"""逐段合成编排器"""
import asyncio
import time
from typing import Optional, Callable, Awaitable
from backend.providers.base import TTSProvider, SynthesizeResult
from backend.engine.smart_splitter import split_text, SplitChunk
from backend.engine.audio_normalizer import normalize_to_pcm16
from backend.engine.audio_concatenator import concatenate_pcm_chunks, pcm_to_wav
from backend.models import StyleConfig


async def synthesize_full(
    text: str,
    provider: TTSProvider,
    voice: str = "苏打",
    model: str = "mimo-v2.5-tts",
    style: StyleConfig = StyleConfig(),
    max_chars: int = 600,
    output_format: str = "wav",
    on_progress: Optional[Callable] = None,
    on_chunk_done: Optional[Callable] = None,
    on_task_done: Optional[Callable] = None,
    on_task_failed: Optional[Callable] = None,
) -> tuple[bytes, list[bytes]]:
    """完整合成流程：文本 → 分段 → 逐段合成 → 拼接 → 输出

    Returns:
        (最终音频 bytes, 各段音频 bytes 列表)
    """
    # 1. 分段
    chunks = split_text(text, max_chars=max_chars)
    total = len(chunks)

    if total == 0:
        raise ValueError("文本为空，无法合成")

    # 2. 逐段合成
    chunk_audios: list[bytes] = []
    section_breaks: list[int] = []
    start_time = time.time()

    for chunk in chunks:
        if chunk.is_section_break:
            section_breaks.append(chunk.index)

        try:
            result = await provider.synthesize(
                text=chunk.text,
                voice=voice,
                model=model,
                style_prompt=style.user_prompt,
                style_tag=style.style_tag,
            )

            # 归一化为 PCM16
            pcm_data = normalize_to_pcm16(result.audio_bytes, result.format)[0]
            chunk_audios.append(pcm_data)

            # 回调：分段完成
            elapsed = time.time() - start_time
            if on_chunk_done:
                await on_chunk_done(chunk.index, elapsed)

            # 回调：进度
            if on_progress:
                percent = int((chunk.index + 1) / total * 100)
                eta = (elapsed / (chunk.index + 1)) * (total - chunk.index - 1) if chunk.index > 0 else None
                await on_progress(
                    chunk=chunk.index,
                    total=total,
                    percent=percent,
                    preview=chunk.text[:50],
                    elapsed=elapsed,
                    eta=eta,
                )

        except Exception as e:
            # 重试逻辑（3 次）
            success = False
            for retry in range(3):
                try:
                    await asyncio.sleep(2 ** retry)  # 指数退避
                    result = await provider.synthesize(
                        text=chunk.text,
                        voice=voice,
                        model=model,
                        style_prompt=style.user_prompt,
                        style_tag=style.style_tag,
                    )
                    pcm_data = normalize_to_pcm16(result.audio_bytes, result.format)[0]
                    chunk_audios.append(pcm_data)
                    success = True

                    if on_progress:
                        elapsed = time.time() - start_time
                        percent = int((chunk.index + 1) / total * 100)
                        await on_progress(
                            chunk=chunk.index, total=total, percent=percent,
                            preview=chunk.text[:50], elapsed=elapsed,
                        )
                    break
                except Exception:
                    continue

            if not success:
                if on_task_failed:
                    await on_task_failed(chunk.index, str(e), retries=3)
                raise

    # 3. 拼接
    final_pcm = concatenate_pcm_chunks(
        chunks=chunk_audios,
        chunk_pause_sec=style.chunk_pause,
        section_pause_sec=style.section_pause,
        section_breaks=section_breaks,
    )

    # 4. 转换为最终格式
    if output_format == "wav":
        final_audio = pcm_to_wav(final_pcm)
    else:
        # Phase 2b: MP3/OGG 转码
        final_audio = pcm_to_wav(final_pcm)

    # 回调：任务完成
    if on_task_done:
        await on_task_done(final_audio)

    return final_audio, chunk_audios
