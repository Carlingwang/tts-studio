"""快速试听 API"""
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from backend.database import get_db
from backend.providers.mimo import MiMoProvider

router = APIRouter(prefix="/api/preview", tags=["preview"])


class PreviewRequest(BaseModel):
    text: str
    provider_id: str = "mimo"
    model: str = "mimo-v2.5-tts"
    voice: str = "苏打"
    style_config: Optional[dict] = None


@router.post("")
async def preview_text(req: PreviewRequest):
    """单段文本快速试听"""
    # Get provider info
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT api_key, base_url, config FROM providers WHERE id = ?",
            (req.provider_id,),
        )
        row = await cursor.fetchone()
    finally:
        await db.close()

    if not row:
        raise HTTPException(status_code=404, detail=f"Provider not found: {req.provider_id}")

    provider = MiMoProvider(api_key=row["api_key"], base_url=row["base_url"])

    try:
        style_prompt = None
        style_tag = None
        if req.style_config:
            style_prompt = req.style_config.get("user_prompt")
            style_tag = req.style_config.get("style_tag")

        result = await provider.synthesize(
            text=req.text,
            voice=req.voice,
            model=req.model,
            style_prompt=style_prompt,
            style_tag=style_tag,
        )
        from backend.engine.audio_concatenator import pcm_to_wav
        wav_bytes = pcm_to_wav(result.audio_bytes, result.sample_rate, result.channels)
        return StreamingResponse(
            iter([wav_bytes]),
            media_type="audio/wav",
            headers={"Content-Disposition": "inline; filename=preview.wav"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")
    finally:
        await provider.close()
