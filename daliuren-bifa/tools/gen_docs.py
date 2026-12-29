# -*- coding: utf-8 -*-
"""生成文档：校勘说明、毕法赋百法拆解。

运行：
    python3 tools/gen_docs.py            # 生成校勘说明 + （若有规则库）拆解文档
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_meta():
    return json.load(open(os.path.join(ROOT, "data", "bifa_100.json"), encoding="utf-8"))


# ----------------------------- 校勘说明 -----------------------------

def gen_collation():
    meta = load_meta()
    lines = []
    lines.append("# 《毕法赋》百法底本校勘说明\n")
    lines.append("## 一、底本\n")
    lines.append("- 主底本：识典古籍《六壬大全》（题「钦定四库全书」本，影印 OCR）卷九「毕法赋上」、卷十「毕法赋下」")
    lines.append("- 网址：https://www.shidianguji.com/book/SK1599")
    lines.append("- 取文范围：一百句赋文 + 每法注文；注文全文见 `data/rules_source/`")
    lines.append("- 本机访问情况：维基文库、ctext 均不可达（连接超时/反爬），故未能取第二种独立底本对校；")
    lines.append("  改以**同书内部互校**为主要手段：一百句赋文与卷内各法标题逐条比对（同一刻本内两处写法往往一正一讹），")
    lines.append("  再参法义、通行法名定夺。凡仅据文义推定者，均在「校记」注明，标记为「待核」。\n")
    lines.append("## 二、校勘原则\n")
    lines.append("1. 异体/俗写字（禄/祿、炁/氣、尸/屍、弔/吊、巳/已、尅/克等）不视为异文，统一于法名时从通行字形；注文照录底本。")
    lines.append("2. 一百句与卷内标题不一致、且一方明显讹误者，取文义可通者，并在校记记录另一写法。")
    lines.append("3. 两说皆通、不能判定者，取通行法名，校记标「待核」，待日后取得第二底本再定。")
    lines.append("4. 注文中的 OCR 讹字不做径改，照录原文；规则库 `annotation` 字段亦照录，避免以意改古书。\n")
    changed = [x for x in meta if x["note"] and "同字異寫" not in x["note"] and "底本「禄」同" not in x["note"]]
    lines.append("## 三、一百句与卷内标题不一致条目（共 %d 条）\n" % len(changed))
    lines.append("| 法 | 定本 | 底本一百句 | 校记 |")
    lines.append("| --- | --- | --- | --- |")
    for x in changed:
        lines.append("| 第%d法 | %s | %s | %s |" % (
            x["id"], x["name"], x["original"], x["note"]))
    lines.append("\n## 四、异体字处理条目\n")
    lines.append("以下条目一百句与定本仅字形差异，不另列异文：第 7、8、20、41、56、62、67、69、72、85、90、92 法等（详见 `data/bifa_100.json` 的 `note` 字段）。\n")
    lines.append("## 五、仍待核条目\n")
    lines.append("因缺第二独立底本，下列各条虽有内证，仍标待核：第 52、60、65、66、84、99 法。")
    lines.append("若日后取得维基文库本或《四库全书》原文影像，应逐条复核。\n")
    lines.append("## 六、注文可信度\n")
    lines.append("注文为影印 OCR，存在少量讹字、缺字与断句错误（如「干乘墓虎」条下混入「虎鬼加干格」等）。")
    lines.append("规则库只从注文中摘录语义完整、可通读的句子；机判条件以注文明确规则为准，")
    lines.append("凡注文残缺、仅有日例而无可归纳条件者，降为 hint/manual 处理。\n")
    out = os.path.join(ROOT, "docs", "校勘说明.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print("✓", os.path.relpath(out, ROOT))


# ----------------------------- 条件转中文 -----------------------------

ENT = {
    "日干": "日干", "日支": "日支", "干上神": "干上神", "干阴神": "干阴神",
    "支上神": "支上神", "支阴神": "支阴神", "初传": "初传", "中传": "中传",
    "末传": "末传", "年命": "年命", "年命上神": "年命上神", "行年": "行年",
    "行年上神": "行年上神", "太岁": "太岁", "太岁上神": "太岁上神",
    "月将": "月将", "旬首": "旬首", "旬尾": "旬尾", "@": "当前项",
}
SETS = {"三传": "三传", "四课": "四课", "四课上神": "四课上神",
        "干支上神": "干支上神", "六处": "六处"}


def et(v):
    return ENT.get(v, SETS.get(v, v))


def cond_text(node):
    if not isinstance(node, dict):
        return "?"
    if "all" in node:
        return "且".join(cond_text(x) for x in node["all"])
    if "any" in node:
        return "或".join("（%s）" % cond_text(x) for x in node["any"])
    if "not" in node:
        return "非（%s）" % cond_text(node["not"])
    p = node.get("p")
    a = node.get("args", {})
    if p == "gan_in":
        return "日干为" + "/".join(a.get("gans", []))
    if p == "zhi_in":
        return "%s为%s" % (et(a.get("target")), "/".join(a.get("in", [])))
    if p == "liuqin":
        return "%s为%s" % (et(a.get("target")), "/".join(a.get("in", [])))
    if p == "jiang":
        return "%s乘%s" % (et(a.get("target")), "/".join(a.get("in", [])))
    if p == "dungan":
        return "%s遁干为%s" % (et(a.get("target")), "/".join(a.get("in", [])))
    if p == "kong":
        return "%s%s空" % (et(a.get("target")), {"日": "旬", "时": "时", "任一": ""}.get(a.get("kind", "日"), ""))
    if p == "same":
        return "%s与%s同支" % (et(a.get("a")), et(a.get("b")))
    if p == "wx":
        return "%s五行%s%s" % (et(a.get("a")), a.get("op"), et(a.get("b")))
    if p == "zhi":
        return "%s与%s相%s" % (et(a.get("a")), et(a.get("b")), a.get("op"))
    if p == "stage":
        return "%s为%s之%s" % (et(a.get("target")), et(a.get("base")), "/".join(a.get("in", [])))
    if p == "month":
        return "%s于月令%s" % (et(a.get("target")), "/".join(a.get("in", [])))
    if p == "shensha":
        nm = a.get("name")
        nm = "/".join(nm) if isinstance(nm, list) else nm
        return "%s为%s" % (et(a.get("target")), nm)
    if p == "on_dipan":
        return "%s加地盘%s" % (et(a.get("target")), a.get("dipan"))
    if p == "structural":
        return "课体含%s" % a.get("kind")
    if p == "keti":
        return "课体含%s" % "/".join(a.get("in", []))
    if p in ("all_of", "any_of", "none_of"):
        head = {"all_of": "全部", "any_of": "任一", "none_of": "无一"}[p]
        return "%s中%s满足：%s" % (SETS.get(a.get("target"), a.get("target")), head, cond_text(a.get("cond")))
    if p == "count_of":
        n = a.get("gte", a.get("eq", a.get("lte", "?")))
        return "%s中满足「%s」者≥%s" % (SETS.get(a.get("target"), a.get("target")), cond_text(a.get("cond")), n)
    if p == "dipan_rel":
        return "%s所临地盘在%s%s%s位" % (
            et(a.get("target")), et(a.get("base")),
            {"前": "前（顺）", "后": "后（逆）"}.get(a.get("dir"), ""),
            "/".join(str(s) for s in a.get("steps", [1])))
    if p == "jiaoche":
        return "交车%s（日支—干上神、干寄—支上神俱%s）" % (a.get("kind"), a.get("kind"))
    if p == "tri_chain":
        return "三传%s日干" % a.get("kind")
    if p == "sanhe_sc":
        return "三传成三合局" + ("（%s局）" % a["wx"] if a.get("wx") else "")
    if p == "liuru":
        return "三传%s茹" % ("连" if a.get("dir") == "连" else "退")
    if p == "sanxing":
        return "%s构成三刑" % et(a.get("target"))
    if p == "xing_pairs":
        return "%s中有成对相刑" % et(a.get("target"))
    if p == "has_jiang":
        return "%s见%s" % (SETS.get(a.get("target", "三传")), "/".join(a.get("in", [])))
    if p == "jiangs_all":
        return "%s全乘%s" % (SETS.get(a.get("target")), "/".join(a.get("in", [])))
    if p == "custom":
        return "自定义谓词 %s" % a.get("name")
    if p == "dipan_wx":
        t, op = et(a.get("target")), a.get("op")
        return {"克": "%s受所临地盘克" % t, "生": "所临地盘生%s" % t,
                "同": "%s与所临地盘同五行" % t}.get(op, "%s所临地盘%s" % (t, op))
    if p == "guiben":
        t, op = et(a.get("target")), a.get("op")
        return {"克": "%s归本宫受上神克" % t, "生": "%s归本宫得上神生" % t,
                "同": "%s归本宫与上神同五行" % t}.get(op, "%s归本宫%s" % (t, op))
    return "%s(%s)" % (p, a)


# ----------------------------- 拆解文档 -----------------------------

def gen_breakdown():
    rules_path = os.path.join(ROOT, "bifa_rules.json")
    if not os.path.exists(rules_path):
        print("· 尚无 bifa_rules.json，跳过拆解文档")
        return
    data = json.load(open(rules_path, encoding="utf-8"))
    rules = data.get("rules", data) if isinstance(data, dict) else data
    lines = []
    lines.append("# 《毕法赋》百法拆解\n")
    lines.append("> 原文、注文出识典古籍《六壬大全》（钦定四库全书本影印 OCR）卷九、卷十；")
    lines.append("> 白话、机判条件为本规则库所加。校勘见《校勘说明》。\n")
    lines.append("## 总表\n")
    lines.append("| 法 | 原文 | 机判 | 类别 | 白话要点 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for r in rules:
        plain = (r.get("plain") or "").replace("\n", " ")
        if len(plain) > 60:
            plain = plain[:60] + "……"
        lines.append("| %d | %s | %s | %s | %s |" % (
            r["id"], r.get("original", ""), r.get("judge", ""),
            "/".join(r.get("category", [])), plain))
    lines.append("\n---\n")
    for r in rules:
        lines.append("## 第%d法　%s（%s）\n" % (r["id"], r["name"], r["name_simp"]))
        lines.append("- **原文**：%s" % r.get("original", ""))
        lines.append("- **机判等级**：`%s`%s" % (r.get("judge", ""),
                     "　（需：%s）" % "/".join(r.get("needs", [])) if r.get("needs") else ""))
        lines.append("- **白话**：%s" % r.get("plain", ""))
        lines.append("- **条件**：%s" % (cond_text(r["conditions"]) if r.get("conditions") else "（人工判断）"))
        if r.get("subcases"):
            for sc in r["subcases"]:
                lines.append("  - 子格「%s」：%s　→ %s" % (
                    sc.get("name", ""), cond_text(sc.get("conditions", {})), sc.get("meaning", "")))
        lines.append("- **命中断语**：%s" % r.get("evidence_note", ""))
        lines.append("- **原注摘录**：%s" % r.get("annotation", ""))
        lines.append("- **机判说明**：%s\n" % r.get("machine_note", ""))
    out = os.path.join(ROOT, "docs", "毕法赋百法拆解.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print("✓", os.path.relpath(out, ROOT), "（%d 法）" % len(rules))


if __name__ == "__main__":
    gen_collation()
    gen_breakdown()
