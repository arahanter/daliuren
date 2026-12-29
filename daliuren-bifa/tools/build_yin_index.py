# -*- coding: utf-8 -*-
"""占类 → 可引案索引表（P1 第一项）。

目的：八章引证时「一眼取到案」。给每条占例算四样东西——
  1. 课体（引擎判据 + 书上课名）
  2. 三传（引擎重建）
  3. 类神（按占类定义取落宫与天将；只对草案已定义类神的占类给值）
  4. 能否三比（同占类里能凑成「课体／三传／类神」两项以上相同的案有几条）

并给出可引级别：
  主库 —— 真年月盘，且同类中至少 1 案可三比（宽解：占两项即可）
  孤证 —— 真年月盘，但同类中无可拟之案
  旁证 —— 年月为推定（《集应钤》562 课），只能旁证，不作主引
  不可用 —— 盘或三传不可重建

输出：
  out/yin_index.json            全量机读（含 stats）
  out/yin_index_huixuan.md      《壬占汇选》341 例（主库），按占类分组
  out/yin_index_jiying.md       《集应钤》562 课（旁证），按占类分组

用法：
  python tools/build_yin_index.py
"""
import argparse
import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pan as panmod  # noqa: E402
from pan import detect_keti, classify_ke, liuqin, stage_of, GAN_WX  # noqa: E402
import stress_test  # noqa: E402
from keti_vocab import normalize_set  # noqa: E402

HX_INDEX = os.path.join(ROOT, "out", "huixuan_index.json")
JY_INDEX = os.path.join(ROOT, "out", "jiyingqian_index.json")
CORPUS = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
OUT_JSON = os.path.join(ROOT, "out", "yin_index.json")
OUT_HX = os.path.join(ROOT, "out", "yin_index_huixuan.md")
OUT_JY = os.path.join(ROOT, "out", "yin_index_jiying.md")

# 占类 → 类神定义（只写草案第八章已明文的六类，其余类神记「未定义」，三比退为课体＋三传两比）
LEISHEN = {
    "求财": {"liuqin": {"财"}, "jiang": {"青龙", "六合"}},
    "疾病": {"liuqin": {"官"}, "jiang": {"白虎", "天空"}},
    "官讼": {"liuqin": {"官"}, "jiang": {"朱雀", "勾陈"}},
    "科名": {"liuqin": {"父"}, "jiang": {"朱雀"}},
    "婚姻": {"liuqin": set(), "jiang": {"天后", "六合"}},
    "行人": {"yima": True, "jiang": {"驿马", "天马"}},
}

# 类神 v2（影子，不替换 lei shen）：
# 按《大六壬说约·卷下·类神说》（L1210-1308）明文枚举，给 5 个原先未定义的高频占类补签名。
# 仅写入 rows[].leishen_v2 供影子评估（tools/shadow_leishen.py）；切换口径须先看影子 diff。
# 签名支持：liuqin（六亲）/ jiang（天将）/ yima（二马）/ stage（十二长生）/ dizhi（地支）。
LEISHEN_V2 = {
    "官爵": {"liuqin": {"父", "官"}, "jiang": {"青龙", "太常"},
            "src": "《大六壬说约》卷下 L1241-1252 仕宦：父爻官爻青龙文太常武"},
    "谒见": {"liuqin": {"父"}, "stage": {"长生"}, "jiang": {"贵人"},
            "src": "《大六壬说约》卷下 L1263 干贵：父爻长生日德贵人（日德未入签名）"},
    "出行": {"yima": True, "jiang": {"白虎"}, "dizhi": {"寅", "申", "辰", "戌"},
            "src": "《大六壬说约》卷下 L1287-1295 出行：日马天马寅申辰戌旬丁白虎（旬丁未入签名）"},
    "田宅": {"liuqin": {"父"}, "stage": {"长生"}, "jiang": {"朱雀", "太常", "贵人"},
            "dizhi": {"午", "丑", "未"},
            "src": "《大六壬说约》卷下 L1241-1252 房屋（长生/父爻/胜光/朱雀）+ 田地（大吉/小吉/贵人/太常）"},
    "婚姻": {"liuqin": {"官", "财"}, "jiang": {"贵人", "天后", "六合"},
            "src": "《大六壬说约》卷下 L1287-1295 婚姻：官爻贵人财爻天后（另存 v1 六合）"},
}


