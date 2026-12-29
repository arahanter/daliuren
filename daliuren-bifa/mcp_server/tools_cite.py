# -*- coding: utf-8 -*-
"""书库引证与课体查询工具。

引证纪律（V10.3 铁律）：只引书库原文，必带书名与行号；[A] 级为原典、[C] 级为
今人著作（只作旁证，不得当依据）；单条引文展示 ≤200 字，超长标「原文至此」。
"""
from __future__ import annotations

import difflib
import os

import core

TIER_NOTE = {
    "A": "原典（可作依据）",
    "B": "今人整理/点校（辅助）",
    "C": "今人著作（只作旁证，不得当依据）",
    "D": "工具书/其他（只作旁证）",
}


def _row_json(r, limit: int = core.QUOTE_LIMIT) -> dict:
    q, cut = core.truncate_quote(r["text"], limit)
    return {
        "book": r["book"], "tier": r["tier"],
        "tier_note": TIER_NOTE.get(r["tier"], ""),
        "volume": r["volume"], "heading": r["heading"],
        "lesson": r["lesson"], "case": r["ccase"],
        "lines": "%s-%s" % (r["line_start"], r["line_end"]),
        "line_start": r["line_start"],
        "quote": q, "truncated": cut,
        "quote_note": "原文至此（单条引文上限 %d 字）" % limit if cut else "",
    }


def cite_book(query: str, book: str = "", tier: str = "", top: int = 5,
              max_quote: int = core.QUOTE_LIMIT) -> dict:
    """在古籍书库（21 种，25,784 段，FTS5 索引）里检索原文。

    query 支持 2 字词（如「涉害」「玄胎」），多词用空格（按 bigram 检索）。
    book 书名过滤（如「六壬大全」「大六壬集应钤」「壬占汇选」）；tier 过滤
    A=原典 / B=今人整理 / C=今人著作。返回每条的**书名 + 行号**，这是引证的
    唯一凭据：行号必须原样写进答案，不得改写原文、不得编造行号。
    """
    q = (query or "").strip()
    if not q:
        return core._err("query 不能为空", "示例：cite_book(query='涉害', book='六壬大全')")
    try:
        rows = core.cite_mod().search(q, book=book or None,
                                      tier=tier or None,
                                      top=max(1, min(int(top or 5), 50)))
    except Exception as e:
        return core._err("检索失败：%s: %s" % (type(e).__name__, e),
                         "确认 library/index.sqlite 存在；否则先跑 library/build_library.py")
    if not rows:
        return {"ok": True, "query": q, "count": 0, "results": [],
                "note": "书库无命中。可换繁体/异体字或更短的关键词，"
                        "也可以改用 keti_lookup 查课体别名。"}
    return {"ok": True, "query": q, "count": len(rows),
            "results": [_row_json(r, max_quote) for r in rows],
            "discipline": "引原文必带书名+行号；[C] 级只作旁证；不得把摘句当全文"}


def _keti_suggestions(name: str, pool: list[str], n: int = 5) -> list[str]:
    return difflib.get_close_matches(name, pool, n=n, cutoff=0.3)


def keti_lookup(name: str, with_cases: int = 5) -> dict:
    """查一个课体：别名归一、是否已入机判、原文出处、同类占例。

    返回 dep 分级（structural=结构可判 / alias=名异实同 / shensha=神煞格 /
    needs_month=需月建 / quyong=取用细则 / needs_nianming=需年命 /
    needs_hour=需占时）、累计实例数、是否已实现、原文行号，以及索引里
    同课体的占例（可选）。若课体未入机判，明确标「依原文人工核」，不得
    凭名字硬断。
    """
    raw = (name or "").strip()
    if not raw:
        return core._err("name 不能为空", "示例：keti_lookup(name='斫轮')")
    canon = core.normalise_keti(raw)
    dep = core.keti_dep()
    impl = core.implemented_keti()
    known = canon in dep or raw in dep
    key = canon if canon in dep else raw

    if not known:
        pool = list(dep.keys())
        return {"ok": True, "query": raw, "normalized": canon, "known": False,
                "suggestions": _keti_suggestions(raw, pool),
                "note": "不在数据表 37 个课体内。若确有此课体，说明书库未收或"
                        "名称不同，请用 cite_book 查原文，不得凭印象断。"}

    info = dep.get(key) or {}
    cites = []
    cd = core.keti_cites()
    for c in (cd.get(key) or {}).get("cites", [])[:4]:
        q, cut = core.truncate_quote(c.get("text", ""), core.QUOTE_LIMIT)
        cites.append({"book": c.get("book", "六壬大全"),
                      "lines": str(c.get("line", "")),
                      "line_start": c.get("line", 0),
                      "quote": q, "truncated": cut})
    if not cites:
        try:
            rows = core.cite_mod().search(key, book="六壬大全", top=2)
            cites = [{"book": r["book"], "lines": "%s-%s" % (r["line_start"], r["line_end"]),
                      "line_start": r["line_start"],
                      "quote": core.truncate_quote(r["text"])[0],
                      "truncated": core.truncate_quote(r["text"])[1]}
                     for r in rows]
        except Exception:
            cites = []

    cases = []
    case_total = 0
    if with_cases:
        try:
            rows = core.yin_index().get("rows") or []
            matched = []
            for r in rows:
                ks = r.get("keti") or []
                if r.get("level") in ("未定类",):
                    continue
                if any(core.normalise_keti(k) == key for k in ks):
                    matched.append(r)
            case_total = len(matched)
            lim = max(1, int(with_cases))
            for r in matched[:lim]:
                cases.append({"case": r.get("case"), "line": r.get("line"),
                              "day": r.get("day"), "category": r.get("category"),
                              "level": r.get("level"),
                              "trio": r.get("trio")})
        except Exception:
            cases = []

    return {"ok": True, "query": raw, "normalized": canon, "known": True,
            "dep": info.get("dep"), "count": info.get("count"),
            "why": info.get("why"), "implemented": key in impl,
            "implemented_note": ("已入机判，可由排盘自动打出"
                                 if key in impl else
                                 "未入机判：只能依原文人工核，不得对号入座"),
            "cites": cites, "cases": cases,
            "cases_returned": len(cases), "case_total": case_total}


def library_status(detail: bool = False) -> dict:
    """服务自检与数据版本：能连上就说明 stdio 通道正常。

    返回模式（pack/repo）、数据根、书库索引大小、规则库与提示词 sha256、
    索引占类数、书传核对分布、工具清单。detail=True 时附各数据文件的时间戳。
    """
    try:
        st = core.status()
    except Exception as e:
        return core._err("自检失败：%s: %s" % (type(e).__name__, e))
    if detail:
        files = {}
        for rel in ("bifa_rules.json", "data/keti_dep.json",
                    "out/yin_index.json", "out/huixuan_index.json",
                    "library/index.sqlite", "prompt/V10.3.md", "PACK.json"):
            p = os.path.join(core.root(), rel)
            files[rel] = {"exists": os.path.exists(p),
                          "bytes": os.path.getsize(p) if os.path.exists(p) else 0,
                          "mtime": (int(os.path.getmtime(p))
                                    if os.path.exists(p) else 0)}
        st["files"] = files
    return {"ok": True, **st}
