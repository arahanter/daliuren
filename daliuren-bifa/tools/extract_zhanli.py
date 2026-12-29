# -*- coding: utf-8 -*-
"""占例断语挖掘：从《大六壬集应钤》《壬占汇选》抽出带占类、带断语的段落。

产物：
  out/zhanli_corpus.jsonl   逐条占例（来源、课/案编号、占类、引经、断语正文、行号）
  out/zhanli_stats.json     分类计数与来源计数
  out/zhanli_samples.md     每类抽样，供人工核读

用法：
    python tools\\extract_zhanli.py
    python tools\\extract_zhanli.py --min-len 40 --max-len 1200
"""
import argparse
import collections
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from cases_from_jiyingqian import RE_LESSON   # noqa: E402

BOOK_DIR = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
SRC_JIYING = os.path.join(BOOK_DIR, "《大六壬集应钤》.md")
SRC_HUIXUAN = os.path.join(BOOK_DIR, "壬占汇选.md")

# 占类关键词表：先匹配到的优先（顺序即优先级）
CATS = [
    ("疾病", ("疾病", "占病", "病", "疾", "医", "疮", "疟", "痨", "疝")),
    ("行人", ("行人", "归家", "音信", "远信", "不至", "望人")),
    ("婚姻", ("婚姻", "婚", "娶", "嫁", "妻", "妾", "媒")),
    ("求财", ("求财", "财", "钱", "买卖", "经营", "利息", "脱货")),
    ("官讼", ("官讼", "讼", "狱", "罪", "告", "吏", "勾", "词讼")),
    ("科名", ("科名", "举", "试", "榜", "及第", "考试", "选")),
    ("胎产", ("胎", "孕", "产", "分娩", "妊")),
    ("出行", ("出行", "远行", "舟", "陆行", "移居", "迁")),
    ("盗贼", ("盗", "贼", "失物", "捕", "亡失")),
    ("田宅", ("宅", "田", "屋", "坟墓", "修造", "宅舍")),
    ("官爵", ("官爵", "升迁", "除授", "差遣", "赴任", "职")),
    ("谋事", ("谋事", "求事", "谋望", "干托", "嘱托", "成事")),
    ("兵战", ("兵", "战", "征", "剿", "军")),
    ("天时", ("天时", "雨", "晴", "风", "雪")),
    ("射覆", ("射覆", "覆射", "其物")),
    ("寻人", ("寻人", "寻贤", "访人", "觅")),
    ("逃亡", ("逃亡", "逃", "走失", "奴走", "婢")),
]
RE_PARA = re.compile(r"《([^》]{1,10})》(又)?占(?:曰|日|断|云)")
RE_HUIXUAN = re.compile(r"^#+\s*占验\s*(\d+)[·．\.]?\s*(.*)$", re.M)
RE_PAGE = re.compile(r"#*\s*Page\s*\d+", re.I)
# 页眉/页码残留、常见 OCR 讹字（先取证：集应钤「卵」74、「占日」17，汇选「卵」25、「占日」5、「断日」9）
OCR_FIX = (("占日", "占曰"), ("断日", "断曰"), ("卵", "卯"))
# 四课三传连串（天将＋六亲＋支），≥10 字视为课式，剥离以免污染断语检索
KSET = "贵蛇雀合勾龙空虎常玄阴后兄官财父子甲乙丙丁戊己庚辛壬癸"
RE_KEZHUANG = re.compile("[%s]{8,}" % KSET)
# 占题短语（「占病」「占前程」「为…占讼」），优先于关键词
ZHAN_MAP = [
    ("来意", ("来意",)),
    ("终身", ("终身", "平生", "一生")),
    ("流年", ("流年", "年内", "今年", "来年", "一年事", "月建")),
    ("疾病", ("病", "疾")), ("官讼", ("讼", "词讼", "狱", "罪", "官事", "回奏", "参劾")),
    ("科名", ("考试", "会试", "试", "举", "榜", "及第", "考选", "入场", "功名", "秋闱", "科")),
    ("官爵", ("前程", "谋干", "差遣", "除授", "升迁", "赴任", "官职", "身位", "入觐",
              "仕宦", "选期", "任所", "上疏", "请告", "经筵")),
    ("求财", ("求财", "财", "买卖", "经营", "开店", "脱货", "利息", "求酒", "交易")),
    ("婚姻", ("婚姻", "婚", "娶", "嫁", "妻", "妾")),
    ("胎产", ("胎", "孕", "产", "子息", "六甲", "月事", "女命")),
    ("行人", ("行人", "音信", "远信", "归家", "望人")),
    ("出行", ("出行", "远行", "舟", "移居", "迁", "出外")),
    ("盗贼", ("盗", "贼", "失物", "捕", "亡失", "鹦鹉", "失马", "失银", "失船", "失红")),
    ("逃亡", ("逃亡", "逃", "走失", "奴走")),
    ("田宅", ("田宅", "宅", "田", "屋", "坟", "修造", "顶店")),
    ("兵战", ("出师", "兵", "战", "征", "剿", "军", "边事", "伐", "攻城", "大兵")),
    ("天时", ("天时", "雨", "晴", "风", "雪")),
    ("射覆", ("射覆", "覆射", "其物")),
    ("寻人", ("寻人", "访人", "觅")),
    ("谒见", ("谒贵", "谒见", "见否", "往见", "谒")),
    ("占梦", ("梦",)),
]
RE_ZHAN = re.compile(r"占([^，。；、）()\s]{1,4})")
# 占题短语里混进的断语开头（「占曰：此課…」）与虚词，先剥掉再查表
RE_PHRASE_JUNK = re.compile(r"^(曰|云|得|凡|其|此|之|：|:)+")


