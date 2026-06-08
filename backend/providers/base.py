"""TTS Provider 抽象基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class Voice:
    """音色信息"""
    id: str
    name: str
    lang: str = "auto"
    gender: str = "neutral"


@dataclass
class SynthesizeResult:
    """合成结果"""
    audio_bytes: bytes       # 原始音频数据
    format: str              # pcm16, mp3, wav 等
    sample_rate: int = 24000
    channels: int = 1


class TTSProvider(ABC):
    """TTS Provider 抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider 名称"""
        ...

    @property
    @abstractmethod
    def models(self) -> list[str]:
        """支持的模型列表"""
        ...

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: str,
        model: str,
        style_prompt: Optional[str] = None,
        style_tag: Optional[str] = None,
    ) -> SynthesizeResult:
        """合成语音

        Args:
            text: 待合成文本
            voice: 音色 ID
            model: 模型 ID
            style_prompt: 自然语言风格指令（V2.5 user message）
            style_tag: 标签风格（V2 style tag）

        Returns:
            SynthesizeResult
        """
        ...

    @abstractmethod
    async def list_voices(self, model: Optional[str] = None) -> list[Voice]:
        """获取音色列表"""
        ...

    async def preview(self, voice_id: str, model: Optional[str] = None) -> SynthesizeResult:
        """试听音色（默认用固定文本）"""
        return await self.synthesize(
            text="你好，我是你的语音助手，很高兴认识你。",
            voice=voice_id,
            model=model or self.models[0],
        )
