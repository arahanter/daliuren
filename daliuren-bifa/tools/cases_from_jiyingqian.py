# -*- coding: utf-8 -*-
"""从《大六壬集应钤》抽课，生成规则库回归课例。

原理：
  1. `tools/keti_regress.py` 已用「三传自洽」把书中每课还原成确定的一个盘
     （时支固定取卯，月将由枚举得到），结果落 `out/keti_regress.json`。
  2. 本脚本按 (日干支, 月将) 用 `build_pan` 重建同一盘，导出本仓库课例格式
     （干支/日空/月将/十二天将/十二遁干/十二天盘支/十二地盘支/三传/四课）。
  3. 同时抓该课块内的《毕法》云引文，按法题名匹配出「书证指向哪几法」，
     写入索引 `out/jiyingqian_index.json`，供规则层回归比对。

用法：
    python tools\\cases_from_jiyingqian.py                # 全部可重建课
    python tools\\cases_from_jiyingqian.py --limit 5      # 抽样
    python tools\\cases_from_jiyingqian.py --only 10      # 只抽书证指向第10法的课
"""
import argparse
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from pan import ZHI, xun_info                     # noqa: E402
from stress_test import build_pan                 # noqa: E402

BOOKS = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
JIYING = os.path.join(BOOKS, "《大六壬集应钤》.md")
RE_LESSON = re.compile(r"^#+\s*([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日第(.+?)课")
RE_BI = re.compile(r"《毕法》")


def load_blocks():
    """返回 {『甲子日第一课』: {"lines": [...], "text": str}}"""
    lines = io.open(JIYING, encoding="utf-8", errors="replace").read().split("\n")
    heads = [(n, RE_LESSON.match(l.strip())) for n, l in enumerate(lines)]
    heads = [(n, m) for n, m in heads if m]
    out = {}
    for i, (n, m) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        key = "%s日第%s课" % (m.group(1), m.group(2))
        out[key] = {"lines": lines[n:end], "text": "\n".join(lines[n:end])}
    return out