def _map_phrase(phrase):
    phrase = RE_PHRASE_JUNK.sub("", phrase or "")
    if not phrase:
        return None
    for cat, kws in ZHAN_MAP:
        for k in kws:
            if k in phrase:
                return cat
    return None


def _earliest(text):
    """取最早出现的关键词所属占类（比按表序硬套更贴近「断语首句点题」）。"""
    best, pos = None, None
    for cat, kws in CATS:
        for k in kws:
            i = text.find(k)
            if i >= 0 and (pos is None or i < pos):
                best, pos = cat, i
    return best


RE_DUANYU = re.compile(r"曰\s*[：:“\"]?\s*(.{0,40})")


def classify(text, title="", source="汇选"):
    """占类：①只认占题短语（标题／句首「占X」）；②《集应钤》引经占例无占题，
    退回断语首句／全文最早关键词。宁可归入「其他」，也不硬套关键词——
    实测「断语窗口」「全文最早」对《壬占汇选》噪声很大（官讼类虚高 105 条）。"""
    for src in (title, text[:60]):
        if not src:
            continue
        m = RE_ZHAN.search(src)
        if m:
            cat = _map_phrase(m.group(1))
            if cat:
                return cat
    if source != "集应钤":
        return "其他"
    m = RE_DUANYU.search(text)
    if m:
        cat = _earliest(m.group(1).replace("无病", "").replace("不病", "").replace("未病", ""))
        if cat:
            return cat
    return _earliest(text.replace("无病", "").replace("不病", "").replace("未病", "").replace("没病", "")) or "其他"


def clean(s):
    s = RE_PAGE.sub("", s)
    s = re.sub(r"[ \t\u3000]+", "", s)
    s = re.sub(r"^[①-⑳0-9]+", "", s)
    for bad, good in OCR_FIX:
        s = s.replace(bad, good)
    s = RE_KEZHUANG.sub("　", s)
    s = re.sub(r"(课式同前|课式同上)[。，]?", "", s)
    s = re.sub(r"[　]{2,}", "　", s)
    return s.strip("　 \t")


