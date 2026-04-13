"""
文件合并 + 字数统计工具 — 按 chunk 编号顺序合并 cleaned 文件，去除重叠部分。

用法：python merge.py --outdir <工作目录> --name <输出文件名> [--overlap 300] [--original <原始文件>]

输出：合并后的最终 .md 文件 + 控制台统计信息
"""

import argparse
import glob
import os
import re
import sys


def count_chars(text: str) -> int:
    """统计有效字符数（去除空白）。"""
    return len(re.sub(r"\s", "", text))


def read_file(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def find_overlap(prev: str, curr: str, overlap_hint: int) -> int:
    """在 curr 开头找到与 prev 尾部重叠的部分，返回 curr 中应跳过的字符数。"""
    if overlap_hint <= 0:
        return 0
    # 取 prev 尾部作为参考
    tail = prev[-overlap_hint:] if len(prev) > overlap_hint else prev
    # 在 curr 开头寻找 tail 的最长公共子串
    # 简化策略：逐步缩短 tail，找到 curr 开头的匹配
    for length in range(len(tail), 50, -10):
        snippet = tail[-length:]
        if curr.startswith(snippet):
            return length
    # 未找到精确匹配，尝试按行匹配
    tail_lines = tail.strip().split("\n")
    curr_lines = curr.strip().split("\n")
    skip_lines = 0
    for tl in reversed(tail_lines):
        tl_clean = tl.strip()
        if not tl_clean:
            continue
        for j, cl in enumerate(curr_lines[:10]):
            if cl.strip() == tl_clean:
                skip_lines = j + 1
                break
        if skip_lines > 0:
            break
    if skip_lines > 0:
        return len("\n".join(curr_lines[:skip_lines])) + 1
    return 0


def merge_chunks(outdir: str, overlap_hint: int) -> str:
    """按 chunk 编号顺序合并 cleaned 文件，去除重叠部分。"""
    pattern = os.path.join(outdir, "chunk_*_cleaned.md")
    files = sorted(
        glob.glob(pattern),
        key=lambda f: int(re.search(r"chunk_(\d+)", f).group(1)),
    )
    if not files:
        sys.exit(f"未找到 cleaned 文件: {pattern}")

    parts = []
    prev_text = ""
    for f in files:
        text = read_file(f)
        if prev_text and overlap_hint > 0:
            skip = find_overlap(prev_text, text, overlap_hint)
            if skip > 0:
                text = text[skip:]
        parts.append(text.strip())
        prev_text = read_file(f)  # 用原始文本做下次比较

    return "\n\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description="文件合并 + 字数统计")
    parser.add_argument("--outdir", required=True, help="工作目录（含 chunk_*_cleaned.md 文件）")
    parser.add_argument("--name", required=True, help="输出文件名")
    parser.add_argument("--overlap", type=int, default=300, help="切片重叠字符数（用于去重）")
    parser.add_argument("--original", help="原始文件路径（用于统计变化比）")
    args = parser.parse_args()

    merged = merge_chunks(args.outdir, args.overlap)

    # 写入最终文件
    out_path = os.path.join(args.outdir, args.name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(merged)

    # 统计
    merged_chars = count_chars(merged)
    print(f"最终文件：{out_path}")
    print(f"处理后字数：{merged_chars}")

    if args.original and os.path.exists(args.original):
        original_text = read_file(args.original)
        original_chars = count_chars(original_text)
        ratio = (1 - merged_chars / original_chars) * 100 if original_chars > 0 else 0
        print(f"原文字数：{original_chars}")
        print(f"变化比：{ratio:.1f}%")


if __name__ == "__main__":
    main()
