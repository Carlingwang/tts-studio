"""文件上传 API"""
import uuid
import shutil
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response
from backend.config import settings
from backend.engine.file_converter import (
    convert_to_markdown, is_supported, get_input_type, SUPPORTED_EXTENSIONS,
)

router = APIRouter(prefix="/api/files", tags=["files"])

UPLOAD_DIR = settings.UPLOAD_DIR
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 最大文件大小 50MB
MAX_FILE_SIZE = 50 * 1024 * 1024


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    上传文件并转换为 Markdown。
    返回文件 ID、原始文件名、转换后的 Markdown 文本。
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    if not is_supported(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式。支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    # 读取文件内容
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"文件过大，最大 {MAX_FILE_SIZE // 1024 // 1024}MB")

    # 保存到 uploads/
    file_id = str(uuid.uuid4())[:12]
    ext = Path(file.filename).suffix.lower()
    saved_path = UPLOAD_DIR / f"{file_id}{ext}"
    saved_path.write_bytes(content)

    # 转换为 Markdown
    try:
        markdown_text = await convert_to_markdown(str(saved_path))
    except Exception as e:
        # 转换失败，删除文件
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"文件转换失败: {str(e)}")

    if not markdown_text or not markdown_text.strip():
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="文件内容为空或无法提取文本")

    return {
        "file_id": file_id,
        "filename": file.filename,
        "input_type": get_input_type(file.filename),
        "size_bytes": len(content),
        "markdown": markdown_text,
        "char_count": len(markdown_text),
    }


@router.get("/formats")
async def list_formats():
    """列出支持的文件格式"""
    return {
        "formats": sorted(SUPPORTED_EXTENSIONS),
        "max_size_mb": MAX_FILE_SIZE // 1024 // 1024,
    }


@router.post("/export")
async def export_markdown(file: UploadFile = File(...)):
    """
    上传文件 → 转换为 Markdown → 返回 .md 文件下载。
    不保存原始文件，纯转换+导出。
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    if not is_supported(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式。支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"文件过大，最大 {MAX_FILE_SIZE // 1024 // 1024}MB")

    # 保存临时文件供 markitdown 转换
    file_id = str(uuid.uuid4())[:8]
    ext = Path(file.filename).suffix.lower()
    tmp_path = UPLOAD_DIR / f"tmp_{file_id}{ext}"
    tmp_path.write_bytes(content)

    try:
        markdown_text = await convert_to_markdown(str(tmp_path))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"文件转换失败: {str(e)}")
    finally:
        tmp_path.unlink(missing_ok=True)

    if not markdown_text or not markdown_text.strip():
        raise HTTPException(status_code=422, detail="文件内容为空或无法提取文本")

    # 返回 .md 文件
    stem = Path(file.filename).stem
    md_filename = f"{stem}.md"
    # RFC 5987: URL-encode non-ASCII filenames
    encoded_filename = quote(md_filename)

    return Response(
        content=markdown_text.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
            "X-Char-Count": str(len(markdown_text)),
        },
    )
