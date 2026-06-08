# PRD: TTS Studio — 长文语音合成工作台

> 版本：v1.0 | 日期：2026-06-07 | 作者：Kayson + Hermes Agent

---

## 一、问题陈述

### 核心痛点

当前市面上的 TTS 工具存在三个根本性缺陷：

1. **长文断裂**：几乎所有 TTS 平台对单次请求有长度限制（通常 1000-4000 字），用户无法一次性将一篇长文（如研报、论文、小说章节）转为连贯的语音内容。现有工具要么截断、要么报错，没有智能分段+无缝拼接的方案。

2. **风格失控**：长文合成时，各段落之间的语气、语速、情绪不一致。第 1 段像财经主播，第 5 段像念课文，听感割裂。

3. **Provider 锁定**：每个 TTS 平台都有自己的 SDK 和 API 格式，用户切换模型（如从 MiMo 换到 OpenAI）需要重写代码。没有统一的抽象层。

### 真实场景验证

2026年6月6日，我们成功将一篇 4000+ 字的美股大跌横纵分析报告（含表格、数据、多章节结构）通过 MiMo V2.5-TTS 合成为 16.9 分钟的专业财经播报音频。过程中遇到并解决了：文本长度限制、Markdown→口语转换、PCM16 音频拼接、风格一致性控制、网络超时重试等全部工程问题。这个方案已经验证可行，现在需要产品化。

---

## 二、解决方案

**TTS Studio** 是一个本地优先的长文语音合成工作台，核心能力：

- **智能长文引擎**：自动将任意长度的文本拆分为最优大小的段落，逐段合成后无缝拼接为完整音频
- **多 Provider 统一接入**：通过统一抽象层支持 MiMo、OpenAI、ElevenLabs、Edge 等主流 TTS 服务
- **双模式交互**：简化版一键出音频；专业版支持逐段风格微调、音色设计、情绪曲线编辑
- **多源输入**：支持 PDF 上传、Markdown 导入、纯文本粘贴、URL 抓取
- **音色实验室**：预览试听、自定义音色设计（MiMo Voice Design）、音色克隆（MiMo Voice Clone）

---

## 三、用户画像与使用场景

### 用户画像

| 角色 | 典型需求 | 使用频率 |
|------|---------|---------|
| 财经博主/分析师 | 将研报转为播报音频，发布到播客/视频号 | 每周 2-3 次 |
| 内容创作者 | 将文章/小说转为有声内容 | 每周 1-2 次 |
| 知识工作者 | 将会议纪要/技术文档转为音频，通勤时听 | 每天 1 次 |
| 教育从业者 | 将课件/教材转为语音讲解 | 每周 3-5 次 |
| 开发者 | 通过 API 集成到自己的应用中 | 持续 |

### 核心使用场景

**场景 1：财经博主生成播报**（已验证）
- 输入：一篇 4000 字的 Markdown 研报
- 期望输出：16 分钟专业财经播报，语气随内容变化（震惊→分析→判断）
- 关键需求：风格一致性、数据读音准确、段落间自然停顿

**场景 2：有声书制作**
- 输入：一本 5 万字的小说 PDF
- 期望输出：按章节分割的多段音频，角色对话有不同音色
- 关键需求：角色音色切换、长时长支持、章节管理

**场景 3：快速试听**
- 输入：一段 200 字的产品介绍
- 期望输出：5 秒内听到不同音色的试听对比
- 关键需求：低延迟、多音色并行预览

---

## 四、功能规格

### 4.1 简化版（Quick Mode）

面向：快速出音频、不想学习复杂配置的用户

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 文本输入 | 粘贴或输入任意长度文本 | P0 |
| PDF 上传 | 上传 PDF 自动提取文本（保留段落结构） | P0 |
| Markdown 导入 | 导入 .md 文件，自动转换为口语化文本 | P0 |
| 一键合成 | 选择音色 → 点击"生成" → 下载音频 | P0 |
| 音色选择 | 下拉列表选择预置音色，附带 5 秒试听 | P0 |
| 进度显示 | 显示当前合成进度（第 N 段/共 M 段） | P0 |
| 历史记录 | 保存最近 20 次合成任务，可回听/下载 | P1 |
| 风格预设 | 提供 5-8 种风格预设（财经播报/有声书/新闻/教学/广告/客服） | P1 |

