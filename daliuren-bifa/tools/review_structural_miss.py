# -*- coding: utf-8 -*-
"""structural 级课名漏判的逐例核对表（判断「引擎缺口」还是「书内口径差」）。

读 `out/cases_regress.json` + `data/keti_dep.json`，把 `dep=structural` 的漏判课名
按名分组列出案例与机器判名，并附上判读结论（DIAGNOSIS：口径差/取传差/判据差/待补）。
输出 out/structural_miss_review.md（只读，不改任何数据）。

用法：
    python tools\\review_structural_miss.py
"""
import collections
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = os.path.join(ROOT, "out", "cases_regress.json")
DEP = os.path.join(ROOT, "data", "keti_dep.json")
OUT = os.path.join(ROOT, "out", "structural_miss_review.md")

# 名 → (类别, 判读)
DIAGNOSIS = {
    "芜淫": ("书内口径差",
             "《大全》L10172 芜淫＝干支上神互克下；集应钤多例机器判「解离」（干支互克上神）或两者同见，"
             "系书内名相宽于/异于《大全》；不建议硬改判据（可考虑重分级为 alias，待定）"),
    "重审": ("取传门口径差",
             "《大全》重审＝下贼上仅一处；多例为多处贼克（引擎按比用/涉害取传）或伏吟有克，集应钤仍标重审"),
    "知一": ("取传门口径差",
             "知一＝比用；多例引擎判涉害（俱比/俱不比）或遥克——属取传门口径差（与 quyong 类同源）"),
    "元首": ("取传门口径差",
             "元首＝上克下仅一处；漏判例引擎判涉害，属取传门口径差"),
    "铸印": ("判据差",
             "《大全》L8713「凡課得戌加巳中傳」；集应钤标铸印者三传多作 子巳戌（中传巳非戌），属判据差"),
    "三奇": ("判据差",
             "引擎只判旬奇／干奇入传；集应钤另有以遁干／他法取三奇者，属判据覆盖差（可补子格）"),
    "斫轮": ("判据差",
             "《大全》L8770「卯加庚或加辛為用」；集应钤标斫轮者初传非卯（四课见卯加庚即标），属判据差"),
    "度厄": ("计数差",
             "《大全》L10239 三上克下／三下贼上；集应钤此例按书四课为三克，重建四课去重后不足三"),
}


def main():
    dep = json.load(io.open(DEP, encoding="utf-8"))["names"]
    rows = json.load(io.open(CASES, encoding="utf-8"))["rows"]
    miss = collections.defaultdict(list)
    for x in rows:
        bk = x.get("keti_book") or []
        mk = x.get("keti_machine") or []
        for n in bk:
            if n not in mk and (dep.get(n) or {}).get("dep") == "structural":
                miss[n].append(x)
    # 名字排序：漏判多的在前
    lines = ["# structural 课名漏判核对表（%d 名 / %d 例）" % (
        len(miss), sum(len(v) for v in miss.values())), "",
        "口径：只列 `dep=structural` 的漏判。每一名给判读（口径差／取传差／判据差），"
        "逐例列案、三传、书课名、机器标签。", ""]
    cat_cnt = collections.Counter()
    for n, items in sorted(miss.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        kind, note = DIAGNOSIS.get(n, ("待核", "未归因，需人工读《大全》原文与书例"))
        cat_cnt[kind] += len(items)
        lines.append("## %s（%d 例）— %s" % (n, len(items), kind))
        lines.append("")
        lines.append("> " + note)
        lines.append("")
        lines.append("| 案例 | 三传 | 书课名 | 机器标签 |")
        lines.append("|---|---|---|---|")
        for x in items:
            lines.append("| %s | %s | %s | %s |" % (
                os.path.basename(x["file"]), x.get("sc", ""),
                "、".join(x.get("keti_book") or []),
                "、".join(x.get("keti_machine") or [])))
        lines.append("")
    lines.append("## 汇总")
    lines.append("")
    for k, v in cat_cnt.most_common():
        lines.append("- %s：%d 例" % (k, v))
    io.open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("structural miss: %d 名 / %d 例 → %s" % (
        len(miss), sum(len(v) for v in miss.values()), OUT))
    for k, v in cat_cnt.most_common():
        print("  %s: %d" % (k, v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
