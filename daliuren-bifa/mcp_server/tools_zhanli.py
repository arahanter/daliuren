# -*- coding: utf-8 -*-
"""占类→可引案索引（903 条：汇选 341 真年月 + 集应钤 562 课例）。

索引口径见 `古籍/13-占类可引案索引.md`：
- 主库：真年月盘 + 至少一条可比案（可引）
- 孤证：真年月盘但无可比案（引时须声明"孤证不作定断"）
- 旁证：集应钤课例（无真年月，只能旁证）
- 未定类：占类未定，不进引证池

返回字段说明（与「三比」对齐）：
- `src`/`book`：案出《壬占汇选》还是《大六壬集应钤》——写引证时要用书名；
- `leishen`：类神（如「朱雀·巳」），三比的第三比；
- `duan_quality`：断语完整度（complete/causal_missing/thin/no_duan/unknown）
  及其中文说明 `duan_quality_note`；`duan_text` 为断语正文（≤200 字，可引）。
  注意：旧版把质量标签错放在 `duan` 字段里，字段名像断语——已改名。
- `score`/`matched`：给了 rank_* 参数时的相关性打分与命中项；
- `compare`/`compare_pass`/`can_cite`：三比（课体/三传/类神）自动比对结果，
  占两项才 `can_cite=True`（V10.3 第八章）。
"""
from __future__ import annotations

import difflib
import re

import core

CATS = ["官爵", "科名", "田宅", "官讼", "疾病", "求财", "盗贼", "行人", "天时",
        "婚姻", "胎产", "逃亡", "兵战", "出行", "射覆", "寻人", "终身", "流年",
        "来意", "谒见", "占梦"]

LEVEL_NOTE = {
    "主库": "真年月盘且有可比案，可引",
    "孤证": "真年月盘但无可比案，引时声明孤证、不作定断",
    "旁证": "集应钤课例（无真年月），只能旁证",
    "未定类": "占类未定，不进引证池",
}

DUAN_NOTE = {
    "complete": "断语完整，可作主引",
    "causal_missing": "断语缺因果语：可引其断，须补引经法讲成因",
    "thin": "断语不足 30 字：不作主引",
    "no_duan": "无断语：不作主引",
    "unknown": "断语状态未标（推定盘/旁证）：不作主引",
}

SRC_BOOK = {"汇选": "壬占汇选", "集应钤": "大六壬集应钤",
            "断案": "六壬断案", "汇选残案": "壬占汇选"}
LEVEL_RANK = {"主库": 0, "孤证": 1, "旁证": 2, "未定类": 3}
ZHI_SET = "子丑寅卯辰巳午未申酉戌亥"
SPLIT_RE = re.compile(r"[,，、\s]+")


def _trio_str(v) -> str:
    if isinstance(v, (list, tuple)):
        return "".join(str(x) for x in v)
    return str(v or "")


def _norm_trio(v) -> str:
    return re.sub(r"[^" + ZHI_SET + "]", "", _trio_str(v))


def _split_set(v) -> list[str]:
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x for x in SPLIT_RE.split(str(v or "")) if x]


def _trio_state(row_trio: str, rank_trio: str, trio_verify) -> str:
    """三传这一比的比对状态。

    V10.3 第八章：书载三传 `diff`（不符）不得拿三传凑数；`absent`（书未载）三比只剩两项，
    也不得靠推盘三传凑「占两项」——两者都返回 `unusable(<why>)`，不计入 compare_pass。
    `partial`（书载不全）可作参考（比对的是推盘三传），照样计通过，但状态带 `partial` 标记。
    """
    if not rank_trio:
        return ""
    if trio_verify == "diff":
        return "unusable(diff)"          # 书载三传与推盘不符
    if trio_verify == "absent":
        return "unusable(absent)"        # 书未载三传 → 三传不可比
    rt = _norm_trio(row_trio)
    if rt == rank_trio:
        return "same"
    if rt and len(rt) >= 3 and len(rank_trio) >= 3 and (rt[0] == rank_trio[0]
                                                        or rt[-1] == rank_trio[-1]):
        return "partial"           # 初传或末传相同（V10.3：比三传尤重初末）
    return "none"


def _out_row(r, rank_day="", rank_trio="", rank_keti=None, rank_leishen=None):
    """统一输出一条占例（字段与三比对齐）。"""
    rank_keti = rank_keti or []
    rank_leishen = rank_leishen or []
    lvl = r.get("level") or ""
    dq = r.get("duan") or "unknown"
    row_day = r.get("day")
    shared_k, shared_l = [], []
    if rank_keti:
        qk = {core.normalise_keti(k) for k in rank_keti if k}
        rk = {core.normalise_keti(k) for k in (r.get("keti") or []) if k}
        shared_k = sorted(qk & rk)
    if rank_leishen:
        shared_l = sorted(set(rank_leishen) & set(r.get("leishen") or []))

    score = 0
    matched = []
    if rank_day and row_day == rank_day:
        score += 2
        matched.append("day")
    state = _trio_state(r.get("trio"), rank_trio, r.get("trio_verify"))
    if state == "same":
        score += 4
        matched.append("trio")
    elif state == "partial":
        score += 2
        matched.append("trio:初末")
    if shared_k:
        score += min(len(shared_k), 3)
        matched.append("keti:" + "、".join(shared_k))
    if shared_l:
        score += 2
        matched.append("leishen:" + "、".join(shared_l))

    compare, n_pass = None, 0
    if rank_trio or rank_keti or rank_leishen:
        compare = {}
        if rank_keti:
            compare["keti"] = bool(shared_k)
            n_pass += int(bool(shared_k))
        if rank_trio:
            compare["trio"] = state
            n_pass += int(state in ("same", "partial"))
        if rank_leishen:
            compare["leishen"] = bool(shared_l)
            n_pass += int(bool(shared_l))

    out = {
        "case": r.get("case"), "line": r.get("line"),
        "src": r.get("src"), "book": SRC_BOOK.get(r.get("src") or "", r.get("src") or ""),
        "day": row_day, "hour": r.get("hour"),
        "yuejiang": r.get("yuejiang"), "year": r.get("year"),
        "category": r.get("category"), "categories": r.get("categories"),
        "keti": r.get("keti"), "trio": r.get("trio"), "lq": r.get("lq"),
        "leishen": r.get("leishen") or [],
        "level": lvl, "level_note": LEVEL_NOTE.get(lvl, ""),
        "partner_count": r.get("partner_count"),
        "trio_verify": r.get("trio_verify"),
        "duan_quality": dq, "duan_quality_note": DUAN_NOTE.get(dq, ""),
        "duan_text": core._trim(r.get("duan_text") or "", core.QUOTE_LIMIT),
    }
    if compare is not None:
        out.update({"score": score, "matched": matched,
                    "compare": compare, "compare_pass": n_pass,
                    "can_cite": n_pass >= 2})
    return out


