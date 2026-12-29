# -*- coding: utf-8 -*-
"""一键入口（compose）：把「读人设 → 起盘 → 机判 → 引证 → 取案」固化成一次调用。

为什么要有它
------------
把「正确的调用顺序」从提示词里的嘱咐变成绕不过去的约束：

* **防漏跑**：模型可以忘记跑 `bifa_check.py`，但只要它调了 `duanke`（CLI 或 MCP），
  机判就一定在结果里；漏跑从「常见事故」变成「要主动不做才会发生」。
* **坑埋在管它的层**：推定年月降级由 `rules.py` 管、未定类不进引证池由
  `tools_zhanli.py` 管，本模块**不做第二套规则**，只串联并把这些事实抬到
  `warnings` 里，让模型没有机会忽略。
* **一份实现两处调用**：CLI `duanke.py` 与 MCP 工具 `duanke` 都调用本函数，
  输出是同一份 JSON 契约，可 diff、可批量核课。

输出契约（`schema = daliuren.compose/2`）::

    ok, schema, input, plate, keti{labels,ke_type,quchuan,...}, rules{...},
    citations[], citations_found, zhanli{...}, warnings[], digest, next_steps[], vintage

（v2 相对 v1 的新增：keti.quchuan 九宗门取传/复核；citations 走预建《大全》法号行号表
（100/100 覆盖，不再因底本异文漏 13%）；zhanli 带三比 compare/can_cite 与打分排序；
digest 摘要（供回答里贴，省 token）；未知/缺失占类的建议与 warning；`when` 公历时间起盘。）

纪律：`hits` 可引；`hints` 只作参考；`manual` 必须人工核；引证只用 `citations`
里的「书名 + 行号」；占例只用 `zhanli.cases`，且三比占两项才可引、孤证不作定断。
"""
from __future__ import annotations

import os
import re

import core
import tools_cite
import tools_pan
import tools_zhanli

SCHEMA = "daliuren.compose/2"

NEXT_STEPS = [
    "1. 先读 V10.3 人设（资源 daliuren://prompt/v10.3，或包内 prompt/V10.3.md）。",
    "2. 盘面、课体、机判、引证、占例已在本 JSON 内，不要再用记忆替代工具结果。",
    "3. hits 可引；hints 只作参考；manual 必须按原文人工核，不得当结论。",
    "4. 引原文只引 citations 里的「书名 + 行号」，单条 ≤200 字，不得改写。",
    "5. 占例只取 zhanli.cases（已按三比打分；compare/can_cite 可参考），三比占两项才可引。",
    "6. 断语分「依原文可判 / 需人工核 / 不确定」三层，缺依据就说缺。",
]

# 占事关键词 → 21 类占类（只作建议，须用户确认；按 21 类正名）
CATEGORY_HINTS = [
    ("科名", ["高考", "中考", "考研", "艺考", "考试", "升学", "考公", "科举", "学业", "文凭", "录取", "上岸", "复试", "面试"]),
    ("疾病", ["病", "手术", "住院", "痊愈", "医", "健康", "体检", "康复"]),
    ("求财", ["求财", "财运", "赚钱", "生意", "投资", "买卖", "营利", "借贷", "回款", "收益"]),
    ("官讼", ["官司", "诉讼", "打官司", "纠纷", "仲裁", "法院", "律师", "判"]),
    ("官爵", ["升迁", "升职", "调动", "任命", "提拔", "仕途", "官职", "公职", "转正"]),
    ("婚姻", ["婚姻", "结婚", "对象", "恋爱", "感情", "相亲", "姻缘", "离婚", "复合"]),
    ("田宅", ["买房", "房屋", "房宅", "房地产", "租房", "搬家", "装修", "店铺", "宅"]),
    ("胎产", ["怀孕", "胎", "分娩", "生产", "孕", "备孕"]),
    ("行人", ["行人", "归来", "回来", "归期", "外出的人", "人在哪", "到哪了"]),
    ("出行", ["出行", "出门", "出差", "旅行", "远行", "旅程"]),
    ("天时", ["天气", "下雨", "晴", "旱", "涝", "气象"]),
    ("盗贼", ["盗", "失窃", "小偷", "丢东西", "被盗", "失物"]),
    ("逃亡", ["逃亡", "逃走", "跑路", "潜逃"]),
    ("兵战", ["兵战", "战争", "打仗", "竞标", "投标", "比赛", "对抗", "竞争"]),
    ("射覆", ["射覆", "猜物", "藏物", "何物"]),
    ("寻人", ["寻人", "找人", "走失", "失踪", "下落"]),
    ("终身", ["终身", "一生", "命运", "格局", "前程", "命格"]),
    ("流年", ["流年", "运势", "年运", "本年运势"]),
    ("来意", ["来意", "测来意", "想问什么"]),
    ("谒见", ["谒见", "拜访", "面见", "见领导", "会谈"]),
    ("占梦", ["解梦", "占梦", "梦境", "做梦"]),
]