### 4.2 专业版（Pro Mode）

面向：对语音品质有高要求、需要精细控制的专业用户

| 功能 | 描述 | 优先级 |
|------|------|--------|
| 分段预览 | 显示文本分段结果，可手动调整分割点 | P0 |
| 逐段风格 | 每段独立设置风格标签、语速、情绪 | P0 |
| 风格曲线 | 时间轴视图，可视化编辑整篇的情绪/语速曲线 | P1 |
| 音色设计 | 通过自然语言描述自定义音色（MiMo Voice Design） | P1 |
| 音色克隆 | 上传参考音频，克隆目标音色（MiMo Voice Clone） | P1 |
| 音频标签编辑器 | 在文本中插入 [停顿] [呼吸] [叹气] 等细粒度控制标签 | P1 |
| 多音色轨道 | 不同段落/角色使用不同音色，类似多轨混音 | P2 |
| 导出格式 | WAV / MP3 / OGG，可选采样率和比特率 | P0 |
| SSML 支持 | 兼容 W3C SSML 标准，可直接粘贴 SSML 代码 | P2 |
| 批量任务 | 队列管理多个合成任务，支持优先级排序 | P2 |

### 4.3 Provider 管理

| 功能 | 描述 | 优先级 |
|------|------|--------|
| Provider 配置 | 添加/编辑/删除 TTS Provider，存储 API Key | P0 |
| MiMo TTS（首选） | 完整支持 V2-TTS 和 V2.5-TTS 全系列模型 | P0 |
| OpenAI TTS | 支持 tts-1 / tts-1-hd，alloy/echo/fable/onyx/nova/shimmer 音色 | P1 |
| Edge TTS | 免费，支持 400+ 音色，无需 API Key | P1 |
| ElevenLabs | 高品质语音克隆，支持 29 种语言 | P2 |
| 自定义 Provider | 用户可配置任意 OpenAI 兼容的 TTS 端点 | P1 |
| 模型切换 | 同一任务中可切换 Provider，自动重新合成 | P1 |
| 音色试听 | 每个 Provider 的音色列表附带预设文本试听 | P0 |

---

## 五、MiMo TTS 深度集成（P0 最高优先级）

基于小米 MiMo 开放平台文档（2026.05.28 更新），完整实现以下能力：

### 5.1 支持的模型

| 模型 | 用途 | 音色来源 |
|------|------|---------|
| `mimo-v2-tts` | 基础 TTS | 预置音色：mimo_default / default_zh / default_en |
| `mimo-v2.5-tts` | 进阶 TTS（推荐） | 预置精品音色：冰糖/茉莉/苏打/白桦/Mia/Chloe/Milo/Dean |
| `mimo-v2.5-tts-voicedesign` | 自定义音色 | 用户通过文本描述生成音色 |
| `mimo-v2.5-tts-voiceclone` | 音色克隆 | 上传音频样本复刻音色 |

### 5.2 风格控制（双模式）

**自然语言控制**（放在 `role: user` 的 content 中）：
- 用户用自然语言描述期望的语音风格
- 支持导演模式：角色 + 场景 + 指导三维度
- 示例："用沉稳有力的男声播报财经新闻，语速适中偏快，关键数据时放慢加重"

**音频标签控制**（放在 `role: assistant` 的 content 中）：
- 整体风格标签：`(磁性 专业)` 置于文本开头
- 细粒度标签：在文本任意位置插入 `[深呼吸]` `[语速加快]` `[冷笑]` 等
- 支持的标签类别：语速与节奏、情绪状态、语音特征、哭笑表达

### 5.3 API 调用规范

