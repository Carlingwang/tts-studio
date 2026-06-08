"""任务 API 端点 + SSE 进度流"""
import json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from backend.models import CreateTaskRequest, TaskResponse, TaskListResponse
from backend.task_manager import TaskManager, QueueFullError, TaskNotFoundError

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

# TaskManager 实例（在 main.py 中注入）
task_manager: TaskManager = None


def set_task_manager(tm: TaskManager):
    global task_manager
    task_manager = tm


@router.post("", response_model=TaskResponse)
async def create_task(req: CreateTaskRequest):
    """创建合成任务"""
    try:
        task = await task_manager.create_task(req)
        return TaskResponse(**task)
    except QueueFullError as e:
        raise HTTPException(status_code=429, detail={"error": "queue_full", "max": 50, "message": str(e)})


@router.get("", response_model=TaskListResponse)
async def list_tasks(limit: int = 20, offset: int = 0):
    """列出任务"""
    result = await task_manager.list_tasks(limit=limit, offset=offset)
    return TaskListResponse(
        tasks=[TaskResponse(**t) for t in result["tasks"]],
        total=result["total"],
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """任务详情"""
    try:
        task = await task_manager.get_task(task_id)
        return TaskResponse(**task)
    except TaskNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """删除任务及文件"""
    try:
        await task_manager.delete_task(task_id)
        return {"ok": True}
    except TaskNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{task_id}/cancel", response_model=TaskResponse)
async def cancel_task(task_id: str):
    """取消进行中的任务"""
    try:
        task = await task_manager.cancel_task(task_id)
        return TaskResponse(**task)
    except TaskNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{task_id}/audio")
async def get_audio(task_id: str):
    """下载/播放音频文件"""
    try:
        audio_path = await task_manager.get_audio_path(task_id)
        return FileResponse(
            path=str(audio_path),
            media_type="audio/wav",
            filename=f"tts_studio_{task_id[:8]}.wav",
        )
    except TaskNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{task_id}/progress")
async def get_progress(task_id: str, request: Request):
    """SSE 实时进度流"""
    try:
        # 验证任务存在
        await task_manager.get_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")

    queue = task_manager.subscribe_events(task_id)

    async def event_stream():
        try:
            # 先发送历史事件（支持 Last-Event-ID 重连）
            last_event_id = request.headers.get("Last-Event-ID")
            if last_event_id:
                from backend.task_manager import _event_history
                history = _event_history.get(task_id, deque())
                for event in history:
                    if event["id"] > int(last_event_id):
                        yield _format_sse(event)

            # 实时事件
            while True:
                event = await queue.get()
                yield _format_sse(event)

                # 任务结束事件后关闭
                if event["event"] in ("task_completed", "task_failed"):
                    break
        finally:
            task_manager.unsubscribe_events(task_id, queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _format_sse(event: dict) -> str:
    """格式化 SSE 事件"""
    lines = []
    if "id" in event:
        lines.append(f"id: {event['id']}")
    lines.append(f"event: {event['event']}")
    lines.append(f"data: {json.dumps(event['data'], ensure_ascii=False)}")
    lines.append("")
    return "\n".join(lines) + "\n"