def load_rule_titles():
    path = os.path.join(ROOT, "data", "bifa_100.json")
    data = json.load(io.open(path, encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("rules", data.get("items"))
    out = []
    for r in items:
        name = (r.get("name_simp") or r.get("name") or "").replace(" ", "")
        if name:
            out.append((r["id"], name))
    return out


def keming_of(block):
    """课名行：标题后第一行非空、且不含《》和不含『云』的短行。"""
    for l in block["lines"][1:8]:
        s = l.strip()
        if not s or s.startswith("##"):
            continue
        if "云" in s or "：" in s or "《" in s:
            continue
        if len(s) <= 30 and re.search(r"[课格局]", s + "格"):
            return s
        return s
    return ""


def bi_lines(block):
    return [l.strip() for l in block["lines"] if RE_BI.search(l)]


def hour_gan(day_gan, hour_zhi):
    g, z = "甲乙丙丁戊己庚辛壬癸".index(day_gan), ZHI.index(hour_zhi)
    return "甲乙丙丁戊己庚辛壬癸"[(g * 2 + z) % 10]


def render(day, seq, yuejiang, p, keming, bi, event):
    dg = day[0]
    hz = "卯"
    hg = hour_gan(dg, hz)
    kong = "".join(p.kong_day)
    tp = ",".join(p.layout[z]["tianpan"] for z in ZHI)
    dp = ",".join(ZHI)
    jj = ",".join(p.layout[z]["jiang"] for z in ZHI)
    dgn = ",".join(p.layout[z]["dungan"] for z in ZHI)
    sc = ",".join(e.zhi for e in p.sc)
    sk = ",".join((e.note or "") + e.zhi for e in p.sk)
    keti = "、".join(sorted(__import__("pan").detect_keti(p)))
    head = "【集应钤原课】%s日第%s课%s" % (day[:2], seq, (" · 书课名：" + keming) if keming else "")
    out = [head, ""]
    for l in bi[:3]:
        out.append("书证：" + l)
    if bi:
        out.append("")
    out += [
        "干支：丙午年 戊戌月 %s %s%s时" % (day if day.endswith("日") else day + "日", hg, hz),
        "日空：%s" % kong,
        "月将：%s" % yuejiang,
        "推定：年（丙午）、月（戊戌）、时支（卯）与月将为重建参数——《集应钤》只载日干支与"
        "四课三传，不载年月与占时；时支取卯为基准、月将随之定，二者只保证天地盘偏移"
        "（月将减时支）与书合。故年、月、时不得用于神煞、太岁、月建类判断。",
        "十二天将：%s" % jj,
        "十二遁干：%s" % dgn,
        "十二天盘支：%s" % tp,
        "十二地盘支：%s" % dp,
        "三传：%s" % sc,
        "四课：%s" % sk,
        "课体：%s" % keti,
        "占事：%s" % event,
    ]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regress", default=os.path.join(ROOT, "out", "keti_regress.json"))
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "cases", "jiyingqian"))
    ap.add_argument("--index", default=os.path.join(ROOT, "out", "jiyingqian_index.json"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", type=int, default=0, help="只抽书证指向第 N 法的课")
    args = ap.parse_args()

    reg = json.load(io.open(args.regress, encoding="utf-8"))
    blocks = load_blocks()
    titles = load_rule_titles()
    os.makedirs(args.out_dir, exist_ok=True)

    rows, written, missing = [], 0, 0
    for rec in reg["lessons"]:
        if rec.get("status") != "ok":
            continue
        key = "%s日第%s课" % (rec["day"][:2], rec["seq"])
        blk = blocks.get(key)
        bi = bi_lines(blk) if blk else []
        ids = []
        if blk:
            txt = blk["text"]
            for rid, name in titles:
                if name[:8] and name[:8] in txt:
                    ids.append(rid)
        if args.only and args.only not in ids:
            continue
        if not blk:
            missing += 1
        p, _ = build_pan(rec["day"], "卯", "卯", "子", rec["yuejiang"])
        kem = keming_of(blk) if blk else ""
        text = render(rec["day"], rec["seq"], rec["yuejiang"], p, kem, bi,
                      "回归用例（集应钤重建）%s" % key)
        fname = "jy_%s_%s.txt" % (rec["day"][:2], seq_cn(rec["seq"]))
        with io.open(os.path.join(args.out_dir, fname), "w", encoding="utf-8") as f:
            f.write(text)
        written += 1
        rows.append({"file": fname, "day": rec["day"], "seq": rec["seq"],
                     "yuejiang": rec["yuejiang"], "trio": rec.get("trio"),
                     "keming": rec.get("keming"), "keming_book": kem,
                     "bi_ids": sorted(ids)})
        if args.limit and written >= args.limit:
            break

    with io.open(args.index, "w", encoding="utf-8") as f:
        json.dump({"count": written, "rows": rows}, f, ensure_ascii=False, indent=1)
    print("写出课例 %d 个 → %s" % (written, args.out_dir))
    print("索引 → %s" % args.index)
    if missing:
        print("注意：%d 课在原文块里找不到标题，课名为空" % missing)
    with_bi = sum(1 for r in rows if r["bi_ids"])
    print("其中书证可对应法题：%d" % with_bi)


CN = "一二三四五六七八九十"


def seq_cn(seq):
    """课序（可能是「一」「十一」「十二」或阿拉伯数字）→ 两位数字串。"""
    s = str(seq)
    if s.isdigit():
        return "%02d" % int(s)
    if s == "十":
        return "10"
    if s.startswith("十"):
        return "%02d" % (10 + CN.index(s[1]) + 1)
    if s.startswith("二十"):
        return "20"
    if s in CN:
        return "%02d" % (CN.index(s) + 1)
    return s


if __name__ == "__main__":
    main()
