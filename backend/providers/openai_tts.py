"""OpenAI TTS Provider（支持自定义端点）"""
import base64
import httpx
from typing import Optional
from backend.providers.base import TTSProvider, SynthesizeResult, Voice


OPENAI_VOICES = [
    {"id": "alloy", "name": "Alloy", "lang": "en", "gender": "neutral"},
    {"id": "echo", "name": "Echo", "lang": "en", "gender": "male"},
    {"id": "fable", "name": "Fable", "lang": "en", "gender": "male"},
    {"id": "onyx", "name": "Onyx", "lang": "en", "gender": "male"},
    {"id": "nova", "name": "Nova", "lang": "en", "gender": "female"},
    {"id": "shimmer", "name": "Shimmer", "lang": "en", "gender": "female"},
]


class OpenAITTSProvider(TTSProvider):
    """OpenAI TTS Provider（支持自定义端点）"""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        default_model: str = "tts-1",
    ):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._default_model = default_model
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(120.0, connect=10.0),
        )

    @property
    def name(self) -> str:
        return "OpenAI TTS"

    @property
    def models(self) -> list[str]:
        return ["tts-1", "tts-1-hd", "gpt-4o-mini-tts"]

    async def synthesize(
        self,
        text: str,
        voice: str = "alloy",
        model: Optional[str] = None,
        style_prompt: Optional[str] = None,
        style_tag: Optional[str] = None,
    ) -> SynthesizeResult:
        model = model or self._default_model

        payload = {
            "model": model,
            "input": text,
            "voice": voice,
            "response_format": "pcm16",
        }

        response = await self._client.post("/audio/speech", json=payload)
        response.raise_for_status()
        audio_bytes = response.content

        return SynthesizeResult(
            audio_bytes=audio_bytes,
            format="pcm16",
            sample_rate=24000,
            channels=1,
        )

    async def list_voices(self, model: Optional[str] = None) -> list[Voice]:
        return [Voice(**v) for v in OPENAI_VOICES]

    async def close(self):
        await self._client.aclose()
