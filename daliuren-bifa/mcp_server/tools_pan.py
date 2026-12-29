# -*- coding: utf-8 -*-
"""排盘与毕法机判工具。

两个工具共用 `core.build()`：既可以给「日干支 + 占时 + 月将」现场起盘，也可以
直接贴一段易兑「袖中金」排盘文本（走 `pan.parse_text`，与 CLI 完全同一函数），
或只给公历时间 `when="2026-10-25 19:14"` 让其推算起盘参数（推算值，需核对）。
"""
from __future__ import annotations

from typing import Any

import core


def paipan(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
           year_zhi: str = "", month_zhi: str = "",
           benming: str = "", xingnian: str = "",
           event: str = "", case_text: str = "", when: str = "") -> dict:
    """起一张六壬课盘。

    传参方式三选一：
    1) 参数起盘：day_gz="壬申", hour_zhi="戌", yuejiang="卯"；年支/月建可省
       （省则按「子」推，天地盘与三传可靠，但依赖年月的规则会降为提示）。
    2) 原文解析：case_text 直接贴「袖中金」排盘文本（含干支/四课/三传/月将）。
    3) 只给公历时间：when="2026-10-25 19:14"（北京时间）→ 推算日干支/时支/月将/
       月建/年支（**推算值，非排盘软件**，返回 from_time 里有推算依据与提示）。
    可选 benming="戊子"、xingnian="甲子"、event="占女儿艺考"。
    返回：四课、三传（含天将/遁干/六亲/空亡）、课体、旬空、贵人、推定标记。
    """
    built = core.build(day_gz, hour_zhi, yuejiang, year_zhi, month_zhi,
                       benming, xingnian, event, case_text, when=when)
    if not built.get("ok"):
        return built
    p, tags = built["pan"], built["tags"]
    out = {"ok": True, "pan": core.pan_dict(p, tags),
           "derived": built["derived"], "assumed": built["assumed"],
           "vintage": core.vintage()}
    if built.get("from_time"):
        out["from_time"] = built["from_time"]
    return out


def bifa_judge(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
               year_zhi: str = "", month_zhi: str = "",
               benming: str = "", xingnian: str = "",
               event: str = "", case_text: str = "",
               include_pan: bool = False, when: str = "") -> dict:
    """跑《毕法赋》一百法机判，返回三层：命中 / 提示 / 待人工核。

    参数同 paipan（含 when 公历时间起盘）。返回每条的 id、法名、judge（auto/hint/manual）、
    原文摘句、命中依据（_evidence）、机判注（machine_note）、以及降级原因（caveat，
    如「依赖推定年月」）。使用纪律见 V10.3：命中可引、提示只作参考、
    manual 必须人工核，不得把提示当结论。
    """
    built = core.build(day_gz, hour_zhi, yuejiang, year_zhi, month_zhi,
                       benming, xingnian, event, case_text, when=when)
    if not built.get("ok"):
        return built
    p, tags = built["pan"], built["tags"]
    judged = core.judge(p)
    out: dict[str, Any] = {"ok": True, **judged, "keti": tags,
                           "assumed": built["assumed"],
                           "derived": built["derived"]}
    if built["assumed"]:
        out["assumed_note"] = (
            "未提供年支/月建，按「子」推定；依赖年月的规则（第 19/20/39/60/65/"
            "71/72/89/92 法）已自动降为提示，不得当命中引用。")
    if include_pan:
        out["pan"] = core.pan_dict(p, tags)
    out["vintage"] = core.vintage()
    return out
