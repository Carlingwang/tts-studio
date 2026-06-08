"""音色 API"""
import json
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from backend.database import get_db
from backend.providers.mimo import MiMoProvider, MIMO_VOICES
from backend.providers.edge_tts import EDGE_VOICES

router = APIRouter(prefix="/api/voices", tags=["voices"])


@router.get("")
async def list_voices(
    provider_id: str = Query(None, description="按 provider 筛选"),
    model: str = Query(None, description="按模型筛选音色"),
):
    """列出音色（可按 provider 和 model 筛选）"""
    # MiMo 硬编码音色表
    if provider_id == "mimo" or provider_id is None:
        if model and model in MIMO_VOICES:
            return [
                {"id": v["id"], "provider_id": "mimo", "name": v["name"],
                 "lang": v["lang"], "gender": v["gender"], "model": model}
                for v in MIMO_VOICES[model]
            ]
        elif model is None and provider_id == "mimo":
            # All MiMo voices
            result = []
            for m, voices in MIMO_VOICES.items():
                for v in voices:
                    result.append({"id": v["id"], "provider_id": "mimo", "name": v["name"],
                                   "lang": v["lang"], "gender": v["gender"], "model": m})
            return result

    # Edge TTS voices
    if provider_id == "edge" or provider_id is None:
        if provider_id == "edge":
            return [{"id": v["id"], "provider_id": "edge", "name": v["name"],
                     "lang": v["lang"], "gender": v["gender"]} for v in EDGE_VOICES]

    # DB voices (for custom providers)
    db = await get_db()
    try:
        if provider_id:
            cursor = await db.execute(
                "SELECT * FROM voices WHERE provider_id = ? ORDER BY voice_id", (provider_id,))
        else:
            cursor = await db.execute("SELECT * FROM voices ORDER BY provider_id, voice_id")
        rows = await cursor.fetchall()
        return [{"id": r["voice_id"], "provider_id": r["provider_id"], "name": r["display_name"],
                 "lang": r["language"], "gender": r["gender"]} for r in rows]
    finally:
        await db.close()


@router.post("/{voice_id}/preview")
async def preview_voice(voice_id: str, provider_id: str = Query("mimo")):
    """试听音色（支持 MiMo 和 Edge TTS）"""
    # 根据音色语言选择试听文本
    if voice_id.startswith("zh-"):
        preview_text = "你好，这是TTS Studio的音色试听。今天天气不错，我们来聊聊最近的市场动态。"
    elif voice_id.startswith("en-"):
        preview_text = "Hello, this is a TTS Studio voice preview. The weather is nice today, let's talk about the latest market trends."
    else:
        preview_text = "你好，这是TTS Studio的音色试听。"

    try:
        if provider_id == "edge":
            from backend.providers.edge_tts import EdgeTTSProvider
            provider = EdgeTTSProvider()
            result = await provider.synthesize(text=preview_text, voice=voice_id)
            await provider.close()
        else:
            db = await get_db()
            try:
                cursor = await db.execute("SELECT api_key, base_url FROM providers WHERE id = ?", (provider_id,))
                row = await cursor.fetchone()
            finally:
                await db.close()
            if not row:
                raise HTTPException(status_code=404, detail=f"Provider not found: {provider_id}")
            provider = MiMoProvider(api_key=row["api_key"], base_url=row["base_url"])
            result = await provider.synthesize(text=preview_text, voice=voice_id, model="mimo-v2.5-tts")
            await provider.close()

        from backend.engine.audio_concatenator import pcm_to_wav
        from backend.engine.audio_normalizer import resample_pcm16
        pcm_44k = resample_pcm16(result.audio_bytes, result.sample_rate, 44100)
        wav_bytes = pcm_to_wav(pcm_44k, 44100, 1)
        return StreamingResponse(iter([wav_bytes]), media_type="audio/wav")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")
