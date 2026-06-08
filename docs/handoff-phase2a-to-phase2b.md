# Handoff — TTS Studio Phase 2a → Phase 2b

> 日期：2026-06-07
> 状态：Phase 2a 完成，准备进入 Phase 2b（markitdown 文件输入 + 多格式支持）

---

## 一、项目概述

**TTS Studio** 是一个长文本 TTS 合成 Web 应用。核心场景：把 4000+ 字中文金融报告转为 16.9 分钟专业财经博主音频（MiMo V2.5-TTS）。

**技术栈**：FastAPI + React + TailwindCSS v4 + SQLite + MiMo TTS API
**设计语言**：Open Design（衬线标题、强调色 #2563eb、暖白 #fafaf9、hairline 边框）

---

## 二、设计规格书

**完整规格书**：`~/tts-studio/docs/superpowers/specs/2026-06-07-tts-studio-design.md`（827 行，v1.3，自包含文档）

**PRD**：`~/tts-studio/docs/prd-tts-studio.md`（685 行）

---

## 三、Phase 2a 已完成内容

### 3.1 项目结构（当前）

```
~/tts-studio/
├── .env                          # MiMo API key
├── .venv/                        # Python 3.14 venv（/opt/homebrew/bin/python3.14）
├── backend/
│   ├── config.py                 # 配置（从 .env 读取）
│   ├── database.py               # SQLite 6 表 schema + 启动恢复 + MiMo seed
│   ├── models.py                 # Pydantic 模型（请求/响应/SSE 事件）
│   ├── main.py                   # FastAPI v0.2.0（8 个路由组 + 静态文件托管）
│   ├── task_manager.py           # 任务队列（asyncio.Queue + 单 worker + SSE 事件分发）
│   ├── api/
│   │   ├── tasks.py              # 7 端点：CRUD + cancel + audio + SSE progress
│   │   ├── providers.py          # [Phase 2a] Provider CRUD（GET/POST/PUT/DELETE）
│   │   ├── voices.py             # [Phase 2a] 音色列表 + 试听
│   │   ├── preview.py            # [Phase 2a] 快速试听
│   │   ├── config.py             # [Phase 2a] 配置读写
│   │   └── files.py              # [Phase 2b 起点] 文件上传端点（骨架已创建，待完善）
│   ├── engine/
│   │   ├── markdown_parser.py    # Markdown → 纯文本
│   │   ├── smart_splitter.py     # 智能分段（章节/段落/句子/逗号四级）
│   │   ├── audio_normalizer.py   # PCM16 透传
│   │   ├── audio_concatenator.py # PCM 拼接 + 静音 + 5-10ms fade
│   │   └── synthesizer.py        # 逐段合成 + 3 次重试
│   └── providers/
│       ├── base.py               # TTSProvider 抽象基类
│       └── mimo.py               # MiMo V2/V2.5 全系列（8 音色，5 风格预设）
├── data/
│   ├── tts_studio.db             # SQLite
│   ├── outputs/                  # WAV 输出
│   └── uploads/                  # 上传文件目录（已创建）
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # 路由：/ 合成, /history 历史, /settings 设置
│   │   ├── main.tsx
│   │   ├── index.css             # Open Design token + 暗色主题
│   │   ├── pages/
│   │   │   ├── QuickMode.tsx     # 核心合成页（文本/模型/音色/风格选择 + SSE 进度 + 结果）
│   │   │   ├── History.tsx       # 任务历史列表（播放/下载/删除）
│   │   │   └── Settings.tsx      # Provider 管理
│   │   ├── components/
│   │   │   ├── ProgressBar.tsx   # 合成进度条
│   │   │   └── AudioPlayer.tsx   # 音频播放器 + 下载
│   │   ├── hooks/
│   │   │   ├── useSSE.ts         # SSE hook（含 Last-Event-ID 断线重连）
│   │   │   └── useProviders.ts   # Provider 数据
│   │   └── lib/
│   │       ├── types.ts          # TS 类型 + 5 种风格预设 + MODEL_VOICES 映射
│   │       ├── api.ts            # API 客户端（所有端点）
│   │       └── utils.ts          # cn() 工具函数
│   ├── package.json
│   ├── tailwind.config.ts
│   └── vite.config.ts            # 代理 /api → localhost:8000
├── docs/
│   ├── prd-tts-studio.md
│   ├── superpowers/specs/2026-06-07-tts-studio-design.md
│   ├── handoff-phase1-to-phase2a.md
│   └── handoff-phase2a-to-phase2b.md  # 本文件
└── docker-compose.yml            # Phase 4
```

### 3.2 已完成的 API 端点