def leishen_v2_sig(p, cat):
    """类神 v2 签名（影子）。签名元组与 v1 同格式，另加 ("生", stage, 支) 与 ("支", 支)。"""
    spec = LEISHEN_V2.get(cat)
    if not spec:
        return None
    out = set()
    ents = list(p.sk) + list(p.sc)
    for e in ents:
        zhi = getattr(e, "zhi_for_rel", None) or e.zhi
        lq = liuqin(p.day_gan, zhi)
        if lq in spec.get("liuqin", ()):
            out.add(("亲", lq, e.zhi, e.jiang))
        if e.jiang in spec.get("jiang", ()):
            out.add(("将", e.jiang, e.zhi))
        st = stage_of(GAN_WX[p.day_gan], e.zhi)
        if st in spec.get("stage", ()):
            out.add(("生", st, e.zhi))
        if e.zhi in spec.get("dizhi", ()):
            out.add(("支", e.zhi))
    if spec.get("yima"):
        for name, fn in (("驿马", panmod.yima_of), ("天马", panmod.tianma_of)):
            try:
                z = fn(p.day_zhi)
            except Exception:
                continue
            if z:
                out.add(("马", name, z))
    return out


def load_json(p, key=None):
    with io.open(p, encoding="utf-8") as f:
        d = json.load(f)
    return d[key] if key else d


def _k(day, seq):
    return ((day or "").replace("日", ""), seq or "")


def jy_lesson_lines():
    """《集应钤》课标题行号：(日,课序) → 物理行。

    课标题形如 `## 甲子日第三课`；引证时必须能指到这一行，
    否则「旁证」也失去可回溯性。
    """
    books = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
    path = os.path.join(books, "《大六壬集应钤》.md")
    man = os.path.join(ROOT, "library", "meta", "00-manifest.json")
    if os.path.exists(man):
        try:
            with io.open(man, encoding="utf-8") as fh:
                for rec in json.load(fh):
                    if rec.get("book") == "大六壬集应钤":
                        path = rec["file"]
        except Exception:
            pass
    out = {}
    if not os.path.exists(path):
        return out
    import re
    rx = re.compile(r"^#+\s*([^\s#]{2})日第([一二三四五六七八九十]+)[课課]")
    with io.open(path, encoding="utf-8", errors="replace") as f:
        for i, ln in enumerate(f, 1):
            m = rx.match(ln)
            if m:
                out.setdefault(_k(m.group(1), m.group(2)), i)
    return out


