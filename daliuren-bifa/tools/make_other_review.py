# -*- coding: utf-8 -*-
"""出「P0-4 中/低置信 32 条」的人工抽检表。

P0-4 回填时只应用了「高」置信（50 条），剩 32 条（中 31／低 1）留待用户抽检。
本脚本把它们连同原文前 60 字排成表，末列留空供填写：采纳／改判（写新占类）／弃。

用法：
    python tools/make_other_review.py
产物：
    out/zhanli_other_review.md
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import fill_zhanli_other as f  # noqa: E402

OUT = os.path.join(ROOT, "out", "zhanli_other_review.md")


def main():
    recs = f.load()
    by_key = {(r["source"], r["line"]): r for r in recs}
    rows = []
    for (src, line), (cat, conf, why) in f.DECISIONS.items():
        if conf == "高":
            continue
        r = by_key.get((src, line))
        if not r:
            continue
        text = (r.get("text") or "").replace("\n", " ")
        rows.append((conf, src, line, cat, why, text))
    rows.sort(key=lambda x: ("中低".index(x[0]), x[1], x[2]))

    lines = ["# P0-4 中/低置信占类：32 条待抽检", "",
             "回填已应用「高」50 条（`category_src=backfill_v1`）；下表 32 条未应用，仍为「其他」。",
             "请按末列填：`采纳` / `改判：占类名` / `弃（保持其他）`。填完跑 `python tools/fill_zhanli_other.py --apply` 前先告知我改 DECISIONS。",
             "",
             "| # | 置信 | 来源 | 行号 | 提案 | 依据 | 原文（前 60 字） | 你的判定 |",
             "|---|---|---|---|---|---|---|---|"]
    for i, (conf, src, line, cat, why, text) in enumerate(rows, 1):
        lines.append("| %d | %s | %s | L%d | %s | %s | %s |  |"
                     % (i, conf, src, line, cat, why.replace("|", "／"), text[:60].replace("|", "／")))
    lines.append("")
    lines.append("合计 %d 条（中 %d／低 %d）。"
                 % (len(rows), sum(1 for r in rows if r[0] == "中"), sum(1 for r in rows if r[0] == "低")))
    with io.open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("%d 条 → %s" % (len(rows), OUT))


if __name__ == "__main__":
    main()
