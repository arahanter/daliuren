#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""大六壬 V10.3 —— MCP 服务（stdio）。

七个工具：
  duanke          **一键入口**：盘面+课体+一百法机判+原文引证+同类占例，一次返回
  paipan          起课盘（参数起盘或贴「袖中金」原文）
  bifa_judge      《毕法赋》一百法机判（命中/提示/待人工核三层）
  cite_book       古籍书库引证（21 种，必带书名+行号）
  zhanli_find     占类→可引案索引（903 条，主库/孤证/旁证/未定类）
  keti_lookup     课体查询（别名归一、是否入机判、原文出处、同类占例）
  library_status  自检与数据版本

一个资源：`daliuren://prompt/v10.3` —— V10.3 人设全文（36KB），客户端可整体读入。
一个提示模板：`duanke_brief` —— 断课开场：先读人设资源，再按第八章引证。

用法：
  python server.py                        # stdio，供 MCP 客户端拉起
  python server.py --check                # 自检（起盘/机判/引证/索引），退出码即结论
  python server.py --print-config         # 打印 DSH/cordis 用的 JSON 片段
  python server.py --http --port 8848     # 可选：streamable-http（跨机用）
  python server.py --data-dir <数据包根>   # 用独立数据包（等价 DLR_MCP_ROOT）
环境变量：DLR_MCP_ROOT / DLR_MCP_DATA 指定数据包根。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compose as compose_mod  # noqa: E402
import core  # noqa: E402
import tools_cite  # noqa: E402
import tools_pan  # noqa: E402
import tools_zhanli  # noqa: E402

SERVER_NAME = "daliuren-v103"

INSTRUCTIONS = """大六壬断课工具服务（V10.3 · 九宗圭臬正本）。

推荐顺序（不得跳步）：
1. 先读资源 daliuren://prompt/v10.3 —— 那是断课人设与全部纪律（四级信源、
   10 条铁律、课体判据、第八章占类引证四步）。
2. **先调 duanke**：它一次给出盘面、课体、一百法三层机判、命中条文原文行号、
   同类占例与必须遵守的 warnings。优先用它，不要用记忆替代工具结果；
   需要单独补查时再用 paipan / bifa_judge / cite_book / zhanli_find / keti_lookup。
3. 断课纪律：hits 可引；hints 只作参考；manual 必须按原文人工核；带 caveat 的
   条目不得当命中引用；引原文必带书名+行号、≤200 字；占例三比占两项才可引，
   孤证不作定断；未入机判的课体只能「依原文人工核」。
   duanke 输出里的 `digest` 是可直接在回答中贴的短摘要；`zhanli.cases` 的
   `compare`/`can_cite` 是已算好的三比；`keti.quchuan` 是九宗门取传与复核。
   只给公历时间时可传 `when="2026-10-25 19:14"` 起盘（推算值，须与排盘软件核对）。
   只想要人设常读核可读资源 daliuren://prompt/v10.3/core（35KB 全文的常用部分）。
4. 禁止编造原文、行号、案号；查不到就说查不到。
"""


