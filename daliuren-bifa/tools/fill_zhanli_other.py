# -*- coding: utf-8 -*-
"""把占例语料里 82 条「其他」占类逐条给出占类提案（P0-4）。

原则：
  1. 只依据原文能读到的占题或事由，不臆测；
  2. 每条给置信度：高＝占题字样明确（占成亲／失羊／逮问…）；中＝事由可推（来意、应候、休咎）；低＝仅「自占」等无信息；
  3. 产生两份文件供审：
       out/zhanli_other_proposals.md   人读表
       out/zhanli_other_patch.jsonl    机读补丁
  4. --apply 只回填「高」置信条目，并写入 category_src="backfill_v1" 与 category_v1="其他"，
     可随时对照原判；中/低留给用户抽检后再定。

用法：
  python tools/fill_zhanli_other.py            # 只出提案
  python tools/fill_zhanli_other.py --apply    # 回填高置信 + 重算 stats
"""
import argparse
import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
STATS = os.path.join(ROOT, "out", "zhanli_stats.json")
PROPOSALS = os.path.join(ROOT, "out", "zhanli_other_proposals.md")
PATCH = os.path.join(ROOT, "out", "zhanli_other_patch.jsonl")

# (来源, 行号) -> (占类, 置信, 依据)
DECISIONS = {
    # ── 集应钤 9 条（多为诸经「占曰」述来意/事应）────────────────
    ("集应钤", 1622): ("来意", "中", "据来意…欲经官，得人和劝"),
    ("集应钤", 1996): ("来意", "中", "主女人口话虚诈事，忧变为喜"),
    ("集应钤", 2502): ("行人", "高", "凡占人出外，不知生死荣辱"),
    ("集应钤", 3878): ("来意", "中", "主东方一人相害"),
    ("集应钤", 15656): ("官爵", "高", "凡占官升转"),
    ("集应钤", 16296): ("来意", "高", "此课来意，主父害其子…遭官事"),
    ("集应钤", 18996): ("谒见", "中", "大不利干贵（干谒贵人）"),
    ("集应钤", 31558): ("疾病", "高", "伤损脾胃、下血痢、药不效"),
    ("集应钤", 36220): ("官讼", "高", "事败到官，断徒五年，杖一百"),
    # ── 壬占汇选 73 条 ───────────────────────────────────────────
    ("壬占汇选", 946): ("官爵", "高", "占忧银纲事，恐罢官"),
    ("壬占汇选", 1230): ("来意", "中", "占主何应候"),
    ("壬占汇选", 1334): ("官讼", "中", "占脱役事"),
    ("壬占汇选", 1672): ("官讼", "中", "占督院文书批发何如"),
    ("壬占汇选", 1686): ("求财", "中", "占求…委买之事允否"),
    ("壬占汇选", 1708): ("寻人", "高", "求占父柩在何处"),
    ("壬占汇选", 2024): ("终身", "中", "代姐占休咎"),
    ("壬占汇选", 2582): ("疾病", "高", "占吴王疾（吴王疾愈）"),
    ("壬占汇选", 2688): ("来意", "中", "有所为而占"),
    ("壬占汇选", 2918): ("兵战", "高", "大兵攻扬城，将士索占吉凶"),
    ("壬占汇选", 2968): ("盗贼", "高", "宋仁宗失鹦鹉"),
    ("壬占汇选", 2984): ("兵战", "高", "探报西番使者入界"),
    ("壬占汇选", 3114): ("兵战", "高", "范蠡为越王占"),
    ("壬占汇选", 3362): ("终身", "高", "占向后何如"),
    ("壬占汇选", 3372): ("终身", "中", "行者占得此课（断终身）"),
    ("壬占汇选", 3456): ("求财", "高", "占纲窝价长否"),
    ("壬占汇选", 3894): ("天时", "高", "日有食之，占当主何应"),
    ("壬占汇选", 3910): ("田宅", "中", "占家中事"),
    ("壬占汇选", 4042): ("谒见", "中", "占吴王召"),
    ("壬占汇选", 4524): ("行人", "中", "占馆…占何时来"),
    ("壬占汇选", 4658): ("天时", "高", "大雪极寒，因占年"),
    ("壬占汇选", 4668): ("官讼", "高", "被逮刑部，已定重辟，索占吉凶"),
    ("壬占汇选", 5170): ("官讼", "高", "占…逮问吉凶"),
    ("壬占汇选", 5248): ("兵战", "高", "报闻兵警，占岁吉凶"),
    ("壬占汇选", 5298): ("兵战", "高", "卜安丰敌寇"),
    ("壬占汇选", 5510): ("科名", "高", "占闱中头场四书题目"),
    ("壬占汇选", 5756): ("官爵", "高", "要求荫授"),
    ("壬占汇选", 5804): ("求财", "中", "占店业"),
    ("壬占汇选", 5950): ("求财", "中", "占行医"),
    ("壬占汇选", 6014): ("官讼", "中", "占州中相论文字何日到"),
    ("壬占汇选", 6144): ("出行", "中", "占孟津"),
    ("壬占汇选", 6212): ("官讼", "高", "占杀伤二人，能遇赦否"),
    ("壬占汇选", 6264): ("求财", "中", "占楚匣可得否"),
    ("壬占汇选", 6312): ("终身", "高", "占身命"),
    ("壬占汇选", 6618): ("来意", "中", "占主何应候"),
    ("壬占汇选", 6690): ("兵战", "高", "请缨行边"),
    ("壬占汇选", 6724): ("兵战", "高", "兵马先扎城外，占进退行止"),
    ("壬占汇选", 6894): ("官讼", "高", "被逮刑部，已定重辟，求占"),
    ("壬占汇选", 6926): ("官爵", "高", "占…枚卜果否"),
    ("壬占汇选", 7116): ("来意", "中", "占事…奴仆附书信而至"),
    ("壬占汇选", 7200): ("官爵", "高", "请假省亲占允否"),
    ("壬占汇选", 7280): ("官讼", "高", "投阁宪呈词，何日得收进"),
    ("壬占汇选", 7488): ("婚姻", "高", "占成亲"),
    ("壬占汇选", 7570): ("兵战", "高", "占城池安危"),
    ("壬占汇选", 7606): ("官讼", "高", "打死欠米钱人解官"),
    ("壬占汇选", 7696): ("来意", "中", "索占，问可知是何等人"),
    ("壬占汇选", 8096): ("行人", "高", "占信"),
    ("壬占汇选", 8112): ("终身", "中", "父占子"),
    ("壬占汇选", 8240): ("官爵", "高", "占差"),
    ("壬占汇选", 8330): ("兵战", "高", "占夷寇"),
    ("壬占汇选", 8462): ("来意", "中", "问鹤何时飞去"),
    ("壬占汇选", 8556): ("盗贼", "高", "占失羊"),
    ("壬占汇选", 8910): ("求财", "高", "占谋生"),
    ("壬占汇选", 8966): ("逃亡", "高", "占失婢"),
    ("壬占汇选", 8990): ("终身", "高", "占向后何如"),
    ("壬占汇选", 9122): ("天时", "高", "占外处飞蝗"),
    ("壬占汇选", 9332): ("盗贼", "高", "占失鸡"),
    ("壬占汇选", 9508): ("终身", "中", "长老占休咎"),
    ("壬占汇选", 9770): ("来意", "中", "占怪异"),
    ("壬占汇选", 9780): ("逃亡", "高", "失婢而求占"),
    ("壬占汇选", 9912): ("兵战", "中", "占省城"),
    ("壬占汇选", 10046): ("来意", "高", "占应何事"),
    ("壬占汇选", 10202): ("来意", "中", "自占动静"),
    ("壬占汇选", 10556): ("求财", "高", "兴贩油麻…未就其价"),
    ("壬占汇选", 10680): ("兵战", "高", "占陈留县城"),
    ("壬占汇选", 10802): ("胎产", "高", "占子嗣"),
    ("壬占汇选", 10840): ("田宅", "高", "造赁屋房廊，占问"),
    ("壬占汇选", 10896): ("兵战", "高", "占燕京安危"),
    ("壬占汇选", 11240): ("来意", "中", "占事坏，欲托人挽回否"),
    ("壬占汇选", 11340): ("来意", "低", "自占"),
    ("壬占汇选", 11384): ("求财", "高", "占进畜"),
    ("壬占汇选", 11460): ("田宅", "中", "占该城住、乡住"),
    ("壬占汇选", 11586): ("终身", "中", "占生地"),
}


