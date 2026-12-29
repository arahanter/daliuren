#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为《毕法赋》一百法预建「法号 → 《六壬大全》卷次 + 行号」映射（data/bifa_lines.json）。

为什么要它：一键入口 `compose` 原先用「歌诀前 8 字」在《六壬大全》A 级里检索，
100 法里有 13 法因底本异文/OCR 差异（如 12 須/雖、16 逢/乘、22 相/皆、84 煞/殺）
查不到行号，模型就拿不到可引的「书名 + 行号」。本脚本直接按《大全》自身的
「歌诀 + 第X」标题行定位，一次建表，引证不再靠检索碰运气。

定位顺序：
  A 歌诀 + 法号连写（如「華蓋覆日人昏晦第五九」；目录页的「第X法：歌诀」不算）；
  B 原文里「第X」出现在条文开头（前 12 字内、且不是「第X課/傳」之类内证引用）；
  C 歌诀尾 4 字 + 法号；
  D 法号前一个歌诀长度的字串与目录歌诀比相似度（OCR 异文，如 裹/裏）。

用法：
    python tools\\build_bifa_lines.py            # 重建 data/bifa_lines.json
    python tools\\build_bifa_lines.py --check    # 只校验 100/100 有映射，不写
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "library", "index.sqlite")
OUT = os.path.join(ROOT, "data", "bifa_lines.json")
BOOK = "六壬大全"
TOC_LINE = 12767
QUOTE_LIMIT = 200

NUM = "零一二三四五六七八九"
CN_DIGITS = "一二三四五六七八九"


def cn(n: int) -> str:
    if n == 100:
        return "百"
    if n < 10:
        return NUM[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + NUM[n - 10]
    t, o = divmod(n, 10)
    return NUM[t] + ("十" if o == 0 else NUM[o])


def cn2int(s: str) -> int:
    s = s.replace("零", "")
    if s in ("百", "一百"):
        return 100
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN_DIGITS.index(s[1]) + 1
    if "十" in s:
        a, b = s.split("十", 1)
        return (CN_DIGITS.index(a) + 1) * 10 + ((CN_DIGITS.index(b) + 1) if b else 0)
    return CN_DIGITS.index(s) + 1


def _flat(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def _slice_from_flat(text: str, flat_start: int, limit: int = QUOTE_LIMIT):
    """把「去空白串」里的下标映射回原文下标，再从该处截取 ≤limit 字。"""
    n = -1
    idx = None
    for i, ch in enumerate(text):
        if not ch.isspace():
            n += 1
            if n == flat_start:
                idx = i
                break
    if idx is None:
        idx = 0
    q = text[idx:].strip()
    if len(q) <= limit:
        return q, False
    return q[:limit] + "……", True


def load_units(con):
    rows = con.execute(
        "SELECT line_start,line_end,volume,text FROM units "
        "WHERE book=? AND volume IN ('卷十','卷十一') ORDER BY line_start",
        (BOOK,)).fetchall()
    return [(r["line_start"], r["line_end"], r["volume"], r["text"], _flat(r["text"]))
            for r in rows]


def toc_verses(con) -> dict:
    row = con.execute("SELECT text FROM units WHERE book=? AND line_start=?",
                      (BOOK, TOC_LINE)).fetchone()
    if not row:
        return {}
    flat = _flat(row["text"])
    out = {}
    for num, verse in re.findall(r"第([一二三四五六七八九十百零]+)法[：:]([^，。；\n]+)", flat):
        try:
            out[cn2int(num)] = verse
        except ValueError:
            pass
    return out


def locate(n: int, verse: str, units):
    """返回 (unit, how, flat_start) 或 (None, '', 0)。"""
    num = cn(n)
    markers = []
    if verse:
        markers.extend([verse + "第" + num, verse + num])
        if n == 100:  # 底本正文作「…一百」，目录作「第一百法」
            markers.append(verse + "一百")
    # A 歌诀 + 法号连写
    for key in markers:
        hits = [(u, u[4].find(key)) for u in units if key in u[4]]
        if len(hits) == 1:
            return hits[0][0], "verse", hits[0][1]
    # B 条文开头「第X」（排除第X課/第X傳 等内证引用；目录页除外）
    pat = re.compile("第" + re.escape(num) + r"(?![課傳传层層])")
    cands = []
    for u in units:
        if u[0] == TOC_LINE:
            continue
        m = pat.search(u[4])
        if m and m.start() <= 12:
            cands.append((m.start(), u))
    if cands:
        cands.sort(key=lambda c: c[0])
        return cands[0][1], "num-head", 0
    # C 歌诀尾 4 字 + 法号
    if verse:
        tail = verse[-4:]
        for key in (tail + "第" + num, tail + num):
            hits = [(u, u[4].find(key)) for u in units if key in u[4]]
            if len(hits) == 1:
                pos = hits[0][1]
                return hits[0][0], "verse-tail", max(0, pos - (len(verse) - 4))
        # D 近似歌诀：法号前一个歌诀长度的字串与目录歌诀比相似度（OCR 异文）
        scored = []
        for u in units:
            if u[0] == TOC_LINE:
                continue
            for m in pat.finditer(u[4]):
                seg = u[4][max(0, m.start() - len(verse)):m.start()]
                r = difflib.SequenceMatcher(None, verse, seg).ratio()
                if r >= 0.6:
                    scored.append((r, u, max(0, m.start() - len(verse))))
        if scored:
            scored.sort(key=lambda x: -x[0])
            if len(scored) == 1 or scored[0][0] > scored[1][0]:
                return scored[0][1], "verse-fuzzy", scored[0][2]
    return None, "", 0


def build() -> dict:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        units = load_units(con)
        verses = toc_verses(con)
    finally:
        con.close()
    out, miss = {}, []
    for n in range(1, 101):
        verse = verses.get(n, "")
        u, how, start = locate(n, verse, units)
        if not u:
            miss.append(n)
            continue
        quote, cut = _slice_from_flat(u[3], start)
        out[str(n)] = {
            "id": n, "book": BOOK, "volume": u[2],
            "line_start": u[0], "line_end": u[1],
            "lines": "%s-%s" % (u[0], u[1]),
            "verse": verse, "how": how, "quote": quote, "truncated": cut,
        }
    return {"schema": "daliuren.bifa_lines/1", "book": BOOK,
            "count": len(out), "missing": miss, "lines": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="预建百法→《六壬大全》行号映射")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args(argv)
    res = build()
    bad = res["missing"]
    if not a.check:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    print("百法行号映射：%d/100%s" % (res["count"], "" if not bad else "，缺 %s" % bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
