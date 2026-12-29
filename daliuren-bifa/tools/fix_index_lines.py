"""fix_index_lines.py —— 重算 huixuan_index.json 的原文行号（以正文文字为准）。

背景：首版索引的行号来自「占验NNN」标题猜位，遇到目录页或缺号就沿用上一案的行，
341 案里 34 组共用同一行。行号是引证的命脉（V10.3 第八步要求「引用带行号」），
故改为：取课例文件「原文：…」的前若干字，在底本**去掉换行**的连续串中唯一命中，
再映射回物理行号。去换行是为了跨行匹配（底本每行约 40 字，正文常被折断）。

用法：python tools/fix_index_lines.py [--dry]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOOKS = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
SRC = os.path.join(BOOKS, "壬占汇选.md")
INDEX = os.path.join(ROOT, "out", "huixuan_index.json")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)

    with io.open(SRC, encoding="utf-8") as f:
        lines = f.read().split("\n")
    flat_parts, starts = [], []
    pos = 0
    for ln in lines:
        starts.append(pos)
        flat_parts.append(ln)
        pos += len(ln)
    flat = "".join(flat_parts)

    with io.open(INDEX, encoding="utf-8") as f:
        data = json.load(f)
    cases = data["cases"]

    def line_of(pos):
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    fixed = same = miss = 0
    for c in cases:
        path = os.path.join(ROOT, "cases", "huixuan", c["file"])
        raw = ""
        try:
            with io.open(path, encoding="utf-8") as f:
                for ln in f:
                    if ln.startswith("原文："):
                        raw = ln[3:]
                        break
        except OSError:
            pass
        clean = re.sub(r"\s", "", raw)
        clean = re.sub(r"^占验0*\d+", "", clean)  # 有的文件把标题并进了原文
        line = None
        for L in (40, 32, 26, 20, 16, 12):
            p = clean[:L]
            if len(p) < 8:
                continue
            hits = []
            i = flat.find(p)
            while i != -1:
                hits.append(i)
                if len(hits) > 1:
                    break
                i = flat.find(p, i + 1)
            if len(hits) == 1:
                line = line_of(hits[0])
                break
        if line is None:
            miss += 1
            continue
        if line != c["line"]:
            fixed += 1
        else:
            same += 1
        c["line"] = line

    print(f"cases {len(cases)} | changed {fixed} | unchanged {same} | unresolved {miss}")
    if a.dry:
        print("dry run, not written")
        return 0
    with io.open(INDEX, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("written", INDEX)
    return 0


if __name__ == "__main__":
    sys.exit(main())
