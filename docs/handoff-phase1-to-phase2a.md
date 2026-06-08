# Handoff — TTS Studio Phase 1 → Phase 2a

> 日期：2026-06-07
> 状态：Phase 1 MVP 完成，准备进入 Phase 2a（前端 Quick Mode）

---

## 一、项目概述

**TTS Studio** 是一个长文本 TTS 合成 Web 应用，核心需求来自一个真实场景：把 4000+ 字的中文金融分析报告转换为 16.9 分钟的专业财经博主音频（使用小米 MiMo V2.5-TTS）。

**技术栈**：FastAPI 后端 + React 前端 + SQLite + MiMo TTS API
**设计语言**：Open Design（衬线标题、单一强调色 #2563eb、暖白背景 #fafaf9、hairline 边框）

---

## 二、设计规格书

**完整规格书**：`~/tts-studio/docs/superpowers/specs/2026-06-07-tts-studio-design.md`（827 行，v1.3，自包含文档）

规格书包含 9 章：
1. 架构审核与调整（问题表 + 修订后架构图 + 模块说明）
2. 数据模型（6 表 schema + trigger + 启动恢复 + API Key 加密方案 + 任务队列策略）
3. API 设计（31 端点，全部标注 Phase，含 SSE 格式 + 重连策略）
4. 前端设计（色彩/字体系统 + 5 个页面 ASCII 布局图）
5. 项目结构（完整目录树）
6. MiMo TTS 集成规格（模型矩阵 + VoiceClone/VoiceDesign 校验 + 代码模板 + 音色表 + 5 种风格预设）
7. 实施计划（Phase 1-4 详细 checklist）
8. 不在范围内
9. 风险与缓解

**PRD**：`~/tts-studio/docs/prd-tts-studio.md`（685 行）

---

## 三、Phase 1 已完成内容

### 3.1 项目结构

```
~/tts-studio/
├── .env                          # 环境变量（含 MiMo API key）
├── .env.example                  # 环境变量模板
├── .venv/                        # Python 3.14 venv（/opt/homebrew/bin/python3.14）
├── backend/
│   ├── __init__.py
│   ├── config.py                 # 配置管理（从 .env 读取）
│   ├── database.py               # SQLite schema + 迁移 + 启动恢复 + 默认 Provider seed
│   ├── models.py                 # Pydantic 数据模型（请求/响应/SSE 事件）
│   ├── main.py                   # FastAPI 入口（lifespan 管理 + CORS）
│   ├── task_manager.py           # 任务管理器（核心，303 行）
│   ├── requirements.txt          # 依赖：fastapi, uvicorn, aiosqlite, httpx, python-dotenv, cryptography
│   ├── api/
│   │   ├── __init__.py
│   │   └── tasks.py              # 任务 API（7 端点 + SSE）
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── markdown_parser.py    # Markdown → 纯文本（格式剥离 + 表格→口语）
│   │   ├── smart_splitter.py     # 智能分段（章节/段落/句子/逗号四级）
│   │   ├── audio_normalizer.py   # 音频归一化（Phase 1: MiMo PCM16 透传）
│   │   ├── audio_concatenator.py # PCM 拼接 + 静音间隔 + 5-10ms fade-in/out
│   │   └── synthesizer.py        # 合成编排器（逐段合成 + 3 次重试 + 回调）
│   └── providers/
│       ├── __init__.py
│       ├── base.py               # TTSProvider 抽象基类
│       └── mimo.py               # MiMo Provider（V2 + V2.5 全系列，8 音色，5 风格预设）
├── data/
│   ├── tts_studio.db             # SQLite 数据库（运行时生成）
│   ├── outputs/                  # 合成的 WAV 文件
│   ├── uploads/                  # 上传文件（Phase 2b PDF 用）
│   └── cache/                    # 分段音频缓存（Phase 3 断点续传用）
├── frontend/                     # 空目录，Phase 2a 填充
│   └── prototype/
├── docs/
│   ├── prd-tts-studio.md
│   └── superpowers/specs/2026-06-07-tts-studio-design.md
└── docker-compose.yml            # 未创建（Phase 4）
```

### 3.2 后端模块详情

#### config.py（47 行）
- 从 `.env` 读取所有配置
- `settings` 单例，自动创建输出目录
- `db_path` 属性返回 SQLite 文件路径

