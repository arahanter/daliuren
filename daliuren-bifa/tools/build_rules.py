# -*- coding: utf-8 -*-
"""把分段规则文件合并为 bifa_rules.json，并做完整性校验。

用法：
    python3 tools/build_rules.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from engine import PREDICATES  # noqa: E402

PARTS = ["data/rules_part_A.json", "data/rules_part_B.json",
         "data/rules_part_C.json", "data/rules_part_D.json"]
OUT = os.path.join(ROOT, "bifa_rules.json")

META = {
    "name": "毕法赋规则库",
    "version": "1.2",
    "classic": "《毕法赋》（宋·凌福之）一百法",
    "base_text": "识典古籍《六壬大全》（钦定四库全书本影印 OCR）卷九、卷十",
    "base_url": "https://www.shidianguji.com/book/SK1599",
    "schema": "docs/SCHEMA.md",
    "judge_levels": {
        "auto": "盘面可直接判定，输出为「命中」",
        "hint": "可算但有前提或需占事配合，输出为「提示」",
        "manual": "须人工判断，输出为「待人工核」",
    },
    "usage": "python bifa_check.py <排盘文本文件>（Windows；macOS/Linux 用 python3）",
}


def main():
    rules = []
    for p in PARTS:
        fp = os.path.join(ROOT, p)
        if not os.path.exists(fp):
            print("⚠ 缺分段文件：%s" % p)
            continue
        rules.extend(json.load(open(fp, encoding="utf-8")))
    if not rules:
        print("✗ 没有可合并的规则")
        return 1
    ids = [r["id"] for r in rules]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    missing = sorted(set(range(1, 101)) - set(ids))
    extra = sorted(set(ids) - set(range(1, 101)))
    if dup:
        print("✗ 重复条号：%s" % dup)
        return 1
    if extra:
        print("✗ 越界条号：%s" % extra)
        return 1
    if missing:
        print("⚠ 缺条号：%s（可先合并，后续补齐）" % missing)
    rules.sort(key=lambda r: r["id"])
    # 统计
    from collections import Counter
    c = Counter(r.get("judge") for r in rules)
    data = dict(META)
    data["count"] = len(rules)
    data["judge_stats"] = dict(c)
    data["rules"] = rules
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("✓ 已写出 %s：%d 条（auto=%d, hint=%d, manual=%d）" % (
        os.path.relpath(OUT, ROOT), len(rules), c.get("auto", 0), c.get("hint", 0), c.get("manual", 0)))
    if missing:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
