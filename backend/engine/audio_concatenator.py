"""PCM 拼接 + 静音间隔 + 首尾短 fade"""
import struct
import io


def concatenate_pcm_chunks(
    chunks: list[bytes],
    sample_rate: int = 24000,
    chunk_pause_sec: float = 1.0,
    section_pause_sec: float = 2.0,
    section_breaks: list[int] | None = None,
    fade_ms: float = 8.0,
) -> bytes:
    """将多段 PCM16 音频拼接为一段

    Args:
        chunks: PCM16LE 音频数据列表
        sample_rate: 采样率
        chunk_pause_sec: 段间停顿（秒）
        section_pause_sec: 章节间停顿（秒）
        section_breaks: 章节边界索引列表（这些段之后用更长的停顿）
        fade_ms: 每段首尾 fade 时长（毫秒）

    Returns:
        拼接后的 PCM16LE 数据
    """
    if not chunks:
        return b""

    section_breaks = set(section_breaks or [])
    fade_samples = int(sample_rate * fade_ms / 1000)

    output = io.BytesIO()
    bytes_per_sample = 2  # PCM16LE

    for i, chunk in enumerate(chunks):
        if not chunk:
            continue

        # 应用 fade-in 和 fade-out
        faded = _apply_fade(chunk, fade_samples, sample_rate)
        output.write(faded)

        # 添加静音间隔（最后一段不加）
        if i < len(chunks) - 1:
            if i in section_breaks:
                pause = _generate_silence(section_pause_sec, sample_rate)
            else:
                pause = _generate_silence(chunk_pause_sec, sample_rate)
            output.write(pause)

    return output.getvalue()


def _apply_fade(pcm_data: bytes, fade_samples: int, sample_rate: int) -> bytes:
    """对 PCM16 数据应用 fade-in 和 fade-out

    使用线性淡入淡出，避免拼接点爆音。
    """
    # 将 bytes 转为 samples
    num_samples = len(pcm_data) // 2
    if num_samples <= fade_samples * 2:
        # 数据太短，不做 fade
        return pcm_data

    samples = struct.unpack(f'<{num_samples}h', pcm_data)
    samples = list(samples)

    # Fade-in
    for i in range(fade_samples):
        factor = i / fade_samples
        samples[i] = int(samples[i] * factor)

    # Fade-out
    for i in range(fade_samples):
        factor = i / fade_samples
        idx = num_samples - 1 - i
        samples[idx] = int(samples[idx] * factor)

    return struct.pack(f'<{num_samples}h', *samples)


def _generate_silence(duration_sec: float, sample_rate: int) -> bytes:
    """生成 PCM16 静音数据"""
    num_samples = int(sample_rate * duration_sec)
    return b'\x00\x00' * num_samples  # PCM16LE 0 值


def pcm_to_wav(pcm_data: bytes, sample_rate: int = 24000, channels: int = 1, bits: int = 16) -> bytes:
    """将 PCM16 数据包装为 WAV 文件"""
    byte_rate = sample_rate * channels * bits // 8
    block_align = channels * bits // 8
    data_size = len(pcm_data)

    # WAV header (44 bytes)
    header = struct.pack(
        '<4sI4s4sIHHIIHH4sI',
        b'RIFF',
        36 + data_size,          # file size - 8
        b'WAVE',
        b'fmt ',
        16,                      # fmt chunk size
        1,                       # PCM format
        channels,
        sample_rate,
        byte_rate,
        block_align,
        bits,
        b'data',
        data_size,
    )

    return header + pcm_data