def load():
    recs = []
    with io.open(CORPUS, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                recs.append(json.loads(ln))
    return recs


def dump(recs):
    with io.open(CORPUS, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_stats(recs):
    by_cat = collections.Counter(r["category"] for r in recs)
    by_src = collections.Counter(r["source"] for r in recs)
    by_jing = collections.Counter(r.get("jing") or "（无）" for r in recs)
    lens = [r["len"] for r in recs]
    stats = {"total": len(recs),
             "from_jiying": by_src.get("集应钤", 0),
             "from_huixuan": by_src.get("壬占汇选", 0),
             "by_category": dict(by_cat.most_common()),
             "by_source": dict(by_src),
             "by_jing_top": dict(by_jing.most_common(12)),
             "len_min": min(lens), "len_med": sorted(lens)[len(lens) // 2],
             "len_max": max(lens)}
    json.dump(stats, io.open(STATS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="回填高置信条目并重算 stats")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    recs = load()
    others = [r for r in recs if r.get("category") == "其他"]
    rows, missing, patch = [], [], []
    for r in others:
        key = (r["source"], r["line"])
        if key not in DECISIONS:
            missing.append(key)
            continue
        cat, conf, basis = DECISIONS[key]
        text = r["text"].replace("\n", " ")
        rows.append({"source": r["source"], "line": r["line"], "seq": r.get("seq") or "",
                     "category": cat, "conf": conf, "basis": basis, "text": text[:40]})
        patch.append({"source": r["source"], "line": r["line"], "from": "其他",
                      "category": cat, "conf": conf, "basis": basis})

    order = {"高": 0, "中": 1, "低": 2}
    rows.sort(key=lambda x: (order[x["conf"]], x["source"], x["line"]))
    cnt = collections.Counter(x["conf"] for x in rows)

    buf = ["# 「其他」82 条占类提案（P0-4）", "",
           "口径：只依原文占题/事由，不臆测；高＝占题明确，中＝事由可推，低＝无信息。",
           "回填只应用「高」置信，字段 `category_src=backfill_v1`，原判保留在 `category_v1`。", "",
           "| # | 来源 | 行号 | 提案 | 置信 | 依据 | 原文（前 40 字） |",
           "|---|---|---|---|---|---|---|"]
    for i, x in enumerate(rows, 1):
        buf.append("| %d | %s | L%d | %s | %s | %s | %s |"
                   % (i, x["source"], x["line"], x["category"], x["conf"],
                      x["basis"], x["text"].replace("|", "｜")))
    buf += ["", "合计：高 %d／中 %d／低 %d／未覆盖 %d"
            % (cnt["高"], cnt["中"], cnt["低"], len(missing)), ""]
    io.open(PROPOSALS, "w", encoding="utf-8").write("\n".join(buf))

    with io.open(PATCH, "w", encoding="utf-8") as f:
        for p in patch:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    applied = 0
    if args.apply:
        idx = {(r["source"], r["line"]): r for r in recs}
        for p in patch:
            if p["conf"] != "高":
                continue
            r = idx[(p["source"], p["line"])]
            r["category_v1"] = r["category"]
            r["category"] = p["category"]
            r["category_src"] = "backfill_v1"
            applied += 1
        dump(recs)
        st = write_stats(recs)

    print("提案 %d 条（高 %d／中 %d／低 %d），未覆盖 %d"
          % (len(rows), cnt["高"], cnt["中"], cnt["低"], len(missing)))
    if missing:
        print("未覆盖：" + "、".join("%s L%d" % m for m in missing))
    if args.apply:
        left = sum(1 for r in recs if r.get("category") == "其他")
        print("已回填高置信 %d 条；「其他」剩 %d 条" % (applied, left))
    print("→ %s\n→ %s" % (PROPOSALS, PATCH))
    return 0


if __name__ == "__main__":
    sys.exit(main())
