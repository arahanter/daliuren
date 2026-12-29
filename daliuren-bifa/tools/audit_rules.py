# -*- coding: utf-8 -*-
"""规则库质量审计：检查注文照录、白话长度、条件可疑模式，并输出两课命中矩阵。

用法：
    python3 tools/audit_rules.py data/rules_part_A.json
    python3 tools/audit_rules.py bifa_rules.json --full
"""
import json
import os
import re
import sys
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from pan import parse_file          # noqa: E402
from engine import Engine          # noqa: E402
from rules import load_rules       # noqa: E402

CASES = {
    "20261014": os.path.join(ROOT, "cases", "case_20261014_xinyou.txt"),
    "20261019": os.path.join(ROOT, "cases", "case_20261019_bingyin.txt"),
}
PUNCT = set("。，、；：！？　 \n「」『』（）()【】…—·“”‘’…·.,;:!?\"' \t")

sys.path.insert(0, os.path.join(ROOT, "tools"))


def norm(s):
    return "".join(c for c in (s or "") if c not in PUNCT)


def source_text(rid):
    import glob
    fs = glob.glob(os.path.join(ROOT, "data", "rules_source", "%03d_*.md" % rid))
    if not fs:
        return ""
    t = open(fs[0], encoding="utf-8").read()
    i = t.find("## 注文")
    return t[i:] if i >= 0 else t


def check_annotation(r, warnings):
    ann = r.get("annotation") or ""
    if not ann or "未摘" in ann:
        return
    src = norm(source_text(r["id"]))
    parts = [p for p in re.split(r"……」|……|…", ann) if p.strip()]
    bad = []
    for part in parts:
        # 逐句核验（允许以「……」连接多个不连续片段，但不允许句间改写拼接）
        for sent in re.split(r"(?<=。)", part):
            sent = sent.strip()
            if len(norm(sent)) < 6:
                continue
            if norm(sent) not in src:
                bad.append(sent)
    if bad:
        warnings.append("第%d法：注文摘录与底本不符（可能改写/拼接）：%s" % (
            r["id"], bad[0][:40]))


def cond_nodes(node):
    if not isinstance(node, dict):
        return []
    if "all" in node:
        return [x for s in node["all"] for x in cond_nodes(s)]
    if "any" in node:
        return [x for s in node["any"] for x in cond_nodes(s)]
    if "not" in node:
        return cond_nodes(node["not"])
    return [node]


def audit(rules, full=False):
    pans = {k: parse_file(v) for k, v in CASES.items()}
    warnings = []
    rows = []
    for r in rules:
        rid = r["id"]
        if len(r.get("plain") or "") < 50:
            warnings.append("第%d法：plain 过短（%d 字）" % (rid, len(r.get("plain") or "")))
        if len(r.get("plain") or "") > 240:
            warnings.append("第%d法：plain 过长（%d 字）" % (rid, len(r.get("plain") or "")))
        if not r.get("machine_note"):
            warnings.append("第%d法：machine_note 为空" % rid)
        check_annotation(r, warnings)
        if r.get("judge") != "manual" and r.get("conditions"):
            nodes = cond_nodes(r["conditions"])
            for n in nodes:
                a = n.get("args", {})
                if n["p"] == "all_of" and a.get("target") == "三传" and "cond" in a:
                    # 正常
                    pass
            hits = {}
            for k, p in pans.items():
                try:
                    ok, _ = Engine(p).eval(r["conditions"])
                except Exception as e:
                    warnings.append("第%d法：求值异常 %s" % (rid, e))
                    ok = False
                hits[k] = ok
            rows.append((rid, r.get("judge"), nodes.__len__(), hits))
    print("=" * 68)
    print("条数：%d　auto=%d hint=%d manual=%d" % (
        len(rules),
        sum(1 for r in rules if r.get("judge") == "auto"),
        sum(1 for r in rules if r.get("judge") == "hint"),
        sum(1 for r in rules if r.get("judge") == "manual")))
    print("=" * 68)
    if full:
        print("%-5s %-6s %-4s %-8s %-8s" % ("法", "判级", "谓词", "20261014", "20261019"))
        for rid, judge, n, hits in rows:
            print("%-5d %-6s %-4d %-8s %-8s" % (
                rid, judge, n,
                "命中" if hits.get("20261014") else "·",
                "命中" if hits.get("20261019") else "·"))
    if warnings:
        print("\n⚠ 可疑 %d 处：" % len(warnings))
        for w in warnings:
            print("  -", w)
    else:
        print("\n✓ 无格式可疑项")
    return len(warnings)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    rules = load_rules(args.file)
    n = audit(rules, args.full)
    return 0 if n == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
