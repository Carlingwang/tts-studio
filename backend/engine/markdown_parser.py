"""Markdown 解析器：格式剥离 + 表格→口语转换"""
import re


def parse_markdown(text: str) -> str:
    """将 Markdown 转换为适合 TTS 的纯文本

    - 剥离所有格式标记
    - 表格转换为口语化描述
    - 保留段落结构（空行分隔）
    """
    lines = text.split("\n")
    result_lines = []
    in_table = False
    table_rows = []
    table_headers = []

    for line in lines:
        stripped = line.strip()

        # 跳过空行（保留一个空行作为段落分隔）
        if not stripped:
            if result_lines and result_lines[-1] != "":
                result_lines.append("")
            continue

        # 表格检测
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]

            # 跳过分隔行（如 |---|---|）
            if all(re.match(r'^[-:]+$', c) for c in cells):
                continue

            if not in_table:
                in_table = True
                table_headers = cells
                table_rows = []
            else:
                table_rows.append(cells)
            continue
        elif in_table:
            # 表格结束，输出口语化描述
            result_lines.append(_table_to_speech(table_headers, table_rows))
            in_table = False
            table_headers = []
            table_rows = []

        # 标题：去掉 # 前缀，保留文本
        if stripped.startswith("#"):
            heading = re.sub(r'^#{1,6}\s+', '', stripped)
            heading = _clean_inline(heading)
            result_lines.append(heading)
            result_lines.append("")
            continue

        # 列表项：去掉标记，加"第X"或直接说
        list_match = re.match(r'^[\-\*\+]\s+', stripped)
        if list_match:
            item_text = _clean_inline(stripped[list_match.end():])
            result_lines.append(item_text)
            continue

        ordered_match = re.match(r'^\d+[\.\)]\s+', stripped)
        if ordered_match:
            item_text = _clean_inline(stripped[ordered_match.end():])
            result_lines.append(item_text)
            continue

        # 引用块：去掉 >
        if stripped.startswith(">"):
            quote_text = _clean_inline(re.sub(r'^>\s*', '', stripped))
            result_lines.append(quote_text)
            continue

        # 代码块：跳过
        if stripped.startswith("```"):
            continue

        # 普通行：清理内联格式
        clean = _clean_inline(stripped)
        if clean:
            result_lines.append(clean)

    # 处理末尾的表格
    if in_table:
        result_lines.append(_table_to_speech(table_headers, table_rows))

    # 合并连续空行
    return _merge_blank_lines("\n".join(result_lines))


def _clean_inline(text: str) -> str:
    """清理内联 Markdown 格式"""
    # 加粗：**text** → text
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # 斜体：*text* → text
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # 删除线：~~text~~ → text
    text = re.sub(r'~~(.+?)~~', r'\1', text)
    # 行内代码：`text` → text
    text = re.sub(r'`(.+?)`', r'\1', text)
    # 链接：[text](url) → text
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    # 图片：![alt](url) → （图片：alt）
    text = re.sub(r'!\[(.+?)\]\(.+?\)', r'（图片：\1）', text)
    # HTML 标签
    text = re.sub(r'<[^>]+>', '', text)
    return text.strip()


def _table_to_speech(headers: list[str], rows: list[list[str]]) -> str:
    """将表格转换为口语化描述"""
    if not headers or not rows:
        return ""

    parts = []
    for row in rows:
        # 每行描述为 "列名：值，列名：值"
        cells = []
        for i, cell in enumerate(row):
            header = headers[i] if i < len(headers) else f"第{i+1}列"
            # 跳过空单元格
            if cell.strip() and cell.strip() not in ("—", "-", "N/A", "n/a"):
                cells.append(f"{header}为{cell}")
        if cells:
            parts.append("，".join(cells))

    return "。".join(parts) + "。" if parts else ""


def _merge_blank_lines(text: str) -> str:
    """合并连续空行为单个空行"""
    return re.sub(r'\n{3,}', '\n\n', text).strip()