```
Endpoint: https://api.xiaomimimo.com/v1/chat/completions
Header:   api-key: {MIMO_API_KEY}
Method:   POST

Body:
{
  "model": "mimo-v2.5-tts",
  "messages": [
    {"role": "user", "content": "风格指令（可选）"},
    {"role": "assistant", "content": "目标合成文本"}
  ],
  "audio": {
    "format": "wav|pcm16",
    "voice": "苏打"
  },
  "stream": false|true
}

Response:
{
  "choices": [{
    "message": {
      "audio": {
        "data": "<base64编码的音频数据>"
      }
    }
  }]
}
```

### 5.4 长文引擎核心逻辑

```
输入文本
  ↓
[Markdown解析器] → 剥离格式标记，表格→口语转换
  ↓
[智能分段器] → 按章节/语义/长度（≤600字）切分
  ↓
[风格一致性引擎] → 为每段注入统一的 user message 风格指令
  ↓
[并发合成器] → 逐段调用 TTS API（带重试+限速）
  ↓
[音频拼接器] → PCM16→WAV，段间插入可配置静音
  ↓
[后处理器] → 可选 MP3 转码、响度标准化、元数据写入
  ↓
输出文件
```

### 5.5 MiMo 特有功能实现

| 功能 | 简化版 | 专业版 |
|------|--------|--------|
| 预置音色选择 | ✅ 下拉选择 | ✅ 下拉 + 试听 |
| 风格预设 | ✅ 5种预设 | ✅ 自定义编辑 |
| 自然语言风格 | ❌ | ✅ 完整支持 |
| 音频标签 | ❌ | ✅ 可视化编辑器 |
| 导演模式 | ❌ | ✅ 三维度编辑 |
| Voice Design | ❌ | ✅ 文本描述→音色 |
| Voice Clone | ❌ | ✅ 上传音频→克隆 |
| 唱歌模式 | ❌ | P2 |

---

## 六、长文引擎详细设计

### 6.1 Markdown 解析器

```python
# 伪代码
def md_to_speech(text):
    1. 移除元数据（YAML frontmatter）
    2. 表格转换：
       - 个股表格 → "来看个股跌幅榜，美光暴跌13.25%，英特尔暴跌11.28%..."
       - 指数表格 → "纳斯达克收于25709点，跌幅4.18%..."
       - 风格/参数表格 → 跳过
    3. 移除链接、代码块、图片引用
    4. 加粗 → 去标记（语音中不需要）
    5. 标题 → 保留为自然口语（"来看第一章，纵向分析"）
    6. 来源列表 → 跳过
    7. 保留段落结构
```

### 6.2 智能分段器

分段策略（优先级从高到低）：
1. **章节边界**：遇到章节标题（一、二、三、…）强制分段
2. **子章节边界**：遇到子标题分段（但不强制，如果当前段很短则合并）
3. **长度限制**：单段不超过配置的 `max_chars`（默认 600 字，可调 200-1500）
4. **语义完整**：不在句子中间断开，优先在段落结尾分段
5. **表格完整性**：同一表格的数据归入同一段

### 6.3 音频拼接器

- 输入格式：PCM16LE，24kHz 单声道（MiMo 输出格式）
- 段间静音：可配置 0.5-3.0 秒（默认 1.0 秒）
- 章节间静音：可配置 1.0-5.0 秒（默认 2.0 秒）
- 输出格式：WAV（无损）/ MP3（需 ffmpeg）/ OGG（需 ffmpeg）
- 响度标准化：可选 -16 LUFS（广播标准）

### 6.4 容错机制

- 单段合成失败：自动重试 3 次（间隔 2/4/8 秒指数退避）
- 全部重试失败：跳过该段，标记为缺失，在最终音频中插入静音占位
- API 限速：自动检测 429 响应，动态调整并发数
- 断点续传：已合成的段落缓存到本地，任务中断后可从断点恢复

---

## 七、技术架构

### 7.1 技术选型

| 层 | 技术 | 理由 |
|----|------|------|
| 前端 | Next.js 14 + React + TailwindCSS | SSR、组件化、快速开发 |
| UI 组件 | shadcn/ui | 可定制、美观、与 Tailwind 集成 |
| 后端 | Next.js API Routes (Edge Runtime) | 与前端同仓库，低延迟 |
| 音频处理 | FFmpeg (via fluent-ffmpeg) | 格式转换、响度标准化 |
| 任务队列 | BullMQ + Redis | 长任务管理、断点续传、优先级 |
| 存储 | SQLite (via better-sqlite3) | 用户配置、任务历史、音色缓存 |
| 文件存储 | 本地文件系统 | 音频文件、上传的 PDF |
| TTS SDK | 统一 Provider 抽象层 | 一个接口对接所有 TTS 服务 |

