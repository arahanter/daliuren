# -*- coding: utf-8 -*-
"""规则库加载与匹配运行。"""
import json
import os

#: 依赖「年、月建、占时、月将」的规则。这些参数在《集应钤》重建课例里是推定值
#: （原书不载，只有天地盘偏移可靠），故这些规则在推定盘上不得按 auto 断言。
#: 清单由 `out/assumption_audit.json` 生成，改动规则库后需重跑该审计。
ASSUMED_DEP_RULE_IDS = {19, 20, 39, 60, 65, 71, 72, 89, 92}

CAVEAT_ASSUMED = "本盘年月/占时/月将为推定值，此行依赖的年月神煞不可靠，仅供参考"


def load_rules(path):
    """加载规则库文件（支持数组或 {rules:[...]} 两种格式）。"""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        rules = data.get("rules", [])
    else:
        rules = data
    rules = sorted(rules, key=lambda r: r.get("id", 0))
    return rules


def run_match(pan, rules, engine_cls):
    """在课盘上跑全部规则，返回 {hits, hints, manual, missing}。"""
    eng = engine_cls(pan)
    assumed = any("推定" in k for k in (pan.extra or {}))
    hits, hints, manual = [], [], []
    for r in rules:
        judge = r.get("judge", "manual")
        needs = r.get("needs") or []
        missing = [n for n in needs if n == "年命" and not pan.benming]
        if judge == "manual" or r.get("conditions") is None:
            item = dict(r)
            reasons = []
            if missing:
                reasons.append("缺" + "/".join(missing))
            meta_needs = [n for n in needs if n in ("占事", "身份")]
            if meta_needs:
                reasons.append("需" + "/".join(meta_needs))
            reasons.append("需人工判断")
            item["_manual_reasons"] = reasons
            manual.append(item)
            continue
        try:
            ok, ev = eng.eval(r["conditions"])
        except Exception as e:  # 规则错误不应中断整盘
            item = dict(r)
            item["_manual_reasons"] = ["规则求值异常：%s" % e]
            manual.append(item)
            continue
        if ok:
            item = dict(r)
            item["_evidence"] = ev
            caveat = assumed and r.get("id") in ASSUMED_DEP_RULE_IDS
            if caveat:
                item["_caveat"] = CAVEAT_ASSUMED
            if missing:
                item["_manual_reasons"] = ["缺年命，仅按日课部分命中，需补年命复核"]
                manual.append(item)
            elif judge == "auto" and not caveat:
                hits.append(item)
            else:
                hints.append(item)
        else:
            if missing:
                item = dict(r)
                item["_manual_reasons"] = ["缺年命"]
                manual.append(item)
    return {"hits": hits, "hints": hints, "manual": manual}
