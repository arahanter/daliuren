# -*- coding: utf-8 -*-
"""集应钤「课名缺失」课的反推提案（人工确认前只出提案，不改数据）。

读 out/keti_regress.json：`keming` 为空的课（OCR 缺课名），按已重建盘的引擎标签与九宗门本名
给出候选课名，输出 out/keti_keming_backfill.md 供人工核对；确认后再回填集应钤/索引。

用法：
    python tools\\propose_keming.py
"""
import collections
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "out", "keti_regress.json")
OUT = os.path.join(ROOT, "out", "keti_keming_backfill.md")

# 引擎标签 → 课名正名映射（只列常见可作课名者）
NAME_PRIORITY = ["重审", "元首", "知一", "涉害", "遥克", "昴星", "别责", "八专", "伏吟",
                 "返吟", "斩关", "元胎", "铸印", "斫轮", "连珠", "三交", "度厄", "稼穑",
                 "解离", "芜淫", "三奇", "六仪", "励德", "闭口", "游子", "九丑", "天网",
                 "龙战", "天狱", "淫泆", "间传", "引从", "无禄绝嗣"]


def main():
    lessons = json.load(io.open(SRC, encoding="utf-8"))["lessons"]
    miss = [x for x in lessons if not (x.get("keming") or [])]
    rows, cats = [], collections.Counter()
    for x in miss:
        tags = x.get("tags") or []
        cand = [n for n in NAME_PRIORITY if n in tags]
        rows.append({"day": x.get("day"), "seq": x.get("seq"), "line": x.get("line"),
                     "trio": "".join(x.get("trio") or []), "status": x.get("status"),
                     "cand": cand, "tags": tags})
        cats[x.get("status")] += 1
    md = ["# 集应钤课名缺失（keming 为空）反推提案", "",
          "- 共 %d 课；其中可重建盘（status=ok）%d，缺三传 %d，无盘 %d" % (
              len(miss), cats.get("ok", 0), cats.get("no_trio", 0), cats.get("no_pan", 0)),
          "- 候选课名＝引擎标签中优先取课名正名（不代表已确认）；无盘课不给候选。",
          "- 回填须人工对照原书/影印后，再改 `out/keti_regress.json` 上游数据并重跑回归。", "",
          "| 日 | 课序 | 行号 | 三传 | 状态 | 候选课名（待核） |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| %s | %s | %s | %s | %s | %s |" % (
            r["day"], r["seq"], r["line"], r["trio"] or "—", r["status"],
            "、".join(r["cand"]) or "（引擎未给课体，需读原书四课三传）"))
    io.open(OUT, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("no_keming lessons: %d (ok=%d, no_trio=%d, no_pan=%d)" % (
        len(miss), cats.get("ok", 0), cats.get("no_trio", 0), cats.get("no_pan", 0)))
    print("→", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
