# -*- coding: utf-8 -*-
r"""《壬占汇选》占例 → 真年月课例（第三套语料）。

与 `cases_from_jiyingqian.py` 的根本区别：
  集应钤只载日干支与四课三传，年、月、占时、月将全是推定值；
  汇选占例的题头写明「建炎己酉年九月甲子日卯将寅时」，年、月、日、将、时俱全，
  故盘面参数全为原文所载，可用于年月神煞、太岁、月建类规则的验证。

流程：
  1. 按「占验NNN」切段（一条占例一段）；
  2. 从段首 60 字解析 月 / 日干支 / 月将 / 时支 / 年（干支年或年号+年数）；
  3. 校验：月将必须落在「月建 ± 1 月」的中气范围内（正月亥将、二月戌将……），
     不合者判为 OCR 误识或跨案粘连，弃录；
  4. 用 build_pan 造盘（五虎遁补月干、五鼠遁补时干），三传由引擎推；
  5. 顺手解析书里的三传栏（六亲+遁干+支+天将，遁干须与旬遁合），仅作交叉核对，
     不符者记 mismatch，不据此拒收（图版线序常被 OCR 打散）。

用法：
    python tools\cases_from_huixuan.py [--limit N] [--out-dir DIR] [--dry-run]
"""
import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

import pan as pan_mod                      # noqa: E402
import stress_test                          # noqa: E402
from pan import ZHI, JIANG, xun_info        # noqa: E402

CORPUS = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
OUT_DIR = os.path.join(ROOT, "cases", "huixuan")
INDEX = os.path.join(ROOT, "out", "huixuan_index.json")

# 农历月 → 月建支（正月建寅）
MONTH_ZHI = {1: "寅", 2: "卯", 3: "辰", 4: "巳", 5: "午", 6: "未",
             7: "申", 8: "酉", 9: "戌", 10: "亥", 11: "子", 12: "丑"}
# 农历月 → 中气后月将：正月亥、二月戌、三月酉……十二月子（即 jiang = -m mod 12）
# 该月中气之前则进一位（如二月雨水前仍是亥将），校验时两者都收。
JIANG_OF_MONTH = {m: ZHI[(-m) % 12] for m in range(1, 13)}

# 年号 → 元年公元（只收汇选中出现过的，多收几个无妨）
ERA = {
    "天圣": 1023, "明道": 1032, "景祐": 1034, "宝元": 1038, "康定": 1040,
    "庆历": 1041, "皇祐": 1049, "至和": 1054, "嘉祐": 1056, "治平": 1064,
    "熙宁": 1068, "元丰": 1078, "元祐": 1086, "绍圣": 1094, "元符": 1098,
    "建中靖国": 1101, "崇宁": 1102, "大观": 1107, "政和": 1111, "重和": 1118,
    "宣和": 1119, "靖康": 1126, "建炎": 1127, "绍兴": 1131, "隆兴": 1163,
    "乾道": 1165, "淳熙": 1174, "绍熙": 1190, "庆元": 1195, "嘉泰": 1201,
    "开禧": 1205, "嘉定": 1208, "宝庆": 1225, "绍定": 1228, "端平": 1234,
    "嘉熙": 1237, "淳祐": 1241, "宝祐": 1253, "开庆": 1259, "景定": 1260,
    "咸淳": 1265, "德祐": 1275, "至元": 1264, "大德": 1297, "延祐": 1314,
    "至治": 1321, "泰定": 1324, "致和": 1328, "天历": 1328, "至顺": 1330,
    "元统": 1333, "至正": 1341, "洪武": 1368, "建文": 1399, "永乐": 1403,
    "洪熙": 1425, "宣德": 1426, "正统": 1436, "景泰": 1450, "天顺": 1457,
    "成化": 1465, "弘治": 1488, "正德": 1506, "嘉靖": 1522, "隆庆": 1567,
    "万历": 1573, "泰昌": 1620, "天启": 1621, "崇祯": 1628, "崇正": 1628,
    "顺治": 1644, "康熙": 1662, "雍正": 1723, "乾隆": 1736, "嘉庆": 1796,
    "道光": 1821, "咸丰": 1851, "同治": 1862, "光绪": 1875, "宣统": 1909,
}
CN_NUM = {"元": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
          "七": 7, "八": 8, "九": 9, "十": 10}