def draw_from_jiying(min_len, max_len, out):
    lines = io.open(SRC_JIYING, encoding="utf-8", errors="replace").read().split("\n")
    heads = [(n, m) for n, m in ((i, RE_LESSON.match(l.strip())) for i, l in enumerate(lines)) if m]
    n = 0
    for i, (start, m) in enumerate(heads):
        day, seq = m.group(1), m.group(2)
        end = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        for ln in range(start, min(end, len(lines))):
            t = lines[ln].strip()
            if not RE_PARA.match(t):
                continue
            body = clean(t)
            if not (min_len <= len(body) <= max_len):
                continue
            cat = classify(body, "", "集应钤")
            rec = {"source": "集应钤", "day": day, "seq": seq, "line": ln + 1,
                   "jing": RE_PARA.match(t).group(1), "category": cat,
                   "text": body, "len": len(body)}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    return n


def draw_from_huixuan(min_len, max_len, out):
    text = io.open(SRC_HUIXUAN, encoding="utf-8", errors="replace").read()
    marks = list(RE_HUIXUAN.finditer(text))
    n = 0
    for i, m in enumerate(marks):
        no, title = m.group(1), (m.group(2) or "").strip()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = clean(re.sub(r"\s+", " ", text[m.end():end]))
        if not (min_len <= len(body) <= max_len):
            continue
        cat = classify(body, title, "汇选")
        rec = {"source": "壬占汇选", "no": int(no), "title": title, "line": text[:m.start()].count("\n") + 1,
               "jing": "", "category": cat, "text": body, "len": len(body)}
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-len", type=int, default=30)
    ap.add_argument("--max-len", type=int, default=1500)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "zhanli_corpus.jsonl"))
    ap.add_argument("--stats", default=os.path.join(ROOT, "out", "zhanli_stats.json"))
    ap.add_argument("--samples", default=os.path.join(ROOT, "out", "zhanli_samples.md"))
    args = ap.parse_args()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    with io.open(args.out, "w", encoding="utf-8") as fh:
        a = draw_from_jiying(args.min_len, args.max_len, fh)
        b = draw_from_huixuan(args.min_len, args.max_len, fh)

    recs = [json.loads(x) for x in io.open(args.out, encoding="utf-8")]
    by_cat = collections.Counter(r["category"] for r in recs)
    by_src = collections.Counter(r["source"] for r in recs)
    by_jing = collections.Counter(r["jing"] or "—" for r in recs if r["source"] == "集应钤")
    lens = [r["len"] for r in recs]
    stats = {"total": len(recs), "from_jiying": a, "from_huixuan": b,
             "by_category": dict(by_cat.most_common()),
             "by_source": dict(by_src), "by_jing_top": dict(by_jing.most_common(12)),
             "len_min": min(lens) if lens else 0, "len_med": sorted(lens)[len(lens) // 2] if lens else 0,
             "len_max": max(lens) if lens else 0}
    json.dump(stats, io.open(args.stats, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 每类抽样
    buf = ["# 占例断语抽样（每类 2 条）\n"]
    for cat, _ in CATS + [("其他", ())]:
        pick = [r for r in recs if r["category"] == cat][:2]
        if not pick:
            continue
        buf.append("\n## %s（共 %d 条）\n" % (cat, by_cat.get(cat, 0)))
        for r in pick:
            where = ("%s 第%s课 L%d" % (r.get("day"), r.get("seq"), r.get("line"))
                     if r["source"] == "集应钤" else "占验%s %s L%d" % (r.get("no"), r.get("title"), r.get("line")))
            buf.append("- **%s**（%s）%s" % (where, r.get("jing") or r["source"], r["text"][:180]))
    io.open(args.samples, "w", encoding="utf-8").write("\n".join(buf) + "\n")

    print("占例 %d 条（集应钤 %d，汇选 %d）｜长度 %d/%d/%d"
          % (len(recs), a, b, stats["len_min"], stats["len_med"], stats["len_max"]))
    print("分类：" + "，".join("%s %d" % (k, v) for k, v in by_cat.most_common()))
    print("集应钤引经 Top12：" + "，".join("%s %d" % (k, v) for k, v in by_jing.most_common(12)))
    print("→ %s\n→ %s\n→ %s" % (args.out, args.stats, args.samples))
    return 0


if __name__ == "__main__":
    sys.exit(main())