_TRAIL = "。，、；：！？·…　 \t\r\n"


def suggest_category(question: str) -> tuple[str, str]:
    """占事关键词 → (占类正名, 命中词)；无命中返回 ("", "")。只作建议。"""
    q = question or ""
    best = ("", "")
    for cat, words in CATEGORY_HINTS:
        for w in words:
            if w and w in q:
                # 取最长命中词，避免「病」抢在「病情」等更具体词之前
                if len(w) > len(best[1]):
                    best = (cat, w)
    return best


def _cite_query(rule: dict) -> str:
    """从法条原文取一个可检索的短句（FTS 回退查证用）。"""
    raw = re.sub(r"\s+", "", rule.get("original") or "")
    raw = raw.strip(_TRAIL)
    if len(raw) >= 4:
        return raw[:8]
    return (rule.get("name_simp") or raw or "").strip()


def _rule_brief(it: dict) -> dict:
    return {
        "id": it.get("id"),
        "name": it.get("name_simp") or it.get("name"),
        "judge": it.get("judge"),
        "evidence": it.get("evidence"),
        "note": it.get("note"),
        "caveat": it.get("caveat"),
    }


def _cite_for_rule(it: dict, lines_map: dict) -> dict:
    """一条命中的引证：先用预建「法号→《大全》行号」表（100/100），
    查不到再回退到 FTS 检索（旧路，容忍个别异文）。"""
    rid = it.get("id")
    item = {"rule_id": rid, "query": _cite_query(it)}
    pre = lines_map.get(str(rid))
    if pre and pre.get("lines") and pre.get("quote"):
        item.update({
            "found": True, "book": pre.get("book") or "六壬大全",
            "volume": pre.get("volume"), "lines": pre.get("lines"),
            "quote": pre["quote"], "source": "bifa_lines",
        })
        if pre.get("truncated"):
            item["quote_note"] = "原文至此（单条引文上限 %d 字）" % core.QUOTE_LIMIT
        return item
    try:
        got = tools_cite.cite_book(item["query"], book="六壬大全", tier="A", top=1)
        if got.get("ok") and got.get("results"):
            r0 = got["results"][0]
            item.update({"found": True, "book": r0["book"], "volume": r0.get("volume"),
                         "lines": r0["lines"], "quote": r0["quote"], "source": "cite_book"})
        else:
            item.update({"found": False,
                         "note": "《六壬大全》未检得该句，引用前须人工核"})
    except Exception as e:  # 引证失败不影响主流程
        item.update({"found": False, "note": "检索失败：%s" % type(e).__name__})
    return item