#### database.py（147 行）
- `SCHEMA_SQL`：6 表（schema_version, settings, providers, tasks, chunks, voices）
- `TRIGGER_SQL`：chunks 表 updated_at 自动更新
- `init_db()`：创建表 + 插入默认 MiMo Provider（id='mimo'）
- `recover_on_startup()`：遗留 processing 状态重置为 pending
- `get_db()`：aiosqlite 连接，WAL 模式，外键开启

#### models.py（116 行）
- `CreateTaskRequest`：text, provider_id, model, voice, input_type, output_format, style_config
- `TaskResponse`：任务详情（含 status, chunks 进度, output_path 等）
- `StyleConfig`：user_prompt（V2.5）, style_tag（V2）, chunk_pause, section_pause
- SSE 事件模型：progress, chunk_completed, task_completed, task_failed

#### task_manager.py（303 行）— 核心
- `TaskManager` 类：生命周期管理（start/stop）
- `create_task()`：校验队列长度（max 50，超出返回 429）→ 解析文本 → 插入 DB → 加入 asyncio.Queue
- `_worker()`：后台 worker，从队列取任务执行
- `_process_task()`：调用 `synthesize_full()`，更新 chunks/tasks 状态，发送 SSE 事件
- `subscribe_events()` / `unsubscribe_events()`：SSE 事件订阅
- `_emit_event()`：事件分发（内存保留最近 100 条，支持 Last-Event-ID 重连）
- 异常类：`QueueFullError`, `TaskNotFoundError`

#### providers/base.py（74 行）
- `TTSProvider` 抽象基类：name, models, synthesize(), list_voices(), preview()
- `SynthesizeResult`：audio_bytes, format, sample_rate, channels
- `Voice`：id, name, lang, gender

#### providers/mimo.py（143 行）
- `MiMoProvider`：httpx.AsyncClient，header 用 `api-key`（不是 `Authorization: Bearer`）
- `MIMO_VOICES` 字典：mimo-v2-tts（3 色）+ mimo-v2.5-tts（8 色）
- `STYLE_PRESETS` 字典：financial_anchor, audiobook, news_broadcast, teaching, podcast
- `synthesize()`：组装 messages（V2.5 user_prompt + assistant content with style_tag）
- 响应解析：`data["choices"][0]["message"]["audio"]["data"]` → base64 decode → PCM16

#### engine/smart_splitter.py（161 行）
- 四级分段：章节标题 → 空行 → 句子（。！？；） → 逗号（，,、）
- `merge_short_chunks()`：合并 < 50 字的短段到前一段
- 返回 `SplitChunk(index, text, is_section_break)`

#### engine/audio_concatenator.py（113 行）
- `concatenate_pcm_chunks()`：拼接 + 静音间隔 + fade
- `_apply_fade()`：线性 fade-in/fade-out（默认 8ms）
- `_generate_silence()`：PCM16 静音
- `pcm_to_wav()`：PCM16 → WAV（44 字节 header）

#### engine/synthesizer.py（129 行）
- `synthesize_full()`：完整流程（分段 → 逐段合成 → 归一化 → 拼接 → WAV）
- 回调机制：on_progress, on_chunk_done, on_task_done, on_task_failed
- 重试逻辑：3 次，指数退避（1s, 2s, 4s）

#### api/tasks.py（135 行）
- 7 个端点：POST/GET/DELETE tasks, cancel, audio download, SSE progress
- SSE 实现：StreamingResponse + asyncio.Queue + Last-Event-ID 重连
- 错误处理：429 队列满，404 任务不存在

#### main.py（70 行）
- FastAPI lifespan：启动 TaskManager，关闭时清理
- CORS 全开（开发阶段）
- 根路由返回 API 信息，/health 健康检查

### 3.3 端到端验证结果

```
测试 1：短文本
  输入："你好，这是一段测试。"
  结果：1 段，2.1 秒，92KB WAV ✅

测试 2：中等 Markdown
  输入：2026年6月美股大跌（约 500 字）
  结果：多段，18.6 秒，3.2MB WAV ✅

测试 3：完整报告（验收测试）
  输入：~/2026年6月美股大跌_横纵分析报告.md（16KB，约 4000 字）
  分段：47 段
  合成：363 秒（约 6 分钟）
  输出：60MB WAV（PCM 16-bit mono 24kHz，约 16 分钟音频）
  格式验证：RIFF WAVE ✅
```

