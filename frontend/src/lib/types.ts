export interface Voice {
  id: string
  name: string
  lang: string
  gender: string
}

export interface Provider {
  id: string
  name: string
  type: string
  endpoint: string
  api_key_set: boolean
  models: string[]
  voices: Voice[]
  is_default: boolean
}

export interface StyleConfig {
  user_prompt?: string
  style_tag?: string
  chunk_pause?: number
  section_pause?: number
}

export interface CreateTaskRequest {
  text: string
  provider_id: string
  model: string
  voice: string
  input_type: 'text' | 'markdown'
  output_format: 'wav'
  style_config?: StyleConfig
}

export interface TaskResponse {
  id: string
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
  provider_id: string
  model: string
  voice: string
  input_type: string
  output_format: string
  total_chunks: number
  completed_chunks: number
  failed_chunks: number
  output_path: string | null
  duration: number | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface SSEProgressEvent {
  task_id: string
  chunk: number
  total: number
  percent: number
  preview: string
  elapsed: number
  eta: number
}

export interface SSEChunkCompletedEvent {
  task_id: string
  chunk: number
  duration: number
}

export interface SSETaskCompletedEvent {
  task_id: string
  output: string
  duration: number
  size: number
}

export interface SSETaskFailedEvent {
  task_id: string
  chunk: number
  error: string
  retries: number
  skipped: boolean
}

export interface StylePreset {
  id: string
  name: string
  name_zh: string
  description: string
  user_prompt: string
  style_tag: string
}

export const STYLE_PRESETS: StylePreset[] = [
  {
    id: 'financial_anchor',
    name: 'Financial Anchor',
    name_zh: '财经播报',
    description: '沉稳有力，语速适中偏快，关键数据放慢加重',
    user_prompt: '用财经主播的播报风格，语速适中偏快，语气沉稳有力，遇到关键数据和百分比时放慢语速并加重语气，整体节奏像专业财经节目主持人',
    style_tag: 'financial',
  },
  {
    id: 'audiobook',
    name: 'Audiobook',
    name_zh: '有声书',
    description: '温暖自然，语速适中，富有感情起伏',
    user_prompt: '用有声书朗读者的风格，语速适中，声音温暖自然，有适当的感情起伏，叙述部分平稳，对话部分生动，像在给听众讲故事',
    style_tag: 'audiobook',
  },
  {
    id: 'news_broadcast',
    name: 'News Broadcast',
    name_zh: '新闻播报',
    description: '标准新闻播报，清晰准确，中性客观',
    user_prompt: '用标准新闻播报的风格，发音清晰准确，语速稳定，语气中性客观，像央视新闻联播主持人',
    style_tag: 'news',
  },
  {
    id: 'teaching',
    name: 'Teaching',
    name_zh: '教学讲解',
    description: '亲切耐心，重点强调，适当停顿',
    user_prompt: '用教学讲解的风格，语气亲切耐心，重要概念会适当放慢并强调，段落之间有自然停顿，像一位好老师在讲课',
    style_tag: 'teaching',
  },
  {
    id: 'podcast',
    name: 'Podcast',
    name_zh: '播客',
    description: '轻松随意，像朋友聊天，有个人风格',
    user_prompt: '用播客主持人的风格，语气轻松随意，像和朋友聊天一样自然，有个人魅力和节奏感，偶尔有感叹和强调',
    style_tag: 'podcast',
  },
]
