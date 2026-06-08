"""智能分段器：按 Provider/model 能力分段"""
import re
from dataclasses import dataclass


@dataclass
class SplitChunk:
    """分段结果"""
    index: int
    text: str
    is_section_break: bool = False  # 是否为章节边界（用更长的停顿）


def split_text(text: str, max_chars: int = 600) -> list[SplitChunk]:
    """将文本智能分段

    分段策略（优先级从高到低）：
    1. 按章节标题分段（Markdown # 开头的行）
    2. 按空行分段（段落边界）
    3. 按句子分段（句号、问号、感叹号）
    4. 按逗号分段（最后手段）

    每段不超过 max_chars 字符。
    """
    if not text.strip():
        return []

    # 第一步：按章节分段
    sections = _split_by_sections(text)

    # 第二步：每段如果超长，按段落/句子进一步分段
    chunks = []
    for section_text, is_section_break in sections:
        if len(section_text) <= max_chars:
            if section_text.strip():
                chunks.append((section_text.strip(), is_section_break))
        else:
            # 按段落分
            paragraphs = re.split(r'\n\s*\n', section_text)
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                if len(para) <= max_chars:
                    chunks.append((para, False))
                else:
                    # 按句子分
                    sub_chunks = _split_by_sentences(para, max_chars)
                    for sc in sub_chunks:
                        chunks.append((sc, False))

    # 第三步：合并过短的段（< 50 字）到前一段
    merged = _merge_short_chunks(chunks, min_chars=50, max_chars=max_chars)

    # 构建结果
    result = []
    for i, (text, is_section_break) in enumerate(merged):
        result.append(SplitChunk(
            index=i,
            text=text,
            is_section_break=is_section_break,
        ))

    return result


def _split_by_sections(text: str) -> list[tuple[str, bool]]:
    """按 Markdown 标题分段"""
    sections = []
    current = []
    current_is_heading = False

    for line in text.split("\n"):
        if re.match(r'^#{1,6}\s+', line.strip()):
            # 遇到标题，保存当前段
            if current:
                sections.append(("\n".join(current), current_is_heading))
                current = []
            current_is_heading = True
        current.append(line)

    if current:
        sections.append(("\n".join(current), current_is_heading))

    return sections


def _split_by_sentences(text: str, max_chars: int) -> list[str]:
    """按句子分段，每段不超过 max_chars"""
    # 中英文句子分隔符
    sentences = re.split(r'(?<=[。！？；\.\!\?\;])\s*', text)

    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(current) + len(sentence) + 1 <= max_chars:
            current = (current + " " + sentence).strip() if current else sentence
        else:
            if current:
                chunks.append(current)
            # 如果单句就超长，按逗号分
            if len(sentence) > max_chars:
                sub = _split_by_comma(sentence, max_chars)
                chunks.extend(sub[:-1])
                current = sub[-1] if sub else ""
            else:
                current = sentence

    if current:
        chunks.append(current)

    return chunks


def _split_by_comma(text: str, max_chars: int) -> list[str]:
    """按逗号分段（最后手段）"""
    parts = re.split(r'(?<=[，,、])\s*', text)
    chunks = []
    current = ""

    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(current) + len(part) + 1 <= max_chars:
            current = (current + " " + part).strip() if current else part
        else:
            if current:
                chunks.append(current)
            current = part

    if current:
        chunks.append(current)

    return chunks


def _merge_short_chunks(
    chunks: list[tuple[str, bool]],
    min_chars: int = 50,
    max_chars: int = 600,
) -> list[tuple[str, bool]]:
    """合并过短的段到前一段"""
    if not chunks:
        return []

    merged = [chunks[0]]
    for text, is_section_break in chunks[1:]:
        prev_text, prev_break = merged[-1]
        # 如果当前段过短，且合并后不超长，且不是章节边界
        if len(text) < min_chars and len(prev_text) + len(text) + 1 <= max_chars and not is_section_break:
            merged[-1] = (prev_text + "\n" + text, prev_break)
        else:
            merged.append((text, is_section_break))

    return merged
