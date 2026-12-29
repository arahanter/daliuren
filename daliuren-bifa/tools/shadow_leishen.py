# -*- coding: utf-8 -*-
"""类神 v2 影子评估：若把 LEISHEN_V2（《大六壬说约·类神说》5 类）当口径，主库/孤证会怎么变？

只读 `out/yin_index.json`（其中 `leishen_v2` 是影子字段，v1 的 `leishen` 与 `level` 未动），
按与 build_yin_index 相同的三比口径（课体∩／三传初末同／类神∩ → 占二项为可比案）重算
partners 与级别，输出差异报告，**不改索引**。

用法：
    python tools\\shadow_leishen.py            # 写 out/shadow_leishen_v2.json 与 .md
"""
import collections
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YIN = os.path.join(ROOT, "out", "yin_index.json")
OUT_JSON = os.path.join(ROOT, "out", "shadow_leishen_v2.json")
OUT_MD = os.path.join(ROOT, "out", "shadow_leishen_v2.md")


def _trio_match(a, b):
    ta, tb = a.get("trio") or [], b.get("trio") or []
    if not ta or not tb:
        return False
    return ta[0] == tb[0] or ta[-1] == tb[-1] or ta == tb


def _match_n(a, b, lei_key):
    n = 0
    if set(a.get("keti") or []) & set(b.get("keti") or []):
        n += 1
    if _trio_match(a, b):
        n += 1
    if set(a.get(lei_key) or []) & set(b.get(lei_key) or []):
        n += 1
    return n


def run():
    d = json.load(io.open(YIN, encoding="utf-8"))
    rows = [r for r in d["rows"] if r.get("src") == "汇选" and r.get("level") != "未定类"]
    v2_defs = d.get("leishen_v2_defs") or {}

    # 影子口径：该类在 v2 定义里 → 用 leishen_v2；否则沿用 v1 leishen
    for r in rows:
        r["_lei_eval"] = (list(r.get("leishen_v2") or [])
                          if r.get("category") in v2_defs else list(r.get("leishen") or []))

    by_cat = collections.defaultdict(list)
    for r in rows:
        by_cat[r.get("category")].append(r)

    changes = []
    new_partners = {}
    for cat, group in by_cat.items():
        for i in group:
            n = 0
            for j in group:
                if i is j:
                    continue
                if _match_n(i, j, "_lei_eval") >= 2:
                    n += 1
            new_partners[(i["src"], i["case"])] = n
            old_lv = i["level"]
            new_lv = "主库" if n >= 1 else "孤证"
            if new_lv != old_lv:
                changes.append({"case": i["case"], "category": cat,
                                "old": old_lv, "new": new_lv,
                                "partners_old": i.get("partners"),
                                "partners_new": n})

    def lv_count(key, src=None):
        return collections.Counter(r[key] for r in rows)

    old_c = lv_count("level")
    new_c = collections.Counter()
    for r in rows:
        n = new_partners[(r["src"], r["case"])]
        new_c["主库" if n >= 1 else "孤证"] += 1

    filled_old = sum(1 for r in rows if r.get("leishen"))
    filled_new = sum(1 for r in rows if r["_lei_eval"])
    per_cat = {}
    for cat, group in sorted(by_cat.items(), key=lambda kv: -len(kv[1])):
        per_cat[cat] = {
            "rows": len(group),
            "leishen_v1_filled": sum(1 for r in group if r.get("leishen")),
            "leishen_v2_filled": sum(1 for r in group if r["_lei_eval"]),
            "in_v2_defs": cat in v2_defs,
        }
    res = {
        "rows_evaluated": len(rows),
        "level_old": dict(old_c),
        "level_new_shadow": dict(new_c),
        "level_changes": changes,
        "leishen_filled_old": filled_old,
        "leishen_filled_new": filled_new,
        "per_category": per_cat,
    }
    json.dump(res, io.open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 类神 v2 影子评估（《大六壬说约·类神说》5 类）", "",
          "- 样本：汇选非未定类 %d 条（v1 的 level/leishen 未改，仅在影子口径下重算三比）" % len(rows),
          "- 级别分布（旧）：主库 %d／孤证 %d" % (old_c.get("主库", 0), old_c.get("孤证", 0)),
          "- 级别分布（影子）：主库 %d／孤证 %d" % (new_c.get("主库", 0), new_c.get("孤证", 0)),
          "- 有类神的占例：旧 %d → 影子 %d" % (filled_old, filled_new),
          "", "| 占类 | 行数 | v1 有类神 | 影子有类神 | 在 v2 定义 |", "|---|---|---|---|---|"]
    for cat, v in per_cat.items():
        md.append("| %s | %d | %d | %d | %s |" % (
            cat, v["rows"], v["leishen_v1_filled"], v["leishen_v2_filled"],
            "是" if v["in_v2_defs"] else "—"))
    md += ["", "## 影子下级别变动（%d 条）" % len(changes), ""]
    if changes:
        md += ["| 案号 | 占类 | 旧级别 | 影子级别 | 可比案(旧→新) |", "|---|---|---|---|---|"]
        for c in changes:
            md.append("| %s | %s | %s | %s | %s→%s |" % (
                c["case"], c["category"], c["old"], c["new"],
                c["partners_old"], c["partners_new"]))
    else:
        md.append("（无）")
    md += ["", "## v2 定义（出处）", ""]
    for cat, spec in v2_defs.items():
        md.append("- **%s**：%s" % (cat, spec.get("src", "")))
    io.open(OUT_MD, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("rows=%d  level_old=%s  level_shadow=%s  changes=%d  filled %d→%d" % (
        len(rows), dict(old_c), dict(new_c), len(changes), filled_old, filled_new))
    print("→ %s\n→ %s" % (OUT_JSON, OUT_MD))
    return res


if __name__ == "__main__":
    run()