---

## 四、遇到的问题及解决方案

### 4.1 numpy 架构不匹配（已解决）
- **问题**：系统 Python 3.9 的 numpy 是 x86_64，在 ARM64 Mac 上无法 import
- **解决**：使用纯 stdlib `wave` 模块 + 手动 PCM16 字节操作，不依赖 numpy
- **影响**：`audio_concatenator.py` 使用 `struct.pack/unpack` 处理 PCM 数据

### 4.2 MiMo API 认证头（已解决）
- **问题**：API 认证用 `api-key` header，不是标准的 `Authorization: Bearer`
- **解决**：MiMoProvider 中 `headers={"api-key": self._api_key}`
- **参考**：已验证的脚本 `~/mimo_tts_retry.py`

### 4.3 MiMo API IncompleteRead（已解决）
- **问题**：长文本合成时偶发 IncompleteRead 错误
- **解决**：synthesizer.py 中 3 次重试 + 指数退避

### 4.4 FOREIGN KEY 约束失败（已解决）
- **问题**：创建任务时 `provider_id='mimo'` 在 providers 表中不存在
- **解决**：`init_db()` 中 seed 默认 MiMo Provider（`INSERT OR IGNORE`）

### 4.5 SQLite WAL 锁（已解决）
- **问题**：多次 kill 服务器进程导致 DB 文件损坏（disk I/O error）
- **解决**：删除 `.db` + `.db-wal` + `.db-shm` 文件重新创建
- **预防**：正常使用 `TaskManager.stop()` 关闭连接

### 4.6 规格书压缩问题（已解决）
- **问题**：规格书从 968 行被压缩到 384 行，丢失了 voices 表、前端设计、项目结构、MiMo 集成规格等关键章节
- **解决**：补回所有缺失内容，最终 827 行 v1.3 自包含文档

### 4.7 Python 3.14 兼容性
- **注意**：项目使用 `/opt/homebrew/bin/python3.14`，系统 Python 3.9 不可用
- **venv 路径**：`~/tts-studio/.venv/`
- **pip 命令**：`source .venv/bin/activate && pip install ...`

---

## 五、关键设计决策

| 决策 | 选择 | 原因 |
|------|------|------|
| 后端框架 | FastAPI | Python TTS 生态，async 原生支持 |
| 前端框架 | React + Vite + TailwindCSS + shadcn/ui | 用户选择 |
| 数据库 | SQLite (aiosqlite) | 本地优先，单用户，无需额外服务 |
| 设计语言 | Open Design | 衬线标题、单一强调色、暖白背景 |
| 音频格式 | PCM16 → WAV | MiMo 原生输出，零转换开销 |
| API Key 加密 | Fernet（cryptography 库） | .env 中 APP_SECRET_KEY 派生 |
| 任务队列 | asyncio.Queue + 单 worker | 简单可靠，无并发竞争 |
| 分段策略 | 600 字默认，按模型配置 | MiMo 限 600，OpenAI 可到 4096 |
| 爆音处理 | Phase 1: 5-10ms fade, Phase 3: crossfade | 渐进式实现 |

---

## 六、Phase 2a 计划（前端 Quick Mode）

### 目标
实现 React 前端，让用户可以通过浏览器粘贴文本 → 选音色 → 一键合成 → 下载音频。

### 具体任务

1. **项目脚手架**
   - `frontend/` 下初始化 React + Vite + TypeScript
   - 安装 TailwindCSS + shadcn/ui
   - 配置 `vite.config.ts` 代理 `/api` 到后端 `localhost:8000`

2. **Quick Mode 页面**（核心）
   - 文本输入区（textarea，字数统计 + 预估时长）
   - Provider/音色选择器（下拉框，试听按钮）
   - 风格预设选择（5 种预设卡片）
   - 输出格式选择（WAV/MP3/OGG）
   - 段间停顿设置（滑块或下拉）
   - "开始合成"按钮

3. **合成进度**
   - SSE 订阅（EventSource）
   - 进度条 + 百分比 + 当前段预览
   - 断线重连（指数退避 + Last-Event-ID）

