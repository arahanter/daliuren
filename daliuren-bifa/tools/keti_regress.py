# -*- coding: utf-8 -*-
"""课体回归：用《大六壬集应钤》720 课实测 engine 的课体判定覆盖率。

原理
----
集应钤按 60 日 × 12 课编排，每课给出「课名 + 天地盘 + 三传」。日干支已知，
而对固定日干支，月将加时的**旋转量 k 只有一个**（天盘 = 地盘 + k）。于是：

    for k in 0..11:  用 build_pan 按 k 造盘 -> 用 qichuan.derive 推三传
                     与书中三传比对 -> 命中的 k 即该书此课的真实天地盘

命中后再跑 pan.detect_keti，把机器标签与书中「课名」比对。这样无需解析书里的
四课与天将，也不依赖任何人工标注，等于用 720 课给课体识别做回归测试。

用法
----
    python tools/keti_regress.py                 # 集应钤，全部
    python tools/keti_regress.py --limit 60      # 只跑前 60 课
    python tools/keti_regress.py --out out/x.json
"""
import argparse
import bisect
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import keti_vocab
import pan as panmod
from pan import ZHI, GAN
from stress_test import build_pan

UNITS = os.path.join(ROOT, "library", "units", "大六壬集应钤.jsonl")
LESSON = re.compile(r"^([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日第([一二三四五六七八九十]+)课$")
GRP = re.compile(r"([父兄官财子])([甲乙丙丁戊己庚辛壬癸])?([子丑寅卯辰巳午未申酉戌亥])([贵后阴玄常白空青勾六朱蛇])")
KEMING = re.compile(r"^课名\s*([^\n，。,；;]{1,20})")


def load_lessons(path=UNITS):
    """返回 [{day, seq, lines, text, trio, keming_names}]，按行号切分。"""
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(l) for l in fh]
    rows.sort(key=lambda r: r["line_start"])
    heads = []
    for r in rows:
        for line in r["text"].split("\n"):
            s = line.strip().lstrip("# ").strip()
            m = LESSON.match(s)
            if m:
                heads.append((r["line_start"], m.group(1) + "日", m.group(2)))
                break
    if not heads:
        raise SystemExit("未找到课标题（集应钤格式应为「## 甲子日第一课」）")
    starts = [h[0] for h in heads]
    buckets = [[] for _ in heads]
    for r in rows:
        i = bisect.bisect_right(starts, r["line_start"]) - 1
        if i >= 0:
            buckets[i].append(r)
    out = []
    for (ls, day, seq), rs in zip(heads, buckets):
        text = "\n".join(r["text"] for r in rs)
        out.append({
            "line": ls,
            "day": day,
            "seq": seq,
            "lines": [r["line_start"] for r in rs],
            "text": text,
            "trios": extract_trios(text),
            "keming": extract_keming(rs),
        })
    return out


def extract_trios(text):
    """从课式串里取三传候选。

    课式里「六亲+遁干+支+将」四元组按 初初中中末末 出现；但书里偶有溢出
    （天地盘段里的「子」既作子孙又作地支）或缺一传，故连续同支折叠后，
    取所有长度为 3 的连续窗口作候选，交由暴力枚举 k 去验证真假。
    """
    zhus = [m[2] for m in GRP.findall(text)]
    if not zhus:
        return []
    seq = [zhus[0]]
    for z in zhus[1:]:
        if z != seq[-1]:
            seq.append(z)
    if len(seq) < 3:
        return []
    wins = [seq[i:i + 3] for i in range(len(seq) - 2)]
    wins.sort(key=lambda w: (w != seq[:3], w != seq[-3:]))
    out = []
    for w in wins:
        if w not in out:
            out.append(w)
    return out


def extract_keming(rs):
    """从各单元里提取「课名」行与「此XX之卦」句中的课体名（已归一）。"""
    names = []
    for r in rs:
        for line in r["text"].split("\n"):
            s = line.strip()
            m = KEMING.match(s)
            if m:
                names.extend(_scan_names(m.group(1)))
    out = []
    for n in names:
        if n not in out:
            out.append(n)
    return out


