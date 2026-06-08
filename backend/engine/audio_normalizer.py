"""音频格式归一化 — PCM16 转换 + ffmpeg MP3→PCM16"""
import struct
import subprocess
import shutil
import tempfile
from pathlib import Path
from typing import Optional


def is_ffmpeg_available() -> bool:
    """检测 ffmpeg 是否安装"""
    return shutil.which("ffmpeg") is not None


def mp3_to_pcm16(mp3_data: bytes, target_sample_rate: int = 24000) -> tuple[bytes, int, int]:
    """
    MP3 → PCM16 转换（需要 ffmpeg）
    返回: (pcm_bytes, sample_rate, channels)
    """
    if not is_ffmpeg_available():
        raise RuntimeError("ffmpeg 未安装，无法转换 MP3 格式。请安装 ffmpeg：brew install ffmpeg")

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as mp3_file:
        mp3_file.write(mp3_data)
        mp3_path = mp3_file.name

    pcm_path = mp3_path + ".pcm"
    try:
        cmd = [
            "ffmpeg", "-y", "-i", mp3_path,
            "-f", "s16le",          # PCM16 little-endian
            "-acodec", "pcm_s16le",
            "-ar", str(target_sample_rate),
            "-ac", "1",              # mono
            pcm_path,
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg 转换失败: {result.stderr.decode()[:200]}")

        pcm_data = Path(pcm_path).read_bytes()
        return pcm_data, target_sample_rate, 1
    finally:
        Path(mp3_path).unlink(missing_ok=True)
        Path(pcm_path).unlink(missing_ok=True)


def wav_to_pcm16(wav_data: bytes) -> tuple[bytes, int, int]:
    """
    WAV → PCM16 提取
    返回: (pcm_bytes, sample_rate, channels)
    """
    if wav_data[:4] != b"RIFF":
        raise ValueError("不是有效的 WAV 文件")

    # Parse WAV header
    sample_rate = struct.unpack_from("<I", wav_data, 24)[0]
    channels = struct.unpack_from("<H", wav_data, 22)[0]
    bits_per_sample = struct.unpack_from("<H", wav_data, 34)[0]

    if bits_per_sample != 16:
        raise ValueError(f"不支持 {bits_per_sample}-bit WAV，仅支持 16-bit")

    # Find data chunk
    offset = 12
    while offset < len(wav_data) - 8:
        chunk_id = wav_data[offset:offset+4]
        chunk_size = struct.unpack_from("<I", wav_data, offset+4)[0]
        if chunk_id == b"data":
            pcm_data = wav_data[offset+8:offset+8+chunk_size]
            return pcm_data, sample_rate, channels
        offset += 8 + chunk_size

    raise ValueError("WAV 文件中未找到 data chunk")


def resample_pcm16(pcm_data: bytes, src_rate: int, dst_rate: int) -> bytes:
    """PCM16 resample (linear interpolation)"""
    if src_rate == dst_rate:
        return pcm_data
    import array
    samples = array.array('h')
    samples.frombytes(pcm_data)
    ratio = dst_rate / src_rate
    new_len = int(len(samples) * ratio)
    out = array.array('h', [0] * new_len)
    for i in range(new_len):
        src_pos = i / ratio
        src_idx = int(src_pos)
        frac = src_pos - src_idx
        if src_idx + 1 < len(samples):
            out[i] = int(samples[src_idx] * (1 - frac) + samples[src_idx + 1] * frac)
        else:
            out[i] = samples[src_idx]
    return out.tobytes()


def normalize_to_pcm16(audio_data: bytes, format_hint: str = "auto") -> tuple[bytes, int, int]:
    """
    通用音频 → PCM16 归一化
    format_hint: "mp3", "wav", "pcm16", "auto"
    返回: (pcm_bytes, sample_rate, channels)
    """
    if format_hint == "pcm16":
        return audio_data, 24000, 1

    if format_hint == "wav" or (format_hint == "auto" and audio_data[:4] == b"RIFF"):
        return wav_to_pcm16(audio_data)

    if format_hint == "mp3" or (format_hint == "auto" and audio_data[:3] == b"ID3") or \
       (format_hint == "auto" and audio_data[:2] == b"\xff\xfb"):
        return mp3_to_pcm16(audio_data)

    # Default: assume PCM16
    return audio_data, 24000, 1
