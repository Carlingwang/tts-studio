"""任务管理器：SQLite 持久化 + 状态机 + SSE 事件"""
import uuid
import asyncio
import time
from pathlib import Path
from typing import Optional, Callable
from collections import deque
import aiosqlite

from backend.database import get_db, init_db, recover_on_startup
from backend.models import CreateTaskRequest, TaskStatus
from backend.engine.markdown_parser import parse_markdown
from backend.engine.synthesizer import synthesize_full
from backend.providers.mimo import MiMoProvider
from backend.config import settings

# 任务队列
MAX_QUEUE_SIZE = 50
_event_listeners: dict[str, list[asyncio.Queue]] = {}  # task_id → [queue1, queue2, ...]
_event_history: dict[str, deque] = {}  # task_id → deque(maxlen=100)


class TaskManager:
    """任务管理器"""

    def __init__(self):
        self.db: Optional[aiosqlite.Connection] = None
        self._processing = False
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._worker_task: Optional[asyncio.Task] = None

    async def start(self):
        """启动任务管理器"""
        self.db = await get_db()
        await init_db(self.db)
        await recover_on_startup(self.db)
        self._worker_task = asyncio.create_task(self._worker())

    async def stop(self):
        """停止任务管理器"""
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        if self.db:
            await self.db.close()

    async def create_task(self, req: CreateTaskRequest) -> dict:
        """创建合成任务"""
        # 检查队列长度
        cursor = await self.db.execute(
            "SELECT COUNT(*) FROM tasks WHERE status IN ('pending', 'processing')"
        )
        row = await cursor.fetchone()
        queue_size = row[0]

        if queue_size >= MAX_QUEUE_SIZE:
            raise QueueFullError(f"任务队列已满（最大 {MAX_QUEUE_SIZE}）")

        # 处理输入文本
        input_text = req.text
        if req.input_type == "markdown":
            input_text = parse_markdown(req.text)

        task_id = str(uuid.uuid4())

        await self.db.execute("""
            INSERT INTO tasks (id, provider_id, model, voice, input_text, input_type,
                             style_config, status, output_format)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """, (
            task_id,
            req.provider_id or "mimo",
            req.model or settings.MIMO_MODEL,
            req.voice or settings.MIMO_VOICE,
            input_text,
            req.input_type.value,
            req.style_config.model_dump_json(),
            req.output_format.value,
        ))
        await self.db.commit()

        # 初始化事件队列
        _event_listeners[task_id] = []
        _event_history[task_id] = deque(maxlen=100)

        # 加入处理队列
        await self._task_queue.put(task_id)

        return await self.get_task(task_id)

    async def get_task(self, task_id: str) -> dict:
        """获取任务详情"""
        cursor = await self.db.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        )
        row = await cursor.fetchone()
        if not row:
            raise TaskNotFoundError(f"任务不存在: {task_id}")
        return dict(row)

    async def list_tasks(self, limit: int = 20, offset: int = 0) -> dict:
        """列出任务"""
        cursor = await self.db.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset)
        )
        rows = await cursor.fetchall()

        count_cursor = await self.db.execute("SELECT COUNT(*) FROM tasks")
        total = (await count_cursor.fetchone())[0]

        return {"tasks": [dict(r) for r in rows], "total": total}

    async def cancel_task(self, task_id: str) -> dict:
        """取消任务"""
        await self.db.execute("""
            UPDATE tasks SET status = 'cancelled', updated_at = datetime('now')
            WHERE id = ? AND status IN ('pending', 'processing')
        """, (task_id,))
        await self.db.commit()
        return await self.get_task(task_id)

    async def delete_task(self, task_id: str) -> None:
        """删除任务及文件"""
        task = await self.get_task(task_id)
        if task.get("output_path"):
            Path(task["output_path"]).unlink(missing_ok=True)
        await self.db.execute("DELETE FROM chunks WHERE task_id = ?", (task_id,))
        await self.db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        await self.db.commit()

    async def get_audio_path(self, task_id: str) -> Path:
        """获取任务音频文件路径"""
        task = await self.get_task(task_id)
        if not task.get("output_path"):
            raise TaskNotFoundError(f"任务 {task_id} 尚未生成音频")
        return Path(task["output_path"])

    def subscribe_events(self, task_id: str) -> asyncio.Queue:
        """订阅任务 SSE 事件"""
        queue = asyncio.Queue()
        if task_id not in _event_listeners:
            _event_listeners[task_id] = []
        _event_listeners[task_id].append(queue)
        return queue

    def unsubscribe_events(self, task_id: str, queue: asyncio.Queue):
        """取消订阅"""
        if task_id in _event_listeners:
            try:
                _event_listeners[task_id].remove(queue)
            except ValueError:
                pass

    async def _emit_event(self, task_id: str, event_type: str, data: dict):
        """发送 SSE 事件"""
        import json
        event_id = len(_event_history.get(task_id, [])) + 1
        event_data = {"id": event_id, "event": event_type, "data": data}

        # 保存到历史
        if task_id in _event_history:
            _event_history[task_id].append(event_data)

        # 发送给所有订阅者
        for queue in _event_listeners.get(task_id, []):
            await queue.put(event_data)

    async def _worker(self):
        """后台 worker：从队列取任务并执行"""
        while True:
            task_id = await self._task_queue.get()
            try:
                await self._process_task(task_id)
            except Exception as e:
                print(f"[TaskManager] 任务 {task_id} 处理异常: {e}")
            finally:
                self._task_queue.task_done()

    async def _create_provider(self, provider_id: str):
        """根据 provider_id 创建对应的 TTS Provider"""
        import json
        if provider_id == "edge":
            from backend.providers.edge_tts import EdgeTTSProvider
            return EdgeTTSProvider()
        elif provider_id == "openai":
            from backend.providers.openai_tts import OpenAITTSProvider
            cursor = await self.db.execute("SELECT api_key, base_url, config FROM providers WHERE id = ?", (provider_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError(f"Provider not found: {provider_id}")
            config = json.loads(row["config"]) if row["config"] else {}
            return OpenAITTSProvider(
                api_key=row["api_key"] or "",
                base_url=row["base_url"] or "https://api.openai.com/v1",
            )
        else:
            # Default: MiMo
            cursor = await self.db.execute("SELECT api_key, base_url, config FROM providers WHERE id = ?", (provider_id,))
            row = await cursor.fetchone()
            if not row:
                return MiMoProvider()
            return MiMoProvider(api_key=row["api_key"], base_url=row["base_url"])

    async def _process_task(self, task_id: str):
        """处理单个任务"""
        # 更新状态为 processing
        await self.db.execute("""
            UPDATE tasks SET status = 'processing', updated_at = datetime('now')
            WHERE id = ?
        """, (task_id,))
        await self.db.commit()

        task = await self.get_task(task_id)
        start_time = time.time()

        try:
            # 根据 provider_id 创建对应的 provider
            provider_id = task.get("provider_id", "mimo")
            provider = await self._create_provider(provider_id)

            # 预先分段以获取 total_chunks
            from backend.engine.markdown_parser import parse_markdown
            from backend.engine.smart_splitter import split_text
            input_text = task["input_text"]
            chunks = split_text(input_text, max_chars=600)
            total = len(chunks)

            # 更新 total_chunks
            await self.db.execute("""
                UPDATE tasks SET total_chunks = ?, updated_at = datetime('now')
                WHERE id = ?
            """, (total, task_id))

            # 为每个 chunk 创建记录
            for chunk in chunks:
                await self.db.execute("""
                    INSERT OR IGNORE INTO chunks (id, task_id, chunk_index, text_content, status)
                    VALUES (?, ?, ?, ?, 'pending')
                """, (f"{task_id}-{chunk.index}", task_id, chunk.index, chunk.text))
            await self.db.commit()

            # SSE 回调
            async def on_progress(chunk, total, percent, preview, elapsed, eta=None):
                await self._emit_event(task_id, "progress", {
                    "task_id": task_id, "chunk": chunk, "total": total,
                    "percent": percent, "preview": preview,
                    "elapsed": round(elapsed, 1), "eta": round(eta, 1) if eta else None,
                })

            async def on_chunk_done(chunk_index, elapsed):
                await self.db.execute("""
                    UPDATE chunks SET status = 'completed', updated_at = datetime('now')
                    WHERE task_id = ? AND chunk_index = ?
                """, (task_id, chunk_index))
                await self.db.execute("""
                    UPDATE tasks SET completed_chunks = completed_chunks + 1,
                    updated_at = datetime('now') WHERE id = ?
                """, (task_id,))
                await self.db.commit()
                await self._emit_event(task_id, "chunk_completed", {
                    "task_id": task_id, "chunk": chunk_index, "duration": round(elapsed, 1),
                })

            async def on_task_done(audio_bytes):
                output_path = settings.OUTPUT_DIR / f"{task_id}.wav"
                output_path.write_bytes(audio_bytes)
                duration = time.time() - start_time
                await self.db.execute("""
                    UPDATE tasks SET status = 'completed', output_path = ?,
                    duration_seconds = ?, file_size_bytes = ?,
                    updated_at = datetime('now') WHERE id = ?
                """, (str(output_path), round(duration, 1), len(audio_bytes), task_id))
                await self.db.commit()
                await self._emit_event(task_id, "task_completed", {
                    "task_id": task_id, "output": f"/api/tasks/{task_id}/audio",
                    "duration": round(duration, 1), "size": len(audio_bytes),
                })

            async def on_task_failed(chunk_idx, error, retries):
                await self.db.execute("""
                    UPDATE tasks SET status = 'failed', error_log = ?,
                    updated_at = datetime('now') WHERE id = ?
                """, (f"chunk {chunk_idx}: {error} (retries={retries})", task_id))
                await self.db.commit()
                await self._emit_event(task_id, "task_failed", {
                    "task_id": task_id, "chunk": chunk_idx, "error": error,
                    "retries": retries, "skipped": False,
                })

            import json
            style_dict = json.loads(task.get("style_config", "{}"))
            style = __import__('backend.models', fromlist=['StyleConfig']).StyleConfig(**style_dict)

            await synthesize_full(
                text=task["input_text"],
                provider=provider,
                voice=task["voice"],
                model=task["model"],
                style=style,
                on_progress=on_progress,
                on_chunk_done=on_chunk_done,
                on_task_done=on_task_done,
                on_task_failed=on_task_failed,
            )

            await provider.close()

        except Exception as e:
            duration = time.time() - start_time
            await self.db.execute("""
                UPDATE tasks SET status = 'failed', error_log = ?,
                duration_seconds = ?, updated_at = datetime('now')
                WHERE id = ?
            """, (str(e), round(duration, 1), task_id))
            await self.db.commit()
            await self._emit_event(task_id, "task_failed", {
                "task_id": task_id, "error": str(e), "retries": 0, "skipped": False,
            })


class QueueFullError(Exception):
    pass


class TaskNotFoundError(Exception):
    pass
