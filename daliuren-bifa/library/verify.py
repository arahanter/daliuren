#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段1 验收：回原书对读 + 覆盖率 + 结构完整性。"""
import io, os, json, random, re, sys, sqlite3
CJKRE = re.compile(r"[\u4e00-\u9fff]")

LIB = os.path.dirname(os.path.abspath(__file__))
G = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(LIB, "..", "..", "古籍"))
man = json.load(io.open(os.path.join(LIB, "meta", "00-manifest.json"), encoding="utf-8"))
random.seed(20261024)

def norm(s):
    s = re.sub(r"^#{1,4}\s*", "", s.strip())
    s = re.sub(r"\s+", "", s)
    return s

ok_all = True
print("书\tunits\t覆盖%\t回读\t课/案")
for rec in man:
    book = rec["book"]
    us = [json.loads(l) for l in io.open(os.path.join(LIB, "units", book + ".jsonl"), encoding="utf-8")]
    src = io.open(rec["file"], encoding="utf-8", errors="replace").read().split("\n")
    unit_cjk = sum(len(CJKRE.findall(u["text"])) for u in us)
    cover = round(100 * min(unit_cjk, rec["cjk"]) / max(1, rec["cjk"]), 1)
    # 抽样 5 条回原书
    checks = 0
    for u in random.sample(us, min(5, len(us))):
        win = src[max(0, u["line_start"] - 1): u["line_end"]]
        winnorm = norm("".join(win))
        parts = [norm(x) for x in u["text"].split("\n") if norm(x)]
        hit = sum(1 for p in parts if p and p in winnorm)
        if hit >= max(1, int(len(parts) * 0.6)):
            checks += 1
    status = "OK" if checks >= 4 else "WARN"
    if checks < 4:
        ok_all = False
    lesson_n = len({u["lesson"] for u in us if u.get("lesson")})
    case_n = len({u["case"] for u in us if u.get("case")})
    print(f'{book}\t{len(us)}\t{cover}\t{checks}/5 {status}\t课{lesson_n} 案{case_n}')

# 关键结构断言
con = sqlite3.connect(os.path.join(LIB, "index.sqlite"))
print("\n--- 结构断言 ---")
for q, expect in [("伏吟", None), ("涉害", None), ("斫轮", None), ("拱貴", None)]:
    n = con.execute("SELECT count(*) FROM units WHERE text LIKE ?", (f"%{q}%",)).fetchone()[0]
    print(f"LIKE {q}: {n}")
print("units 总数:", con.execute("SELECT count(*) FROM units").fetchone()[0])
print("fts 总数:", con.execute("SELECT count(*) FROM fts").fetchone()[0])
print("书数:", con.execute("SELECT count(DISTINCT book) FROM units").fetchone()[0])
print("\n总结:", "PASS" if ok_all else "CHECK WARNED BOOKS")