GZ_RE = "[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
RE_SEG = re.compile(r"占验(\d{3})")
RE_MONTH = re.compile(r"(十二|十一|十|九|八|七|六|五|四|三|二|正|元)月")
RE_DAY = re.compile(r"(%s)日" % GZ_RE)
RE_JIANG = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])将")
RE_HOUR = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])时")
RE_GZ_YEAR = re.compile(r"(%s)年" % GZ_RE)
RE_TAISUI = re.compile(r"太岁(%s)" % GZ_RE)
RE_ERA_YEAR = re.compile(r"([\u4e00-\u9fa5]{2,4}?)([元一二三四五六七八九十]{1,3})年")
RE_TRIO = re.compile(r"([父兄官财子])([甲乙丙丁戊己庚辛壬癸])?([子丑寅卯辰巳午未申酉戌亥])"
                     r"([贵蛇雀合勾龙空虎常玄阴后])")


def cn_number(s):
    if s in CN_NUM:
        return CN_NUM[s]
    if len(s) == 2 and s[0] == "十":
        return 10 + CN_NUM.get(s[1], 0)
    if len(s) == 2 and s[1] == "十":
        return CN_NUM.get(s[0], 0) * 10
    if len(s) == 3 and s[1] == "十":
        return CN_NUM.get(s[0], 0) * 10 + CN_NUM.get(s[2], 0)
    return None


def gz_of_year(year):
    i = (year - 4) % 60
    gan = "甲乙丙丁戊己庚辛壬癸"[i % 10]
    zhi = "子丑寅卯辰巳午未申酉戌亥"[i % 12]
    return gan + zhi


def hour_gan(day_gan, hour_zhi):
    """五鼠遁：甲己还加甲，乙庚丙作初……"""
    gi = "甲乙丙丁戊己庚辛壬癸".index(day_gan)
    zi = ZHI.index(hour_zhi)
    return "甲乙丙丁戊己庚辛壬癸"[(gi * 2 + zi) % 10]


def month_gan(year_gan, month_zhi):
    """五虎遁：甲己之年丙作首，乙庚戊为头……正月建寅起，顺行十二支。"""
    yi = "甲乙丙丁戊己庚辛壬癸".index(year_gan)
    g0 = (2 * yi + 2) % 10          # 正月（寅）月干
    step = (ZHI.index(month_zhi) - 2) % 12
    return "甲乙丙丁戊己庚辛壬癸"[(g0 + step) % 10]


def parse_header(text):
    """从段首解析年/月/日/将/时；返回 dict 或 (None, 原因)。

    难点：段首常先写占者生辰（「三月二十日巳时生」），再写占课日。故以「日干支」
    为锚点，向前 30 字找月、向后 30 字找将与时，并取第一组「月将合月建」的组合。
    """
    head = text[:120]
    m_jiang = m_hour = None
    month = day = None
    for mday in RE_DAY.finditer(head):
        back = head[max(0, mday.start() - 30):mday.start()]
        m_month = None
        for mm in RE_MONTH.finditer(back):
            m_month = mm
        if not m_month:
            continue
        mv = cn_number(m_month.group(1))
        if not mv or not 1 <= mv <= 12:
            continue
        fwd = head[mday.end():mday.end() + 30]
        mj = RE_JIANG.search(fwd)
        mh = RE_HOUR.search(fwd)
        if not mj or not mh:
            continue
        if not jiang_ok(mv, mj.group(1)):
            continue
        month, day, m_jiang, m_hour = mv, mday.group(1), mj, mh
        break
    if day is None:
        # 失败原因归类（供统计）
        if not RE_MONTH.search(head):
            return None, "无月"
        if not RE_DAY.search(head):
            return None, "无日干支"
        if not RE_JIANG.search(head):
            return None, "无月将"
        if not RE_HOUR.search(head):
            return None, "无占时"
        return None, "月将与月建不合"
    year_gz = None
    year_src = ""
    year_raw = ""
    m = RE_GZ_YEAR.search(head)
    if m:
        year_gz, year_src, year_raw = m.group(1), "干支年", m.group(0)
    else:
        m = RE_TAISUI.search(head)
        if m:
            year_gz, year_src, year_raw = m.group(1), "太岁", m.group(0)
        else:
            m = RE_ERA_YEAR.search(head)
            if m and m.group(1) in ERA:
                n = cn_number(m.group(2))
                if n:
                    year_gz, year_src, year_raw = gz_of_year(ERA[m.group(1)] + n - 1), "年号", m.group(0)
    return {
        "month": month,
        "day": day,
        "jiang": m_jiang.group(1),
        "hour": m_hour.group(1),
        "year_gz": year_gz,
        "year_src": year_src,
        "year_raw": year_raw,
        "raw": "%s月%s日 %s将%s时" % (month, day, m_jiang.group(1), m_hour.group(1)),
    }, None


