"""Edge TTS Provider"""
import io
import asyncio
from typing import Optional
from backend.providers.base import TTSProvider, SynthesizeResult, Voice

EDGE_VOICES = [
    {"id": "zh-CN-XiaoxiaoNeural", "name": "晓晓（女）", "lang": "zh", "gender": "female"},
    {"id": "zh-CN-YunxiNeural", "name": "云希（男）", "lang": "zh", "gender": "male"},
    {"id": "zh-CN-YunjianNeural", "name": "云健（男）", "lang": "zh", "gender": "male"},
    {"id": "zh-CN-XiaoyiNeural", "name": "晓伊（女）", "lang": "zh", "gender": "female"},
    {"id": "zh-CN-YunyangNeural", "name": "云扬（男）", "lang": "zh", "gender": "male"},
    {"id": "en-US-JennyNeural", "name": "Jenny (F)", "lang": "en", "gender": "female"},
    {"id": "en-US-GuyNeural", "name": "Guy (M)", "lang": "en", "gender": "male"},
    {"id": "en-US-AriaNeural", "name": "Aria (F)", "lang": "en", "gender": "female"},
]


class EdgeTTSProvider(TTSProvider):
    """Edge TTS Provider"""

    def __init__(self):
        self._default_model = "edge-tts"

    @property
    def name(self) -> str:
        return "Edge TTS"

    @property
    def models(self) -> list[str]:
        return ["edge-tts"]

    async def synthesize(
        self,
        text: str,
        voice: str = "zh-CN-YunxiNeural",
        model: Optional[str] = None,
        style_prompt: Optional[str] = None,
        style_tag: Optional[str] = None,
    ) -> SynthesizeResult:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice)
        audio_data = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        if not audio_data:
            raise ValueError("Edge TTS returned empty audio")
        from backend.engine.audio_normalizer import mp3_to_pcm16
        pcm_data, sample_rate, channels = mp3_to_pcm16(audio_data)
        return SynthesizeResult(audio_bytes=pcm_data, format="pcm16", sample_rate=sample_rate, channels=channels)

    async def list_voices(self, model: Optional[str] = None) -> list[Voice]:
        return [Voice(**v) for v in EDGE_VOICES]

    async def close(self):
        pass
