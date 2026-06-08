# TTS Studio — 设计规格书

> 版本：v1.3 | 日期：2026-06-07 | 状态：修订完成（自包含文档）
> 设计语言：Open Design（nexu-io/open-design）
> 技术栈：FastAPI + React + TailwindCSS + shadcn/ui

---

## 一、架构审核与调整

### 原架构问题

| # | 问题 | 影响 | 调整 |
|---|------|------|------|
| 1 | 缺少音频格式归一化层 | MiMo 输出 PCM16、OpenAI 输出 MP3、Edge 输出 MP3——无法直接拼接 | 新增 AudioNormalizer 模块 |
| 2 | 分段器不感知 Provider | MiMo 限 600 字、OpenAI 按模型 token 限制配置——统一 600 字会浪费 OpenAI 的能力 | SmartSplitter 接受 `max_chars` 参数，按 Provider 配置 |
| 3 | 任务队列用内存 | 服务器重启丢失所有进行中任务 | 用 SQLite 持久化任务状态，启动时恢复未完成任务 |
| 4 | 缺少文本预处理层 | PDF 提取、URL 抓取、Markdown 解析混在 API 路由里 | 新增 TextExtractor 模块，统一处理多源输入 |
| 5 | 没有音频后处理 | 段间拼接有爆音风险，响度不一致 | 新增 AudioPostProcessor（crossfade + 响度标准化） |
| 6 | Provider 抽象太薄 | 不同 Provider 的错误码、限速策略、重试逻辑差异大 | 每个 Provider 实现独立的错误处理和限速策略 |

### 修订后架构

```
浏览器 (React SPA)
    │
    │  HTTP REST + SSE
    ▼
┌─────────────────────────────────────────────────────────┐
│  FastAPI Application                                     │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  API Layer                                           │ │
│  │  ├─ /api/tasks        CRUD + SSE progress           │ │
│  │  ├─ /api/providers    配置管理                       │ │
│  │  ├─ /api/voices       音色列表 + 试听                │ │
│  │  └─ /api/files        上传/下载                      │ │
│  └──────────────────────┬──────────────────────────────┘ │
│                         │                                │
│  ┌──────────────────────▼──────────────────────────────┐ │
│  │  Task Manager                                        │ │
│  │  ├─ 任务状态: pending → processing → completed       │ │
│  │  │              ↘ failed / cancelled                  │ │
│  │  ├─ chunk 状态: pending → processing → completed     │ │
│  │  │               ↘ failed / cancelled                 │ │
│  │  ├─ 单进程 worker（无并发竞争）                       │ │
│  │  ├─ 启动恢复: 遗留 processing → pending              │ │
│  │  ├─ asyncio 后台任务                                 │ │
│  │  └─ SSE 事件: progress | chunk_completed             │ │
│  │                  task_completed | task_failed          │ │
│  └──────────────────────┬──────────────────────────────┘ │
│                         │                                │
│  ┌──────────────────────▼──────────────────────────────┐ │
│  │  TTS Engine (核心编排器)                              │ │
│  │                                                      │ │
│  │  TextExtractor ──→ SmartSplitter ──→ Synthesizer     │ │
│  │       │                  │                 │         │ │
│  │  PDF/MD/Text          按 Provider 配置     逐段合成    │ │
│  │  (URL: Phase 3)        分段 (按模型能力)              │ │
│  │                                         │           │ │
│  │                              AudioNormalizer         │ │
│  │                              (→ PCM16 24kHz)         │ │
│  │                                         │           │ │
│  │                              AudioConcatenator       │ │
│  │                              (拼接 + 静音 + fade)    │ │
│  │                                         │           │ │
│  │                              AudioPostProcessor      │ │
│  │                              (响度标准化             │ │
│  │                               + 转码 MP3/OGG/FLAC)        │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  Provider Registry                                   │ │
│  │  ├─ MiMoProvider (V2 + V2.5 全系列，4 模型)          │ │
│  │  ├─ OpenAIProvider (tts-1/hd + gpt-4o-mini-tts)      │ │
│  │  ├─ EdgeProvider (免费, 数百种音色, 动态获取)              │ │
│  │  ├─ ElevenLabsProvider                              │ │
│  │  └─ CustomProvider (任意 OpenAI 兼容端点)            │ │
│  │                                                      │ │
│  │  每个 Provider 实现:                                 │ │
│  │  - synthesize(text, voice, style) → raw_audio       │ │
│  │  - list_voices() → Voice[]                          │ │
│  │  - preview(voice_id) → raw_audio                    │ │
│  │  - normalize(raw_audio) → pcm16_bytes               │ │
│  │  - handle_error(response) → retry/fail/skip         │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  Storage                                             │ │
│  │  ├─ SQLite (aiosqlite) — 任务/分段/Provider 配置     │ │
│  │  ├─ uploads/  — 上传的 PDF/MD 文件                   │ │
│  │  ├─ outputs/  — 生成的音频文件                       │ │
│  │  └─ cache/    — 分段音频缓存（断点续传用）           │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

### 新增模块说明

**TextExtractor**：统一文本提取入口（产品支持 text / PDF / Markdown；Phase 1 仅 text + Markdown，PDF 在 Phase 2b）
- PDF → pymupdf 提取文本，保留段落结构
- Markdown → 格式剥离 + 表格→口语转换
- 纯文本 → 直接透传
- ⚠️ URL 抓取推迟到 Phase 3（需处理 SSRF 防护、超时、内容大小限制、robots.txt）

**AudioNormalizer**：格式归一化
- MiMo PCM16 24kHz → 直接透传（已是目标格式，零转换开销）
- OpenAI MP3 → ffmpeg 解码为 PCM16 24kHz
- Edge MP3 → ffmpeg 解码为 PCM16 24kHz
- ElevenLabs MP3 → ffmpeg 解码为 PCM16 24kHz
- 输出统一：PCM16LE, 24kHz, 单声道
- MiMo Provider 的 `normalize()` 方法直接返回原始字节，不做任何处理

**AudioConcatenator**：段间拼接 + 短 fade
- 在段落之间插入可配置的静音（默认 1.0 秒，章节间 2.0 秒）
- 每段首尾做 5-10ms fade-in/fade-out（消除拼接爆音）
- 输出：连续的 PCM16 字节流

**AudioPostProcessor**：全局信号后处理（Phase 3+）
- 响度标准化（-16 LUFS，广播标准）
- 格式转码（WAV/MP3/OGG/FLAC，通过 ffmpeg）
- 完整 crossfade（高级段间平滑，Phase 3）

---

## 二、数据模型

```sql
-- ============================================================
-- Schema version tracking (migration strategy)
-- ============================================================
CREATE TABLE schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT DEFAULT (datetime('now')),
    description TEXT
);
INSERT INTO schema_version (version, description) VALUES (2, 'v1.2 schema update');