def _build_digest(res: dict) -> str:
    """回答里可直接贴的短摘要（比整份 JSON 省很多 token，字段都可回查原 JSON）。"""
    p = res.get("plate") or {}
    out = []
    out.append("盘面｜%s日 %s时 月将%s 日空%s 课体%s" % (
        p.get("day"), p.get("hour_zhi"), p.get("yuejiang"),
        "".join(p.get("kong_day") or []),
        "/".join((res.get("keti") or {}).get("labels") or []) or "—"))
    qc = (res.get("keti") or {}).get("quchuan")
    if qc:
        out.append("取传｜九宗门推得：%s；与盘面三传%s" % (
            qc.get("men"), "一致" if qc.get("match") else "不一致（以盘面为准）"))
    r = res.get("rules") or {}
    out.append("命中(%d)｜%s" % (len(r.get("hits") or []), "；".join(
        "第%s法 %s%s" % (h.get("id"), h.get("name"),
                         (" — " + (h.get("evidence") or "")[:48]) if h.get("evidence") else "")
        for h in r.get("hits") or []) or "无"))
    out.append("提示(%d)｜%s" % (len(r.get("hints") or []), "；".join(
        "第%s法 %s" % (h.get("id"), h.get("name")) for h in r.get("hints") or []) or "无"))
    out.append("待人工核(%d)｜%s" % (len(r.get("manual") or []), "、".join(
        "第%s法" % m.get("id") for m in r.get("manual") or []) or "无"))
    cs = [c for c in res.get("citations") or [] if c.get("found")]
    out.append("引证｜" + ("；".join("《%s》%sL%s" % (c.get("book"), (c.get("volume") or ""),
                                                   c.get("lines")) for c in cs) or "无"))
    zl = res.get("zhanli") or {}
    if zl.get("cases"):
        out.append("占例｜" + "；".join(
            "%s（%s，L%s%s）" % (c.get("case"), c.get("level"), c.get("line"),
                                 "，三比过可引" if c.get("can_cite") else "")
            for c in zl.get("cases")))
    if res.get("warnings"):
        out.append("warnings｜" + " ／ ".join(res["warnings"]))
    return "\n".join(out)