```
# Phase 1
POST   /api/tasks                     创建合成任务
GET    /api/tasks                     列出任务（分页）
GET    /api/tasks/{id}                任务详情
DELETE /api/tasks/{id}                删除任务
POST   /api/tasks/{id}/cancel         取消任务
GET    /api/tasks/{id}/audio          下载/播放音频
GET    /api/tasks/{id}/progress       SSE 实时进度

# Phase 2a
GET    /api/providers                 Provider 列表
POST   /api/providers                 添加 Provider
PUT    /api/providers/{id}            更新 Provider
DELETE /api/providers/{id}            删除 Provider
GET    /api/voices                    音色列表
POST   /api/voices/{id}/preview       试听音色
POST   /api/preview                   单段快速试听
GET    /api/config                    当前配置
PUT    /api/config                    更新配置

# Phase 2b 骨架（已有端点，待完善实现）
POST   /api/files/upload              文件上传 + 文本提取（骨架）
POST   /api/files/convert             仅转换不创建任务（骨架）
GET    /api/files/formats             支持的格式列表（骨架）
```

### 3.3 端到端验证结果

```
前端 UI 渲染：QuickMode 完整渲染（模型/音色/风格选择器、进度条、播放器） ✅
后端 API：providers/voices/tasks CRUD 全部通过 ✅
合成测试：短文本 → 1 段 → 1.8s → WAV ✅
Vite 代理：/api 正确代理到 localhost:8000 ✅
TypeScript 编译：零错误 ✅
Vite 生产构建：成功（33 modules, 252KB JS） ✅
```

---

## 四、Phase 2a 遇到的问题及解决方案

### 4.1 React Refresh 在 headless 浏览器中失败
- **问题**：`$RefreshReg$ is not defined`，Browserbase headless 环境中 Vite HMR WebSocket 时序问题
- **解决**：`index.html` 中添加 fallback script
  ```html
  <script>
    window.$RefreshReg$ = window.$RefreshReg$ || function() {};
    window.$RefreshSig$ = window.$RefreshSig$ || function() { return function(type) { return type; }; };
  </script>
  ```

### 4.2 npm devDependencies 不安装
- **问题**：`~/.npmrc` 中 `omit=dev` 导致 `npm install` 跳过 devDependencies
- **解决**：`npm install --include=dev`

### 4.3 @vitejs/plugin-react-swc 不兼容 Vite 8
- **问题**：`_jsxDEV is not a function`，SWC plugin v4.3.1 不支持 Vite 8
- **解决**：回退到 `@vitejs/plugin-react` + fallback script

### 4.4 MiMo V2/V2.5 音色混用导致 400
- **问题**：默认模型 `mimo-v2-tts`，但音色列表包含 V2.5 音色（如白桦），MiMo API 返回 400
- **解决**：
  - 添加 `MODEL_VOICES` 映射字典（V2: 3 色, V2.5: 8 色）
  - 默认模型改为 `mimo-v2.5-tts`
  - 音色下拉框按选中模型过滤
  - 新增模型选择器下拉框

### 4.5 MiMo Provider API Key 未存入 DB
- **问题**：seed 时未读取 `.env` 中的 `MIMO_API_KEY`
- **解决**：`database.py` 的 `init_db()` 从 `settings.MIMO_API_KEY` 读取并写入 providers 表

### 4.6 Python 3.14 兼容性
- **注意**：必须用 `/opt/homebrew/bin/python3.14`，系统 Python 3.9 有 numpy 架构问题
- **venv 路径**：`~/tts-studio/.venv/`

---

## 五、Phase 2b 计划

### 目标

集成微软 **markitdown** 库（147k ⭐），支持上传 PDF/Word/PPT/Excel/HTML/EPub 等文件，自动转换为 Markdown 后合成语音。

### 为什么选 markitdown 而不是 marker-pdf

| 维度 | marker-pdf | markitdown (微软) |
|------|-----------|-------------------|
| Stars | ~20k | **147k** |
| 重量 | 需要 ML 模型，安装 ~2GB | **纯 Python，pip install 一行** |
| 格式 | 仅 PDF | **PDF/Word/PPT/Excel/HTML/CSV/JSON/XML/EPub/YouTube** |
| API | 较复杂 | **一行**：`MarkItDown().convert("file.pdf").text_content` |
| 维护 | 社区 | **微软 AutoGen 团队** |
| Token 效率 | 输出 Markdown | 输出 Markdown（原生 LLM 友好） |

### 具体任务

#### 后端

1. **安装 markitdown**
   ```bash
   source ~/tts-studio/.venv/bin/activate
   pip install 'markitdown[pdf,docx,pptx,xlsx]'
   ```

2. **engine/file_converter.py** — 文件转换模块
   - 封装 markitdown，提供 `convert_file(path) -> str` 和 `convert_bytes(bytes, filename) -> str`
   - 自动检测文件类型（按扩展名）
   - 错误处理：格式不支持、转换失败、文件过大
   - 文件大小限制：50MB

3. **api/files.py** — 文件 API 完善
   - `POST /api/files/upload`：上传文件 → markitdown 转 Markdown → 创建 TTS 任务
   - `POST /api/files/convert`：仅转换预览（不创建任务），返回 Markdown 文本
   - `GET /api/files/formats`：返回支持的格式列表及限制
   - 文件保存到 `data/uploads/` 目录

4. **task_manager.py** — 任务管理器扩展
   - `create_task()` 新增 `file_path` 参数支持
   - 当 `input_type` 为 pdf/docx/pptx 等时，先调用 file_converter 转 Markdown，再走现有 pipeline

