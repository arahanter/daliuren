#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""引文库检索 CLI（阶段1）。

  python cite.py 涉害
  python cite.py "伏吟 拱贵" --book 大六壬集应钤 --top 5
  python cite.py 邵彦和 --tier A --json
"""
import sqlite3, sys, os, re, json, argparse

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.sqlite")


try:
    import warnings as _warnings
    with _warnings.catch_warnings():
        # zhconv 会触发 pkg_resources 弃用警告，命令输出/日志里很吵；只静默这一条
        _warnings.simplefilter("ignore")
        import zhconv
    _conv = lambda x: zhconv.convert(x, "zh-cn")
except Exception:
    _conv = lambda x: x


def bigrams(s):
    s = _conv(s)
    s = re.sub(r"\s+", "", s)
    if len(s) < 2:
        return s
    return " ".join(s[i:i + 2] for i in range(len(s) - 1))


def snippet(text, q, width=70):
    t = re.sub(r"\s+", " ", text)
    pos = t.find(q)
    if pos < 0:
        for ch in q:
            pos = t.find(ch)
            if pos >= 0:
                break
    if pos < 0:
        pos = 0
    a = max(0, pos - width)
    b = min(len(t), pos + width + len(q))
    return ("…" if a > 0 else "") + t[a:b] + ("…" if b < len(t) else "")


def search(q, book=None, tier=None, top=5):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    where, args = [], []
    if book:
        where.append("u.book = ?"); args.append(book)
    if tier:
        where.append("u.tier = ?"); args.append(tier)
    w = (" AND " + " AND ".join(where)) if where else ""
    if len(re.sub(r"\s+", "", q)) < 2:
        sql = ("SELECT u.*, 0 AS score FROM units u WHERE u.text LIKE ?" + w +
               " LIMIT ?")
        rows = con.execute(sql, ["%" + _conv(q) + "%"] + args + [top]).fetchall()
    else:
        sql = ("SELECT u.*, bm25(fts) AS score FROM fts JOIN units u ON u.id = fts.id "
               "WHERE fts MATCH ?" + w + " ORDER BY score LIMIT ?")
        rows = con.execute(sql, [bigrams(q)] + args + [top]).fetchall()
    con.close()
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("q")
    ap.add_argument("--book")
    ap.add_argument("--tier")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = search(a.q, a.book, a.tier, a.top)
    out = []
    for r in rows:
        out.append({
            "id": r["id"], "book": r["book"], "tier": r["tier"],
            "volume": r["volume"], "heading": r["heading"],
            "lesson": r["lesson"], "case": r["ccase"],
            "lines": f'{r["line_start"]}-{r["line_end"]}',
            "ocr": r["ocr"], "text": r["text"],
        })
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"命中 {len(out)} 条（查询：{a.q}）")
    for o in out:
        tag = f'[{o["tier"]}] {o["book"]}'
        if o["volume"]:
            tag += f' · {o["volume"]}'
        if o["heading"] and o["heading"] != o["volume"]:
            tag += f' · {o["heading"]}'
        if o["lesson"]:
            tag += f' · {o["lesson"]}'
        if o["case"]:
            tag += f' · {o["case"]}'
        print(f'\n{tag}  L{o["lines"]}  ocr={o["ocr"]}')
        print("  " + snippet(o["text"], a.q))


if __name__ == "__main__":
    main()
