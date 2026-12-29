#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毕法赋断课辅助：读易兑「袖中金」排盘文本，匹配《毕法赋》规则库。

用法：
    python3 bifa_check.py <排盘文本文件>
    python3 bifa_check.py <排盘文本文件> --json [--out 结果.json]
    python3 bifa_check.py <排盘文本文件>
    python3 bifa_check.py <排盘文本文件> --benming 壬戌 --xingnian 丙寅   # 命令行补年命/行年
    python3 bifa_check.py <排盘文本文件> --json [--out 结果.json]
    python3 bifa_check.py <排盘文本文件> --explain      # 显示逐条条件求值
    python3 bifa_check.py --selftest                    # 跑标定用例自检（5 课，含反例）

规则库默认取本文件同目录的 bifa_rules.json，可用 --rules 指定。
仅依赖 Python 标准库（3.8+）。
"""
import sys
import os
import json
import re
import argparse

# Windows 控制台/管道默认 GBK，注文含生僻字（如 䕶）会抛 UnicodeEncodeError。
# 统一按 UTF-8 输出；不支持的宿主（3.6 以前、被替换的 stdout）静默跳过。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

from pan import parse_file, detect_keti, liuqin          # noqa: E402
from engine import Engine                                # noqa: E402
from rules import load_rules, run_match                  # noqa: E402

ET = {"hits": "命中", "hints": "提示"}


def fmt_pan(pan):
    """课盘摘要（人读）。"""
    kind = pan.guiren_kind()
    lines = []
    lines.append("日课：%s日 %s时（%s占）　月将：%s　旬：%s旬，空%s" % (
        pan.gz["day"], pan.hour_zhi, kind, pan.yuejiang,
        pan.xunshou, "".join(pan.kong_day)))
    sk = []
    for e in pan.sk:
        sk.append("%s%s加%s" % (e.jiang or "", e.zhi, e.note))
    lines.append("四课：" + "｜".join(sk))
    sc = []
    for e in pan.sc:
        sc.append("%s%s（%s·遁%s·%s%s）" % (
            e.zhi, "", e.jiang or "?", e.dungan or "无",
            liuqin(pan.day_gan, e.zhi), "·空" if e.kong_day else ""))
    lines.append("三传：" + " → ".join(sc))
    tags = sorted(detect_keti(pan))
    lines.append("课体：软件「%s」；结构判定「%s」" % (
        "、".join(pan.keti) or "未标", "、".join(tags) or "常规"))
    lines.append("年命：%s" % (pan.benming or "未录"))
    if any("推定" in k for k in (pan.extra or {})):
        lines.append("数据：△ 年、月、占时为推定值（原书未载，仅天地盘偏移可靠），"
                     "年月神煞类判断已降为提示")
    return "\n".join(lines)


def render(pan, result, explain=False, rules=None):
    out = []
    out.append("═" * 46)
    out.append("毕法赋匹配 · 六壬课盘审定")
    out.append("═" * 46)
    out.append(fmt_pan(pan))
    if pan.warnings:
        out.append("\n【盘面校验提示】")
        for w in pan.warnings:
            out.append("  · " + w)
    else:
        out.append("盘面校验：通过")

    for key, title in (("hits", "命中"), ("hints", "提示")):
        items = result[key]
        out.append("\n── %s（%d）%s" % (title, len(items), "──" if items else " ── 无"))
        for it in items:
            out.append("第%d法　%s（%s）" % (it["id"], it["name"], it["name_simp"]))
            out.append("  原文：%s" % it.get("original", ""))
            if it.get("_evidence"):
                out.append("  依据：%s" % it["_evidence"])
            if it.get("_caveat"):
                out.append("  ⚠ %s" % it["_caveat"])
            if it.get("evidence_note"):
                out.append("  断语：%s" % it["evidence_note"])
            if it.get("annotation"):
                out.append("  原注：%s" % it["annotation"])
            out.append("  机判说明：%s" % it.get("machine_note", ""))

    if result["manual"]:
        out.append("\n── 待人工核（%d）──" % len(result["manual"]))
        for it in result["manual"]:
            reasons = "；".join(it.get("_manual_reasons") or [])
            out.append("第%d法　%s%s" % (it["id"], it["name"],
                                         ("（%s）" % reasons) if reasons else ""))
            note = (it.get("machine_note") or "").strip()
            if note:
                out.append("  说明：%s" % (note if len(note) <= 90 else note[:90] + "……"))
    return "\n".join(out)


def selftest(rules_path):
    # (排盘文件, 期望命中, 期望不命中)
    cases = [
        ("cases/case_20261014_xinyou.txt", {25, 32, 37}, set()),
        ("cases/case_20261019_bingyin.txt", {21, 63, 76, 79}, set()),
        ("cases/case_jiyingqian_xinhai08.txt", {10, 76}, set()),
        # 壬申日戌时占艺考：华盖覆日（原注正举「壬申日辰加壬为用」）/将逢内战/干支乘墓
        ("cases/anchors/case_20261025_renshen_yikao.txt", {59, 86, 88}, set()),
        # 反例：庚上卯空而初传戌，非斫轮正格，不得判第10法
        ("cases/huixuan/hx_500_庚戌亥辰.txt", set(), {10}),
    ]
    rules = load_rules(rules_path)
    ok_all = True
    for rel, expect, forbid in cases:
        path = os.path.join(HERE, rel)
        pan = parse_file(path)
        res = run_match(pan, rules, Engine)
        got = {it["id"] for it in res["hits"]}
        missing = sorted(expect - got)
        wrong = sorted(got & forbid)
        status = "✓" if not (missing or wrong) else "✗"
        tail = ""
        if missing or wrong:
            tail = " 缺:%s 误:%s" % (missing, wrong)
        elif not expect:
            tail = " 反例（应为空）"
        print("%s %s：命中%s（期望%s）%s" % (
            status, os.path.basename(rel), sorted(got), sorted(expect), tail))
        if missing or wrong:
            ok_all = False
    return 0 if ok_all else 1


def main():
    ap = argparse.ArgumentParser(description="毕法赋断课辅助")
    ap.add_argument("pan", nargs="?", help="易兑袖中金排盘文本文件")
    ap.add_argument("--rules", default=os.path.join(HERE, "bifa_rules.json"),
                    help="规则库 JSON 路径")
    ap.add_argument("--benming", help="本命（如 壬戌；也可只给地支 戌）")
    ap.add_argument("--xingnian", help="行年（如 丙寅；也可只给地支）")
    ap.add_argument("--event", help="占事（仅作记录，不参与机判）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--out", help="结果另存为文件")
    ap.add_argument("--explain", action="store_true", help="逐条显示判定细节")
    ap.add_argument("--selftest", action="store_true", help="用标准两课自检规则库")
    args = ap.parse_args()

    if not os.path.exists(args.rules):
        print("✗ 找不到规则库：%s" % args.rules, file=sys.stderr)
        return 2
    if args.selftest:
        return selftest(args.rules)
    if not args.pan:
        ap.print_help()
        return 2
    if not os.path.exists(args.pan):
        print("✗ 找不到排盘文件：%s" % args.pan, file=sys.stderr)
        return 2

    pan = parse_file(args.pan)
    # 命令行补充/覆盖年命、行年、占事
    if args.benming:
        v = args.benming.strip()
        if not re.fullmatch(r"[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]{1,2}", v):
            print("✗ 年命格式应为干支（如壬戌）或地支（如戌）：%s" % v, file=sys.stderr)
            return 2
        pan.benming = v
    if args.xingnian:
        v = args.xingnian.strip()
        if not re.fullmatch(r"[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]{1,2}", v):
            print("✗ 行年格式应为干支或地支：%s" % v, file=sys.stderr)
            return 2
        pan.xingnian = v
    if args.event:
        pan.event = args.event
    rules = load_rules(args.rules)
    result = run_match(pan, rules, Engine)

    payload = {
        "pan": {
            "day": pan.gz.get("day"), "hour": pan.gz.get("hour"),
            "day_gan": pan.day_gan, "day_zhi": pan.day_zhi,
            "hour_zhi": pan.hour_zhi, "month_zhi": pan.month_zhi,
            "year_zhi": pan.year_zhi, "yuejiang": pan.yuejiang,
            "xun": pan.xunshou, "kong_day": list(pan.kong_day),
            "kong_hour": list(pan.kong_hour),
            "guiren_kind": pan.guiren_kind(),
            "benming": pan.benming,
            "software_keti": pan.keti,
            "structural_keti": sorted(detect_keti(pan)),
            "sike": [{"name": e.name, "xia": e.note, "shang": e.zhi,
                      "jiang": e.jiang, "dungan": e.dungan} for e in pan.sk],
            "sanchuan": [{"name": e.name, "zhi": e.zhi, "jiang": e.jiang,
                          "dungan": e.dungan, "liuqin": liuqin(pan.day_gan, e.zhi),
                          "kong": e.kong_day} for e in pan.sc],
            "warnings": pan.warnings,
        },
        "hits": result["hits"],
        "hints": result["hints"],
        "manual": result["manual"],
    }

    if args.json:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        print(text)
        if args.out:
            open(args.out, "w", encoding="utf-8").write(text)
        return 0

    text = render(pan, result)
    print(text)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
