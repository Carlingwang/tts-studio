"""文件转换模块 — 基于微软 markitdown，将多种格式转为 Markdown"""
import asyncio
from pathlib import Path
from typing import Optional
from markitdown import MarkItDown

# 支持的文件扩展名 → input_type 映射
SUPPORTED_EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".doc": "docx",
    ".pptx": "pptx",
    ".ppt": "pptx",
    ".xlsx": "xlsx",
    ".xls": "xlsx",
    ".html": "html",
    ".htm": "html",
    ".csv": "csv",
    ".json": "json",
    ".xml": "xml",
    ".epub": "epub",
    ".txt": "text",
    ".md": "markdown",
}

# 单例 MarkItDown 实例（线程安全，可复用）
_mdx: Optional[MarkItDown] = None


def _get_mdx() -> MarkItDown:
    global _mdx
    if _mdx is None:
        _mdx = MarkItDown()
    return _mdx


def is_supported(filename: str) -> bool:
    """检查文件格式是否支持"""
    ext = Path(filename).suffix.lower()
    return ext in SUPPORTED_EXTENSIONS


def get_input_type(filename: str) -> str:
    """根据文件扩展名返回 input_type"""
    ext = Path(filename).suffix.lower()
    return SUPPORTED_EXTENSIONS.get(ext, "text")


def convert_to_markdown_sync(file_path: str) -> str:
    """同步转换文件为 Markdown（在线程池中运行以避免阻塞事件循环）"""
    mdx = _get_mdx()
    result = mdx.convert(file_path)
    return result.text_content


async def convert_to_markdown(file_path: str) -> str:
    """异步转换文件为 Markdown"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, convert_to_markdown_sync, file_path)


def convert_bytes_to_markdown_sync(data: bytes, filename: str) -> str:
    """将字节内容转换为 Markdown（先写临时文件再转换）"""
    import tempfile
    ext = Path(filename).suffix.lower()
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        return convert_to_markdown_sync(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)


async def convert_bytes_to_markdown(data: bytes, filename: str) -> str:
    """异步将字节内容转换为 Markdown"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, convert_bytes_to_markdown_sync, data, filename)