def _scan_names(seg):
    """在短句中找出所有已知课体名（长名优先，避免「无禄」吃掉「无禄绝嗣」）。"""
    known = sorted(set(keti_vocab.CANON) | set(keti_vocab.ALIAS), key=len, reverse=True)
    found, buf = [], seg
    for k in known:
        if k and k in buf:
            found.append(keti_vocab.normalize(k))
            buf = buf.replace(k, "　")
    out = []
    for f in found:
        if f not in out:
            out.append(f)
    return out


def rebuild(day, trios):
    """暴力枚举 k（月将加时旋转量）× 候选三传，返回命中的 [(k, yuejiang, trio)]。

    真盘的判据是「按该 k 推得的三传 == 书中三传」；三传由 derive 从四课重新
    推导，等于用九宗门反过来校验盘面，因此伪候选几乎不可能蒙对。
    """
    hour_zhi = "卯"
    hits = []
    for trio in trios:
        for k in range(12):
            yuejiang = ZHI[(ZHI.index(hour_zhi) + k) % 12]
            p, r = build_pan(day, hour_zhi, "卯", "子", yuejiang)
            got = [r["chu"], r["zhong"], r["mo"]]
            if got == trio:
                hits.append((k, yuejiang, trio))
    return hits


def run(units=UNITS, limit=0, out=None, quiet=False):
    """跑 720 课回归，返回指标 dict（供 gates.py / 测试调用）。"""
    out = out or os.path.join(ROOT, "out", "keti_regress.json")
    lessons = load_lessons(units)
    if limit:
        lessons = lessons[: limit]

    rows, no_trio, no_k, amb, no_keming = [], 0, 0, 0, 0
    tag_hit = tag_miss = 0
    miss_counter = {}
    for L in lessons:
        rec = {"day": L["day"], "seq": L["seq"], "line": L["line"],
               "trios": L["trios"], "keming": L["keming"]}
        if not L["trios"]:
            no_trio += 1
            rec["status"] = "no_trio"
            rows.append(rec)
            continue
        hits = rebuild(L["day"], L["trios"])
        if not hits:
            no_k += 1
            rec["status"] = "no_pan"
            rows.append(rec)
            continue
        if len({h[0] for h in hits}) > 1:
            amb += 1
        k, yj, trio = hits[0]
        rec["trio"] = trio
        p, r = build_pan(L["day"], "卯", "卯", "子", yj)
        tags = panmod.detect_keti(p)
        rec.update({"k": k, "yuejiang": yj, "tags": sorted(tags),
                    "hits": len(hits), "status": "ok"})
        rows.append(rec)
        if not L["keming"]:
            no_keming += 1
            continue
        for name in L["keming"]:
            if name in tags:
                tag_hit += 1
            else:
                tag_miss += 1
                miss_counter[name] = miss_counter.get(name, 0) + 1

    total = len(lessons)
    ok = sum(1 for r in rows if r.get("status") == "ok")
    named = tag_hit + tag_miss
    m = {"total": total, "ok": ok, "no_trio": no_trio, "no_pan": no_k, "amb": amb,
         "tag_hit": tag_hit, "tag_miss": tag_miss, "no_keming": no_keming,
         "tag_rate": (tag_hit / named) if named else 0.0,
         "miss": miss_counter, "out": out}
    if not quiet:
        print("课数 %d｜三传可解析 %d｜盘可重建 %d｜多解 %d｜无盘 %d"
              % (total, total - no_trio, ok, amb, no_k))
        print("课名命中 %d｜未命中 %d｜课名缺失 %d｜命中率 %.1f%%"
              % (tag_hit, tag_miss, no_keming, m["tag_rate"] * 100))
        if miss_counter:
            print("未命中课体 Top10：")
            for n, c in sorted(miss_counter.items(), key=lambda x: -x[1])[:10]:
                print("   %-8s %d" % (n, c))

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"summary": {k: v for k, v in m.items() if k != "out"},
                   "lessons": rows}, f, ensure_ascii=False, indent=1)
    if not quiet:
        print("已写 %s" % out)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=UNITS)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "keti_regress.json"))
    args = ap.parse_args()
    run(units=args.units, limit=args.limit, out=args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