def _mk_server(http: bool = False, host: str = "127.0.0.1", port: int = 8848):
    from mcp.server.fastmcp import FastMCP

    kwargs = {"instructions": INSTRUCTIONS}
    if http:
        kwargs.update({"host": host, "port": port})
    mcp = FastMCP(SERVER_NAME, **kwargs)

    @mcp.tool(name="duanke", description=compose_mod.compose.__doc__)
    def _duanke(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
                year_zhi: str = "", month_zhi: str = "",
                benming: str = "", xingnian: str = "",
                event: str = "", case_text: str = "",
                question: str = "", category: str = "",
                top_cases: int = 3, top_cites: int = 5,
                when: str = "") -> dict:
        return compose_mod.compose(
            day_gz, hour_zhi, yuejiang, year_zhi, month_zhi, benming, xingnian,
            event, case_text, question, category, top_cases, top_cites, when=when)

    @mcp.tool(name="paipan", description=tools_pan.paipan.__doc__)
    def _paipan(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
                year_zhi: str = "", month_zhi: str = "",
                benming: str = "", xingnian: str = "",
                event: str = "", case_text: str = "", when: str = "") -> dict:
        return tools_pan.paipan(day_gz, hour_zhi, yuejiang, year_zhi, month_zhi,
                                benming, xingnian, event, case_text, when=when)

    @mcp.tool(name="bifa_judge", description=tools_pan.bifa_judge.__doc__)
    def _bifa(day_gz: str = "", hour_zhi: str = "", yuejiang: str = "",
              year_zhi: str = "", month_zhi: str = "",
              benming: str = "", xingnian: str = "",
              event: str = "", case_text: str = "",
              include_pan: bool = False, when: str = "") -> dict:
        return tools_pan.bifa_judge(day_gz, hour_zhi, yuejiang, year_zhi,
                                    month_zhi, benming, xingnian, event,
                                    case_text, include_pan, when=when)

    @mcp.tool(name="cite_book", description=tools_cite.cite_book.__doc__)
    def _cite(query: str, book: str = "", tier: str = "", top: int = 5,
              max_quote: int = 200) -> dict:
        return tools_cite.cite_book(query, book, tier, top, max_quote)

    @mcp.tool(name="zhanli_find", description=tools_zhanli.zhanli_find.__doc__)
    def _zhanli(category: str = "", keti: str = "", day_gz: str = "",
                trio: str = "", level: str = "", limit: int = 10,
                need_partner: bool = False,
                rank_keti: str = "", rank_trio: str = "",
                rank_day: str = "", rank_leishen: str = "") -> dict:
        return tools_zhanli.zhanli_find(
            category, keti, day_gz, trio, level, limit, need_partner,
            rank_keti, rank_trio, rank_day, rank_leishen)

    @mcp.tool(name="keti_lookup", description=tools_cite.keti_lookup.__doc__)
    def _keti(name: str, with_cases: int = 5) -> dict:
        return tools_cite.keti_lookup(name, with_cases)

    @mcp.tool(name="library_status", description=tools_cite.library_status.__doc__)
    def _status(detail: bool = False) -> dict:
        return tools_cite.library_status(detail)

    @mcp.resource("daliuren://prompt/v10.3",
                  name="大六壬提示词 V10.3 定稿",
                  description="V10.3 断课人设全文：四级信源、10 条铁律、课体判据表、第八章占类引证四步、自检清单。",
                  mime_type="text/markdown")
    def _prompt() -> str:
        text = core.prompt_text()
        return text or "（未找到 V10.3 提示词文件：请检查数据包 prompt/V10.3.md）"

    def _prompt_split():
        """把 36KB 人设拆成「常读核」（流程/铁律/输出）与「查表用」（第五章判据表）
        两段。上下文紧时可只读 core，判据表用到时再读 tables。"""
        text = core.prompt_text() or ""
        key = "## 五、"
        i = text.find(key)
        if i < 0:
            return text, ""
        j = text.find("## 六、", i)
        core_part = (text[:i] + ("\n（第五章「九宗门取传法与课体判据表」已拆到资源 daliuren://prompt/v10.3/tables，用到再读）\n"
                                 if j > i else ""))
        tail = text[j:] if j > i else ""
        return core_part + tail, text[i:j] if j > i else text[i:]

    @mcp.resource("daliuren://prompt/v10.3/core",
                  name="大六壬提示词 V10.3 · 常读核",
                  description="去掉了第五章判据表的人设（流程/铁律/输出结构/自检）；上下文紧时先读这一份。",
                  mime_type="text/markdown")
    def _prompt_core() -> str:
        return _prompt_split()[0] or "（未找到 V10.3 提示词）"

    @mcp.resource("daliuren://prompt/v10.3/tables",
                  name="大六壬提示词 V10.3 · 第五章判据表",
                  description="第五章：九宗门取传法与课体判据表（约 3.8KB），判课体/取传时按需读取。",
                  mime_type="text/markdown")
    def _prompt_tables() -> str:
        return _prompt_split()[1] or "（未找到 V10.3 提示词）"

    @mcp.prompt(name="duanke_brief",
                description="断课开场：先读 V10.3 人设资源，先调 duanke 一键入口，再按第八章取案引证")
    def _brief(question: str = "") -> str:
        return ("请先读取资源 daliuren://prompt/v10.3 并严格遵守其中纪律，"
                "然后**先调 duanke 一键入口**（盘面/课体/一百法三层/引证行号/占例/警告一次给出），"
                "需要补查时再用 cite_book / zhanli_find / keti_lookup。\n"
                "断课对象：%s\n"
                "输出必须分层：盘面 → 课体 → 一百法（命中/提示/待人工核）→ "
                "占类引证（带书名行号）→ 断语与应期 → 不确定项。" % (question or "（未提供）"))

    return mcp