def jiang_ok(month, jiang):
    """月将是否落在该月建 ±1 月的中气范围内。"""
    for dm in (0, -1, 1):
        m = (month - 1 + dm) % 12 + 1
        if JIANG_OF_MONTH[m] == jiang:
            return True
    return False


def make_pan(d, with_year=True):
    month_zhi = MONTH_ZHI[d["month"]]
    year_gz = d["year_gz"] if with_year and d["year_gz"] else "甲子"
    p, res = stress_test.build_pan(d["day"], d["hour"], month_zhi, year_gz[1], d["jiang"])
    # build_pan 的月/年/时干一律取甲，这里按五虎遁、五鼠遁补正
    hg = hour_gan(d["day"][0], d["hour"])
    mg = month_gan(year_gz[0], month_zhi)
    p.gz["hour"] = hg + d["hour"]
    p.hour_gan = hg
    p.gz["month"] = mg + month_zhi
    p.month_gan, p.month_zhi = mg, month_zhi
    p.gz["year"] = year_gz
    p.year_gan, p.year_zhi = year_gz[0], year_gz[1]
    p.kong_hour = xun_info(hg + d["hour"])[2]
    return p, res


def text_trio(p, text):
    """书里的三传栏（六亲+遁干+支+将），遁干须与该支旬遁相合；仅作交叉核对。"""
    dun = {v["tianpan"]: v["dungan"] for v in p.layout.values()}
    out = []
    for m in RE_TRIO.finditer(text):
        g, z = m.group(2), m.group(3)
        if g and dun.get(z) != g:
            continue
        if not g and dun.get(z):
            continue
        out.append(z)
    dedup = [c for i, c in enumerate(out) if not (i and out[i - 1] == c)]
    return dedup


def render(d, p, res, seg_no, text, agree):
    tp = ",".join(p.layout[z]["tianpan"] for z in ZHI)
    dp = ",".join(ZHI)
    jj = ",".join(p.layout[z]["jiang"] for z in ZHI)
    dgn = ",".join(p.layout[z]["dungan"] for z in ZHI)
    sc = ",".join(e.zhi for e in p.sc)
    sk = ",".join((e.note or "") + e.zhi for e in p.sk)
    keti = "、".join(sorted(pan_mod.detect_keti(p)))
    year_note = "%s年（原文「%s」）" % (d["year_gz"], d["year_raw"]) if d["year_gz"] else "年未载"
    out = ["【壬占汇选 · 占验%s】大六壬" % seg_no,
           "来源：壬占汇选（OCR 文本）",
           "原文：%s" % text[:180].replace("\n", " "),
           "干支：%s %s%s月 %s日 %s%s时" % (
               year_note, p.month_gan, p.month_zhi,
               d["day"], p.hour_gan, p.hour_zhi),
           "日空：%s" % "".join(p.kong_day),
           "时空：%s" % "".join(p.kong_hour),
           "月将：%s　占时：%s时（原文所载）" % (d["jiang"], d["hour"]),
           "十二天将：%s" % jj,
           "十二遁干：%s" % dgn,
           "十二天盘支：%s" % tp,
           "十二地盘支：%s" % dp,
           "三传：%s" % sc,
           "四课：%s" % sk,
           "课体：%s" % keti,
           "占事：%s" % "(见原文)",
           ]
    if agree is True:
        out.append("核对：书中三传栏与引擎一致")
    elif agree is False:
        out.append("核对：书中三传栏线序存疑（OCR 图版错行），未采信")
    return "\n".join(out) + "\n"


