# -*- coding: utf-8 -*-
"""课名可判性分级（神煞格 / 课体格 边界）。

用法：
    python tools/keti_dep.py            # 统计并写 out/keti_dep_stats.json + .md

口径：
  * structural  依《大全》明文判据、四课三传干支天将即可判定 → 引擎应有能力命中
  * needs_hour / needs_month / needs_nianming  判据含占时／月令／行年 → 集应钤不载，不可复现
  * shensha     判据含神煞（驿马、印绶、二马、旬丁…）→ 须另备神煞表
  * alias       集应钤名相与《大全》判据系统性不合 → 属书内标签，不追平
  * quyong      九宗门取用底本互歧（见古籍/15 号报告）
"""
import io
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import keti_vocab as KV  # noqa: E402

DEP_FILE = os.path.join(ROOT, "data", "keti_dep.json")
CASES = os.path.join(ROOT, "out", "cases_regress.json")


def load_table():
    with io.open(DEP_FILE, encoding="utf-8") as fh:
        return json.load(fh)["names"]


def collect():
    with io.open(CASES, encoding="utf-8") as fh:
        rows = json.load(fh)["rows"]
    total, miss = Counter(), Counter()
    for x in rows:
        bk = set(KV.normalize_set(x.get("keti_book") or []))
        mc = set(KV.normalize_set(x.get("keti_machine") or []))
        for n in bk:
            total[n] += 1
        for n in bk - mc:
            miss[n] += 1
    return rows, total, miss


def stats():
    table = load_table()
    rows, total, miss = collect()
    unknown = sorted(set(total) - set(table))
    by_dep = defaultdict(lambda: {"names": 0, "occ": 0, "miss": 0})
    for n, c in total.items():
        dep = (table.get(n) or {}).get("dep", "未分类")
        d = by_dep[dep]
        d["names"] += 1
        d["occ"] += c
        d["miss"] += miss.get(n, 0)
    occ_all, miss_all = sum(total.values()), sum(miss.values())
    occ_s = sum(total[n] for n in total if (table.get(n) or {}).get("dep") == "structural")
    miss_s = sum(miss.get(n, 0) for n in total if (table.get(n) or {}).get("dep") == "structural")
    return {
        "cases": len(rows),
        "occ_all": occ_all,
        "miss_all": miss_all,
        "rate_all": round(1 - miss_all / occ_all, 4) if occ_all else 0,
        "occ_structural": occ_s,
        "miss_structural": miss_s,
        "rate_structural": round(1 - miss_s / occ_s, 4) if occ_s else 0,
        "unknown_names": unknown,
        "by_dep": {k: dict(v) for k, v in sorted(by_dep.items())},
        "per_name": {n: {"dep": (table.get(n) or {}).get("dep"),
                         "count": total[n], "miss": miss.get(n, 0)}
                     for n in sorted(total, key=lambda k: -miss.get(k, 0))},
    }


def as_md(st):
    lines = ["# 课名可判性分级统计", "",
             "| 口径 | 出现次数 | 未命中 | 命中率 |", "|---|---|---|---|",
             "| 全部课名（名相，含书内标签） | %d | %d | %.2f%% |" % (
                 st["occ_all"], st["miss_all"], st["rate_all"] * 100),
             "| 仅结构可判课名 | %d | %d | %.2f%% |" % (
                 st["occ_structural"], st["miss_structural"], st["rate_structural"] * 100),
             "", "| 分级 | 课名数 | 出现 | 未命中 |", "|---|---|---|---|"]
    for dep, d in st["by_dep"].items():
        lines.append("| %s | %d | %d | %d |" % (dep, d["names"], d["occ"], d["miss"]))
    lines += ["", "## 逐名（按未命中降序）", "", "| 课名 | 分级 | 出现 | 未命中 |", "|---|---|---|---|"]
    for n, d in st["per_name"].items():
        lines.append("| %s | %s | %d | %d |" % (n, d["dep"], d["count"], d["miss"]))
    return "\n".join(lines) + "\n"


def main(argv):
    st = stats()
    if st["unknown_names"]:
        print("!! 未分类课名：%s（请在 data/keti_dep.json 补 dep）" % "、".join(st["unknown_names"]))
    out = os.path.join(ROOT, "out", "keti_dep_stats.json")
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    with io.open(os.path.join(ROOT, "out", "keti_dep_stats.md"), "w", encoding="utf-8") as fh:
        fh.write(as_md(st))
    print("课名全量命中 %.2f%%（%d/%d）；仅结构可判 %.2f%%（%d/%d）" % (
        st["rate_all"] * 100, st["occ_all"] - st["miss_all"], st["occ_all"],
        st["rate_structural"] * 100, st["occ_structural"] - st["miss_structural"], st["occ_structural"]))
    for dep, d in st["by_dep"].items():
        print("  %-14s 课名 %2d  出现 %4d  未命中 %3d" % (dep, d["names"], d["occ"], d["miss"]))
    print("写出 %s" % out)
    return 0 if not st["unknown_names"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