def load_categories():
    """(来源, 定位) → 占类；占类以回填后的语料为准。

    《集应钤》一课可挂多个占例（如甲子日第三课同时有来意/盗贼/行人/婚姻），
    故按课收成列表，取第一个非「其他」者作主类，其余保留在 categories 里。
    """
    hx, jy = {}, collections.defaultdict(list)
    line_of = {}
    with io.open(CORPUS, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            r = json.loads(ln)
            if r["source"] == "集应钤":
                k = _k(r["day"], r.get("seq"))
                jy[k].append(r["category"])
                line_of[k] = r["line"]
            else:
                hx[r["line"]] = r["category"]
    return hx, dict(jy), line_of


def leishen_sig(p, cat):
    """某占类的类神签名：{("六亲",支,将), ("天将",将,支), ("祿马",名,支)}。"""
    spec = LEISHEN.get(cat)
    if not spec:
        return None
    out = set()
    ents = list(p.sk) + list(p.sc)
    for e in ents:
        zhi = getattr(e, "zhi_for_rel", None) or e.zhi
        lq = liuqin(p.day_gan, zhi)
        if lq in spec.get("liuqin", ()):
            out.add(("亲", lq, e.zhi, e.jiang))
        if e.jiang in spec.get("jiang", ()):
            out.add(("将", e.jiang, e.zhi))
    if spec.get("yima"):
        for name, fn in (("驿马", panmod.yima_of), ("天马", panmod.tianma_of)):
            try:
                z = fn(p.day_zhi)
            except Exception:
                continue
            if z:
                out.add(("马", name, z))
    return out


def hx_feats(c):
    """汇选案：真年月，可建盘。"""
    year_zhi = (c.get("year") or "")[-1:]
    try:
        p, _ = stress_test.build_pan(c["day"], c["hour"], c["month_zhi"], year_zhi, c["yuanjiang"])
        trio = [e.zhi for e in p.sc]
        keti = set(detect_keti(p))
        ke = classify_ke(p)
    except Exception as e:  # 盘建不起来就明确标不可用，不静默
        return {"ok": False, "err": repr(e), "keti": set(), "trio": [], "lq": [], "leishen": None}
    return {"ok": bool(trio), "pan": p, "ke": ke, "keti": keti, "trio": trio,
            "lq": [liuqin(p.day_gan, z) for z in trio],
            "leishen": leishen_sig(p, c["_cat"]),
            "leishen_v2": leishen_v2_sig(p, c["_cat"])}


def jy_feats(row, cat):
    keti = set(normalize_set(row.get("keming") or []))
    return {"ok": bool(row.get("trio")), "keti": keti, "trio": row.get("trio") or [],
            "lq": [], "leishen": None}


def da_feats(it):
    """断案：日+时+月将可重建盘（年/月缺则占位），得课体/三传/类神。"""
    try:
        yz = (it.get("year") or "")[-1:] or "子"
        mz = it.get("month_zhi") or "戌"
        p, _ = stress_test.build_pan(it["day"], it["hour"], mz, yz, it["yuejiang"])
        trio = [e.zhi for e in p.sc]
        return {"ok": bool(trio), "pan": p, "keti": set(detect_keti(p)), "trio": trio,
                "lq": [liuqin(p.day_gan, z) for z in trio],
                "leishen": leishen_sig(p, it["_cat"]),
                "leishen_v2": leishen_v2_sig(p, it["_cat"])}
    except Exception as e:
        return {"ok": False, "err": repr(e), "keti": set(), "trio": [], "lq": [], "leishen": None}


def matches(a, b):
    """三比命中项数（课体／三传／类神），返回 (n, 明细)。"""
    why = []
    n = 0
    if a["keti"] & b["keti"]:
        n += 1
        why.append("课体")
    ta, tb = a["trio"], b["trio"]
    if ta and tb and (ta[0] == tb[0] or ta[-1] == tb[-1] or ta == tb):
        n += 1
        why.append("三传")
    la, lb = a.get("leishen"), b.get("leishen")
    if la and lb and (la & lb):
        n += 1
        why.append("类神")
    return n, why


def _int_or_none(v):
    try:
        return int(str(v))
    except (TypeError, ValueError):
        return v


def load_duan_map():
    """断语状态与断语正文映射。

    不能按行号 join——`out\\zhanli_corpus.jsonl` 的行号是「占题行」（原索引未修正时抓的），
    而 `out\\huixuan_index.json` 的行号是「正文首行」，二者差几行且旧行号有重复。
    故汇选按占验号、集应钤按「某日第某课」对齐。
    断语正文：duan_check 的 line 与 corpus 的 (source, line) 对齐后取出 corpus.text。
    """
    path = os.path.join(ROOT, "out", "duan_check.json")
    if not os.path.exists(path):
        return {}, {}, {}, {}
    with io.open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    # corpus: (source, line) → 断语正文
    corpus = {}
    cpath = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
    if os.path.exists(cpath):
        try:
            with io.open(cpath, encoding="utf-8") as ch:
                for ln in ch:
                    ln = ln.strip()
                    if not ln:
                        continue
                    c = json.loads(ln)
                    corpus[(c.get("source"), str(c.get("line")))] = c.get("text") or ""
        except Exception:
            corpus = {}
    hx, jy, thx, tjy = {}, {}, {}, {}
    for r in d.get("rows", []):
        txt = corpus.get((r.get("source"), str(r.get("line"))), "")
        if r.get("source") == "壬占汇选":
            try:
                k = str(int(r.get("case")))
            except (TypeError, ValueError):
                k = str(r.get("case"))
            hx[k] = r.get("status")
            thx[k] = txt
        else:
            jy[str(r.get("case"))] = r.get("status")
            tjy[str(r.get("case"))] = txt
    return hx, jy, thx, tjy


def build():
    hx_rows = load_json(HX_INDEX, "cases")
    jy_rows = load_json(JY_INDEX, "rows")
    cat_hx, cat_jy, corpus_line = load_categories()
    les_line = jy_lesson_lines()
    duan_hx, duan_jy, duan_t_hx, duan_t_jy = load_duan_map()

    items = []
    for c in hx_rows:
        c = dict(c)
        c["_cat"] = cat_hx.get(c["line"]) or c.get("category") or "其他"
        c["_cats"] = [c["_cat"]]
        c["_src"] = "汇选"
        c["_tv"] = c.get("trio_verify") or "absent"
        _kno = str(_int_or_none(c.get("no")))
        c["_duan"] = duan_hx.get(_kno, "unknown")
        c["_duan_text"] = duan_t_hx.get(_kno, "")
        items.append(c)
    for r in jy_rows:
        f = dict(r)
        k = _k(r["day"], r.get("seq"))
        cats = cat_jy.get(k) or []
        prim = next((x for x in cats if x != "其他"), "其他")
        f["_cat"] = prim
        f["_cats"] = cats or ["其他"]
        f["line"] = les_line.get(k) or corpus_line.get(k)
        f["_src"] = "集应钤"
        _ky = "%s第%s课" % (str(r["day"]).replace("日", ""), r.get("seq"))
        f["_duan"] = duan_jy.get(_ky, "unknown")
        f["_duan_text"] = duan_t_jy.get(_ky, "")
        items.append(f)

    # ---- 断案（《六壬断案》邵彦和）：第三来源（v0.25）----
    da_path = os.path.join(ROOT, "out", "duan_an_index.json")
    da_cases = (load_json(da_path).get("cases") if os.path.exists(da_path) else []) or []
    for c in da_cases:
        f = {"_src": "断案", "case": c["case"], "line": c.get("line"),
             "day": c.get("day"), "hour": c.get("hour"),
             "yuejiang": c.get("yuejiang"), "year": c.get("year_gz") or None,
             "month_zhi": c.get("month_zhi") or "", "seq": None,
             "trio_book": c.get("trio_book") or [], "full": bool(c.get("year_gz") and c.get("month_zhi")),
             "_cat": c.get("category") or "其他"}
        f["_cats"] = [f["_cat"]]
        f["_duan_text"] = c.get("duan") or ""
        _dt = f["_duan_text"]
        if not _dt:
            f["_duan"] = "unknown"
        elif len(_dt) < 30:
            f["_duan"] = "thin"
        elif any(w in _dt for w in ("因", "故", "盖", "所以", "由是", "是以", "缘")):
            f["_duan"] = "complete"
        else:
            f["_duan"] = "causal_missing"
        f["_tv"] = "absent"
        items.append(f)

    # ---- 汇选残案（语料有断语、但无真年月盘/未入 huixuan_index 的汇选案）----
    hx_ok_nos = {str(_int_or_none(c.get("no"))) for c in hx_rows}
    _corpus = []
    with io.open(CORPUS, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if ln:
                _corpus.append(json.loads(ln))
    for r in _corpus:
        if r.get("source") != "壬占汇选":
            continue
        kno = str(_int_or_none(r.get("no")))
        if kno in hx_ok_nos:
            continue
        rr = {"_src": "汇选残案", "case": "占验%s" % r.get("no"), "line": r.get("line"),
              "day": None, "hour": None, "yuejiang": None, "year": None, "seq": None,
              "_cat": r.get("category") or "其他"}
        rr["_cats"] = [rr["_cat"]]
        rr["_duan_text"] = duan_t_hx.get(kno) or (r.get("text") or "")[:300]
        rr["_duan"] = duan_hx.get(kno, "unknown")
        rr["_tv"] = "absent"
        items.append(rr)

    # 特征
    for it in items:
        if it["_src"] == "汇选":
            it["_f"] = hx_feats(it)
        elif it["_src"] == "断案":
            it["_f"] = da_feats(it)
            _bk = it.get("trio_book") or []
            it["_tv"] = ("agree" if _bk == it["_f"]["trio"] else "diff") if _bk else "absent"
        elif it["_src"] == "集应钤":
            it["_f"] = jy_feats(it, it["_cat"])
        else:   # 汇选残案：无盘
            it["_f"] = {"ok": False, "keti": set(), "trio": [], "lq": [], "leishen": None}

    # 同类内可比案数（只在真年月主库之间算）
    hx_items = [i for i in items if i["_src"] == "汇选" and i["_f"]["ok"]]
    by_cat = collections.defaultdict(list)
    for i in hx_items:
        by_cat[i["_cat"]].append(i)
    for cat, group in by_cat.items():
        for i in group:
            n = 0
            for j in group:
                if i is j:
                    continue
                m, _ = matches(i["_f"], j["_f"])
                if m >= 2:
                    n += 1
            i["_partners"] = n

    # 断案的可比案数：在（汇选真年月 + 断案可重建）池内同占类算三比（不动汇选 partners）
    da_items = [i for i in items if i["_src"] == "断案" and i["_f"]["ok"]]
    pool = hx_items + da_items
    by_cat2 = collections.defaultdict(list)
    for i in pool:
        by_cat2[i["_cat"]].append(i)
    for i in da_items:
        n = 0
        for j in by_cat2.get(i["_cat"], []):
            if i is j:
                continue
            m, _ = matches(i["_f"], j["_f"])
            if m >= 2:
                n += 1
        i["_partners"] = n

    for it in items:
        f = it["_f"]
        it["_keti"] = sorted(f["keti"])
        it["_trio"] = f["trio"]
        it["_lq"] = f.get("lq") or []
        it["_lei"] = sorted("·".join(x[1:]) for x in (f.get("leishen") or []))
        it["_lei2"] = sorted("·".join(str(y) for y in x[1:]) for x in (f.get("leishen_v2") or []))
        if it["_cat"] == "其他":
            it["_level"] = "未定类"
        elif it["_src"] == "集应钤":
            it["_level"] = "旁证"
        elif it["_src"] == "汇选残案":
            it["_level"] = "旁证"
        elif it["_src"] == "断案":
            if it.get("full") and it.get("_partners", 0) >= 1:
                it["_level"] = "主库"
            elif it.get("full"):
                it["_level"] = "孤证"
            else:
                it["_level"] = "旁证"
        elif not f["ok"]:
            it["_level"] = "不可用"
        elif it.get("_partners", 0) >= 1:
            it["_level"] = "主库"
        else:
            it["_level"] = "孤证"

    stats = collections.defaultdict(lambda: collections.Counter())
    for it in items:
        stats[it["_cat"]][it["_level"]] += 1
    return items, {k: dict(v) for k, v in stats.items()}


def fmt_case(it):
    if it["_src"] == "汇选":
        return "占验%s" % it["no"]
    if it["_src"] in ("断案", "汇选残案"):
        return it.get("case")
    return "%s第%s课" % (it["day"], it.get("seq") or "")


def fmt_date(it):
    if it["_src"] == "汇选":
        return "%s年 %s日 月将%s %s时" % (it.get("year") or "?", it["day"], it.get("yuanjiang") or "?",
                                          it.get("hour") or "?")
    if it["_src"] in ("断案", "汇选残案"):
        return "%s年 %s日 月将%s %s时" % (it.get("year") or "（无年）", it.get("day") or "?",
                                          it.get("yuejiang") or "?", it.get("hour") or "?")
    return "推定（月将%s）" % (it.get("yuejiang") or "?")


def write_md(items, path, title, note):
    groups = collections.defaultdict(list)
    for it in items:
        groups[it["_cat"]].append(it)
    rank = {"主库": 0, "孤证": 1, "旁证": 2, "未定类": 3, "不可用": 4}
    buf = [title, "", note, ""]
    total = collections.Counter()
    for cat, rows in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        rows.sort(key=lambda x: (rank[x["_level"]], -x.get("_partners", 0), fmt_case(x)))
        c = collections.Counter(r["_level"] for r in rows)
        for k, v in c.items():
            total[k] += v
        buf.append("## %s（%d 条：主库 %d／孤证 %d／旁证 %d／未定类 %d／不可用 %d）"
                   % (cat, len(rows), c["主库"], c["孤证"], c["旁证"], c["未定类"], c["不可用"]))
        buf.append("")
        buf.append("| 案号 | 行号 | 年月 | 课体 | 三传 | 书传核对 | 断语 | 类神 | 可比案 | 级别 |")
        buf.append("|---|---|---|---|---|---|---|---|---|---|")
        tvname = {"agree": "书载全同", "diff": "书载不符", "partial": "书载不全", "absent": "书未载"}
        dnname = {"complete": "完整", "causal_missing": "无因果语", "thin": "不足30字",
                  "no_duan": "无断语", "unknown": "未入语料"}
        for r in rows:
            buf.append("| %s | L%s | %s | %s | %s | %s | %s | %s | %s | %s |"
                       % (fmt_case(r), r.get("line") or "—", fmt_date(r),
                          "、".join(r["_keti"][:4]) or "—",
                          "／".join(r["_trio"]) or "—",
                          tvname.get(r.get("_tv"), "—"),
                          dnname.get(r.get("_duan"), "—"),
                          "、".join(r["_lei"][:4]) or "—",
                          r.get("_partners", "—") if r["_level"] not in ("旁证", "未定类") else "—",
                          r["_level"]))
        buf.append("")
    buf.append("合计：主库 %d／孤证 %d／旁证 %d／未定类 %d／不可用 %d"
               % (total["主库"], total["孤证"], total["旁证"], total["未定类"], total["不可用"]))
    io.open(path, "w", encoding="utf-8").write("\n".join(buf) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    items, stats = build()
    rows = []
    for it in items:
        rows.append({"src": it["_src"], "case": fmt_case(it), "line": it.get("line"),
                     "day": it.get("day"), "seq": it.get("seq"), "year": it.get("year"),
                     "yuejiang": it.get("yuejiang"), "hour": it.get("hour"),
                     "category": it["_cat"], "categories": it.get("_cats") or [it["_cat"]],
                     "keti": it["_keti"], "trio": it["_trio"],
                     "lq": it["_lq"], "leishen": it["_lei"],
                     "leishen_v2": it.get("_lei2") or [],
                     "trio_verify": it.get("_tv"), "duan": it.get("_duan"),
                     "duan_text": it.get("_duan_text") or "",
                     "partners": it.get("_partners"), "level": it["_level"]})
    def _defs_json(d):
        return {k: {kk: (sorted(vv) if isinstance(vv, (set, tuple)) else vv)
                    for kk, vv in v.items()} for k, v in d.items()}
    json.dump({"stats": stats, "leishen_defs": _defs_json(LEISHEN),
               "leishen_v2_defs": _defs_json(LEISHEN_V2), "rows": rows},
              io.open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    hx = [i for i in items if i["_src"] == "汇选"]
    jy = [i for i in items if i["_src"] == "集应钤"]
    write_md(hx, OUT_HX, "# 占类 → 可引案索引（《壬占汇选》341 例·主库）",
             "真年月日时俱全，可重建课盘；「可比案」＝同占类中能凑成课体／三传／类神两项以上相同的条数（宽解）。"
             "级别：主库＝有可比案可引；孤证＝同类无案可拟，只能旁证。"
             "「书传核对」：书载全同可拿三传作比，书载不符不得拿三传凑数，书载不全只作参考，书未载只剩两项比。"
             "「断语」：完整可作主引，无因果语须补引经法，不足30字/无断语不作主引。")
    write_md(jy, OUT_JY, "# 占类 → 可引案索引（《集应钤》562 课·旁证）",
             "年月为推定值（见 `古籍\\08-课例数据说明.md`），只作旁证；课体取书上课名归一，三传取书中三传。")

    hx_c = collections.Counter(i["_level"] for i in hx)
    print("汇选 341 例：" + "／".join("%s %d" % (k, hx_c[k]) for k in ("主库", "孤证", "未定类", "不可用")))
    print("集应钤 562 课：" + "／".join("%s %d" % (k, sum(1 for i in jy if i["_level"] == k))
                                     for k in ("旁证", "未定类")))
    no_main = [c for c, s in stats.items() if s.get("主库", 0) == 0 and c != "其他"]
    print("无主库可引之占类：%s" % ("、".join(no_main) or "无"))
    print("→ %s\n→ %s\n→ %s" % (OUT_JSON, OUT_HX, OUT_JY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