### 7.2 Provider 抽象层

```typescript
// 核心接口（伪代码）
interface TTSProvider {
  name: string;
  models: TTSModel[];
  voices: TTSVoice[];
  
  // 合成单段
  synthesize(request: SynthesizeRequest): Promise<AudioChunk>;
  
  // 流式合成（如果支持）
  synthesizeStream?(request: SynthesizeRequest): AsyncIterable<AudioChunk>;
  
  // 获取可用音色
  listVoices(): Promise<TTSVoice[]>;
  
  // 试听音色
  previewVoice(voiceId: string, text?: string): Promise<AudioChunk>;
}

interface SynthesizeRequest {
  text: string;           // 目标文本
  voice: string;          // 音色 ID
  style?: StyleConfig;    // 风格配置
  format: 'wav' | 'pcm16' | 'mp3';
  sampleRate: number;     // 采样率
}

interface StyleConfig {
  // 通用
  speed?: number;         // 0.5-2.0
  pitch?: number;         // -12 到 +12
  emotion?: string;       // 情绪标签
  
  // MiMo 专用
  userPrompt?: string;    // 自然语言风格指令
  styleTag?: string;      // 音频标签 (磁性 专业)
  audioTags?: string[];   // 细粒度标签 [深呼吸] [语速加快]
  
  // OpenAI 专用
  instructions?: string;  // OpenAI style instructions
}
```

### 7.3 Provider 实现计划

| Provider | 模型 | 音色数 | 免费额度 | 实现优先级 |
|----------|------|--------|---------|-----------|
| MiMo V2.5-TTS | 3个 | 8+自定义+克隆 | 限时免费 | P0（首个实现） |
| MiMo V2-TTS | 1个 | 3 | 限时免费 | P0（兼容） |
| Edge TTS | 1个 | 400+ | 完全免费 | P1 |
| OpenAI TTS | 2个 | 6 | 按量计费 | P1 |
| ElevenLabs | 3个 | 自定义+克隆 | 免费额度 | P2 |
| 自定义端点 | 用户指定 | 用户指定 | — | P1 |

### 7.4 数据模型

```
// Provider 配置
providers {
  id: string (PK)
  name: string           // "MiMo TTS"
  type: enum             // "mimo" | "openai" | "edge" | "elevenlabs" | "custom"
  base_url: string
  api_key: string (encrypted)
  config: json           // Provider 特有配置
  is_active: boolean
  created_at: timestamp
}

// 合成任务
tasks {
  id: string (PK)
  provider_id: string (FK)
  model: string
  voice: string
  input_text: text       // 原始输入文本
  input_type: enum       // "text" | "pdf" | "markdown" | "url"
  style_config: json     // 风格配置
  status: enum           // "pending" | "processing" | "completed" | "failed" | "cancelled"
  total_chunks: int
  completed_chunks: int
  output_path: string    // 输出文件路径
  output_format: enum
  duration_seconds: float
  file_size_bytes: int
  error_log: text
  created_at: timestamp
  completed_at: timestamp
}

// 音频分段缓存
chunks {
  id: string (PK)
  task_id: string (FK)
  chunk_index: int
  text_content: text
  audio_path: string     // 缓存的 PCM/WAV 文件路径
  duration_seconds: float
  status: enum           // "pending" | "completed" | "failed"
  retry_count: int
  created_at: timestamp
}

// 音色收藏
voices {
  id: string (PK)
  provider_id: string (FK)
  voice_id: string       // Provider 内部 ID
  display_name: string
  language: string
  gender: string
  preview_url: string    // 预览音频路径
  is_favorite: boolean
  custom_config: json    // Voice Design / Clone 的配置
}
```

---

## 八、用户界面设计

### 8.1 页面结构