5. **models.py** — 新增 Pydantic 模型
   - `UploadResponse`：file_id, filename, format, char_count, estimated_minutes, preview（前 500 字）

#### 前端

6. **QuickMode.tsx** — 文件上传 UI
   - 文本输入区上方添加「上传文件」按钮（Phase 2a 已有 text/markdown 切换，扩展支持文件）
   - 文件选择器（accept: .pdf,.docx,.pptx,.xlsx,.html,.csv,.json,.epub）
   - 上传进度指示
   - 上传成功后自动填充文本预览区（显示转换后的 Markdown）
   - 字数统计和预估时长更新

7. **api.ts** — 新增文件 API 客户端
   - `uploadFile(file: File, options)`: multipart/form-data 上传
   - `convertFile(file: File)`: 仅转换预览

8. **types.ts** — 新增类型
   - `UploadResponse`
   - `SupportedFormats`

### 已有的 API 端点（可直接对接）

```
POST   /api/tasks                     创建任务（已有，需扩展支持 file_path）
POST   /api/files/upload              [待完善] 文件上传 + 创建任务
POST   /api/files/convert             [待完善] 仅转换预览
GET    /api/files/formats             [待完善] 支持的格式列表
```

### 待实现的端点

```
POST   /api/files/upload              文件上传 + markitdown 转换 + 创建 TTS 任务
POST   /api/files/convert             仅转换（返回 Markdown 预览，不创建任务）
GET    /api/files/formats             支持的格式列表（含大小限制）
```

---

## 六、关键设计决策

| 决策 | 选择 | 原因 |
|------|------|------|
| 前端框架 | React + Vite + TailwindCSS v4 | 用户选择 |
| React 插件 | @vitejs/plugin-react + fallback | SWC plugin 不兼容 Vite 8 |
| 文件转换 | markitdown (微软) | 147k ⭐，轻量，多格式，一行 API |
| 默认 TTS 模型 | mimo-v2.5-tts | 8 音色，自然语言风格控制 |
| 模型-音色映射 | 前端 MODEL_VOICES 字典 | 防止 V2/V2.5 音色混用 |
| 文件存储 | data/uploads/ | 与 outputs/ 并列 |

---

## 七、MiMo TTS API 参考

```
POST {MIMO_BASE_URL}/chat/completions
Header: api-key: {MIMO_API_KEY}
（需在 .env 中配置，或在设置页添加 Provider 时填写）
```
V2.5 请求体：
{
  "model": "mimo-v2.5-tts",
  "messages": [
    {"role": "user", "content": "风格指令"},
    {"role": "assistant", "content": "待合成文本"}
  ],
  "audio": {"format": "pcm16", "voice": "苏打"},
  "stream": false
}

响应：choices[0].message.audio.data → base64 PCM16LE

音色：V2.5 八色（苏打/白桦/冰糖/茉莉/Mia/Chloe/Milo/Dean）
风格预设：financial_anchor / audiobook / news_broadcast / teaching / podcast
```

---

## 八、启动命令

```bash
# 后端
cd ~/tts-studio
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 前端（开发）
cd ~/tts-studio/frontend
npm run dev   # → http://localhost:5173

# 前端（生产构建 → FastAPI 托管）
npm run build
# 然后启动后端，自动 serve frontend/dist/

# API 文档
open http://localhost:8000/docs
```

---

## 九、注意事项

1. **Python 版本**：必须用 `/opt/homebrew/bin/python3.14`，系统 Python 3.9 有 numpy 架构问题
2. **MiMo API Key**：需在 `.env` 中配置 `MIMO_API_KEY`，或在设置页添加 MiMo Provider 时填写
3. **npm 问题**：`~/.npmrc` 有 `omit=dev`，安装 devDependencies 需加 `--include=dev`
4. **端口**：后端 8000，前端 5173
5. **CORS**：已全开（开发阶段）
6. **数据库**：SQLite 在 `~/tts-studio/data/tts_studio.db`，可删除重建
7. **uploads 目录**：`~/tts-studio/data/uploads/` 已创建
8. **markitdown 依赖**：需额外 `pip install 'markitdown[pdf,docx,pptx,xlsx]'`，PDF 转换依赖 `pdfminer.six`，Word 依赖 `python-docx`
9. **文件大小限制**：建议 50MB，前端也要做客户端校验
10. **暗色主题**：CSS 变量已就绪（`prefers-color-scheme: dark`），未经充分测试

---

## 十、建议加载的 Skills

- `frontend-dev` 或 `frontend-skill` — 前端开发
- `taste-skill` — UI 审美
- `diagnose` — 遇到 bug 时使用
- `verification-before-completion` — 完成前验证

---

## 十一、相关文件

- `~/tts-studio/.env`：MiMo API key
- `~/2026年6月美股大跌_横纵分析报告.md`：16KB 测试报告
- `~/.hermes/config.yaml`：含 MiMo API key
- `~/mimo_tts_retry.py`：参考 TTS 脚本