def print_config(http: bool = False, host: str = "127.0.0.1", port: int = 8848,
                 client: str = "dsh") -> dict:
    """客户端配置片段。client：dsh（默认，cordis patch 行）/ opencode / claude。"""
    server = os.path.join(HERE, "server.py")
    env = {"DLR_MCP_ROOT": core.root(), "PYTHONIOENCODING": "utf-8"}
    if http:
        cfg = {"serverName": "daliuren", "transport": "streamable-http",
               "url": "http://%s:%d/mcp" % (host, port),
               "failOnStartupError": True}
    else:
        cfg = {"serverName": "daliuren", "transport": "stdio",
               "command": sys.executable,
               "args": [server],
               "env": env,
               "failOnStartupError": True}
    if client == "opencode":
        # OpenCode 的 opencode.json：mcp 段一条 local 服务
        return {"mcp": {"daliuren": {"type": "local", "enabled": True,
                                     "command": [sys.executable, server],
                                     "env": env}}}
    if client == "claude":
        # Claude Desktop / Claude Code 的 mcpServers 写法
        return {"mcpServers": {"daliuren": {"command": sys.executable,
                                            "args": [server], "env": env}}}
    return {"id": "mcp-daliuren", "name": "@deepseek-ai/dsh-mcp-client",
            "config": cfg}