```
/                          → 首页（快速开始）
/studio                    → 合成工作台（主页面）
  ├── 简化版标签页          → 一键合成
  └── 专业版标签页          → 精细控制
/voices                    → 音色库
  ├── 预置音色              → 按 Provider 浏览
  ├── 音色设计              → MiMo Voice Design
  └── 音色克隆              → MiMo Voice Clone
/history                   → 历史记录
/settings                  → 设置
  ├── Provider 管理         → 添加/编辑 Provider
  ├── 默认配置              → 默认 Provider、音色、格式
  └── 关于                  → 版本、许可证
```

### 8.2 合成工作台 — 简化版

```
┌─────────────────────────────────────────────┐
│  📝 输入文本                                  │
│  ┌─────────────────────────────────────────┐ │
│  │                                         │ │
│  │  [粘贴文本] 或 [上传PDF] 或 [导入MD]     │ │
│  │                                         │ │
│  │  ─────────────────────────────────────  │ │
│  │  文本内容预览...                         │ │
│  │  ─────────────────────────────────────  │ │
│  │                                         │ │
│  └─────────────────────────────────────────┘ │
│  字数统计: 4,231 字 | 预估时长: ~15 分钟       │
├─────────────────────────────────────────────┤
│  🎤 音色选择                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│  │ 🔊 苏打   │ 🔊 冰糖   │ 🔊 白桦   │ ... │
│  │  中文男声  │  中文女声  │  中文男声  │     │
│  │ [试听]    │ [试听]    │ [试听]    │     │
│  └──────────┘ └──────────┘ └──────────┘     │
├─────────────────────────────────────────────┤
│  🎨 风格预设                                  │
│  [财经播报] [有声书] [新闻联播] [教学讲解]      │
│  [广告配音] [客服话术] [睡前故事] [播客主持]    │
├─────────────────────────────────────────────┤
│  ⚙️ 输出设置                                  │
│  格式: [WAV ▾]  段间停顿: [1.0s ▾]            │
├─────────────────────────────────────────────┤
│         [ ▶️ 开始合成 ]                       │
│  ┌─────────────────────────────────────────┐ │
│  │  ████████████░░░░░░░░░  12/19 段 63%   │ │
│  │  当前: 第7章 - 半导体个股暴跌            │ │
│  └─────────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
```

### 8.3 合成工作台 — 专业版

```
┌─────────────────────────────────────────────┐
│ 左侧面板 (40%)          │ 右侧面板 (60%)     │
│                         │                    │
│ 📝 文本分段视图          │ 🎨 风格编辑器       │
│                         │                    │
│ ┌───────────────────┐   │ 当前段落: #7        │
│ │ ▶ 1. 标题 (23字)  │   │                    │
│ │   5.3秒 ✅        │   │ 风格指令:           │
│ │                   │   │ ┌──────────────┐   │
│ │ ▶ 2. 一句话定义   │   │ │沉稳有力，语速  │   │
│ │   (150字)         │   │ │适中偏快，关键  │   │
│ │   32.5秒 ✅       │   │ │数据放慢加重    │   │
│ │                   │   │ └──────────────┘   │
│ │ ▶ 3. 纵向分析     │   │                    │
│ │   (13字)          │   │ 音频标签:           │
│ │   4.0秒 ✅        │   │ [深呼吸] [语速+10%] │
│ │                   │   │ [停顿1秒] [叹气]    │
│ │ ▶ 4. 前传...     │   │                    │
│ │   (512字)         │   │ ┌──────────────┐   │
│ │   100.0秒 ✅      │   │ │(磁性 专业)    │   │
│ │                   │   │ │2026年6月5日， │   │
│ │ ▶ 5. ...         │   │ │美国三大股指   │   │
│ │                   │   │ │全线暴跌...    │   │
│ └───────────────────┘   │ └──────────────┘   │
│                         │                    │
│ [合并段落] [拆分段落]    │ [▶ 试听本段] [💾 保存]│
│ [重新分段]              │                    │
├─────────────────────────┴────────────────────┤
│ 📊 风格曲线                                   │
│ ┌───────────────────────────────────────────┐ │
│ │ 语速 ─────╲╱──────────╲╱─────            │ │
│ │ 情绪 ──╲╱──────╲╱╲╱──────────╲╱──       │ │
│ │ 音量 ──────────────────────────────       │ │
│ │      [1] [2] [3] [4] [5] ... [19]        │ │
│ └───────────────────────────────────────────┘ │
│                                              │
│  Provider: [MiMo V2.5-TTS ▾]                │
│  音色: [苏打 ▾]  输出: [WAV 24kHz ▾]          │
│                                              │
│  [ ▶️ 合成全部 ]  [ ⏸ 暂停 ]  [ ⏹ 取消 ]     │
│  ████████████████░░░░░  14/19  74%  已用时: 8分│
└──────────────────────────────────────────────┘
```

