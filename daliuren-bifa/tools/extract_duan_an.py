# -*- coding: utf-8 -*-
"""从《六壬断案》（邵彦和）抽占例：`out/duan_an_index.json`（供 build_yin_index 并入索引）。

《六壬断案》是提示词所称「首席案例库」，此前只在书库作引文检索、没进占例索引。
本脚本按「日期句」切案（`…己酉岁十一月初四己卯日寅将酉时`），逐案收：
  case（断案001…）、line（起始物理行）、day/hour/yuejiang、year_gz/month_zhi（能解析才有）、
  trio_book（书里三传图：前三行「六亲+支+天将」取中字）、category（占题关键词自动归 21 类）、
  duan（「曰」后断语，≤200 字）。
多数案只给日/将/时、不载年月 → 与《集应钤》同类，作「旁证」；年月俱全者另标 full。

用法：
    python tools\\extract_duan_an.py
"""
from __future__ import annotations

import collections
import io
import json
import os
import re
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "library", "index.sqlite")
OUT = os.path.join(ROOT, "out", "duan_an_index.json")
BOOK = "六壬断案"

GZ = r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
MON_NUM = {"正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
           "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12, "冬": 11, "腊": 12}
MON_ZHI = ["", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]

DATE_RE = re.compile(
    r"(?:([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])[年岁])?"
    r"[^。\n]{0,8}?"
    r"(?:(闰?[正一二三四五六七八九十冬腊]{1,2})月(?:(?:[初廿][一二三四五六七八九十]+|[一二三四五六七八九十]{1,3})日)?)?"
    r"[^。\n]{0,10}?"
    r"(" + GZ + r")日([子丑寅卯辰巳午未申酉戌亥])将([子丑寅卯辰巳午未申酉戌亥])时")

CAT_WORDS = [
    ("天时", ["占雨", "占雪", "占晴", "晴雨", "祈雪", "祈雨", "天时"]),
    ("疾病", ["占病", "疾病", "问病", "病", "医"]),
    ("婚姻", ["占婚", "婚姻", "娶", "嫁", "媒", "婚"]),
    ("求财", ["求财", "占财", "买卖", "经营", "开店", "贸易", "财"]),
    ("官讼", ["占讼", "官讼", "讼", "词讼", "对理"]),
    ("官爵", ["升迁", "官职", "赴任", "除授", "仕宦", "荐举", "官"]),
    ("科名", ["占试", "科", "举", "考试", "及第", "解试", "省试"]),
    ("田宅", ["占宅", "宅", "屋", "店", "房", "田", "家宅"]),
    ("胎产", ["占胎", "胎产", "产", "孕"]),
    ("行人", ["占行人", "行人", "归期", "何时归"]),
    ("出行", ["占出", "出行", "远行"]),
    ("盗贼", ["盗", "贼", "失脱", "失物"]),
    ("逃亡", ["逃亡"]),
    ("兵战", ["兵", "战", "军"]),
    ("谒见", ["占见", "谒", "晋见", "求见"]),
    ("占梦", ["梦"]),
    ("来意", ["来意"]),
    ("射覆", ["射覆", "藏"]),
    ("寻人", ["寻人", "访人", "寻访", "失踪"]),
    ("流年", ["流年", "年运"]),
    ("终身", ["终身", "一生"]),
]

CHART_LINE = re.compile(r"^[\u4e00-\u9fff]{1,2}([" + ZHI + r"])[\u4e00-\u9fff]{1,2}$")


def _cat(text: str) -> str:
    best, bl = "其他", 0
    for cat, ws in CAT_WORDS:
        for w in ws:
            if w in text and len(w) > bl:
                best, bl = cat, len(w)
    return best


def _trio_of(lines):
    for k in range(0, min(3, len(lines))):
        seg = lines[k:k + 3]
        if len(seg) == 3:
            zs = []
            for s in seg:
                m = CHART_LINE.match(s)
                if not m:
                    break
                zs.append(m.group(1))
            if len(zs) == 3:
                return zs
    return []


def _duan(text: str):
    m = [x for x in re.finditer(r"曰|云[：:]", text)]
    if not m:
        return ""
    tail = text[m[-1].end():].strip()
    tail = re.sub(r"[ \t]+", " ", tail)
    tail = tail.replace("\n", "")
    return tail[:200]


def _pick(matches):
    """左匹配可能「跳过」年/月（惰性段先满足日将时）——挑组最全、且最早的匹配。"""
    def score(m):
        g = m.groups()
        return (bool(g[0]), bool(g[1]), -m.start())
    return sorted(matches, key=score, reverse=True)[0]


def load_units():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        return con.execute(
            "SELECT line_start,line_end,text FROM units WHERE book=? ORDER BY line_start",
            (BOOK,)).fetchall()
    finally:
        con.close()


def main():
    rows = load_units()
    cases = []
    seq = 0
    for r in rows:
        t = r["text"]
        ms = list(DATE_RE.finditer(t))
        if not ms:
            continue
        # 一个 unit 可能含多案（不同「日/将/时」三元组）；主案 = 最靠前的最佳匹配
        seen = set()
        ordered = []
        first = _pick(ms)
        for m in [first] + list(ms):
            key = (m.group(3), m.group(4), m.group(5))
            if key in seen:
                continue
            # 同一 unit 里后续的日期句若与主案不同，也各自成案（但只收主案所在句之后的）
            if m is not first and m.start() < first.end():
                continue
            seen.add(key)
            ordered.append(m)
        for i, m in enumerate(ordered):
            year_gz, mon_txt, day, jiang, hour = m.groups()
            seq += 1
            lines = [x.strip() for x in t.split("\n") if x.strip()]
            mon = MON_NUM.get((mon_txt or "").replace("闰", "")) if mon_txt else None
            # 断语：取全 unit（同 unit 多案时后续案文本仍共享，duan 只放主案）
            cases.append({
                "case": "断案%03d" % seq,
                "line": r["line_start"], "line_end": r["line_end"],
                "day": day, "hour": hour, "yuejiang": jiang,
                "year_gz": year_gz or "",
                "month_zhi": MON_ZHI[mon] if mon else "",
                "trio_book": _trio_of(lines[:6]) if i == 0 else [],
                "category": _cat(t[:m.start() + 40]),
                "duan": _duan(t) if i == 0 else "",
                "header": re.sub(r"\s+", " ", t[:60]),
            })
    st = {
        "total": len(cases),
        "full": sum(1 for c in cases if c.get("year_gz") and c.get("month_zhi")),
        "with_chart": sum(1 for c in cases if c.get("trio_book")),
        "by_cat": dict(collections.Counter(c["category"] for c in cases)),
    }
    json.dump({"stats": st, "cases": cases}, io.open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("断案 cases:", st["total"], "full:", st["full"], "with_chart:", st["with_chart"])
    print("by_cat:", st["by_cat"])
    print("→", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
