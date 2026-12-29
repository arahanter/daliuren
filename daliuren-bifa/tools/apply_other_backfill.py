# -*- coding: utf-8 -*-
"""应用「其他」占类提案（中/低置信 32 条）为 backfill_v2，并重算 zhanli_stats.json。

读 out/zhanli_other_proposals.md 中置信=中/低 的行（#51-82），按（来源,行号）回填
out/zhanli_corpus.jsonl：category=提案、category_src=backfill_v2、category_v1=其他。

用法：
    python tools\\apply_other_backfill.py [--check]
"""
import collections
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROP = os.path.join(ROOT, "out", "zhanli_other_proposals.md")
CORPUS = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
STATS = os.path.join(ROOT, "out", "zhanli_stats.json")


def parse_props():
    out = []
    for ln in io.open(PROP, encoding="utf-8"):
        if not ln.startswith("|"):
            continue
        cols = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cols) < 6 or not cols[0].isdigit():
            continue
        if cols[4] not in ("中", "低"):
            continue
        line = re.sub(r"[^0-9]", "", cols[2])
        src = cols[1].strip()
        out.append({"src": src, "line": line, "prop": cols[3], "conf": cols[4]})
    return out


def main(argv=None):
    check = "--check" in (argv or sys.argv[1:])
    props = parse_props()
    rows = [json.loads(l) for l in io.open(CORPUS, encoding="utf-8") if l.strip()]
    idx = {(r["source"], str(r["line"])): r for r in rows}
    hit, miss = 0, []
    for p in props:
        r = idx.get((p["src"], p["line"]))
        if r is None:
            miss.append(p)
            continue
        r["category_v1"] = r.get("category_v1") or r.get("category")
        r["category"] = p["prop"]
        r["category_src"] = "backfill_v2"
        hit += 1
    print("proposals:", len(props), "applied:", hit, "miss:", len(miss), miss[:3])
    if check:
        return 0 if not miss else 1

    with io.open(CORPUS, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    zs = json.load(io.open(STATS, encoding="utf-8"))
    byc = dict(collections.Counter(r.get("category") or "其他" for r in rows))
    zs["by_category"] = byc
    json.dump(zs, io.open(STATS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("其他 remaining:", byc.get("其他", 0), "labeled:", sum(v for k, v in byc.items() if k != "其他"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