-- ============================================================
-- Application settings (key-value config store)
-- ============================================================
CREATE TABLE settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,               -- JSON string
    updated_at  TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- Provider 配置
-- ============================================================
CREATE TABLE providers (
    id          TEXT PRIMARY KEY,            -- uuid
    name        TEXT NOT NULL,               -- "MiMo TTS"
    type        TEXT NOT NULL
                CHECK (type IN ('mimo','openai','edge','elevenlabs','custom')),
    base_url    TEXT,
    api_key     TEXT,                        -- Fernet 加密存储
    config      TEXT DEFAULT '{}',           -- JSON: 模型、默认音色等
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- 合成任务
-- ============================================================
CREATE TABLE tasks (
    id               TEXT PRIMARY KEY,
    provider_id      TEXT REFERENCES providers(id),
    model            TEXT,
    voice            TEXT,
    input_text       TEXT,                    -- 原始输入文本
    input_type       TEXT
                     CHECK (input_type IN ('text','pdf','markdown')),
    input_file_path  TEXT,                    -- 上传文件路径（如有）
    style_config     TEXT DEFAULT '{}',       -- JSON: 风格配置
    status           TEXT DEFAULT 'pending'
                     CHECK (status IN ('pending','processing','completed','failed','cancelled')),
    total_chunks     INTEGER DEFAULT 0,
    completed_chunks INTEGER DEFAULT 0,
    failed_chunks    INTEGER DEFAULT 0,
    output_path      TEXT,
    output_format    TEXT DEFAULT 'wav'
                     CHECK (output_format IN ('wav','mp3','ogg','flac')),
    duration_seconds REAL,
    file_size_bytes  INTEGER,
    error_log        TEXT,
    created_at       TEXT DEFAULT (datetime('now')),
    updated_at       TEXT DEFAULT (datetime('now'))
);

-- ============================================================
-- 音频分段
-- ============================================================
CREATE TABLE chunks (
    id               TEXT PRIMARY KEY,
    task_id          TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    chunk_index      INTEGER NOT NULL,
    text_content     TEXT NOT NULL,
    style_override   TEXT,                    -- 段落级风格覆盖（Pro Mode）
    audio_path       TEXT,                    -- 缓存的音频文件路径
    duration_seconds REAL,
    status           TEXT DEFAULT 'pending'
                     CHECK (status IN ('pending','processing','completed','failed','cancelled')),
    retry_count      INTEGER DEFAULT 0,
    error_message    TEXT,
    created_at       TEXT DEFAULT (datetime('now')),
    updated_at       TEXT DEFAULT (datetime('now')),
    UNIQUE (task_id, chunk_index)
);
-- Update trigger for chunks
-- 注：SQLite 递归触发器默认关闭，此 trigger 不会递归触发。
-- 实现时也可选择在应用层手动维护 updated_at，更简单可控。
CREATE TRIGGER chunks_updated_at AFTER UPDATE ON chunks
BEGIN UPDATE chunks SET updated_at = datetime('now') WHERE id = NEW.id; END;

-- ============================================================
-- Provider 音色缓存
-- ============================================================
CREATE TABLE voices (
    id           TEXT PRIMARY KEY,
    provider_id  TEXT NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    voice_id     TEXT NOT NULL,              -- Provider 内部 ID
    display_name TEXT,
    language     TEXT,
    gender       TEXT,
    preview_path TEXT,                       -- 预览音频缓存路径
    is_favorite  INTEGER DEFAULT 0,
    metadata     TEXT DEFAULT '{}',          -- JSON: 额外信息
    created_at   TEXT DEFAULT (datetime('now')),
    UNIQUE (provider_id, voice_id)
);

-- ============================================================
-- Indexes
-- ============================================================
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_created ON tasks(created_at DESC);
CREATE INDEX idx_chunks_task ON chunks(task_id, chunk_index);
CREATE INDEX idx_chunks_status ON chunks(status) WHERE status IN ('pending','processing');
CREATE INDEX idx_voices_provider ON voices(provider_id);
CREATE INDEX idx_voices_favorites ON voices(is_favorite) WHERE is_favorite = 1;
```

### 启动恢复机制

应用启动时，Task Manager 执行以下恢复逻辑（单进程约束）：

```python
async def recover_on_startup(db: aiosqlite.Connection):
    """服务器重启后恢复任务状态"""
    await db.execute("""
        UPDATE tasks SET status = 'pending', updated_at = datetime('now')
        WHERE status = 'processing'
    """)
    await db.execute("""
        UPDATE chunks SET status = 'pending', updated_at = datetime('now')
        WHERE status = 'processing'
    """)
    await db.commit()
```

### API Key 加密方案

使用 **Fernet 对称加密** 保护 Provider API Key：

- 加密密钥来源：`.env` 中的 `APP_SECRET_KEY`，即 Fernet key——32 字节 url-safe base64 编码后的字符串（44 字符，末尾含 `=`）
- 未配置或格式非法时：**拒绝保存 API Key**，返回 500 错误并提示用户在 `.env` 中配置
- 生成命令：`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- 存储：`providers.api_key` 字段存储 Fernet 加密后的密文
- 读取时解密：Provider Registry 加载时自动解密

### 任务队列策略

单 worker FIFO 队列，并发任务数为 1。
- 最大队列长度：50 个 pending 任务。
- 超出响应：`429 Too Many Requests`，Body 为 `{"error": "queue_full", "max": 50}`。

---

## 三、API 设计

### 核心端点

```
# 任务 [Phase 1]
POST   /api/tasks                     创建合成任务（Phase 1: text/markdown，Phase 2b: +pdf）
GET    /api/tasks                     列出任务（分页）
GET    /api/tasks/{id}                任务详情
DELETE /api/tasks/{id}                删除任务及文件
POST   /api/tasks/{id}/cancel         取消进行中的任务
GET    /api/tasks/{id}/audio          下载/播放音频文件
GET    /api/tasks/{id}/progress       SSE 实时进度流

# 快速试听 [Phase 2a]
POST   /api/preview                   单段文本试听
POST   /api/preview/batch             多音色对比试听

# 文本处理 [Phase 1: markdown, Phase 2b: +pdf]
POST   /api/extract                   上传文件提取文本（PDF/MD）
POST   /api/parse-markdown            Markdown → 语音文本预览

# Provider [Phase 2a]
GET    /api/providers                 已配置的 Provider 列表
POST   /api/providers                 添加 Provider
PUT    /api/providers/{id}            更新
DELETE /api/providers/{id}            删除
GET    /api/providers/{id}/models     Provider 的模型列表

# 音色 [Phase 2a: 基础, Phase 3: design/clone]
GET    /api/voices                    所有音色（跨 Provider）
GET    /api/voices?provider_id=xxx    指定 Provider 的音色
POST   /api/voices/{id}/preview       试听音色
POST   /api/voices/favorites          收藏/取消收藏
POST   /api/voices/design             MiMo Voice Design       [Phase 3]
POST   /api/voices/clone              MiMo Voice Clone         [Phase 3]

# 配置 [Phase 2a]
GET    /api/config                    当前配置
PUT    /api/config                    更新配置
```

### SSE 进度格式

每个 SSE 事件包含递增 `id`，用于断线重连时补发遗漏事件。

```
id: 1
event: progress
data: {"task_id":"abc","chunk":7,"total":19,"percent":37,"preview":"崩塌：6月5日...","elapsed":120,"eta":200}

id: 2
event: chunk_completed
data: {"task_id":"abc","chunk":6,"duration":73.0}

id: 3
event: task_completed
data: {"task_id":"abc","output":"/api/tasks/abc/audio","duration":1012,"size":48562176}

id: 4
event: task_failed
data: {"task_id":"abc","chunk":9,"error":"API timeout","retries":3,"skipped":true}
```

**前端重连策略**：
1. 使用浏览器原生 `EventSource`，断线后自动重连
2. 重连时携带 `Last-Event-ID` header（EventSource 原生支持）
3. 服务端根据 `id` 补发遗漏事件（内存保留最近 100 条）
4. 若事件已过期（任务已完成），前端调用 `GET /api/tasks/{id}` 补齐最终状态

---

## 四、前端设计（Open Design 语言）

### 设计原则

遵循 Open Design 平台设计规范：

1. **单一强调色**：每个页面最多使用 2 次强调色（主按钮 + 一个标记）
2. **衬线标题**：标题使用 serif 字体（Charter / Georgia / Iowan Old Style），正文 sans-serif
3. **等宽数字**：所有数字/数据使用 monospace 字体
4. **边框不用背景色**：用 hairline border 分隔，不用色块填充
5. **留白慷慨**：段落间距 ≥ 24px，区块间距 ≥ 56px
6. **不发明新 class**：所有 UI 元素基于设计系统的 token

### 色彩系统

```css
:root {
  --bg-primary:    #fafaf9;
  --bg-secondary:  #ffffff;
  --bg-tertiary:   #f5f5f4;
  --border:        #e7e5e4;
  --text-primary:  #1c1917;
  --text-secondary:#78716c;
  --text-tertiary: #a8a29e;
  --accent:        #2563eb;
  --accent-hover:  #1d4ed8;
  --success:       #16a34a;
  --warning:       #d97706;
  --error:         #dc2626;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg-primary:    #0c0a09;
    --bg-secondary:  #1c1917;
    --bg-tertiary:   #292524;
    --border:        #44403c;
    --text-primary:  #fafaf9;
    --text-secondary:#a8a29e;
    --accent:        #3b82f6;
    --accent-hover:  #60a5fa;
  }
}
```

### 字体系统

```css
--font-display: 'Charter', 'Georgia', 'Iowan Old Style', serif;
--font-body:    'Inter', system-ui, -apple-system, sans-serif;
--font-mono:    'JetBrains Mono', 'SF Mono', 'Menlo', monospace;
```

### Quick Mode 布局

```
┌──────────────────────────────────────────────────────┐
│  <p class="eyebrow">QUICK MODE</p>                   │
│  <h1>将文本转为自然语音</h1>                           │
│  <p class="lead">粘贴文本或上传文件，一键生成音频</p>   │
│                                                      │
│  ┌──────────────────────────────────────────────┐    │
│  │  [📝 文本] [📄 PDF] [📋 Markdown]  ← 标签切换│    │
│  │  ┌────────────────────────────────────────┐  │    │
│  │  │  在此粘贴文本...                        │  │    │
│  │  └────────────────────────────────────────┘  │    │
│  │  4,231 字 · 预估 15 分钟                      │    │
│  └──────────────────────────────────────────────┘    │
│                                                      │
│  ┌──────────────────────────────────────────────┐    │
│  │  Provider  [MiMo V2.5-TTS ▾]                 │    │
│  │  音色      [苏打 ▾]        [🔊 试听]          │    │
│  │  风格预设  [财经播报] [有声书] [新闻] [教学]    │    │
│  │  输出格式  [WAV ▾]  段间停顿 [1.0s ▾]         │    │
│  └──────────────────────────────────────────────┘    │
│                                                      │
│  ┌──────────────────────────────────────────────┐    │
│  │          [ ▶ 开始合成 ]                       │    │
│  │  ████████████████░░░░░  12/19  63%            │    │
│  │  当前: 崩塌：6月5日的交易日...                  │    │
│  └──────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────┘
```

### Pro Mode 布局

```
┌───────────────────────────────────────────────────────────────┐
│  <p class="eyebrow">PRO MODE</p>                              │
│  ┌─── 左侧面板 (35%) ────┐  ┌─── 右侧面板 (65%) ──────────┐  │
│  │  文本分段视图           │  │  风格编辑器                  │  │
│  │  ┌──────────────────┐  │  │  当前段落: #7                │  │
│  │  │ ▶ 1. 标题 (23字) │  │  │  风格指令:                   │  │
│  │  │   5.3s ✅        │  │  │  ┌────────────────────────┐  │  │
│  │  │ ▶ 2. 一句话定义  │  │  │  │沉稳有力，语速适中偏快， │  │  │
│  │  │   32.5s ✅       │  │  │  │关键数据放慢加重         │  │  │
│  │  │ ▶ 3. 纵向分析    │  │  │  └────────────────────────┘  │  │
│  │  │   4.0s ✅        │  │  │  音频标签:                   │  │
│  │  │ ▶ 4. 前传...     │  │  │  [+ 深呼吸] [+ 语速加快]     │  │
│  │  │   100.0s ✅      │  │  │  [+ 停顿] [+ 叹气]           │  │
│  │  └──────────────────┘  │  └──────────────────────────────┘  │
│  │  [合并] [拆分] [重分段]│  │  [▶ 试听本段] [💾 保存]       │  │
│  └────────────────────────┘  └──────────────────────────────┘  │
│                                                                │
│  ⚠️ 切换 Provider/model 时弹窗确认「重新分段」                  │
│     SmartSplitter 按 Provider/model 能力分段，旧 chunk 不可复用  │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  风格曲线                                                 │  │
│  │  语速 ──╲╱──────────╲╱──────                             │  │
│  │  情绪 ──────╲╱╲╱──────────╲╱──                           │  │
│  │  音量 ────────────────────────────                        │  │
│  │       [1] [2] [3] [4] [5] ... [19]                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Provider [MiMo V2.5 ▾]  音色 [苏打 ▾]  格式 [WAV ▾]    │  │
│  │  [ ▶ 合成全部 ]  [ ⏸ 暂停 ]  [ ⏹ 取消 ]                  │  │
│  │  ████████████████░░░░░  14/19  74%  已用: 8min            │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────┘
```

### 音色库页面

```
┌──────────────────────────────────────────────────┐
│  <p class="eyebrow">VOICE LAB</p>                │
│  <h1>音色实验室</h1>                               │
│  [预置音色] [音色设计] [音色克隆]   ← 标签          │
│  ┌──────────────────────────────────────────────┐ │
│  │  Provider: [全部 ▾]  语言: [中文 ▾]           │ │
│  └──────────────────────────────────────────────┘ │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐    │
│  │ 🔊 苏打 │ │ 🔊 冰糖 │ │ 🔊 白桦 │ │ 🔊 茉莉 │    │
│  │ 中文男  │ │ 中文女  │ │ 中文男  │ │ 中文女  │    │
│  │ MiMo   │ │ MiMo   │ │ MiMo   │ │ MiMo   │    │
│  │[试听]⭐│ │[试听]⭐│ │[试听]  │ │[试听]  │    │
│  └────────┘ └────────┘ └────────┘ └────────┘    │
│  ── 音色设计（MiMo Voice Design）──                │
│  ┌──────────────────────────────────────────────┐ │
│  │  描述你想要的音色:                             │ │
│  │  ┌──────────────────────────────────────────┐ │ │
│  │  │一位年迈的老先生，说带北方口音的普通话，   │ │ │
│  │  │语速缓慢而沉稳，嗓音略带沙哑和沧桑感...   │ │ │
│  │  └──────────────────────────────────────────┘ │ │
│  │  合成文本: [在此输入试听文本...]               │ │
│  │  [ ▶ 生成音色 ]                               │ │
│  └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────┘
```

### 设置页面

```
┌──────────────────────────────────────────────────┐
│  <p class="eyebrow">SETTINGS</p>                 │
│  <h1>设置</h1>                                    │
│  ── Provider 管理 ──                              │
│  ┌──────────────────────────────────────────────┐ │
│  │  ✅ MiMo TTS          [编辑] [删除]          │ │
│  │     {MIMO_BASE_URL} · 4 模型 · 8 音色        │ │
│  │  ✅ OpenAI TTS        [编辑] [删除]          │ │
│  │     api.openai.com · 3 模型 · 6 音色         │ │
│  │  ✅ Edge TTS (免费)   [编辑]                  │ │
│  │     无需 API Key · 数百种音色（动态获取）      │ │
│  │  [+ 添加 Provider]                            │ │
│  └──────────────────────────────────────────────┘ │
│  ── 默认配置 ──                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │  默认 Provider    [MiMo V2.5-TTS ▾]          │ │
│  │  默认音色         [苏打 ▾]                    │ │
│  │  默认输出格式     [WAV ▾]                     │ │
│  │  段间停顿         [1.0 秒 ▾]                  │ │
│  │  章节间停顿       [2.0 秒 ▾]                  │ │
│  │  最大分段长度     [按模型配置 ▾]               │ │
│  │  自动重试次数     [3 ▾]                       │ │
│  │  响度标准化       [开启 ▾]                    │ │
│  └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────┘
```

---

## 五、项目结构

```
tts-studio/
├── backend/
│   ├── main.py                  # FastAPI 入口
│   ├── config.py                # 配置管理（.env + SQLite）
│   ├── database.py              # SQLite 连接 + 迁移
│   ├── models.py                # Pydantic 数据模型
│   ├── api/
│   │   ├── tasks.py             # 任务 CRUD + SSE
│   │   ├── providers.py         # Provider 管理
│   │   ├── voices.py            # 音色管理 + 试听
│   │   ├── files.py             # 文件上传/下载
│   │   └── preview.py           # 快速试听
│   ├── engine/
│   │   ├── text_extractor.py    # Text/MD 提取（Phase 2b: +PDF）
│   │   ├── markdown_parser.py   # MD → 语音文本
│   │   ├── smart_splitter.py    # 智能分段（按模型 max_chars）
│   │   ├── synthesizer.py       # 逐段合成编排
│   │   ├── audio_normalizer.py  # 格式归一化 → PCM16
│   │   ├── audio_concatenator.py # PCM 拼接 + 静音 + 短 fade
│   │   └── audio_postprocessor.py # 响度 + 转码（Phase 3+）
│   ├── providers/
│   │   ├── base.py              # TTSProvider 抽象基类
│   │   ├── mimo.py              # MiMo V2 + V2.5 全系列
│   │   ├── openai_tts.py        # OpenAI TTS（Phase 2b）
│   │   ├── edge_tts.py          # Edge TTS（Phase 2b）
│   │   ├── elevenlabs.py        # ElevenLabs（Phase 3）
│   │   └── custom.py            # 自定义 OpenAI 兼容（Phase 3）
│   ├── task_manager.py          # 任务队列 + 状态机
│   └── requirements.txt
├── frontend/
│   ├── prototype/
│   │   └── index.html           # Open Design 视觉原型（设计参考，非生产代码）
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── pages/
│   │   │   ├── QuickMode.tsx    # 简化版（Phase 2a）
│   │   │   ├── ProMode.tsx      # 专业版（Phase 3）
│   │   │   ├── VoiceLab.tsx     # 音色库（Phase 3）
│   │   │   ├── History.tsx      # 历史记录（Phase 2b）
│   │   │   └── Settings.tsx     # 设置（Phase 3）
│   │   ├── components/
│   │   │   ├── TextInput.tsx     # 文本输入区
│   │   │   ├── FileUpload.tsx    # 文件上传
│   │   │   ├── VoiceSelector.tsx # 音色选择器
│   │   │   ├── StyleEditor.tsx   # 风格编辑器（Pro）
│   │   │   ├── ChunkList.tsx     # 分段列表（Pro）
│   │   │   ├── StyleCurve.tsx    # 风格曲线（Pro）
│   │   │   ├── ProgressBar.tsx   # 合成进度
│   │   │   ├── AudioPlayer.tsx   # 音频播放器
│   │   │   └── ProviderConfig.tsx # Provider 配置
│   │   ├── hooks/
│   │   │   ├── useSSE.ts         # SSE（含断线重连）
│   │   │   ├── useProviders.ts   # Provider 数据
│   │   │   └── useVoices.ts      # 音色数据
│   │   └── lib/
│   │       ├── api.ts            # API 客户端
│   │       └── types.ts          # TypeScript 类型
│   ├── package.json
│   ├── tailwind.config.ts
│   └── vite.config.ts
├── docs/
│   ├── prd-tts-studio.md
│   └── superpowers/specs/2026-06-07-tts-studio-design.md
├── docker-compose.yml
├── Dockerfile
├── .env.example
└── README.md
```

---

## 六、MiMo TTS 深度集成规格

### 支持的模型矩阵

| 模型 ID | 功能 | 音色来源 | 风格控制 | 其他 |
|---------|------|---------|---------|------|
| `mimo-v2-tts` | 基础 TTS | 预置 3 色 | `<style>` 标签 | — |
| `mimo-v2.5-tts` | 进阶 TTS | 预置 8 色 | 自然语言 + `(标签)` | 推荐默认 |
| `mimo-v2.5-tts-voicedesign` | 音色设计 | 文本描述生成 | 自然语言 + `(标签)` | user 消息**必填** |
| `mimo-v2.5-tts-voiceclone` | 音色克隆 | 音频样本 | 自然语言 + `(标签)` | voice = `data:{MIME};base64,{B64}` |

### VoiceClone 输入校验规则

| 约束 | 值 | 校验位置 |
|------|------|---------|
| 参考音频格式 | 仅 mp3 / wav | 前端 accept + 后端 content-type |
| Base64 后大小 | ≤ 10 MB（编码后字符串长度，不含 `data:` 前缀） | 后端 base64 长度检查 |
| voice 字段前缀 | `data:{MIME_TYPE};base64,{B64_AUDIO}` | Provider 模块自动拼接 |
| MIME 类型 | `audio/mpeg` (mp3) 或 `audio/wav` (wav) | Provider 模块自动检测 |

```python
def _build_voice_payload(self, audio_path: str) -> str:
    ext = Path(audio_path).suffix.lower()
    mime_map = {".mp3": "audio/mpeg", ".wav": "audio/wav"}
    if ext not in mime_map:
        raise ValueError(f"VoiceClone 仅支持 mp3/wav，收到: {ext}")
    audio_bytes = Path(audio_path).read_bytes()
    b64 = base64.b64encode(audio_bytes).decode()
    if len(b64) > 10 * 1024 * 1024:
        raise ValueError(f"Base64 编码后字符串长度超过 10MB 限制: {len(b64)} chars（不含 data: 前缀）")
    return f"data:{mime_map[ext]};base64,{b64}"
```

### VoiceDesign 输入校验规则

| 约束 | 值 | 校验位置 |
|------|------|---------|
| user 消息 | **必填**（音色描述文本） | API 层强制 |
| 描述长度 | 1-4 句，≤ 500 字 | 前端字数提示 + 后端截断 |
| assistant 消息 | 可选，或设 `optimize_text_preview=true` 自动生成 | API 层逻辑 |

### API 调用模板

```python
async def synthesize(self, text: str, voice: str, style: StyleConfig) -> bytes:
    messages = []
    if self.model.startswith("mimo-v2.5") and style.user_prompt:
        messages.append({"role": "user", "content": style.user_prompt})
    content = text
    if style.style_tag:
        content = f"({style.style_tag}){text}"
    messages.append({"role": "assistant", "content": content})
    payload = {
        "model": self.model,
        "messages": messages,
        "audio": {"format": "pcm16", "voice": voice},
        "stream": False
    }
    response = await self.client.post(self.endpoint, json=payload)
    data = response.json()
    return base64.b64decode(data["choices"][0]["message"]["audio"]["data"])
```

### 预置音色表

```python
MIMO_VOICES = {
    "mimo-v2-tts": [
        {"id": "mimo_default", "name": "MiMo-默认", "lang": "auto", "gender": "neutral"},
        {"id": "default_zh", "name": "中文女声", "lang": "zh", "gender": "female"},
        {"id": "default_en", "name": "英文女声", "lang": "en", "gender": "female"},
    ],
    "mimo-v2.5-tts": [
        {"id": "冰糖", "name": "冰糖", "lang": "zh", "gender": "female"},
        {"id": "茉莉", "name": "茉莉", "lang": "zh", "gender": "female"},
        {"id": "苏打", "name": "苏打", "lang": "zh", "gender": "male"},
        {"id": "白桦", "name": "白桦", "lang": "zh", "gender": "male"},
        {"id": "Mia", "name": "Mia", "lang": "en", "gender": "female"},
        {"id": "Chloe", "name": "Chloe", "lang": "en", "gender": "female"},
        {"id": "Milo", "name": "Milo", "lang": "en", "gender": "male"},
        {"id": "Dean", "name": "Dean", "lang": "en", "gender": "male"},
    ]
}
```

### 风格预设

> ⚠️ **V2/V2.5 兼容提示**：`user_prompt` 仅 V2.5 支持。选择 MiMo V2 时前端提示「V2 仅支持标签风格」，切换为 `style_tag`。

```python
STYLE_PRESETS = {
    "financial_anchor": {
        "name": "财经播报",
        "user_prompt": "你是一位资深财经博主，声音沉稳有力，略带磁性。语速适中偏快，关键数据时放慢加重。",
        "style_tag": "沉稳 专业",
        "chunk_pause": 1.0, "section_pause": 2.0,
    },
    "audiobook": {
        "name": "有声书",
        "user_prompt": "你是一位有声书播音员，声音温暖有感染力，像在给读者讲故事。",
        "style_tag": "温暖 有感染力",
        "chunk_pause": 1.5, "section_pause": 3.0,
    },
    "news_broadcast": {
        "name": "新闻联播",
        "user_prompt": "你是一位新闻主播，声音清晰标准，语速稳定，吐字清晰，庄重而不失亲和力。",
        "style_tag": "标准 庄重",
        "chunk_pause": 0.8, "section_pause": 1.5,
    },
    "teaching": {
        "name": "教学讲解",
        "user_prompt": "你是一位大学教授，声音温和而有条理，语速偏慢，重点处会重复强调。",
        "style_tag": "温和 有条理",
        "chunk_pause": 1.2, "section_pause": 2.5,
    },
    "podcast": {
        "name": "播客主持",
        "user_prompt": "你是一位播客主持人，声音自然放松，像在和听众聊天。",
        "style_tag": "自然 放松",
        "chunk_pause": 1.0, "section_pause": 2.0,
    },
}
```

---

## 七、实施计划

### Phase 1：MVP — 一条完整链路（7 天）

> 目标：文本/Markdown → MiMo → PCM/WAV → 下载。能跑通、能用、能验证。

- [ ] 项目脚手架（FastAPI + SQLite + 目录结构 + .env）
- [ ] 数据库 schema + 迁移 + 启动恢复
- [ ] MiMo Provider（仅 `mimo-v2.5-tts`，预置音色，非流式）
- [ ] Markdown 解析器（格式剥离 + 表格→口语，**不含 PDF**）
- [ ] SmartSplitter（章节/语义/长度，**按 Provider/model 的 `max_chars` 配置，默认 600**）
- [ ] AudioNormalizer（MiMo 透传，**不做 ffmpeg 转换**）
- [ ] AudioConcatenator（PCM 拼接 + 静音间隔 + **首尾 5-10ms 短 fade**，不含 crossfade）
- [ ] TaskManager（SQLite 持久化 + 状态机 + 启动恢复）
- [ ] SSE 进度推送
- [ ] API：`POST /api/tasks`、`GET /api/tasks/{id}`、`GET /api/tasks/{id}/progress`、`GET /api/tasks/{id}/audio`
- [ ] 端到端测试：4000 字 Markdown → 约 16 分钟 WAV

**验收标准：** 粘贴一篇 Markdown 报告 → 选音色 → 合成 → 下载 WAV。风格一致、无爆音、进度实时。

### Phase 2a：前端 Quick Mode（4 天）

- [ ] React + Vite + TailwindCSS + shadcn/ui 脚手架
- [ ] Quick Mode 页面（文本输入 + 音色选择 + 一键合成）
- [ ] 合成进度条 + SSE 订阅（含断线重连）
- [ ] 音频播放器 + 下载
- [ ] Provider 管理页面（添加/编辑/删除，Fernet 加密）
- [ ] 风格预设系统（5 种预设）
- [ ] 暗色主题
- [ ] FastAPI 静态文件托管（生产模式）
- [ ] **切换 Provider/model 时弹窗确认重新分段**

### Phase 2b：PDF + 多 Provider（3 天）

- [ ] PDF 上传 + 文本提取（pymupdf）
- [ ] Edge TTS Provider（免费，数百种音色，动态获取）
- [ ] OpenAI TTS Provider（tts-1 + tts-1-hd + gpt-4o-mini-tts）
- [ ] AudioNormalizer 扩展（ffmpeg MP3→PCM16 转换，未安装 ffmpeg 时降级提示）
- [ ] 音色试听
- [ ] 历史记录页面

### Phase 3：Pro Mode + 音色实验室（6 天）

- [ ] Pro Mode 页面（分段预览 + 逐段风格编辑）
- [ ] StyleEditor 组件（自然语言 + 音频标签）
- [ ] ChunkList 组件（合并/拆分/重分段）
- [ ] 风格曲线编辑器（时间轴视图）
- [ ] Voice Design（MiMo voicedesign 模型）
- [ ] Voice Clone（MiMo voiceclone 模型 + 校验）
- [ ] AudioPostProcessor（crossfade + 响度标准化 + MP3/OGG/FLAC 转码）
- [ ] 断点续传（chunk 级缓存）
- [ ] ElevenLabs Provider
- [ ] Custom Provider（任意 OpenAI 兼容端点）
- [ ] URL 输入（SSRF 防护 + 超时 + 大小限制）
- [ ] 设置页面（默认配置 + 输出目录）

### Phase 4：打磨 + 发布（3 天）

- [ ] README + 使用文档
- [ ] Dockerfile（预装 ffmpeg）+ docker-compose.yml
- [ ] .env.example（含 `APP_SECRET_KEY` 生成说明）
- [ ] 响应式设计（移动端适配）
- [ ] 性能优化
- [ ] 错误提示优化
- [ ] ffmpeg 检测：启动时检测 `ffmpeg`，未安装则禁用 MP3/OGG/FLAC/响度处理，仅支持 WAV 输出，前端显示提示
- [ ] 开源发布

---

## 八、不在范围内

- ❌ 实时流式播放（MiMo V2.5 流式尚未上线）
- ❌ 多用户认证/计费（本地优先，单用户）
- ❌ 移动端原生 App
- ❌ 视频字幕同步
- ❌ 实时语音对话
- ❌ 音乐生成

---

## 九、风险与缓解

| 风险 | 缓解 |
|------|------|
| MiMo API 限速/变更 | Provider 抽象层隔离 + 自动限速检测 |
| 长文合成耗时 | 断点续传 + 分段缓存 + 进度预估 |
| 音频拼接爆音 | 每段首尾 5-10ms fade（Phase 1）+ 完整 crossfade（Phase 3）|
| PDF 提取质量差 | 支持手动编辑 + 多解析库备选 |
| ffmpeg 未安装 | 本机运行时检测：未安装则禁用 MP3/OGG/响度处理，仅支持 WAV；Docker 镜像预装 ffmpeg |

---

*本设计规格基于：已验证的 600 行 Python TTS 引擎、MiMo V2.5-TTS 完整 API 文档、Open Design 设计语言规范。*