def zhanli_find(category: str = "", keti: str = "", day_gz: str = "",
                trio: str = "", level: str = "", limit: int = 10,
                need_partner: bool = False,
                rank_keti: str = "", rank_trio: str = "",
                rank_day: str = "", rank_leishen: str = "") -> dict:
    """按占类/课体/日干支/三传查可引占例（带三比自动比对与相关性排序）。

    category 用 21 类正名（官爵/科名/田宅/官讼/疾病/求财/盗贼/行人/天时/
    婚姻/胎产/逃亡/兵战/出行/射覆/寻人/终身/流年/来意/谒见/占梦）。
    keti / trio / day_gz 是**严格过滤**；rank_keti / rank_trio / rank_day /
    rank_leishen 是**相关性打分**（不过滤、只排序）。给了任一 rank_* 时每条
    结果附 `score`、`matched`、`compare`（课体/三传/类神三比）与 `can_cite`
    （三比占两项为 True），并先按级别（主库>孤证>旁证）再按分数排序。
    返回每条案号、行号、书名（book）、课体、三传、类神、级别与断语状态——
    引证时按 V10.3 第八章：先查此表取 1~3 案，再比课体/三传/类神，
    三比占两项才可引；一章不得只引一案例定吉凶。
    """
    idx = core.yin_index()
    rows = idx.get("rows") or []
    if not rows:
        return core._err("索引为空：out/yin_index.json 无 rows",
                         "先跑 tools/build_yin_index.py")

    cat = (category or "").strip()
    if cat and cat not in CATS:
        return core._err("未知占类 %r" % cat,
                         "合法占类：%s；近似：%s" % (
                             "、".join(CATS),
                             "、".join(difflib.get_close_matches(cat, CATS, n=3)) or "无"))

    kt = core.normalise_keti(keti) if keti else ""
    day = (day_gz or "").strip()
    tr = _norm_trio(trio)
    lv = (level or "").strip()
    if lv and lv not in LEVEL_NOTE:
        return core._err("未知级别 %r" % lv,
                         "合法级别：主库/孤证/旁证/未定类")

    r_keti = _split_set(rank_keti)
    r_leishen = _split_set(rank_leishen)
    r_trio = _norm_trio(rank_trio)
    r_day = (rank_day or "").strip()
    ranked = bool(r_keti or r_trio or r_day or r_leishen)

    hit, tally = [], {}
    for i, r in enumerate(rows):
        lvl = r.get("level") or ""
        tally[lvl] = tally.get(lvl, 0) + 1
        if lv:
            if lvl != lv:
                continue
        elif lvl == "未定类":
            continue
        if cat:
            cats = [c for c in (r.get("categories") or []) if c]
            if cat not in cats and r.get("category") != cat:
                continue
        if kt:
            ks = [core.normalise_keti(x) for x in (r.get("keti") or [])]
            if kt not in ks:
                continue
        if day and r.get("day") != day:
            continue
        if tr:
            rt = _norm_trio(r.get("trio"))
            if len(tr) >= 3:
                if rt != tr:
                    continue
            elif not rt.startswith(tr):
                continue
        partners = r.get("partners") or 0
        if isinstance(partners, (list, tuple)):
            partners = len(partners)
        partners = int(partners)
        if need_partner and partners < 1:
            continue
        rr = dict(r)
        rr["partner_count"] = partners
        hit.append((i, rr))

    out = []
    for i, rr in hit:
        item = _out_row(rr, rank_day=r_day, rank_trio=r_trio,
                        rank_keti=r_keti, rank_leishen=r_leishen)
        out.append((i, item))

    if ranked:
        out.sort(key=lambda x: (LEVEL_RANK.get(x[1].get("level") or "", 9),
                                -(x[1].get("score") or 0), x[0]))
    lim = max(1, min(int(10 if limit is None else limit), 50))
    out = out[:lim]
    return {"ok": True, "ranked": ranked,
            "filters": {"category": cat, "keti": kt, "day_gz": day,
                        "trio": tr, "level": lv,
                        "need_partner": bool(need_partner),
                        "rank_keti": r_keti, "rank_trio": r_trio,
                        "rank_day": r_day, "rank_leishen": r_leishen},
            "count": len(out), "tally": tally,
            "results": [it for _, it in out]}
