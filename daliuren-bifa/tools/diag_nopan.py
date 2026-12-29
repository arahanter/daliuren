# -*- coding: utf-8 -*-
"""F2 余项归因：把「书三传推不出盘」的课逐条定位，能推到「差一字」还是「差两字」，
再判这个字是 OCR 讹形可解释，还是别本/取法不同。

背景：`tools/keti_regress.py` 用 12 个旋转量穷举月将加时，只有当推得三传与书中三传
**完全一致**时才认盘。余下 65 课「无盘」。本工具不认盘，改算「最接近的盘差在哪儿」。

用法：
    python tools/diag_nopan.py
产物：
    out/nopan_diag.json   逐课诊断
    out/nopan_diag.md     人读表
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

import keti_regress  # noqa: E402
from stress_test import build_pan  # noqa: E402
from pan import ZHI  # noqa: E402

OUT_JSON = os.path.join(ROOT, "out", "nopan_diag.json")
OUT_MD = os.path.join(ROOT, "out", "nopan_diag.md")

# OCR 讹形：地支字被误识成的常见形近字（在课式串附近出现即可解释）
CONFUSE = {
    "卯": "卵夘夗", "巳": "己已", "戌": "戊戍茂", "未": "末朱",
    "亥": "玄㐪", "酉": "西酒酋", "申": "甲由田电", "午": "牛干",
    "丑": "醜丒扭", "寅": "演寅", "子": "孑了", "辰": "晨辰",
}


def all_pans(day):
    """12 个旋转量下的三传。"""
    out = []
    for k in range(12):
        yj = ZHI[(ZHI.index("卯") + k) % 12]
        p, r = build_pan(day, "卯", "卯", "子", yj)
        out.append((k, yj, [r["chu"], r["zhong"], r["mo"]]))
    return out


def confusable(eng_ch, text):
    """误差字在原文里是否有可解释的讹形。"""
    for ch in CONFUSE.get(eng_ch, ""):
        if ch in text:
            return ch
    return ""


def diag(L):
    best = None  # (matches, k, yj, trio, eng, diffs)
    for k, yj, eng in all_pans(L["day"]):
        for trio in L["trios"]:
            m = sum(1 for a, b in zip(eng, trio) if a == b)
            if best is None or m > best[0]:
                diffs = [(i, trio[i], eng[i]) for i in range(3) if trio[i] != eng[i]]
                best = (m, k, yj, trio, eng, diffs)
    if best is None:
        return {"status": "no_trio"}
    m, k, yj, trio, eng, diffs = best
    notes = []
    for pos, book_ch, eng_ch in diffs:
        alt = confusable(eng_ch, L["text"])
        notes.append({"pos": pos + 1, "book": book_ch, "engine": eng_ch, "ocr_like": alt})
    if m == 2:
        kind = "ocr1" if all(n["ocr_like"] for n in notes) else "variant1"
    elif m == 1:
        kind = "ocr2" if all(n["ocr_like"] for n in notes) else "variant2"
    else:
        kind = "unexplained"
    return {"status": "ok", "matches": m, "k": k, "yuejiang": yj,
            "book": trio, "engine": eng, "diffs": notes, "kind": kind}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    lessons = keti_regress.load_lessons()
    rows = []
    for L in lessons:
        hits = keti_regress.rebuild(L["day"], L["trios"])
        if hits or not L["trios"]:
            continue
        rec = diag(L)
        rec.update({"day": L["day"], "seq": L["seq"], "line": L["line"],
                    "keming": L["keming"]})
        rows.append(rec)

    kinds = {}
    for r in rows:
        kinds[r.get("kind") or r.get("status")] = kinds.get(r.get("kind") or r.get("status"), 0) + 1

    buf = ["# F2：无盘课 65 条逐课诊断", "",
           "判法：穷举 12 个旋转量，取与书载三传字面最接近的一盘，看差在哪一位、差几个字。",
           "`ocr1/ocr2`＝差的那个字在原文课式附近有可解释讹形（卵/己/戊/末/玄/西…）；`variant1/2`＝无讹形，疑别本或取法不同。",
           "",
           "| 日 | 课 | 行号 | 书载三传 | 最接近盘 | 差位 | 类别 | 课名 |",
           "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] != "ok":
            buf.append("| %s | %s | L%s | — | — | — | %s | %s |"
                       % (r["day"], r["seq"], r["line"], r["status"], "、".join(r["keming"])))
            continue
        d = "；".join("第%d位 %s→%s%s" % (n["pos"], n["book"], n["engine"],
                                          "(讹形 %s)" % n["ocr_like"] if n["ocr_like"] else "")
                     for n in r["diffs"])
        buf.append("| %s | %s | L%s | %s | %s | %s | %s | %s |"
                   % (r["day"], r["seq"], r["line"], "".join(r["book"]), "".join(r["engine"]),
                      d, r["kind"], "、".join(r["keming"])))
    buf.append("")
    buf.append("合计 %d 课：%s" % (len(rows), "／".join("%s %d" % (k, v) for k, v in sorted(kinds.items()))))
    io.open(OUT_MD, "w", encoding="utf-8").write("\n".join(buf))

    json.dump({"total": len(rows), "kinds": kinds, "rows": rows},
              io.open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d 课 → %s" % (len(rows), OUT_JSON))
    print("；".join("%s %d" % (k, v) for k, v in sorted(kinds.items())))


if __name__ == "__main__":
    main()
