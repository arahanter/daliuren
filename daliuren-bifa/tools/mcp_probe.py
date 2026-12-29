#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP 协议级冒烟测试：真子进程 + 真 JSON-RPC（stdio）。

为什么不用 `server.self_check()` 代替：自检直调函数，验证不了「stdout 是否干净、
initialize 握手是否成功、工具 schema 是否注册、资源/模板能否读出」。这一层才是
MCP 客户端实际会走的路。

用法：
  python tools/mcp_probe.py                 # 仓库模式
  python tools/mcp_probe.py --root <数据包>  # 数据包模式
退出码 0 = 全过；非 0 = 有用例失败（并打印差异）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "mcp_server", "server.py")


class Client:
    def __init__(self, root: str | None = None, timeout: float = 30.0):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        if root:
            env["DLR_MCP_ROOT"] = os.path.abspath(root)
        self.proc = subprocess.Popen(
            [sys.executable, "-X", "utf8", SERVER],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env, text=True, encoding="utf-8", bufsize=1)
        self.timeout = timeout
        self.next_id = 0
        self.lines: list[str] = []
        self._t = threading.Thread(target=self._pump, daemon=True)
        self._t.start()

    def _pump(self):
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            self.lines.append(line.rstrip("\n"))

    def send(self, method: str, params: dict | None = None, notify: bool = False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.next_id += 1
            msg["id"] = self.next_id
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        return msg.get("id")

    def wait_for(self, rid: int) -> dict:
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            for raw in self.lines:
                try:
                    obj = json.loads(raw)
                except Exception:
                    continue
                if obj.get("id") == rid:
                    self.lines.remove(raw)
                    return obj
            time.sleep(0.05)
        raise TimeoutError("等不到 id=%s 的响应；已知输出行：%r"
                           % (rid, self.lines[-5:]))

    def call(self, method: str, params: dict | None = None) -> dict:
        rid = self.send(method, params)
        return self.wait_for(rid)

    def initialize(self) -> dict:
        r = self.call("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "dlr-probe", "version": "0.1"}})
        self.send("notifications/initialized", notify=True)
        return r

    def close(self):
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
        return self.proc.returncode


def _tool_json(res: dict) -> dict:
    assert "result" in res, res
    content = res["result"].get("content") or []
    assert content, res
    return json.loads(content[0]["text"])


def run(root: str | None = None) -> tuple[bool, list[str]]:
    out: list[str] = []
    ok = True

    def check(name: str, cond: bool, detail: str = ""):
        nonlocal ok
        if cond:
            out.append("PASS  " + name)
        else:
            ok = False
            out.append("FAIL  " + name + ("  ← " + detail if detail else ""))

    c = Client(root)
    try:
        init = c.initialize()
        info = (init.get("result") or {}).get("serverInfo") or {}
        check("initialize 握手", info.get("name") == "daliuren-v103",
              "serverInfo=%r" % (info,))
        check("initialize 协议版", bool((init.get("result") or {}).get("protocolVersion")))

        tl = c.call("tools/list")
        names = sorted(t["name"] for t in (tl["result"]["tools"]))
        want = sorted(["duanke", "paipan", "bifa_judge", "cite_book",
                       "zhanli_find", "keti_lookup", "library_status"])
        check("tools/list = 7 工具", names == want, "got %r" % (names,))
        schemas_ok = all("inputSchema" in t for t in tl["result"]["tools"])
        check("每个工具带 inputSchema", schemas_ok)

        p = _tool_json(c.call("tools/call", {"name": "paipan", "arguments": {
            "day_gz": "壬申", "hour_zhi": "戌", "yuejiang": "卯",
            "year_zhi": "午", "month_zhi": "戌", "benming": "戊子"}}))
        trio = [x["zhi"] for x in (p.get("pan") or {}).get("san_chuan", [])]
        check("paipan 三传 辰酉寅", trio == ["辰", "酉", "寅"], "got %r" % (trio,))
        check("paipan 四课齐全", len((p.get("pan") or {}).get("si_ke", [])) == 4)
        check("paipan 课体非空", bool((p.get("pan") or {}).get("keti")))

        pw = _tool_json(c.call("tools/call", {"name": "paipan", "arguments": {
            "when": "2026-10-25 19:14"}}))
        pwp = pw.get("pan") or {}
        check("paipan when=公历时间起盘（壬申/戌/卯）",
              pwp.get("day") == "壬申" and pwp.get("hour_zhi") == "戌"
              and pwp.get("yuejiang") == "卯",
              "got %r/%r/%r" % (pwp.get("day"), pwp.get("hour_zhi"), pwp.get("yuejiang")))

        dk = _tool_json(c.call("tools/call", {"name": "duanke", "arguments": {
            "day_gz": "壬申", "hour_zhi": "戌", "yuejiang": "卯",
            "year_zhi": "午", "month_zhi": "戌", "benming": "戊子",
            "xingnian": "甲子", "question": "占女儿艺术高考",
            "category": "科名"}}))
        check("duanke schema", dk.get("schema") == "daliuren.compose/2",
              "got %r" % (dk.get("schema"),))
        check("duanke 机判 59/86/88",
              [i["id"] for i in (dk.get("rules") or {}).get("hits", [])] == [59, 86, 88],
              "got %r" % ([i["id"] for i in (dk.get("rules") or {}).get("hits", [])],))
        check("duanke 引证带行号",
              dk.get("citations_found", 0) >= 1
              and all(x.get("lines") for x in dk.get("citations", []) if x.get("found")))
        check("duanke 给出纪律 warnings", bool(dk.get("warnings")))
        check("duanke 带 digest 摘要", "命中(" in (dk.get("digest") or ""),
              "got %r" % ((dk.get("digest") or "")[:60],))
        check("duanke 九宗门取传 quchuan",
              bool((dk.get("keti") or {}).get("quchuan")),
              "got %r" % ((dk.get("keti") or {}).get("quchuan"),))
        check("duanke 占例取自主库",
              bool((dk.get("zhanli") or {}).get("cases"))
              and all(x.get("level") == "主库"
                      for x in (dk.get("zhanli") or {}).get("cases", [])))

        b = _tool_json(c.call("tools/call", {"name": "bifa_judge", "arguments": {
            "day_gz": "壬申", "hour_zhi": "戌", "yuejiang": "卯",
            "year_zhi": "午", "month_zhi": "戌", "benming": "戊子"}}))
        hits = [i["id"] for i in b.get("hits", [])]
        hints = [i["id"] for i in b.get("hints", [])]
        check("bifa_judge 命中 59/86/88", hits == [59, 86, 88], "got %r" % (hits,))
        check("bifa_judge 提示 3/68", hints == [3, 68], "got %r" % (hints,))

        b2 = _tool_json(c.call("tools/call", {"name": "bifa_judge", "arguments": {
            "day_gz": "壬申", "hour_zhi": "戌", "yuejiang": "卯"}}))
        check("缺年/月 → 推定标记 + 提示语",
              b2.get("assumed") == ["年", "月"] and bool(b2.get("assumed_note")),
              "assumed=%r note=%r" % (b2.get("assumed"), (b2.get("assumed_note") or "")[:40]))

        case_file = os.path.join(ROOT, "cases", "jiyingqian", "jy_丁丑_01.txt")
        if os.path.exists(case_file):
            with open(case_file, encoding="utf-8") as fh:
                case_text = fh.read()
            b3 = _tool_json(c.call("tools/call", {"name": "bifa_judge", "arguments": {
                "case_text": case_text}}))
            ids_h = [i["id"] for i in b3.get("hits", [])]
            down = [i for i in b3.get("hints", []) if i["id"] in (19, 20, 39, 60, 65, 71, 72, 89, 92)]
            check("推定盘：依赖年月的命中降为提示并带 caveat",
                  89 not in ids_h and bool(down) and all(i.get("caveat") for i in down),
                  "hits=%r downgraded=%r" % (ids_h, [i["id"] for i in down]))

        cb = _tool_json(c.call("tools/call", {"name": "cite_book", "arguments": {
            "query": "涉害", "book": "六壬大全", "top": 3}}))
        check("cite_book 有命中且带行号",
              cb.get("count", 0) > 0 and all(r.get("lines") for r in cb["results"]),
              "count=%r" % (cb.get("count"),))
        check("cite_book 单条 ≤200 字",
              all(len(r["quote"]) <= 205 for r in cb["results"]))

        zf = _tool_json(c.call("tools/call", {"name": "zhanli_find", "arguments": {
            "category": "疾病", "limit": 3}}))
        check("zhanli_find 疾病有案", zf.get("count", 0) > 0)
        check("zhanli_find 带行号与级别",
              all(r.get("line") and r.get("level") for r in zf["results"]))
        check("zhanli_find 带书名/类神/断语质量字段",
              all(all(k in r for k in ("book", "src", "leishen", "duan_quality",
                                       "duan_quality_note", "duan_text"))
                  and "duan" not in r for r in zf["results"]),
              "kernel=%r" % (sorted(zf["results"][0].keys()) if zf["results"] else None,))

        zr = _tool_json(c.call("tools/call", {"name": "zhanli_find", "arguments": {
            "category": "科名", "limit": 3, "rank_keti": "三奇,干奇",
            "rank_trio": "辰酉寅", "rank_day": "甲子"}}))
        check("zhanli_find rank 三比与排序",
              bool(zr.get("ranked")) and zr["results"]
              and zr["results"][0].get("case") == "占验6"
              and "compare" in zr["results"][0] and "can_cite" in zr["results"][0],
              "top=%r" % (zr["results"][0].get("case") if zr.get("results") else None,))

        kl = _tool_json(c.call("tools/call", {"name": "keti_lookup",
                                              "arguments": {"name": "斫轮"}}))
        check("keti_lookup 归一 + 已实现",
              kl.get("normalized") == "斫轮" and kl.get("implemented") is True,
              "got %r/%r" % (kl.get("normalized"), kl.get("implemented")))
        kl3 = _tool_json(c.call("tools/call", {"name": "keti_lookup",
                                               "arguments": {"name": "元首", "with_cases": 2}}))
        check("keti_lookup case_total 是全量而非截断值",
              (kl3.get("case_total") or 0) > 10 and kl3.get("cases_returned") == 2,
              "total=%r returned=%r" % (kl3.get("case_total"), kl3.get("cases_returned")))
        kl2 = _tool_json(c.call("tools/call", {"name": "keti_lookup",
                                               "arguments": {"name": "不存在的课体xyz"}}))
        check("keti_lookup 未知课体给建议", kl2.get("known") is False
              and isinstance(kl2.get("suggestions"), list))

        st = _tool_json(c.call("tools/call", {"name": "library_status",
                                              "arguments": {"detail": False}}))
        check("library_status 可用",
              bool(st.get("root")) and st.get("books_index", {}).get("exists"))

        rl = c.call("resources/list")
        uris = [r["uri"] for r in rl["result"]["resources"]]
        check("resources/list 含 V10.3", "daliuren://prompt/v10.3" in uris, "got %r" % (uris,))
        rr = c.call("resources/read", {"uri": "daliuren://prompt/v10.3"})
        text = (rr["result"]["contents"] or [{}])[0].get("text", "")
        nbytes = len(text.encode("utf-8"))
        check("resources/read 人设 ≥30KB", nbytes >= 30000, "bytes=%d" % nbytes)
        check("人设含 V10.3 标题", "V10.3" in text[:2000])
        for uri, minlen in (("daliuren://prompt/v10.3/core", 8000),
                            ("daliuren://prompt/v10.3/tables", 2000)):
            rr2 = c.call("resources/read", {"uri": uri})
            t2 = ((rr2.get("result") or {}).get("contents") or [{}])[0].get("text", "")
            check("分段资源可读 %s" % uri, len(t2) >= minlen, "len=%d" % len(t2))

        pl = c.call("prompts/list")
        pnames = [x["name"] for x in pl["result"]["prompts"]]
        check("prompts/list 含 duanke_brief", "duanke_brief" in pnames, "got %r" % (pnames,))
        pg = c.call("prompts/get", {"name": "duanke_brief",
                                    "arguments": {"question": "占女儿艺考"}})
        msgs = (pg.get("result") or {}).get("messages") or []
        check("prompts/get 返回消息", bool(msgs) and "daliuren://prompt" in json.dumps(msgs, ensure_ascii=False),
              "got %r" % (json.dumps(pg, ensure_ascii=False)[:200],))

        bad = _tool_json(c.call("tools/call", {"name": "paipan", "arguments": {
            "day_gz": "壬申申", "hour_zhi": "戌", "yuejiang": "卯"}}))
        check("非法干支返回 ok=false 而非崩溃", bad.get("ok") is False
              and bool(bad.get("error")))

        unknown = c.call("tools/call", {"name": "no_such_tool", "arguments": {}})
        err = ("error" in unknown) or bool((unknown.get("result") or {}).get("isError"))
        check("未知工具报错（JSON-RPC error 或 isError）", err, "got %r" % (unknown,))
    finally:
        rc = c.close()

    stray = []
    for raw in c.lines:
        try:
            json.loads(raw)
        except Exception:
            stray.append(raw)
    check("stdout 只有 JSON-RPC（无杂音）", not stray, "stray=%r" % (stray[:3],))
    check("进程正常退出", rc in (0, None), "rc=%r" % (rc,))
    return ok, out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="")
    a = ap.parse_args()
    ok, lines = run(a.root or None)
    print("\n".join(lines))
    print("== RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