4. **音频播放 + 下载**
   - 合成完成后显示音频播放器（<audio> 元素）
   - 下载按钮
   - 任务历史列表

5. **Provider 管理页面**
   - 添加/编辑/删除 Provider
   - API Key 输入（前端加密或明文传输，后端 Fernet 加密存储）

6. **暗色主题**
   - CSS 变量 + `prefers-color-scheme`

7. **FastAPI 静态文件托管**
   - 生产模式下 FastAPI 直接 serve 前端 build

### 已有的 API 端点（可直接对接）

```
POST   /api/tasks                     创建任务
GET    /api/tasks                     列出任务
GET    /api/tasks/{id}                任务详情
DELETE /api/tasks/{id}                删除
POST   /api/tasks/{id}/cancel         取消
GET    /api/tasks/{id}/audio          下载音频
GET    /api/tasks/{id}/progress       SSE 进度
```

### 待实现的 API（Phase 2a 需要新增）

```
POST   /api/preview                   单段试听
POST   /api/preview/batch             多音色对比
GET    /api/providers                 Provider 列表
POST   /api/providers                 添加 Provider
PUT    /api/providers/{id}            更新
DELETE /api/providers/{id}            删除
GET    /api/voices                    音色列表
POST   /api/voices/{id}/preview       试听音色
GET    /api/config                    配置
PUT    /api/config                    更新配置
```

---

## 七、MiMo TTS API 参考

### 端点
```
POST {MIMO_BASE_URL}/chat/completions
Header: api-key: {MIMO_API_KEY}
（需在 .env 中配置）
```

### 请求体
```json
{
  "model": "mimo-v2.5-tts",
  "messages": [
    {"role": "user", "content": "风格指令（V2.5 only）"},
    {"role": "assistant", "content": "待合成文本"}
  ],
  "audio": {
    "format": "pcm16",
    "voice": "苏打"
  },
  "stream": false
}
```

### 响应
```json
{
  "choices": [{
    "message": {
      "audio": {
        "data": "<base64 编码的 PCM16LE 音频>"
      }
    }
  }]
}
```

### 音色列表
- V2.5: 苏打（男）, 白桦（男）, 冰糖（女）, 茉莉（女）, Mia, Chloe, Milo, Dean
- V2: mimo_default, default_zh, default_en

### 风格控制
- V2.5：`user` message 放自然语言风格指令，`assistant` message 放 `(标签)文本`
- V2：只有 `assistant` message，`(style_tag)文本`

---

## 八、启动命令

```bash
# 启动后端
cd ~/tts-studio
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# API 文档
open http://localhost:8000/docs

# 健康检查
curl http://localhost:8000/health
```

---

## 九、相关文件（不在 tts-studio 目录内）

- `~/mimo_tts_reader.py`：第一版 TTS 脚本（纯 stdlib wave 模块）
- `~/mimo_tts_retry.py`：第二版 TTS 脚本（3 次重试，已验证可用）
- `~/2026年6月美股大跌_横纵分析报告.md`：16KB 测试报告
- `~/2026年6月美股大跌_财经博主播报_v2.wav`：46MB 参考音频（mimo_tts_retry.py 生成）
- `~/.hermes/config.yaml`：含 MiMo API key

---

## 十、建议加载的 Skills

- `open-design-landing` 或 `web-prototype` — 前端设计参考
- `taste-skill` — UI 审美指导
- `shadcn-ui` — 组件库使用
- `gsap-react` — 动画（如果需要）
- `design-md` — 设计系统规范

---

## 十一、注意事项

1. **Python 版本**：必须用 `/opt/homebrew/bin/python3.14`，系统 Python 3.9 有 numpy 架构问题
2. **MiMo API Key**：需在 `.env` 中配置 `MIMO_API_KEY`
3. **APP_SECRET_KEY**：当前为空，Phase 2a 添加 Provider 管理时需要配置（Fernet 加密）
4. **ffmpeg**：当前未安装，Phase 2b 需要（MP3/OGG 转码）
5. **数据库**：SQLite 文件在 `~/tts-studio/data/tts_studio.db`，可随时删除重建
6. **端口**：后端默认 8000，前端开发时 Vite 默认 5173
7. **CORS**：已全开（开发阶段），生产模式需要收紧
