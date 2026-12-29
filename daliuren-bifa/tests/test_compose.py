# -*- coding: utf-8 -*-
"""一键入口 compose 的一致性测试。

这一层的价值不在"能跑"，而在**CLI / MCP / 进程内三者给出同一份结论**：
如果哪天有人单独改了 CLI 的拼装、或把某个坑绕过，这里会先红。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))

import compose as compose_mod  # noqa: E402
import core  # noqa: E402

ANCHOR = os.path.join(ROOT, "cases", "anchors", "case_20261025_renshen_yikao.txt")
ARGS = dict(day_gz="壬申", hour_zhi="戌", yuejiang="卯", year_zhi="午",
            month_zhi="戌", benming="戊子", xingnian="甲子",
            event="占女儿艺术高考", category="科名")


def _anchor_text() -> str:
    with open(ANCHOR, encoding="utf-8") as fh:
        return fh.read()


def _run_cli(*extra: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore",
                           os.path.join(ROOT, "duanke.py"), *extra],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env, cwd=ROOT, timeout=180)


class ComposeContract(unittest.TestCase):
    """契约与硬结论：盘面/机判/引证/占例必须与已标定的一致。"""

    @classmethod
    def setUpClass(cls):
        cls.res = compose_mod.compose(**ARGS)

    def test_schema_and_input_echo(self):
        self.assertTrue(self.res["ok"])
        self.assertEqual(self.res["schema"], compose_mod.SCHEMA)
        self.assertEqual(self.res["input"]["day"], "壬申")
        self.assertEqual(self.res["input"]["category"], "科名")

    def test_rule_layers_follow_discipline(self):
        rules = self.res["rules"]
        self.assertEqual([i["id"] for i in rules["hits"]], [59, 86, 88])
        self.assertEqual([i["id"] for i in rules["hints"]], [3, 68])
        # 命中只能是 auto；manual 不得混入 hits
        self.assertTrue(all(i["judge"] == "auto" for i in rules["hits"]))
        self.assertEqual(rules["counts"]["hit"], len(rules["hits"]))

    def test_citations_carry_book_and_line(self):
        cites = self.res["citations"]
        self.assertGreaterEqual(self.res["citations_found"], 3)
        for c in cites:
            if c.get("found"):
                self.assertTrue(c.get("book"))
                self.assertRegex(c["lines"], r"^\d+-\d+$")
                self.assertLessEqual(len(c.get("quote") or ""), 210)

    def test_case_text_and_params_agree(self):
        by_text = compose_mod.compose(case_text=_anchor_text(),
                                      question="占女儿艺术高考", category="科名")
        self.assertEqual([i["id"] for i in by_text["rules"]["hits"]],
                         [i["id"] for i in self.res["rules"]["hits"]])
        self.assertEqual([i["id"] for i in by_text["rules"]["hints"]],
                         [i["id"] for i in self.res["rules"]["hints"]])
        self.assertEqual(by_text["plate"]["benming"], "戊子")
        self.assertEqual(by_text["plate"]["xingnian"], "甲子")
        self.assertEqual([x["zhi"] for x in by_text["plate"]["san_chuan"]],
                         ["辰", "酉", "寅"])

    def test_zhanli_never_uses_undecided_category(self):
        cases = (self.res["zhanli"] or {}).get("cases") or []
        self.assertTrue(cases)
        self.assertTrue(all(c["level"] == "主库" for c in cases))
        self.assertTrue(all(c.get("level") != "未定类" for c in cases))

    def test_warnings_are_present_and_specific(self):
        txt = " | ".join(self.res["warnings"])
        self.assertIn("hints", txt)
        self.assertIn("manual", txt)
        self.assertTrue(self.res["next_steps"])

    def test_output_has_no_absolute_paths(self):
        blob = json.dumps(self.res, ensure_ascii=False)
        self.assertNotIn(ROOT, blob)
        self.assertNotIn(":\\", blob)   # Windows 盘符路径

    def test_deterministic(self):
        again = compose_mod.compose(**ARGS)
        self.assertEqual(json.dumps(again, ensure_ascii=False, sort_keys=True),
                         json.dumps(self.res, ensure_ascii=False, sort_keys=True))


def _pan_to_text(p) -> str:
    """把 core.build 出来的 Pan 序列化成「袖中金」排盘文本（测试用；干支行故意不写年）。"""
    order = list("子丑寅卯辰巳午未申酉戌亥")
    return "\n".join([
        "干支：%s月 %s日 %s时" % (p.month_gan + p.month_zhi, p.gz["day"], p.gz["hour"]),
        "日空：%s" % "".join(p.kong_day),
        "时空：%s" % "".join(p.kong_hour),
        "月将：%s" % p.yuejiang,
        "三传天将：" + ",".join(e.jiang or "" for e in p.sc),
        "三传遁干：" + ",".join(e.dungan or "" for e in p.sc),
        "三传：" + ",".join(e.zhi for e in p.sc),
        "四课天将：" + ",".join(e.jiang or "" for e in p.sk),
        "四课：" + ",".join((e.note or "") + e.zhi for e in p.sk),
        "十二天将：" + ",".join(p.layout[z]["jiang"] for z in order),
        "十二遁干：" + ",".join(p.layout[z]["dungan"] for z in order),
        "十二天盘支：" + ",".join(p.layout[z]["tianpan"] for z in order),
        "十二地盘支：" + ",".join(order),
    ])


class ComposeFixes(unittest.TestCase):
    """本轮修的问题锁死：缺年推定、九宗门、占类建议、公历起盘、摘要。"""

    @classmethod
    def setUpClass(cls):
        cls.res = compose_mod.compose(**ARGS)

    def test_case_text_missing_year_downgrades_like_param_mode(self):
        """case_text 干支行没写年：应与参数模式一致——按子推定、60 法降为提示。"""
        a = compose_mod.compose(day_gz="甲子", hour_zhi="子", yuejiang="卯",
                                month_zhi="戌", category="求财")
        self.assertEqual(a["input"]["assumed"], ["年"])
        self.assertIn(60, [i["id"] for i in a["rules"]["hints"]])
        self.assertNotIn(60, [i["id"] for i in a["rules"]["hits"]])

        built = core.build("甲子", "子", "卯", None, "戌")
        txt = _pan_to_text(built["pan"])
        self.assertNotIn("年 ", txt.splitlines()[0])   # 干支行确实没有年
        b = compose_mod.compose(case_text=txt, category="求财")
        self.assertTrue(b["ok"], b)
        self.assertEqual(b["input"]["assumed"], ["年"])
        self.assertIn(60, [i["id"] for i in b["rules"]["hints"]])
        self.assertNotIn(60, [i["id"] for i in b["rules"]["hits"]])
        self.assertIn("推定", " | ".join(b["warnings"]))

    def test_quchuan_present(self):
        """九宗门取传要出现在 compose 输出里（以前被吞掉）。"""
        r = compose_mod.compose(**ARGS)
        qc = r["keti"].get("quchuan")
        self.assertTrue(qc and qc.get("men"))
        self.assertTrue(qc.get("match"))
        by_text = compose_mod.compose(case_text=_anchor_text(), category="科名")
        qc2 = by_text["keti"].get("quchuan")
        self.assertTrue(qc2 and qc2.get("match"), qc2)

    def test_category_suggestion_and_invalid_warning(self):
        r = compose_mod.compose(case_text=_anchor_text(), question="占女儿艺术高考")
        txt = " | ".join(r["warnings"])
        self.assertIn("科名", txt)
        r2 = compose_mod.compose(case_text=_anchor_text(), question="占女儿艺术高考",
                                 category="考试")
        self.assertIn("不是 21 类正名", " | ".join(r2["warnings"]))
        self.assertTrue(r2["zhanli"].get("error"))

    def test_when_paipan_from_datetime(self):
        """只给公历时间也能起盘（推算值，须带 warning）。"""
        r = compose_mod.compose(when="2026-10-25 19:14", question="占女儿艺术高考",
                                category="科名")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["plate"]["day"], "壬申")
        self.assertEqual(r["plate"]["hour_zhi"], "戌")
        self.assertEqual(r["plate"]["yuejiang"], "卯")
        self.assertEqual(r["plate"]["year_zhi"], "午")
        self.assertEqual(r["plate"]["month_zhi"], "戌")
        self.assertEqual([i["id"] for i in r["rules"]["hits"]], [59, 86, 88])
        self.assertIn("公历时间推算", " | ".join(r["warnings"]))
        self.assertTrue(r.get("from_time"))

    def test_citations_from_bifa_lines(self):
        for c in self.res["citations"]:
            self.assertTrue(c.get("found"))
            self.assertEqual(c.get("source"), "bifa_lines")
            self.assertTrue(c.get("lines"))

    def test_digest_present_and_compact(self):
        d = self.res.get("digest") or ""
        self.assertIn("命中(3)", d)
        self.assertIn("warnings｜", d)
        self.assertLess(len(d), 2500)

    def test_when_with_explicit_params_warning_is_truthful(self):
        """when 与显式参数并用：warning 只报真正取自推算的字段；全给时 when 不生效。"""
        r = compose_mod.compose(when="2026-10-25 19:14", day_gz="甲子", hour_zhi="子",
                                yuejiang="卯", year_zhi="午", month_zhi="戌")
        txt = " | ".join(r["warnings"])
        self.assertNotIn("由公历时间推算", txt)
        self.assertIn("未参与起盘", txt)
        self.assertEqual(r["input"]["when"], "")
        self.assertEqual(r["plate"]["day"], "甲子")

        r2 = compose_mod.compose(when="2026-10-25 19:14", day_gz="甲子", category="科名")
        w = [x for x in r2["warnings"] if "公历时间推算" in x][0]
        self.assertIn("时 戌", w)
        self.assertNotIn("日 甲子", w)
        self.assertEqual(r2["plate"]["day"], "甲子")
        self.assertEqual(r2["plate"]["hour_zhi"], "戌")
        self.assertEqual(r2["input"]["when"], "2026-10-25 19:14")

    def test_case_text_ignores_when_with_warning(self):
        r = compose_mod.compose(case_text=_anchor_text(), when="2020-01-01 00:00",
                                category="科名")
        self.assertTrue(any("when=2020-01-01 00:00 被忽略" in w for w in r["warnings"]))


class ComposePortability(unittest.TestCase):
    """CLI 与库函数必须同一结论；MCP 侧与 CLI 也必须同一结论。"""

    def test_cli_matches_library(self):
        r = _run_cli("--day", "壬申", "--hour", "戌", "--yuejiang", "卯",
                     "--year", "午", "--month", "戌", "--benming", "戊子",
                     "--xingnian", "甲子", "--question", "占女儿艺术高考",
                     "--category", "科名")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        cli = json.loads(r.stdout)
        lib = compose_mod.compose(**ARGS)
        self.assertEqual([i["id"] for i in cli["rules"]["hits"]],
                         [i["id"] for i in lib["rules"]["hits"]])
        self.assertEqual(cli["citations_found"], lib["citations_found"])
        self.assertEqual([c["case"] for c in cli["zhanli"]["cases"]],
                         [c["case"] for c in lib["zhanli"]["cases"]])

    def test_cli_case_file_mode(self):
        r = _run_cli("--case", ANCHOR, "--question", "占女儿艺术高考",
                     "--category", "科名", "--compact")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        got = json.loads(r.stdout)
        self.assertEqual([i["id"] for i in got["rules"]["hits"]], [59, 86, 88])
        self.assertIn("plate", got)

    def test_cli_when_mode(self):
        """CLI --when：只给公历时间也能起盘，结果与参数模式同盘。"""
        r = _run_cli("--when", "2026-10-25 19:14", "--question", "占女儿艺术高考",
                     "--category", "科名")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        got = json.loads(r.stdout)
        self.assertEqual(got["plate"]["day"], "壬申")
        self.assertEqual(got["plate"]["yuejiang"], "卯")
        self.assertEqual([i["id"] for i in got["rules"]["hits"]], [59, 86, 88])
        self.assertTrue((got.get("keti", {}).get("quchuan") or {}).get("men", "").startswith("元首"))
        self.assertIn("公历时间推算", " | ".join(got.get("warnings") or []))
        self.assertTrue(got.get("digest"))


class ComposeIntegration(unittest.TestCase):
    """MCP 侧注册与输出（无 mcp SDK 时跳过，但工具名清单必须已含 duanke）。"""

    def test_tool_name_registered(self):
        self.assertIn("duanke", core.TOOL_NAMES)

    def test_mcp_tool_matches_library(self):
        try:
            import server as srv
        except Exception as e:  # 没装 mcp SDK
            self.skipTest("MCP SDK 不可用：%s" % e)
        got = srv.compose_mod.compose(**ARGS)
        lib = compose_mod.compose(**ARGS)
        self.assertEqual(got["schema"], lib["schema"])
        self.assertEqual([i["id"] for i in got["rules"]["hits"]],
                         [i["id"] for i in lib["rules"]["hits"]])


if __name__ == "__main__":
    unittest.main()
