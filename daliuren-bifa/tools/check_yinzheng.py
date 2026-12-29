"""check_yinzheng.py —— 用 341 例汇选真盘，检验《大六壬提示词 V10.3》第八章
「占类引证」四步流程是否可操作、能落到多少条。

流程对照（草案原文）：
  1 定占类：疾病／求财／官讼／科名／婚姻／田宅／行人／出行／天时／兵战／官爵／盗贼／胎产／逃亡／射覆／寻人
  2 取案：同类占例 1～3 条，优先"事由明确＋断语完整＋断语讲成因"，带行号
  3 用案之法：先比课体，次比三传（尤重初末），再比类神与天将；三者不齐则不引
  4 禁止：不得一案定吉凶；不得改写断语；不得以占例补古法定义

本工具只做机器可判的部分：占类归属、候选池、三比命中、能否满足"非一案"。
不断吉凶、不改写断语。

用法：
  python tools/check_yinzheng.py            # 全量统计 + 抽样 8 例引证草样
  python tools/check_yinzheng.py --md out/yinzheng_check.md
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from pan import Pan, classify_ke, detect_keti, liuqin  # noqa: E402
from stress_test import build_pan  # noqa: E402

INDEX = os.path.join(ROOT, "out", "huixuan_index.json")

# 草案第八步第 1 条 16 类，加 2026-10-25 检验后补的五类
DRAFT_CATS = ["疾病", "求财", "官讼", "科名", "婚姻", "田宅", "行人", "出行",
              "天时", "兵战", "官爵", "盗贼", "胎产", "逃亡", "射覆", "寻人",
              "终身", "流年", "来意", "谒见", "占梦"]


def load_cases():
    with open(INDEX, encoding="utf-8") as f:
        return json.load(f)["cases"]


def make_pan(c):
    year_zhi = c["year"][1]
    p, _ = build_pan(c["day"], c["hour"], c["month_zhi"], year_zhi, c["yuanjiang"])
    return p


def feats(c):
    p = make_pan(c)
    trio = [e.zhi for e in p.sc]
    lq = [liuqin(p.day_gan, z) for z in trio]
    jj = [e.jiang for e in p.sc]
    return {
        "case": c,
        "pan": p,
        "ke": classify_ke(p),
        "keti": set(detect_keti(p)),
        "trio": trio,
        "lq": lq,
        "jiang": jj,
        "chu": trio[0] if trio else None,
        "mo": trio[-1] if trio else None,
    }


def score(a, b):
    """三比打分：课体 / 三传（初末） / 类神（六亲）＋天将。

    同时返回「三比齐否」的三位标记 (课体, 三传, 类神)，供草案第 3 条
    「三者不齐则不引」做可判性统计。
    """
    s = 0.0
    why = []
    flag_k = bool(a["keti"] & b["keti"])
    flag_t = bool((a["chu"] and a["chu"] == b["chu"]) or
                  (a["mo"] and a["mo"] == b["mo"]) or
                  (a["trio"] and a["trio"] == b["trio"]))
    flag_l = bool(sorted(a["lq"]) == sorted(b["lq"]))
    if a["chu"] and a["chu"] == b["chu"]:
        s += 2
        why.append("初传同")
    if a["mo"] and a["mo"] == b["mo"]:
        s += 2
        why.append("末传同")
    inter = a["keti"] & b["keti"]
    if inter:
        s += len(inter)
        why.append("课体同：" + "／".join(sorted(inter)[:3]))
    if flag_l:
        s += 3
        why.append("三传六亲全同")
    jj = [x for x in a["jiang"] if x and x in (b["jiang"] or [])]
    if jj:
        s += 0.5 * len(jj)
        why.append("天将重：" + "／".join(jj[:2]))
    return s, why, (flag_k, flag_t, flag_l)


def run(md_path=None, sample=8, seed=11):
    cases = load_cases()
    feats_all = {}
    for c in cases:
        try:
            feats_all[c["file"]] = feats(c)
        except Exception as e:  # 单个课盘坏了不拖垮全量
            print("FEATURE FAIL", c["file"], e)

    by_cat = collections.defaultdict(list)
    for f in feats_all.values():
        by_cat[f["case"]["category"]].append(f)

    rows = []
    for f in feats_all.values():
        cat = f["case"]["category"]
        in_draft = cat in DRAFT_CATS
        pool = [g for g in by_cat[cat] if g["case"]["file"] != f["case"]["file"]]
        scored = []
        for g in pool:
            s, why, flags = score(f, g)
            if s > 0:
                scored.append((s, why, g, flags))
        scored.sort(key=lambda t: -t[0])
        comparable = scored  # 三比有一即「可比」
        strict = [t for t in scored if sum(t[3]) >= 2]   # 三比占两项
        all3 = [t for t in scored if sum(t[3]) == 3]     # 三比全齐
        rows.append({
            "file": f["case"]["file"],
            "no": f["case"]["no"],
            "line": f["case"]["line"],
            "category": cat,
            "in_draft_cats": in_draft,
            "ke": f["ke"],
            "keti": sorted(f["keti"]),
            "trio": f["trio"],
            "lq": f["lq"],
            "pool": len(pool),
            "n_comparable": len(comparable),
            "n_strict": len(strict),
            "n_all3": len(all3),
            "top": [
                {
                    "file": t[2]["case"]["file"],
                    "line": t[2]["case"]["line"],
                    "score": round(t[0], 1),
                    "why": t[1],
                    "trio": t[2]["trio"],
                    "keti": sorted(t[2]["keti"])[:4],
                }
                for t in comparable[:3]
            ],
        })

    n = len(rows)
    stat = {
        "n": n,
        "in_draft_cats": sum(1 for r in rows if r["in_draft_cats"]),
        "cats_outside_draft": sorted({r["category"] for r in rows if not r["in_draft_cats"]}),
        "pool_zero": sum(1 for r in rows if r["pool"] == 0),
        "comparable_zero": sum(1 for r in rows if r["n_comparable"] == 0),
        "strict_zero": sum(1 for r in rows if r["n_strict"] == 0),
        "strict_one": sum(1 for r in rows if r["n_strict"] == 1),
        "strict_two_plus": sum(1 for r in rows if r["n_strict"] >= 2),
        "all3_zero": sum(1 for r in rows if r["n_all3"] == 0),
        "all3_two_plus": sum(1 for r in rows if r["n_all3"] >= 2),
        "median_pool": sorted(r["pool"] for r in rows)[n // 2],
        "median_strict": sorted(r["n_strict"] for r in rows)[n // 2],
    }

    # 分类层面：无案可引 / 不足以满足"非一案"
    per_cat = {}
    for cat, groups in sorted(by_cat.items(), key=lambda kv: -len(kv[1])):
        rs = [r for r in rows if r["category"] == cat]
        per_cat[cat] = {
            "n": len(rs),
            "comparable_zero": sum(1 for r in rs if r["n_comparable"] == 0),
            "strict_lt2": sum(1 for r in rs if r["n_strict"] < 2),
        }

    # 抽样：优先抽「有案可引」与「无案可引」各若干，看流程能否走完
    rnd = random.Random(seed)
    good = [r for r in rows if r["n_strict"] >= 2]
    bad = [r for r in rows if r["n_strict"] == 0]
    samples = rnd.sample(good, min(sample // 2 + sample % 2, len(good))) + \
              rnd.sample(bad, min(sample // 2, len(bad)))

    lines = []
    P = lines.append
    P("# V10.3 第八章「占类引证」流程检验报告\n")
    P(f"样本：汇选真盘 {n} 例（年月日时将皆为原文所载）。\n")
    P("## 一、第 1 步「定占类」的覆盖\n")
    P(f"- 占类落在草案明列 16 类之内：**{stat['in_draft_cats']}/{n}**")
    P(f"- 落在 16 类之外：{n - stat['in_draft_cats']} 例，标签为 "
      + "、".join(stat["cats_outside_draft"]))
    P("- 结论：草案第 1 条的分类清单少了「终身／流年／来意／谒见／占梦」五类，"
      "且「其他」是索引里的未标桶。这五类占事在汇选里占相当比例，流程必须先扩表或先做映射。\n")
    P("## 二、第 2 步「取案」的可取池\n")
    P(f"- 同类候选为空：{stat['pool_zero']} 例（{stat['pool_zero']/n:.1%}）")
    P(f"- 候选池中位数：{stat['median_pool']} 例")
    P("- 结论：" + ("小类（逃亡/射覆/盗贼）常出现零池，必须允许「跨类借案」或明写「无案可引」。"
                   if stat["pool_zero"] else "池子够用，但小类仍偏窄。"))
    P("")
    P("## 三、第 3 步「三比」的机器可判性\n")
    P(f"- 三比全无（课体、初末传、六亲皆不沾）：**{stat['comparable_zero']} 例"
      f"（{stat['comparable_zero']/n:.1%}）** → 按草案「三者不齐则不引」，"
      "只能输出「未见可拟之案」")
    P(f"- 三比占两项以上：**{stat['strict_two_plus']} 例"
      f"（{stat['strict_two_plus']/n:.1%}）**")
    P(f"- 三比只占一项（撞草案第 3 条「不齐不引」）：{stat['strict_one']} 例"
      f"（{stat['strict_one']/n:.1%}）")
    P(f"- 三比全齐（课体＋三传＋类神三项俱同）：{n - stat['all3_zero']} 例；"
      f"其中有两案以上可引的仅 **{stat['all3_two_plus']} 例"
      f"（{stat['all3_two_plus']/n:.1%}）**")
    P("- 这就是草案第 3 条的真正代价：若「齐」按三项俱同解，341 例里只有 "
      f"{stat['all3_two_plus']} 例能凑出两案；按「占两项」解则有 "
      f"{stat['strict_two_plus']} 例。两种解法差 "
      f"{stat['strict_two_plus'] - stat['all3_two_plus']} 例，提示词必须择一定死。")
    P("- 机器化障碍：草案说「再比类神与天将」，但未定义「类神」是哪几个神（三传六亲？"
      "日干上神？占类专属神？），本工具暂按「三传六亲」算；天将只按三传所乘将比，"
      "未及「类神乘何将」。这一句在提示词里必须落到可执行的定义，否则每课判法不一。\n")
    P("- 机器化障碍：草案说「再比类神与天将」，但未定义「类神」是哪几个神（三传六亲？"
      "日干上神？占类专属神？），本工具暂按「三传六亲」算；天将只按三传所乘将比，"
      "未及「类神乘何将」。这一句在提示词里必须落到可执行的定义，否则每课判法不一。\n")
    P("## 四、分占类细账\n")
    P("| 占类 | 例数 | 无可比案 | 不足 2 条实质可比 |")
    P("| --- | ---: | ---: | ---: |")
    for cat, v in per_cat.items():
        P(f"| {cat} | {v['n']} | {v['comparable_zero']} | {v['strict_lt2']} |")
    P("")
    P("## 五、抽样走流程（看它长什么样）\n")
    for r in samples:
        P(f"### 占验{r['no']}（{r['category']}，L{r['line']}，{r['ke']}）")
        P(f"- 本课三传：{'／'.join(r['trio'])}；六亲：{'／'.join(r['lq'])}；课体：{'、'.join(r['keti'][:5]) or '—'}")
        if not r["top"]:
            P("- 第 2 步取案：同类无一条可比 → 按第 3 条规定输出「同类占例中未见可拟之案」，不引。")
        else:
            P(f"- 第 2 步取案：可比 {r['n_comparable']} 条，实质可比 {r['n_strict']} 条。前三：")
            for t in r["top"]:
                P(f"  - 占验{t['file'].split('_')[1]}（L{t['line']}）三传 {'／'.join(t['trio'])}｜"
                  f"分 {t['score']}｜{'；'.join(t['why'])}")
            if r["n_strict"] < 2:
                P("- 第 4 条禁令：仅 1 条实质可比，**不得据此定吉凶**；草案未说此时该怎么办"
                  "（只作旁证？还是也判「不引」？）——这是流程的规则空洞。")
        P("")

    P("## 六、对草案的修订建议（须回写 V10.3）\n")
    P("1. 第 1 步分类表补「终身／流年／来意／谒见／占梦」，并注明「其他」= 原书未标事由、不作引证主库。")
    P("2. 第 2 步加可执行判据：「断语完整」= 断语 ≥30 字且含因果连词（因/故/盖/所以/由是）；"
      "「事由明确」= 题头有占者身份或所问之事；「无案可引」时的输出格式固定。")
    P("3. 第 3 步把「类神」定义死：本课占类对应的类神（如求财取财爻／日支财、疾病取白虎/官鬼），"
      "并规定「比类神」= 类神落宫与乘将是否同；否则一句「再比类神与天将」无法执行。")
    P("4. 第 4 条与第 2 条冲突（1～3 条 vs 不得一案定吉凶）：补一句「只取到 1 条时，"
      "可作旁证引述，但结论须由本课课体三传自证，且明标『孤证』」。")
    P(f"\n---\n*统计口径：占类取索引标签；三比＝初传同／末传同／三传六亲全同；"
      f"种子 {seed}。*")

    text = "\n".join(lines)
    out = {"stat": stat, "per_cat": per_cat, "rows": rows}
    with open(os.path.join(ROOT, "out", "yinzheng_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    if md_path:
        with open(md_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("written", md_path)
    print(json.dumps(stat, ensure_ascii=False, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=os.path.join(ROOT, "out", "yinzheng_check.md"))
    ap.add_argument("--sample", type=int, default=8)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args(argv)
    run(a.md, a.sample, a.seed)


if __name__ == "__main__":
    main()