def split_segments(text):
    """按「占验NNN」切段；段前导文字归第一段。"""
    marks = [(m.start(), m.group(1)) for m in RE_SEG.finditer(text)]
    if not marks:
        return [("", text)]
    segs = []
    if marks[0][0] > 0:
        segs.append(("", text[:marks[0][0]]))
    for i, (pos, no) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        segs.append((no, text[pos:end]))
    return segs


def main():
    ap = argparse.ArgumentParser(description="壬占汇选占例 → 真年月课例")
    ap.add_argument("--limit", type=int, default=0, help="最多处理多少段（0=不限）")
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--index", default=INDEX)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rows = [json.loads(l) for l in io.open(CORPUS, encoding="utf-8")]
    rows = [r for r in rows if r.get("source") == "壬占汇选"]
    if not args.dry_run:
        os.makedirs(args.out_dir, exist_ok=True)

    stats = {"total": 0, "no_year": 0, "jiang_mismatch": 0, "ok": 0,
             "trio_agree": 0, "trio_diff": 0, "trio_unknown": 0}
    rejects = []
    index = []
    seen = set()
    for row in rows:
        for seg_no, seg in split_segments(row.get("text") or ""):
            if args.limit and len(index) >= args.limit:
                break
            d, why = parse_header(seg)
            if not d:
                stats[{"无月": "no_year", "无日干支": "no_year"}.get(why, "jiang_mismatch")] += 1
                rejects.append({"no": seg_no or row.get("no"), "why": why})
                continue
            if not jiang_ok(d["month"], d["jiang"]):
                stats["jiang_mismatch"] += 1
                rejects.append({"no": seg_no or row.get("no"), "why": "月将不合月建",
                                "month": d["month"], "jiang": d["jiang"]})
                continue
            if not d["year_gz"]:
                stats["no_year"] += 1
                rejects.append({"no": seg_no or row.get("no"), "why": "无年"})
                continue
            key = (d["year_gz"], d["month"], d["day"], d["jiang"], d["hour"])
            if key in seen:
                stats["jiang_mismatch"] += 1
                rejects.append({"no": seg_no or row.get("no"), "why": "重复占例"})
                continue
            seen.add(key)
            p, res = make_pan(d)
            trio = text_trio(p, seg)
            eng = [res["chu"], res["zhong"], res["mo"]]
            agree = None
            if len(trio) >= 3:
                agree = trio[:3] == eng
            stats["ok"] += 1
            stats["trio_agree" if agree is True else ("trio_diff" if agree is False else "trio_unknown")] += 1
            no = seg_no or str(row.get("no"))
            fname = "hx_%s_%s%s%s.txt" % (no, d["day"], d["jiang"], d["hour"])
            text = render(d, p, res, no, seg, agree)
            if not args.dry_run:
                with io.open(os.path.join(args.out_dir, fname), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
            index.append({
                "file": fname, "no": no, "year": d["year_gz"], "year_src": d["year_src"],
                "month": d["month"], "month_zhi": MONTH_ZHI[d["month"]],
                "day": d["day"], "yuanjiang": d["jiang"], "hour": d["hour"],
                "sc": eng, "trio_text": "".join(trio[:3]), "trio_agree": agree,
                "line": row.get("line"), "category": row.get("category"),
            })
    stats["total"] = stats["ok"] + len(rejects)
    if not args.dry_run:
        with io.open(args.index, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"stats": stats, "cases": index, "rejects": rejects[:200]},
                      fh, ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False))
    print("三传核对：一致 %d / 存疑 %d / 无法核 %d" % (
        stats["trio_agree"], stats["trio_diff"], stats["trio_unknown"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
