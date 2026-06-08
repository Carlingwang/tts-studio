"""MiMo TTS Provider（V2 + V2.5 全系列）"""
import base64
import httpx
from typing import Optional
from backend.providers.base import TTSProvider, SynthesizeResult, Voice
from backend.config import settings

# 预置音色表
MIMO_VOICES = {
    "mimo-v2-tts": [
        {"id": "mimo_default", "name": "MiMo-默认", "lang": "auto", "gender": "neutral"},
        {"id": "default_zh", "name": "中文女声", "lang": "zh", "gender": "female"},
        {"id": "default_en", "name": "英文女声", "lang": "en", "gender": "female"},
    ],
    "mimo-v2.5-tts": [
        {"id": "冰糖", "name": "冰糖", "lang": "zh", "gender": "female"},
        {"id": "茉莉", "name": "茉莉", "lang": "zh", "gender": "female"},
        {"id": "苏打", "name": "苏打", "lang": "zh", "gender": "male"},
        {"id": "白桦", "name": "白桦", "lang": "zh", "gender": "male"},
        {"id": "Mia", "name": "Mia", "lang": "en", "gender": "female"},
        {"id": "Chloe", "name": "Chloe", "lang": "en", "gender": "female"},
        {"id": "Milo", "name": "Milo", "lang": "en", "gender": "male"},
        {"id": "Dean", "name": "Dean", "lang": "en", "gender": "male"},
    ],
}

# 风格预设
STYLE_PRESETS = {
    "financial_anchor": {
        "name": "财经播报",
        "user_prompt": "你是一位资深财经博主，声音沉稳有力，略带磁性。语速适中偏快，关键数据时放慢加重。语气自信专业，像在做高端财经直播解说。",
        "style_tag": "沉稳 专业",
        "chunk_pause": 1.0, "section_pause": 2.0,
    },
    "audiobook": {
        "name": "有声书",
        "user_prompt": "你是一位有声书播音员，声音温暖有感染力，像在给读者讲故事。语速适中，情感随情节起伏。",
        "style_tag": "温暖 有感染力",
        "chunk_pause": 1.5, "section_pause": 3.0,
    },
    "news_broadcast": {
        "name": "新闻联播",
        "user_prompt": "你是一位新闻主播，声音清晰标准，语速稳定，吐字清晰，庄重而不失亲和力。",
        "style_tag": "标准 庄重",
        "chunk_pause": 0.8, "section_pause": 1.5,
    },
    "teaching": {
        "name": "教学讲解",
        "user_prompt": "你是一位大学教授，声音温和而有条理，善于用通俗的语言解释复杂概念。语速偏慢，重点处会重复强调。",
        "style_tag": "温和 有条理",
        "chunk_pause": 1.2, "section_pause": 2.5,
    },
    "podcast": {
        "name": "播客主持",
        "user_prompt": "你是一位播客主持人，声音自然放松，像在和听众聊天。语速随内容变化，有趣的地方会加快，严肃的地方会放慢。",
        "style_tag": "自然 放松",
        "chunk_pause": 1.0, "section_pause": 2.0,
    },
}


class MiMoProvider(TTSProvider):
    """MiMo TTS Provider"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        default_model: str = "mimo-v2.5-tts",
    ):
        self._api_key = api_key or settings.MIMO_API_KEY
        self._base_url = base_url or settings.MIMO_BASE_URL or "https://token-plan-sgp.xiaomimimo.com/v1"
        if not self._api_key:
            raise ValueError("MiMo API Key 未配置。请在设置页添加 MiMo Provider 并填写 API Key。")
        self._default_model = default_model
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={
                "api-key": self._api_key,
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(120.0, connect=10.0),
        )

    @property
    def name(self) -> str:
        return "MiMo TTS"

    @property
    def models(self) -> list[str]:
        return ["mimo-v2-tts", "mimo-v2.5-tts", "mimo-v2.5-tts-voicedesign", "mimo-v2.5-tts-voiceclone"]

    async def synthesize(
        self,
        text: str,
        voice: str = "苏打",
        model: Optional[str] = None,
        style_prompt: Optional[str] = None,
        style_tag: Optional[str] = None,
    ) -> SynthesizeResult:
        model = model or self._default_model
        messages = []

        # V2.5: 风格指令放 user message
        if model.startswith("mimo-v2.5") and style_prompt:
            messages.append({"role": "user", "content": style_prompt})

        # 组装 assistant content（含可选 style_tag）
        content = text
        if style_tag:
            content = f"({style_tag}){text}"

        messages.append({"role": "assistant", "content": content})

        payload = {
            "model": model,
            "messages": messages,
            "audio": {
                "format": "pcm16",
                "voice": voice,
            },
            "stream": False,
        }

        response = await self._client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()

        audio_b64 = data["choices"][0]["message"]["audio"]["data"]
        audio_bytes = base64.b64decode(audio_b64)

        return SynthesizeResult(
            audio_bytes=audio_bytes,
            format="pcm16",
            sample_rate=24000,
            channels=1,
        )

    async def list_voices(self, model: Optional[str] = None) -> list[Voice]:
        model = model or self._default_model
        voices_data = MIMO_VOICES.get(model, [])
        return [Voice(**v) for v in voices_data]

    async def close(self):
        await self._client.aclose()
