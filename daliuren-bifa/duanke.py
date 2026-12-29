#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键入口（CLI）：一次调用拿到盘面 / 课体 / 一百法机判 / 原文引证 / 同类占例。

与 MCP 工具 `duanke` 调用**同一个函数**（`mcp_server/compose.py::compose`），
输出同一份 JSON 契约（`schema = daliuren.compose/2`，含 `digest` 短摘要、
`keti.quchuan` 九宗门复核、`zhanli.cases[].compare/can_cite` 三比、占类建议与 warnings）。
CLI 与 MCP 不一致属于缺陷，闸门 G23 会卡住。

用法
----
    # 1) 贴整段「袖中金」排盘原文（最稳，与 bifa_check.py 同一解析器）
    python duanke.py --case cases/anchors/case_20261025_renshen_yikao.txt \
        --question "占女儿艺术高考" --category 科名

    # 2) 参数起盘
    python duanke.py --day 壬申 --hour 戌 --yuejiang 卯 --year 午 --month 戌 \
        --benming 戊子 --xingnian 甲子 --question "占女儿艺术高考" --category 科名

    # 2b) 只给公历时间（推算日干支/时支/月将/月建/年支；非排盘软件，须核对）
    python duanke.py --when "2026-10-25 19:14" --question "占女儿艺术高考" --category 科名

    # 3) 落盘
    python duanke.py --case ... --out out/duanke.json

    # 4) 只看摘要（省略 plate 明细，保留 digest 等；真要省 token 请直接贴 digest）
    python duanke.py --case ... --compact

纪律：hits 可引、hints 只作参考、manual 必须人工核；引证只用 citations 里的
「书名 + 行号」；占例只用 zhanli.cases，三比占两项才可引，孤证不作定断。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))

import compose as compose_mod  # noqa: E402

COMPACT_KEYS = ("ok", "schema", "input", "keti", "rules", "citations",
                "zhanli", "warnings", "next_steps", "digest")


def _read_case(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="大六壬 V10.3 一键入口：盘面+课体+机判+引证+占例",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：python duanke.py --case cases/anchors/case_20261025_renshen_yikao.txt "
               "--question 占女儿艺术高考 --category 科名")
    ap.add_argument("--case", default="", help="排盘原文文件（袖中金格式）")
    ap.add_argument("--day", default="", help="日干支，如 壬申")
    ap.add_argument("--hour", default="", help="占时地支，如 戌")
    ap.add_argument("--yuejiang", default="", help="月将，如 卯")
    ap.add_argument("--year", default="", help="年支（可省，省则按子推定）")
    ap.add_argument("--month", default="", help="月建（可省，省则按子推定）")
    ap.add_argument("--benming", default="", help="本命，如 戊子")
    ap.add_argument("--xingnian", default="", help="行年，如 甲子")
    ap.add_argument("--when", default="",
                    help="公历时间（如 2026-10-25 19:14）→ 推算日干支/时支/月将/月建/年支"
                         "（推算值，非排盘软件，须核对）")
    ap.add_argument("--event", default="", help="占事（同 --question）")
    ap.add_argument("--question", default="", help="占事，如 占女儿艺术高考")
    ap.add_argument("--category", default="",
                    help="占类正名（21 类之一），用于取同类占例")
    ap.add_argument("--top-cases", type=int, default=3, help="取几条占例（默认 3）")
    ap.add_argument("--top-cites", type=int, default=5, help="查几条命中原文（默认 5）")
    ap.add_argument("--out", default="", help="把 JSON 写到文件")
    ap.add_argument("--compact", action="store_true",
                    help="省略完整盘面（四课/三传细节），只留摘要")
    a = ap.parse_args(argv)

    case_text = ""
    if a.case:
        path = a.case if os.path.isabs(a.case) else os.path.join(os.getcwd(), a.case)
        if not os.path.exists(path):
            path = os.path.join(ROOT, a.case)
        try:
            case_text = _read_case(path)
        except OSError as e:
            print(json.dumps({"ok": False, "error": "读不到排盘文件：%s" % e},
                             ensure_ascii=False), file=sys.stderr)
            return 2

    res = compose_mod.compose(
        day_gz=a.day, hour_zhi=a.hour, yuejiang=a.yuejiang,
        year_zhi=a.year, month_zhi=a.month,
        benming=a.benming, xingnian=a.xingnian,
        event=a.event, case_text=case_text,
        question=a.question, category=a.category,
        top_cases=a.top_cases, top_cites=a.top_cites,
        when=a.when)

    if a.compact and res.get("ok"):
        slim = {k: res[k] for k in COMPACT_KEYS if k in res}
        pan = res.get("plate") or {}
        slim["plate"] = {"day": pan.get("day"), "hour_zhi": pan.get("hour_zhi"),
                         "yuejiang": pan.get("yuejiang"),
                         "kong_day": pan.get("kong_day"),
                         "san_chuan": pan.get("san_chuan"),
                         "si_ke": pan.get("si_ke"), "keti": pan.get("keti")}
        res = slim

    text = json.dumps(res, ensure_ascii=False, indent=2)
    if a.out:
        out = a.out if os.path.isabs(a.out) else os.path.join(os.getcwd(), a.out)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")
        print("written: %s" % (os.path.relpath(out, os.getcwd())
                               if out.startswith(os.getcwd()) else out))
    else:
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
        print(text)
    return 0 if res.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