def self_check() -> tuple[bool, dict]:
    """不经过 MCP 层，直接验证工具逻辑与数据可用性。"""
    report: dict = {"tools": {}, "pass": True}

    def check(name: str, fn):
        try:
            got = fn()
            report["tools"][name] = {"ok": True, "sample": got}
            return got
        except Exception as e:
            report["pass"] = False
            report["tools"][name] = {"ok": False, "error": "%s: %s"
                                     % (type(e).__name__, e)}
            return None

    st = check("library_status", lambda: {
        k: v for k, v in tools_cite.library_status(False).items() if k != "ok"})
    if st and st.get("books_index", {}).get("bytes", 0) < 1_000_000:
        report["pass"] = False
        report["tools"]["library_status"]["note"] = "书库索引过小或缺失"
    if st and st.get("bifa_lines") != 100:
        report["pass"] = False
        report["tools"]["library_status"]["note"] = "百法行号映射缺失（data/bifa_lines.json 应为 100 条）"

    dk = check("duanke", lambda: (lambda r: {
        "hits": [i["id"] for i in r["rules"]["hits"]],
        "hints": [i["id"] for i in r["rules"]["hints"]],
        "citations_found": r["citations_found"],
        "citation_source": [c.get("source") for c in r["citations"]],
        "cases": [c["case"] for c in (r["zhanli"].get("cases") or [])]})(
            compose_mod.compose(day_gz="壬申", hour_zhi="戌", yuejiang="卯",
                                year_zhi="午", month_zhi="戌", benming="戊子",
                                xingnian="甲子", event="占女儿艺术高考",
                                category="科名")))
    if dk:
        if dk["hits"] != [59, 86, 88] or dk["citations_found"] < 1:
            report["pass"] = False
            report["tools"]["duanke"]["note"] = "一键入口机判/引证与标定不符"
        elif any(s != "bifa_lines" for s in dk["citation_source"]):
            report["pass"] = False
            report["tools"]["duanke"]["note"] = "锚点课引证未走预建百法行号表"

    pan = check("paipan", lambda: {
        k: v for k, v in tools_pan.paipan(
            day_gz="壬申", hour_zhi="戌", yuejiang="卯", year_zhi="午",
            month_zhi="戌", benming="戊子").items() if k in ("ok", "assumed")}
        | {"san_chuan": ["辰", "酉", "寅"]})
    judged = check("bifa_judge", lambda: {
        "hits": [i["id"] for i in tools_pan.bifa_judge(
            day_gz="壬申", hour_zhi="戌", yuejiang="卯", year_zhi="午",
            month_zhi="戌", benming="戊子")["hits"]],
        "hints": [i["id"] for i in tools_pan.bifa_judge(
            day_gz="壬申", hour_zhi="戌", yuejiang="卯", year_zhi="午",
            month_zhi="戌", benming="戊子")["hints"]]})
    if judged:
        if judged["hits"] != [59, 86, 88] or judged["hints"] != [3, 68]:
            report["pass"] = False
            report["tools"]["bifa_judge"]["note"] = "锚点课机判与标定不符（应 59/86/88 + 3/68）"

    check("cite_book", lambda: {
        "count": (r := tools_cite.cite_book("涉害", book="六壬大全", top=2))["count"],
        "first": (r["results"][0]["book"], r["results"][0]["lines"]) if r["results"] else None})
    check("zhanli_find", lambda: {
        "count": (r := tools_zhanli.zhanli_find(category="疾病", limit=3))["count"],
        "tally": r["tally"]})
    check("keti_lookup", lambda: {
        "normalized": (r := tools_cite.keti_lookup("斫轮", 2))["normalized"],
        "implemented": r["implemented"]})

    report["pass"] = bool(report["pass"])
    return report["pass"], report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="大六壬 V10.3 MCP 服务（stdio）")
    ap.add_argument("--data-dir", default="", help="数据包根目录（等价 DLR_MCP_ROOT）")
    ap.add_argument("--check", action="store_true", help="自检后退出")
    ap.add_argument("--print-config", action="store_true", help="打印 MCP 客户端配置片段")
    ap.add_argument("--client", default="dsh", choices=["dsh", "opencode", "claude"],
                    help="配合 --print-config：输出哪种客户端的配置形状（默认 dsh）")
    ap.add_argument("--http", action="store_true", help="改用 streamable-http")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8848)
    a = ap.parse_args(argv)

    if a.data_dir:
        os.environ["DLR_MCP_ROOT"] = os.path.abspath(a.data_dir)

    if a.print_config:
        print(json.dumps(print_config(a.http, a.host, a.port, a.client),
                         ensure_ascii=False, indent=2))
        return 0

    if a.check:
        ok, report = self_check()
        print(json.dumps({"pass": ok, **report}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    try:
        mcp = _mk_server(a.http, a.host, a.port)
    except ImportError as e:
        sys.stderr.write("缺少 mcp SDK：%s\n请安装：pip install -r requirements-mcp.txt\n" % e)
        return 2
    mode = "streamable-http %s:%d" % (a.host, a.port) if a.http else "stdio"
    sys.stderr.write("[daliuren-mcp] %s | root=%s | mode=%s\n"
                     % (SERVER_NAME, core.root(), core.mode()))
    mcp.run(transport="streamable-http" if a.http else "stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
