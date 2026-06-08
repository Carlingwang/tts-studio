# TTS Studio

长文本 TTS 合成平台 — 将 Markdown、PDF、Word 等文档转换为自然语音。

[![Python 3.14](https://img.shields.io/badge/Python-3.14-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-green.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 功能特性

### ✅ 已完成（Phase 1-2b）

| 功能 | 说明 |
|------|------|
| **Quick Mode** | 粘贴文本或上传文件 → 选音色 → 一键合成 → 下载 WAV |
| **文件上传** | 支持 PDF/Word/PPT/Excel/HTML/CSV/JSON/XML/EPub，基于微软 [markitdown](https://github.com/microsoft/markitdown) |
| **Markdown 导出** | 上传文件后可导出为 .md 文件 |
| **多 Provider** | MiMo TTS（V2/V2.5）+ Edge TTS（免费，无需 API Key） |
| **音色试听** | 选择音色后实时试听 |
| **风格预设** | 5 种预设：财经播报、有声书、新闻播报、教学讲解、播客 |
| **SSE 进度** | 实时合成进度，支持断线重连 |
| **任务历史** | 查看/播放/下载/删除历史任务 |
| **暗色主题** | 跟随系统偏好自动切换 |
| **智能分段** | 4 级分段（章节→段落→句子→逗号），自动合并短段 |
| **音频拼接** | PCM 拼接 + 段间静音 + fade-in/out |

### 🔜 计划中

| Phase | 内容 |
|-------|------|
| **Phase 3** | Pro Mode（逐段风格编辑）、音色实验室（Voice Design/Clone）、断点续传、MP3/OGG 转码 |
| **Phase 4** | Docker 部署、README、响应式设计、开源发布 |

详见 [设计规格书](docs/superpowers/specs/2026-06-07-tts-studio-design.md)。

---

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3.14 + FastAPI + aiosqlite |
| 前端 | React 19 + Vite + TypeScript + TailwindCSS v4 |
| 数据库 | SQLite（WAL 模式） |
| TTS | MiMo V2.5-TTS + Edge TTS（微软） |
| 文件转换 | markitdown（微软，147k ⭐） |
| 音频 | 纯 stdlib wave 模块（无 numpy 依赖） |

---

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/Carlingwang/tts-studio.git
cd tts-studio
```

### 2. 后端

```bash
# 创建虚拟环境
/opt/homebrew/bin/python3.14 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r backend/requirements.txt
pip install 'markitdown[pdf,docx,pptx,xlsx]'
pip install edge-tts

# 配置环境变量
cp .env.example .env
# 编辑 .env，可选配置 MiMo API Key

# 启动后端
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### 3. 前端

```bash
cd frontend

# 安装依赖（注意：需要 --include=dev）
npm install --include=dev

# 开发模式
npm run dev
# 访问 http://localhost:5173

# 或构建生产版本（由 FastAPI 托管）
npm run build
```

### 4. 访问

- **前端**：http://localhost:5173
- **API 文档**：http://localhost:8000/docs
- **健康检查**：http://localhost:8000/health

---

## 项目结构

```
tts-studio/
├── backend/
│   ├── api/
│   │   ├── tasks.py          # 任务 CRUD + SSE 进度
│   │   ├── providers.py      # Provider 管理
│   │   ├── voices.py         # 音色列表 + 试听
│   │   ├── files.py          # 文件上传 + markitdown 转换
│   │   ├── preview.py        # 快速试听
│   │   └── config.py         # 配置管理
│   ├── engine/
│   │   ├── smart_splitter.py # 智能分段
│   │   ├── synthesizer.py    # 合成编排器
│   │   ├── audio_concatenator.py  # PCM 拼接 + fade
│   │   ├── audio_normalizer.py    # 音频格式归一化
│   │   ├── file_converter.py      # markitdown 封装
│   │   └── markdown_parser.py     # Markdown 解析
│   ├── providers/
│   │   ├── base.py           # TTSProvider 抽象基类
│   │   ├── mimo.py           # MiMo TTS（V2 + V2.5）
│   │   ├── edge_tts.py       # Edge TTS（免费）
│   │   └── openai_tts.py     # OpenAI TTS（可配置端点）
│   ├── main.py               # FastAPI 入口
│   ├── task_manager.py       # 任务队列 + 状态机
│   ├── database.py           # SQLite schema + 迁移
│   ├── models.py             # Pydantic 数据模型
│   └── config.py             # 配置管理
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── QuickMode.tsx # 合成页
│   │   │   ├── History.tsx   # 历史记录
│   │   │   └── Settings.tsx  # 设置页
│   │   ├── components/
│   │   │   ├── ProgressBar.tsx   # 进度条
│   │   │   ├── AudioPlayer.tsx   # 音频播放器
│   │   │   └── FileUpload.tsx    # 文件上传 + 导出
│   │   ├── hooks/
│   │   │   ├── useSSE.ts        # SSE 订阅
│   │   │   └── useProviders.ts  # Provider 数据
│   │   └── lib/
│   │       ├── api.ts           # API 客户端
│   │       ├── types.ts         # TypeScript 类型
│   │       └── utils.ts         # 工具函数
│   └── vite.config.ts
├── docs/
│   ├── prd-tts-studio.md
│   └── superpowers/specs/
├── .env.example
├── .gitignore
└── README.md
```

---

## API 端点

### 任务

```
POST   /api/tasks                  创建合成任务
GET    /api/tasks                  列出任务
GET    /api/tasks/{id}             任务详情
DELETE /api/tasks/{id}             删除任务
POST   /api/tasks/{id}/cancel      取消任务
GET    /api/tasks/{id}/audio       下载音频
GET    /api/tasks/{id}/progress    SSE 实时进度
```

### Provider

```
GET    /api/providers              Provider 列表
POST   /api/providers              添加 Provider
PUT    /api/providers/{id}         更新
DELETE /api/providers/{id}         删除
```

### 音色

```
GET    /api/voices                 音色列表（支持 provider_id + model 筛选）
POST   /api/voices/{id}/preview    试听音色
```

### 文件

```
POST   /api/files/upload           上传文件 → 转 Markdown
POST   /api/files/export           上传文件 → 导出 .md
GET    /api/files/formats          支持的格式列表
```

### 其他

```
POST   /api/preview                快速试听
GET    /api/config                 获取配置
PUT    /api/config                 更新配置
GET    /health                     健康检查
```

---

## 设计语言

遵循 [Open Design](https://github.com/nexu-io/open-design) 规范：

- **衬线标题**：Charter / Georgia
- **单一强调色**：#2563eb
- **暖白背景**：#fafaf9
- **hairline 边框**
- **留白慷慨**

---

## 致谢

- [markitdown](https://github.com/microsoft/markitdown) — 微软文件转 Markdown 工具
- [edge-tts](https://github.com/rany2/edge-tts) — 免费 Edge TTS Python 库
- [MiMo TTS](https://xiaomimimo.com) — 小米语音合成 API

---

## License

MIT
