"""
文本切片工具 — 按字数切分大文本为多个 chunk 文件。

用法：python chunking.py <输入文件> [--target 3000] [--max 3500] [--overlap 300]
     [--outdir .]
输出：chunk_0.md, chunk_1.md, ... 到指定目录
"""

import argparse
import os
import re
import sys


def read_file(path: str) -> str:
    for enc in ("utf-8", "gbk", "utf-8-sig"):
        try:
            with open(path, encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    sys.exit(f"无法读取文件（编码不支持）: {path}")


def chunk_text(text: str, target: int, maximum: int, overlap: int) -> list[str]:
    """纯字数切分：按 target 字数切分，在切分点附近寻找最近换行符，相邻切片有 overlap 重叠。"""
    if len(text) <= target:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        # 确定本块结束位置
        end = start + target

        if end >= text_len:
            # 最后一块，直接取到末尾
            chunks.append(text[start:].strip())
            break

        # 在 [end - 200, end + 200] 范围内寻找最近的换行符，避免切断句子
        search_start = max(start + 1, end - 200)
        search_end = min(text_len, end + 200)
        search_zone = text[search_start:search_end]

        # 优先找双换行（段落边界），其次单换行，最后句号
        best_pos = None
        for pattern in ["\n\s*\n", "\n", "[。！？]"]:
            matches = list(re.finditer(pattern, search_zone))
            if matches:
                # 选择离 end 最近的匹配
                target_offset = end - search_start
                closest = min(matches, key=lambda m: abs(m.start() - target_offset))
                best_pos = search_start + closest.end()
                break

        if best_pos is None or best_pos <= start:
            # 找不到好的切分点，硬切但不超过 maximum
            best_pos = min(end, start + maximum)

        # 不超过 maximum
        if best_pos - start > maximum:
            best_pos = start + maximum

        chunk = text[start:best_pos].strip()
        if chunk:
            chunks.append(chunk)

        # 下一块从 overlap 之前开始
        start = best_pos - overlap if overlap else best_pos
        if start <= (best_pos - maximum):
            # 防止 overlap 导致无限循环
            start = best_pos

    return chunks


def main():
    parser = argparse.ArgumentParser(description="文本切片工具")
    parser.add_argument("input", help="输入文件路径")
    parser.add_argument("--target", type=int, default=3000, help="目标 chunk 大小（字符）")
    parser.add_argument("--max", type=int, default=3500, help="chunk 硬上限（字符）")
    parser.add_argument("--overlap", type=int, default=300, help="相邻 chunk 重叠（字符）")
    parser.add_argument("--outdir", default=".", help="输出目录")
    args = parser.parse_args()

    text = read_file(args.input)
    print(f"原文长度：{len(text)} 字符")

    if len(text) <= args.target:
        out_path = os.path.join(args.outdir, "chunk_0.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"文本较短，无需切片。输出：{out_path}")
        return

    chunks = chunk_text(text, args.target, args.max, args.overlap)

    os.makedirs(args.outdir, exist_ok=True)
    for i, chunk in enumerate(chunks):
        out_path = os.path.join(args.outdir, f"chunk_{i}.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(chunk)

    print(f"切片完成：{len(chunks)} 个 chunk")
    for i, chunk in enumerate(chunks):
        print(f"  chunk_{i}.md — {len(chunk)} 字符")


if __name__ == "__main__":
    main()