---

## 九、API 设计

### 9.1 REST API

```
POST   /api/tasks                    → 创建合成任务
GET    /api/tasks                    → 获取任务列表
GET    /api/tasks/:id                → 获取任务详情
DELETE /api/tasks/:id                → 删除任务
POST   /api/tasks/:id/cancel         → 取消任务
POST   /api/tasks/:id/retry          → 重试失败的段落

POST   /api/synthesize/preview       → 快速试听单段（不创建任务）
POST   /api/synthesize/upload        → 上传 PDF/MD 文件
GET    /api/synthesize/progress/:id  → SSE 实时进度推送

GET    /api/providers                → 获取已配置的 Provider 列表
POST   /api/providers                → 添加 Provider
PUT    /api/providers/:id            → 更新 Provider
DELETE /api/providers/:id            → 删除 Provider
GET    /api/providers/:id/voices     → 获取 Provider 的音色列表

GET    /api/voices                   → 获取所有音色（跨 Provider）
POST   /api/voices/preview           → 试听指定音色
POST   /api/voices/design            → MiMo Voice Design 生成音色
POST   /api/voices/clone             → MiMo Voice Clone 克隆音色
```

### 9.2 WebSocket / SSE 进度推送

```json
// SSE 事件流
event: progress
data: {
  "task_id": "abc123",
  "status": "processing",
  "current_chunk": 7,
  "total_chunks": 19,
  "percent": 37,
  "current_text_preview": "崩塌：6月5日的交易日...",
  "elapsed_seconds": 120,
  "estimated_remaining_seconds": 200
}

event: chunk_complete
data: {
  "task_id": "abc123",
  "chunk_index": 6,
  "duration_seconds": 73.0,
  "audio_url": "/api/chunks/abc123/6/audio"
}

event: task_complete
data: {
  "task_id": "abc123",
  "output_url": "/api/tasks/abc123/audio",
  "total_duration_seconds": 1012,
  "file_size_bytes": 48562176
}

event: error
data: {
  "task_id": "abc123",
  "chunk_index": 9,
  "error": "API timeout after 180s",
  "retry_count": 3,
  "will_retry": false
}
```

---

## 十、实施计划

### Phase 1：核心引擎 + MiMo 集成（2 周）

**目标：能用，跑通完整的长文→音频流程**

- [ ] 项目脚手架（Next.js + TailwindCSS + shadcn/ui）
- [ ] MiMo TTS Provider 实现（V2 + V2.5 全系列）
- [ ] Markdown 解析器（表格→口语、格式剥离）
- [ ] 智能分段器（章节/语义/长度三策略）
- [ ] 音频拼接器（PCM16→WAV，可配置静音）
- [ ] 简化版 UI（文本输入 + 音色选择 + 一键合成）
- [ ] 合成进度 SSE 推送
- [ ] 基础错误处理和重试
- [ ] 任务历史（SQLite）

**验收标准：** 上传一篇 4000 字 Markdown 报告 → 选择苏打音色 → 一键生成 16 分钟 WAV 文件，全程风格一致。

### Phase 2：专业版 UI + 多 Provider（2 周）

**目标：专业用户可用，支持主流 TTS 服务**

