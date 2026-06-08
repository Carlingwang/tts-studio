"""Pydantic 数据模型"""
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class TaskStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class InputType(str, Enum):
    text = "text"
    markdown = "markdown"
    pdf = "pdf"
    docx = "docx"
    pptx = "pptx"
    xlsx = "xlsx"
    html = "html"
    csv = "csv"
    json = "json"
    xml = "xml"
    epub = "epub"


class OutputFormat(str, Enum):
    wav = "wav"
    mp3 = "mp3"
    ogg = "ogg"
    flac = "flac"


class StyleConfig(BaseModel):
    """风格配置"""
    user_prompt: Optional[str] = None  # V2.5 自然语言风格指令
    style_tag: Optional[str] = None    # V2 标签风格
    chunk_pause: float = 1.0           # 段间停顿（秒）
    section_pause: float = 2.0         # 章节间停顿（秒）


class CreateTaskRequest(BaseModel):
    """创建合成任务请求"""
    text: str = Field(..., min_length=1, description="待合成文本（纯文本或 Markdown）")
    provider_id: Optional[str] = None  # 默认使用配置中的 provider
    model: Optional[str] = None        # 默认 mimo-v2.5-tts
    voice: Optional[str] = None        # 默认 苏打
    input_type: InputType = InputType.text
    output_format: OutputFormat = OutputFormat.wav
    style_config: StyleConfig = StyleConfig()


class TaskResponse(BaseModel):
    """任务详情响应"""
    id: str
    status: TaskStatus
    provider_id: Optional[str] = None
    model: Optional[str] = None
    voice: Optional[str] = None
    input_type: str
    output_format: str
    total_chunks: int = 0
    completed_chunks: int = 0
    failed_chunks: int = 0
    output_path: Optional[str] = None
    duration_seconds: Optional[float] = None
    file_size_bytes: Optional[int] = None
    error_log: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class TaskListResponse(BaseModel):
    """任务列表响应"""
    tasks: list[TaskResponse]
    total: int


class ChunkResponse(BaseModel):
    """分段详情"""
    id: str
    task_id: str
    chunk_index: int
    text_content: str
    status: TaskStatus
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None


class SSEProgressEvent(BaseModel):
    """SSE 进度事件"""
    task_id: str
    chunk: int
    total: int
    percent: int
    preview: str
    elapsed: float
    eta: Optional[float] = None


class SSEChunkCompletedEvent(BaseModel):
    """SSE 分段完成事件"""
    task_id: str
    chunk: int
    duration: float


class SSETaskCompletedEvent(BaseModel):
    """SSE 任务完成事件"""
    task_id: str
    output: str
    duration: float
    size: int


class SSETaskFailedEvent(BaseModel):
    """SSE 任务失败事件"""
    task_id: str
    chunk: Optional[int] = None
    error: str
    retries: int = 0
    skipped: bool = False
