#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""diagnose_nopan.py — F2：余 65 课「书三传推不出盘」逐条归因。

思路（不靠巧合）：
  集应钤 原文多数明说发用：「初传丑加卯为用」「戌加寅为用」「卯临申」……
  天盘偏移 offset = 初传 - 所加地盘，月将 = 时 + offset，于是盘被原文钉死。
  再跑引擎，看初传是否同：
    初传同、中末异 → 三传推法（中末）差异
    初传异        → 九宗门取用差异（F1 同类）
    无此类字样    → 待人工

用法：
  python tools/diagnose_nopan.py            # 只打印汇总
  python tools/diagnose_nopan.py --out out/nopan_diag.json --md out/nopan_diag.md
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import keti_regress as K  # noqa: E402
from stress_test import build_pan  # noqa: E402

Z = "子丑寅卯辰巳午未申酉戌亥"


RE_CHU_JIA = re.compile(r"初[传傳]?\s*([%s])\s*加\s*([%s])" % (Z, Z))
RE_JIA = re.compile(r"([%s])\s*加\s*([%s])" % (Z, Z))
RE_LIN = re.compile(r"([%s])\s*[临臨]\s*([%s])" % (Z, Z))


def find_anchor(text):
    """返回 (初传, 地盘, 原始片段) 或 None。优先「初传X加Y」。"""
    for rx in (RE_CHU_JIA, RE_JIA, RE_LIN):
        m = rx.search(text)
        if m:
            return m.group(1), m.group(2), m.group(0)
    return None


def pan_by_anchor(day, chu, di):
    """按「初传加地盘」钉盘：offset = chu - di；时固定卯，月将 = 卯 + offset。"""
    off = (Z.index(chu) - Z.index(di)) % 12
    yj = Z[(Z.index("卯") + off) % 12]
    p, r = build_pan(day, "卯", "卯", "子", yj)
    return p, r, yj, off


def classify(rec):
    """给单课归因。rec 来自 keti_regress.load_lessons()。"""
    anchors = find_anchor(rec["text"])
    out = {
        "day": rec["day"],
        "seq": rec["seq"],
        "book_trio": rec["trios"][0],
        "keming": rec["keming"],
        "line": rec.get("line"),
        "anchor": None,
        "offset": None,
        "yuejiang": None,
        "engine_trio": None,
        "engine_men": None,
        "verdict": "no_anchor",
        "note": "",
    }
    if not anchors:
        out["note"] = "原文无「X加Y」「X临Y」字样，盘不可由文意钉定"
        return out
    chu, di, frag = anchors
    out["anchor"] = frag
    p, r, yj, off = pan_by_anchor(rec["day"], chu, di)
    eng = [r["chu"], r["zhong"], r["mo"]]
    out["offset"] = off
    out["yuejiang"] = yj
    out["engine_trio"] = eng
    out["engine_men"] = r["men"]
    book = rec["trios"][0]
    if eng[0] != book[0]:
        out["verdict"] = "取用异"
        out["note"] = "原文称 %s 发用（%s），引擎按九宗门取 %s（%s）" % (
            book[0], frag, eng[0], r["men"])
    elif eng == book:
        out["verdict"] = "文意与引擎全同"
        out["note"] = "原文锚定的盘上，引擎三传与书全同（说明先前重建漏了这盘）"
    else:
        out["verdict"] = "初传同中末异"
        out["note"] = "初传同为 %s；书中末 %s，引擎中末 %s" % (
            book[0], "".join(book[1:]), "".join(eng[1:]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--md", default="")
    args = ap.parse_args()

    lessons = K.load_lessons()
    nopan = [x for x in lessons if x["trios"] and not K.rebuild(x["day"], x["trios"])]
    rows = [classify(x) for x in nopan]

    from collections import Counter
    cnt = Counter(r["verdict"] for r in rows)
    men_cnt = Counter((r["engine_men"] or "").split("：")[0].split("（")[0]
                      for r in rows if r["verdict"] == "取用异")

    print("无盘（按书三传推不出盘）总计 %d" % len(rows))
    for k, v in cnt.most_common():
        print("  %-14s %d" % (k, v))
    if men_cnt:
        print("取用异 的门类分布：")
        for k, v in men_cnt.most_common():
            print("  %-10s %d" % (k, v))

    if args.out:
        path = args.out if os.path.isabs(args.out) else os.path.join(ROOT, args.out)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print("写出 %s" % path)

    if args.md:
        path = args.md if os.path.isabs(args.md) else os.path.join(ROOT, args.md)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("# F2 无盘 65 课归因表\n\n")
            f.write("判据：原文「X加Y」钉定天盘偏移；再看引擎初传是否与书同。\n\n")
            f.write("| 日 | 课 | 行 | 书课名 | 书三传 | 原文锚 | 引擎三传 | 结论 |\n")
            f.write("|---|---|---|---|---|---|---|---|\n")
            for r in rows:
                f.write("| %s | %s | %s | %s | %s | %s | %s | %s |\n" % (
                    r["day"], r["seq"], r["line"] or "",
                    "、".join(r["keming"][:2]),
                    "".join(r["book_trio"]),
                    r["anchor"] or "—",
                    "".join(r["engine_trio"]) if r["engine_trio"] else "—",
                    r["verdict"]))
        print("写出 %s" % path)


if __name__ == "__main__":
    main()
