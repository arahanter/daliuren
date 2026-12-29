# -*- coding: utf-8 -*-
"""零命中规则审计：567 课例里 0 命中/0 提示的 auto/hint 规则，到底「规则写错」还是「语料/输入约束」。

判法：
  1. 从 out/cases_regress.json 统计 567 课例的 hits / hints 次数；
  2. 在 8640 组（60 日干支 × 12 时支 × 12 月将，月建固定戌、年支午——与集应钤推定盘同形）
     上用引擎直接求值，看条件本身可不可满足；
  3. 外加 4000 组全随机输入盘（年/月/时/月将随机、70% 带年命）求命中率；
  4. 结合人工判读给出结论并写 out/zero_hit_audit.md。

用法：
    python tools\\audit_zero_rules.py
"""
import collections
import io
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import stress_test                 # noqa: E402
from engine import Engine          # noqa: E402
from rules import load_rules       # noqa: E402

OUT = os.path.join(ROOT, "out", "zero_hit_audit.md")
GZ = [g + z for g in "甲乙丙丁戊己庚辛壬癸" for z in "子丑寅卯辰巳午未申酉戌亥"]
ZHI = "子丑寅卯辰巳午未申酉戌亥"

NOTE = {
    19: "集应钤推定盘月建恒为戌 → 生气(戌)=申，非任何日干之胎位（胎位仅酉/子/卯/午）→ 567 结构上不可能命中；"
        "8640 同形组合仍 0，随机全输入盘 0.47%。属语料约束（推定依赖清单已含 19），非规则错。",
    20: "同理：死气(戌)=寅，非胎位 → 567 结构上 0；随机全输入盘 0.47%。非规则错。",
    39: "集应钤推定盘时支恒卯（昼）→ 玄武地盘由日干定、不临卯（等价于 玄武≠月将）→ 567 结构上 0；"
        "随机盘 8.9%。非规则错。",
    27: "旧条件「三传逐传六亲皆妻财＋干上神官鬼」在 8640 全组合不可满足（三传全财 360 例 × 干上神官鬼 3456 例 交集 0）"
        "——注文「三傳皆作日之財」指三传成三合局为日干之财（未卯亥中未为父母、亥为子孙）。v0.23 已改按三合局财判：567 命中 6。",
    28: "提示级；条件（三合局鬼＋两传旬空＋独存为财等）在 8640 全组合仍 0 命中 → 疑似过窄，"
        "下轮按 L14400 注文复核条件（未改）。",
    56: "需年命：集应钤课例多不载年命 → 命中不了时进 manual 而非 hints，567 无提示属正常；"
        "随机带年命 0.42% 可命中。非规则错。",
    94: "条件（干上神为日干长生 ＋ 三传皆官鬼）在 8640 全组合 0 命中 → 疑似过严，下轮按注文复核（未改）。",
}


def main():
    rules = {r["id"]: r for r in load_rules(os.path.join(ROOT, "bifa_rules.json"))}
    rows = json.load(io.open(os.path.join(ROOT, "out", "cases_regress.json"), encoding="utf-8"))["rows"]
    hc, hn = collections.Counter(), collections.Counter()
    for x in rows:
        for i in x.get("hits") or []:
            hc[i] += 1
        for i in x.get("hints") or []:
            hn[i] += 1
    auto = {rid for rid, r in rules.items() if r.get("judge") == "auto"}
    hint = {rid for rid, r in rules.items() if r.get("judge") == "hint"}
    zero_auto = sorted(auto - set(hc))
    zero_hint = sorted(hint - set(hn))
    targets = sorted(set(zero_auto) | set(zero_hint))

    # 2) 8640 同形组合
    ex = collections.Counter()
    for day in GZ:
        for hour in ZHI:
            for yj in ZHI:
                p, _ = stress_test.build_pan(day, hour, "戌", "午", yj)
                eng = Engine(p)
                for rid in targets:
                    try:
                        ok, _ = eng.eval(rules[rid]["conditions"])
                    except Exception:
                        continue
                    if ok:
                        ex[rid] += 1
    # 3) 4000 全随机盘（70% 带年命）
    rnd = random.Random(20261225)
    rnd_hit = collections.Counter()
    N = 4000
    for _ in range(N):
        day = rnd.choice(GZ); hour = rnd.choice(ZHI); month = rnd.choice(ZHI)
        year = rnd.choice(ZHI); yj = rnd.choice(ZHI)
        bm = rnd.choice(GZ) if rnd.random() < 0.7 else None
        p, _ = stress_test.build_pan(day, hour, month, year, yj, bm)
        eng = Engine(p)
        for rid in targets:
            try:
                ok, _ = eng.eval(rules[rid]["conditions"])
            except Exception:
                continue
            if ok:
                rnd_hit[rid] += 1

    md = ["# 零命中规则审计（567 课例 0 命中/0 提示）", "",
          "口径：auto 零命中 %d 条：%s；hint 零触发 %d 条：%s" % (
              len(zero_auto), zero_auto, len(zero_hint), zero_hint),
          "（8640 = 60 日干支×12 时支×12 月将，月建戌、年支午，与集应钤推定盘同形；随机 = 全随机 4000 盘、70% 带年命）", "",
          "| 法 | 名 | 判级 | 567 命中 | 567 提示 | 8640 同形 | 随机 4000 |", "|---|---|---|---|---|---|---|"]
    for rid in targets:
        r = rules[rid]
        md.append("| %d | %s | %s | %d | %d | %d | %d |" % (
            rid, r.get("name_simp") or r.get("name"), r.get("judge"),
            hc.get(rid, 0), hn.get(rid, 0), ex.get(rid, 0), rnd_hit.get(rid, 0)))
    md.append("")
    for rid in targets:
        r = rules[rid]
        md.append("- **第 %d 法 %s**：%s" % (
            rid, r.get("name_simp") or r.get("name"), NOTE.get(rid, "未归因，待人工复核")))
    md.append("")
    md.append("**结论**：auto 零命中 %d 条：65/71/72/89 在提示层（推定降级，正常）；19/20/39 是集应钤推定盘"
              "（月建恒戌、时支恒卯）的结构性约束，规则本身没错；原第 27 法属条件写错（v0.23 已修，现 567 命中 6，"
              "不在零命中列）；hint 28/94 在 8640 全组合也 0，疑似过窄（待复核）；56 需年命（语料无），正常。" % len(zero_auto))
    io.open(OUT, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("zero-hit audit: auto=%s hint=%s → %s" % (zero_auto, zero_hint, OUT))
    for rid in targets:
        print("  %-3d 567h=%d 567n=%d ex8640=%d rnd=%d" % (
            rid, hc.get(rid, 0), hn.get(rid, 0), ex.get(rid, 0), rnd_hit.get(rid, 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