def compose(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
            year_zhi: str = "", month_zhi: str = "",
            benming: str = "", xingnian: str = "",
            event: str = "", case_text: str = "",
            question: str = "", category: str = "",
            top_cases: int = 3, top_cites: int = 5,
            when: str = "") -> dict:
    """一次调用返回断课所需的全部机器结果（盘面/课体/机判/引证/占例/纪律）。

    传参同 `paipan`：参数起盘（day_gz + hour_zhi + yuejiang，年月可省；年月省则按子
    推定并降级 9 条依赖规则）、`case_text` 贴完整「袖中金」排盘原文、或 `when`
    给公历时间（如 "2026-10-25 19:14"，推算起盘参数——**非排盘软件**，须核对）。
    另可给 `question`（占事）、`category`（21 类占类正名，用于取同类占例）。
    返回 JSON 契约见模块 docstring；`warnings` 是必须遵守的纪律提醒；
    `digest` 是可直接在回答里贴的短摘要。
    """
    q = (question or event or "").strip()
    built = core.build(day_gz, hour_zhi, yuejiang, year_zhi, month_zhi,
                       benming, xingnian, event, case_text, when=when or None)
    if not built.get("ok"):
        return built
    p, tags = built["pan"], built["tags"]
    pan = core.pan_dict(p, tags)
    judged = core.judge(p)
    from_time = built.get("from_time") or None

    try:
        ke_type = core._mod("pan").classify_ke(p)
    except Exception:
        ke_type = ""
    dep = core.keti_dep()
    impl = core.implemented_keti()
    # 只把「登记过的课体」判为未入机判；子标签（斩关发用等）不在此列
    unimplemented = [t for t in tags if t in dep and t not in impl]

    hits = judged["hits"]
    hints = judged["hints"]
    manual = judged["manual"]

    # 九宗门取传（引擎推得；参数起盘时即软件三传本身，case_text 时是复核结果）
    derived = built.get("derived") or None
    quchuan = None
    if derived:
        quchuan = {"men": derived.get("men"),
                   "derived": [derived.get("chu"), derived.get("zhong"), derived.get("mo")],
                   "match": bool(derived.get("match"))}

    lines_map = core.bifa_lines()
    citations = [_cite_for_rule(it, lines_map)
                 for it in hits[:max(0, min(int(5 if top_cites is None else top_cites), 10))]]

    warnings: list[str] = []
    ft_used = list((from_time or {}).get("used") or [])
    if when and case_text:
        warnings.append("已给 case_text（排盘原文），when=%s 被忽略——以排盘原文为准" % when)
    if from_time and ft_used:
        # 只报「真正来自公历时间推算」的字段（调用方显式给的那几项不算）
        bits = []
        if "day" in ft_used:
            bits.append("日 %s" % pan.get("day"))
        if "hour" in ft_used:
            bits.append("时 %s" % pan.get("hour_zhi"))
        if "yuejiang" in ft_used:
            bits.append("月将 %s" % pan.get("yuejiang"))
        if "year" in ft_used:
            bits.append("%s年" % pan.get("year_zhi"))
        if "month" in ft_used:
            bits.append("%s月" % pan.get("month_zhi"))
        warnings.append(
            "起盘参数中 %s 由公历时间推算（%s；非排盘软件输出，交节交接前后 ±1 天请与排盘软件核对；"
            "行年/本命仍需自报）" % ("、".join(bits), from_time.get("when")))
        if from_time.get("time_defaulted") and "hour" in ft_used:
            warnings.append("未给占时钟点，已按 12:00 午时计；请补钟点后重跑")
    elif from_time and when:
        warnings.append("起盘参数已由调用方给全，when=%s 未参与起盘（要按时间起盘请只传 when）"
                        % when)
    if built["assumed"]:
        warnings.append("未提供%s，已按「子」推定；依赖年月的规则（第 19/20/39/60/"
                        "65/71/72/89/92 法）已自动降为提示，不得当命中引用"
                        % "、".join(built["assumed"]))
    warnings.append("hints（%d 条）只作参考，manual（%d 条）必须人工核；"
                    "只有 hits（%d 条）可引" % (len(hints), len(manual), len(hits)))
    caveats = [str(it.get("id")) for it in hits if it.get("caveat")]
    if caveats:
        warnings.append("命中中第 %s 法带 caveat（依赖推定/年命等），引用时须写明前提"
                        % "/".join(caveats))
    miss = [str(c["rule_id"]) for c in citations if not c.get("found")]
    if miss:
        warnings.append("第 %s 法的原文行号未检得，引用前请用 cite_book 人工核"
                        % "/".join(miss))
    if unimplemented:
        warnings.append("课体 %s 未入机判，只能「依原文人工核」，不得凭名字硬断"
                        % "、".join(unimplemented))
    if quchuan and not quchuan.get("match"):
        warnings.append(
            "九宗门推得三传 %s 与盘面三传 %s 不一致——以盘面（软件）三传为准，"
            "须在断语里说明取传差异（多解课或涉害/伏吟等细则不同）"
            % ("".join(quchuan.get("derived") or []),
               "".join(x.get("zhi") for x in pan.get("san_chuan") or [])))

    # 占类：校验 / 建议
    cat = (category or "").strip()
    sug_cat, sug_word = suggest_category(q)
    if cat and cat not in tools_zhanli.CATS:
        warnings.append(
            "占类「%s」不是 21 类正名，故未取占例；合法占类：%s%s"
            % (cat, "、".join(tools_zhanli.CATS),
               ("；依占事建议用「%s」" % sug_cat) if sug_cat else ""))
    elif not cat and sug_cat:
        warnings.append(
            "未给占类，未取占例；依占事「%s」建议占类：%s（命中词「%s」）——确认后带 category 重跑"
            % (q[:24], sug_cat, sug_word))

    zhanli: dict = {"requested": bool(cat and cat in tools_zhanli.CATS)}
    if cat and not zhanli["requested"]:
        zhanli["error"] = "未知占类 %r（不在 21 类正名内）" % cat
    if zhanli["requested"]:
        trio = "".join(x.get("zhi") or "" for x in pan.get("san_chuan") or [])
        found = tools_zhanli.zhanli_find(
            category=cat, limit=max(1, min(int(3 if top_cases is None else top_cases), 10)),
            rank_keti=",".join(tags), rank_trio=trio, rank_day=pan.get("day") or "")
        if not found.get("ok"):
            zhanli["error"] = found.get("error")
            zhanli["hint"] = found.get("hint")
        else:
            cases = found["results"]
            zhanli.update({"category": cat, "tally": found["tally"],
                           "ranked": found.get("ranked", False), "cases": cases})
            if not cases:
                warnings.append("占类「%s」无可引占例：不得用别的占类凑数" % cat)
            else:
                diff = [c["case"] for c in cases if c.get("trio_verify") == "diff"]
                if diff:
                    warnings.append("占例 %s 书载三传与推盘不符（trio_verify=diff），"
                                    "不得拿它凑三比" % "、".join(diff))
                unverified = [c["case"] for c in cases
                              if c.get("trio_verify") not in ("agree", "diff")]
                if unverified:
                    warnings.append("占例 %s 书载三传不全，三比只依推盘，"
                                    "不得把书中残文当依据" % "、".join(unverified))
                weak = [c["case"] for c in cases if c.get("level") != "主库"]
                if weak:
                    warnings.append("占例 %s 非主库（孤证/旁证），引时须声明、不作定断"
                                    % "、".join(weak))
                none_cite = [c["case"] for c in cases if c.get("can_cite") is False]
                if none_cite:
                    warnings.append("占例 %s 三比可计项不足两项（compare 可比；absent/diff 的三传不计），只能述不能断"
                                    % "、".join(none_cite))
    elif not cat:
        warnings.append("未给 category，故未取占例；要引同类案请补 21 类之一的占类名")

    vin = core.vintage()
    vintage = {"compose": SCHEMA,
               "rules_sha256": core.sha256_file(
                   os.path.join(core.root(), "bifa_rules.json")),
               "prompt_sha256": core.sha256_file(core.prompt_path())}
    for k in ("mode", "pack", "built_at"):
        if k in vin:
            vintage[k] = vin[k]

    res = {
        "ok": True,
        "schema": SCHEMA,
        "input": {"day": pan.get("day"), "hour_zhi": pan.get("hour_zhi"),
                  "yuejiang": pan.get("yuejiang"), "year_zhi": pan.get("year_zhi"),
                  "month_zhi": pan.get("month_zhi"), "benming": pan.get("benming"),
                  "xingnian": pan.get("xingnian"), "question": q,
                  "category": cat, "assumed": built["assumed"],
                  "when": (((from_time or {}).get("when") or "") if ft_used else "")},
        "plate": pan,
        "keti": {"labels": tags, "ke_type": ke_type,
                 "quchuan": quchuan,
                 "unimplemented": unimplemented,
                 "implemented_count": len([t for t in tags if t not in unimplemented])},
        "rules": {"hits": [_rule_brief(i) for i in hits],
                  "hints": [{"id": i["id"], "name": i["name"], "evidence": i["evidence"]}
                            for i in hints],
                  "manual": [{"id": i["id"], "name": i["name"],
                              "reasons": i.get("reasons")} for i in manual],
                  "counts": judged["counts"]},
        "citations": citations,
        "citations_found": len([c for c in citations if c.get("found")]),
        "zhanli": zhanli,
        "warnings": warnings,
        "next_steps": NEXT_STEPS,
        "vintage": vintage,
    }
    if from_time:
        res["from_time"] = from_time
    res["digest"] = _build_digest(res)
    return res
