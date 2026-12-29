#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""link_jiying_zhanli.py — P1#8：把《集应钤》65 条占例钉到 562 课盘上。

占例（out/zhanli_corpus.jsonl, source=集应钤）自带 day/seq；
课盘（out/jiyingqian_index.json, rows）也以 day/seq 为键。
join 之后重算该课的盘（月将取索引值），附：课名、书三传、引擎三传、课体、占类。

产出：
  out/jiying_zhanli_link.json
  out/jiying_zhanli_link.md

用法：
  python tools/link_jiying_zhanli.py
  python tools/link_jiying_zhanli.py --md out/jiying_zhanli_link.md
"""
import argparse
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from stress_test import build_pan            # noqa: E402
from pan import detect_keti, classify_ke     # noqa: E402
import keti_vocab as KV                      # noqa: E402

SPECIAL = {"伏吟", "返吟", "反吟", "昴星", "别责", "八专"}


def load():
    corpus = [json.loads(l) for l in open(os.path.join(ROOT, "out", "zhanli_corpus.jsonl"),
                                          encoding="utf-8")]
    zhan = [r for r in corpus if r.get("source") == "集应钤"]
    idx = json.load(open(os.path.join(ROOT, "out", "jiyingqian_index.json"), encoding="utf-8"))
    rows = idx["rows"]
    key = {}
    for r in rows:
        key[(r["day"].rstrip("日"), r["seq"])] = r
    # 562 索引只收「课名/三传可解析」的课；其余课回落到 720 课全集，标「无盘旁证」
    import keti_regress as K
    less = {}
    for x in K.load_lessons():
        less[(x["day"].rstrip("日"), x["seq"])] = x
    return zhan, key, less


def build_row(z):
    day = (z.get("day") or "").rstrip("日")
    seq = z.get("seq") or ""
    k = (day, seq)
    row = {
        "zhanli_line": z.get("line"),
        "jing": z.get("jing"),
        "category": z.get("category"),
        "day": day,
        "seq": seq,
        "len": z.get("len"),
        "file": None,
        "keming": [],
        "trio_book": None,
        "trio_engine": None,
        "trio_ok": None,
        "keti_engine": [],
        "linked": False,
        "level": "未接",
        "note": "",
    }
    rec = _KEY.get(k)
    if not rec:
        les = _LESS.get(k)
        if not les:
            row["note"] = "720 课里找不到该日该课"
            return row
        row["linked"] = True
        row["keming"] = les.get("keming") or []
        row["trio_book"] = les["trios"][0] if les.get("trios") else None
        row["trio_ok"] = None
        row["level"] = "旁证（该书无盘）"
        row["note"] = "562 索引未收（无课名或三传不可解析），本条只有书三传"
        if not row["trio_book"]:
            row["note"] = "720 课里该课三传亦不可解析"
            row["level"] = "旁证"
        return row
    row["linked"] = True
    row["file"] = rec.get("file")
    row["keming"] = rec.get("keming") or []
    row["trio_book"] = rec.get("trio")
    yj = rec.get("yuejiang")
    try:
        p, r = build_pan(rec["day"], "卯", "卯", "子", yj)
        eng = [r["chu"], r["zhong"], r["mo"]]
        row["trio_engine"] = eng
        row["trio_ok"] = eng == rec.get("trio")
        tags = list(detect_keti(p))
        ck = classify_ke(p)
        tags += ck if isinstance(ck, list) else [ck]
        row["keti_engine"] = sorted(set(KV.normalize_set(tags)))
        row["pan_men"] = r["men"]
    except Exception as e:  # 保 0 崩
        row["note"] = "建盘失败：%s" % e

    has_keti = bool(row["keming"])
    cat_ok = row["category"] and row["category"] != "其他"
    trio_known = bool(row["trio_book"]) and bool(row["trio_ok"])
    if has_keti and cat_ok and trio_known:
        row["level"] = "可引"
    elif has_keti and trio_known:
        row["level"] = "旁证（占类未定）"
    else:
        row["level"] = "旁证"
    if row["trio_ok"] is False:
        row["note"] = (row["note"] + "；" if row["note"] else "") + "引擎三传与书不合"
    return row


_KEY = {}
_LESS = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/jiying_zhanli_link.json")
    ap.add_argument("--md", default="out/jiying_zhanli_link.md")
    args = ap.parse_args()

    zhan, key, less = load()
    _KEY.update(key)
    _LESS.update(less)
    rows = [build_row(z) for z in zhan]

    print("集应钤占例 %d 条；可 join 课盘 %d 条；未接 %d"
          % (len(rows), sum(1 for r in rows if r["linked"]),
             sum(1 for r in rows if not r["linked"])))
    print("等级：", dict(Counter(r["level"] for r in rows)))
    print("引擎三传与书一致：", dict(Counter(str(r["trio_ok"]) for r in rows)))
    print("占类：", dict(Counter(r["category"] for r in rows).most_common()))

    out = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"count": len(rows), "rows": rows}, f, ensure_ascii=False, indent=1)
    print("写出 %s" % out)

    md = os.path.join(ROOT, args.md)
    with open(md, "w", encoding="utf-8") as f:
        f.write("# 《集应钤》占例 ↔ 课盘 对照表（P1#8）\n\n")
        f.write("| 占例行 | 经 | 占类 | 课 | 课名 | 书三传 | 引擎三传 | 盘一致 | 等级 |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write("| %s | %s | %s | %s日%s课 | %s | %s | %s | %s | %s |\n" % (
                r["zhanli_line"], r["jing"] or "—", r["category"] or "—",
                r["day"], r["seq"],
                "、".join(r["keming"][:3]) or "—",
                "".join(r["trio_book"]) if r["trio_book"] else "—",
                "".join(r["trio_engine"]) if r["trio_engine"] else "—",
                {True: "同", False: "异", None: "—"}[r["trio_ok"]],
                r["level"]))
    print("写出 %s" % md)


if __name__ == "__main__":
    main()