- [ ] 专业版 UI（分段预览 + 逐段风格编辑）
- [ ] 音频标签可视化编辑器
- [ ] 自然语言风格控制面板
- [ ] PDF 上传 + 文本提取（pdf-parse）
- [ ] Edge TTS Provider 实现
- [ ] OpenAI TTS Provider 实现
- [ ] Provider 管理页面（添加/编辑/删除）
- [ ] 音色试听功能
- [ ] 导出格式选择（WAV / MP3）
- [ ] 段间/章节间静音配置

**验收标准：** 用户可以在专业版中逐段调整风格，切换 Provider，上传 PDF 生成音频。

### Phase 3：音色实验室 + 高级功能（2 周）

**目标：差异化竞争力，MiMo 深度集成**

- [ ] MiMo Voice Design（文本描述→自定义音色）
- [ ] MiMo Voice Clone（上传音频→克隆音色）
- [ ] 风格曲线编辑器（时间轴视图）
- [ ] 多音色轨道（不同段落不同音色）
- [ ] ElevenLabs Provider 实现
- [ ] 自定义 Provider 配置（任意 OpenAI 兼容端点）
- [ ] 批量任务队列
- [ ] 断点续传
- [ ] 响度标准化
- [ ] 风格预设系统（保存/加载/分享）

**验收标准：** 用户可以通过文本描述创建自定义音色，编辑风格曲线，批量处理多个文件。

### Phase 4：打磨 + 发布（1 周）

- [ ] 响应式设计（移动端适配）
- [ ] 暗色主题
- [ ] 快捷键支持
- [ ] 性能优化（并发合成、流式输出）
- [ ] 文档和使用教程
- [ ] 错误提示优化
- [ ] 开源发布准备（LICENSE、README、贡献指南）

---

## 十一、非功能需求

| 维度 | 要求 |
|------|------|
| 性能 | 单段合成延迟 < 120 秒（600 字以内），总任务进度每秒更新 |
| 可靠性 | 单段失败不影响整体任务，自动重试 3 次 |
| 安全性 | API Key 加密存储，上传文件 24 小时后自动清理 |
| 可扩展性 | 新增 Provider 只需实现 `TTSProvider` 接口，无需修改核心引擎 |
| 兼容性 | 支持 Chrome/Firefox/Safari 最新版，macOS/Windows/Linux |

---

## 十二、不在范围内（Out of Scope）

以下功能在 v1.0 中明确排除：

- ❌ 实时流式播放（边合成边播放）— MiMo V2.5-TTS 流式功能尚未上线
- ❌ 移动端原生 App — v1 仅 Web 版
- ❌ 多用户/团队协作 — 单用户本地部署
- ❌ 视频字幕/配音同步 — 仅音频输出
- ❌ 实时语音对话 — 仅文本→语音单向转换
- ❌ 音乐生成 — 仅语音合成
- ❌ 翻译功能 — 仅处理输入文本，不翻译

---

## 十三、风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|---------|
| MiMo API 限速/变更 | 中 | 高 | Provider 抽象层隔离；自动限速检测；缓存已合成段落 |
| 长文合成耗时过长 | 高 | 中 | 并发合成（受限速约束）；断点续传；进度预估 |
| MiMo 限时免费结束 | 中 | 中 | 多 Provider 支持；成本估算提示；用户可切换 |
| 音频拼接出现爆音 | 低 | 中 | 在静音边界处做淡入淡出（crossfade） |
| PDF 提取文本质量差 | 中 | 低 | 支持手动编辑提取结果；多 PDF 解析库备选 |

---

## 十四、成功指标

| 指标 | 目标 | 衡量方式 |
|------|------|---------|
| 合成成功率 | > 95%（含重试） | 任务完成率统计 |
| 风格一致性 | 人工评估 ≥ 4/5 分 | A/B 测试：合成音频 vs 人工朗读 |
| 端到端延迟 | 4000字 < 10 分钟 | 任务计时 |
| 新 Provider 接入时间 | < 1 天 | 开发者实测 |
| 用户满意度 | NPS > 40 | 用户调研 |

---

*本 PRD 基于 2026 年 6 月 6 日的实际工程验证编写。所有技术方案（长文分段、PCM 拼接、MiMo API 调用、风格一致性控制）均已通过真实数据验证。*
