# -*- coding: utf-8 -*-
"""MCP 工具层单测（不依赖 mcp SDK，直接调函数）。

覆盖点（每个都对应一个真实踩过的坑）：
- 锚点课 壬申/戌/卯：三传 辰酉寅、机判 59-86-88 + 3-68（与 CLI 同源）
- 推定年月：依赖年月的命中必须降为提示并带 caveat（否则模型会照错数断课）
- 引文：必须带行号、单条 ≤200 字、超长标 truncated
- 占类索引：默认排除「未定类」；need_partner 只回主库
- 课体：别名归一（反吟→返吟）、未知课体给建议、implemented 由引擎反推
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import core            # noqa: E402
import tools_cite      # noqa: E402
import tools_pan       # noqa: E402
import tools_zhanli    # noqa: E402

ANCHOR = dict(day_gz="壬申", hour_zhi="戌", yuejiang="卯",
              year_zhi="午", month_zhi="戌", benming="戊子")


class TestPaipan(unittest.TestCase):
    def test_gold_anchor(self):
        r = tools_pan.paipan(**ANCHOR)
        self.assertTrue(r["ok"])
        pan = r["pan"]
        self.assertEqual([x["zhi"] for x in pan["san_chuan"]], ["辰", "酉", "寅"])
        self.assertEqual(len(pan["si_ke"]), 4)
        self.assertIn("元首", pan["keti"])
        self.assertIn("斩关", pan["keti"])
        self.assertEqual(pan["kong_day"], ["戌", "亥"])
        self.assertEqual(pan["benming"], "戊子")
        self.assertTrue(pan["guiren"])

    def test_assumed_year_month(self):
        r = tools_pan.paipan(day_gz="壬申", hour_zhi="戌", yuejiang="卯")
        self.assertTrue(r["ok"])
        self.assertEqual(r["assumed"], ["年", "月"])
        self.assertEqual(r["pan"]["assumed"], ["推定"])

    def test_case_text_equivalent(self):
        path = os.path.join(ROOT, "cases", "anchors", "case_20261025_renshen_yikao.txt")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        a = tools_pan.bifa_judge(case_text=text)
        b = tools_pan.bifa_judge(**ANCHOR)
        self.assertEqual([i["id"] for i in a["hits"]], [i["id"] for i in b["hits"]])
        self.assertEqual([i["id"] for i in a["hints"]], [i["id"] for i in b["hints"]])

    def test_bad_ganzhi(self):
        r = tools_pan.paipan(day_gz="壬申申", hour_zhi="戌", yuejiang="卯")
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])

    def test_when_paipan(self):
        """只给公历时间：与锚点课同盘（壬申/戌/卯，三传 辰酉寅）。"""
        r = tools_pan.paipan(when="2026-10-25 19:14")
        self.assertTrue(r["ok"])
        p = r["pan"]
        self.assertEqual(p["day"], "壬申")
        self.assertEqual(p["hour_zhi"], "戌")
        self.assertEqual(p["yuejiang"], "卯")
        self.assertEqual([x["zhi"] for x in p["san_chuan"]], ["辰", "酉", "寅"])
        self.assertTrue(r.get("from_time"))


class TestBifaJudge(unittest.TestCase):
    def test_gold_hits_hints(self):
        r = tools_pan.bifa_judge(**ANCHOR)
        self.assertTrue(r["ok"])
        self.assertEqual([i["id"] for i in r["hits"]], [59, 86, 88])
        self.assertEqual([i["id"] for i in r["hints"]], [3, 68])
        for item in r["hits"]:
            self.assertEqual(item["judge"], "auto")
            self.assertTrue(item["evidence"] or item["original"])

    def test_assumed_downgrade_has_caveat(self):
        path = os.path.join(ROOT, "cases", "jiyingqian", "jy_丁丑_01.txt")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        r = tools_pan.bifa_judge(case_text=text)
        self.assertTrue(r["ok"])
        self.assertNotIn(89, [i["id"] for i in r["hits"]])
        down = [i for i in r["hints"] if i.get("caveat")]
        self.assertTrue(down, "推定盘应有降级提示")
        self.assertTrue(any(i["id"] == 89 for i in r["hints"]))

    def test_assumed_note(self):
        r = tools_pan.bifa_judge(day_gz="壬申", hour_zhi="戌", yuejiang="卯")
        self.assertIn("推定", r.get("assumed_note", ""))


class TestCite(unittest.TestCase):
    def test_lines_and_quote_limit(self):
        r = tools_cite.cite_book("涉害", book="六壬大全", top=5)
        self.assertTrue(r["ok"])
        self.assertGreater(r["count"], 0)
        for item in r["results"]:
            self.assertTrue(item["lines"])
            self.assertLessEqual(len(item["quote"]), core.QUOTE_LIMIT + 2)
            self.assertEqual(item["truncated"], item["quote"].endswith("……"))
        self.assertEqual(r["results"][0]["book"], "六壬大全")

    def test_two_char_query(self):
        # 2 字词曾因 trigram 分词查不到，这里锁死「玄胎」必须能命中
        r = tools_cite.cite_book("玄胎", top=3)
        self.assertGreater(r["count"], 0)

    def test_no_hit_is_ok(self):
        r = tools_cite.cite_book("zzzz不存在的词", top=3)
        self.assertTrue(r["ok"])
        self.assertEqual(r["count"], 0)

    def test_empty_query(self):
        r = tools_cite.cite_book("")
        self.assertFalse(r["ok"])


class TestKeti(unittest.TestCase):
    def test_known_implemented(self):
        r = tools_cite.keti_lookup("斫轮", with_cases=2)
        self.assertTrue(r["known"])
        self.assertEqual(r["normalized"], "斫轮")
        self.assertTrue(r["implemented"])
        self.assertEqual(r["dep"], "structural")
        self.assertTrue(r["cites"])

    def test_alias_normalise(self):
        r = tools_cite.keti_lookup("反吟", with_cases=0)
        self.assertEqual(r["normalized"], "返吟")

    def test_unknown_suggestions(self):
        r = tools_cite.keti_lookup("乱七八糟课", with_cases=0)
        self.assertFalse(r["known"])
        self.assertIsInstance(r["suggestions"], list)

    def test_case_total_is_not_truncated_count(self):
        """case_total 曾恒等于返回条数（5=5），实际「元首」有 51 条。"""
        r = tools_cite.keti_lookup("元首", with_cases=5)
        self.assertEqual(r["cases_returned"], 5)
        self.assertGreater(r["case_total"], 50)

    def test_implemented_subset_of_vocab(self):
        impl = core.implemented_keti()
        self.assertTrue(impl)
        self.assertTrue(impl <= set(core.keti_dep()))


class TestZhanli(unittest.TestCase):
    def test_category(self):
        r = tools_zhanli.zhanli_find(category="疾病", limit=5)
        self.assertTrue(r["ok"])
        self.assertGreater(r["count"], 0)
        for item in r["results"]:
            self.assertIn(item["level"], ("主库", "孤证", "旁证"))
            self.assertTrue(item["line"])
            self.assertTrue(item["case"])

    def test_need_partner(self):
        r = tools_zhanli.zhanli_find(category="疾病", limit=10, need_partner=True)
        self.assertTrue(all(x["partner_count"] >= 1 for x in r["results"]))

    def test_bad_category(self):
        r = tools_zhanli.zhanli_find(category="考试")
        self.assertFalse(r["ok"])
        self.assertIn("合法占类", r["hint"])

    def test_keti_filter(self):
        r = tools_zhanli.zhanli_find(keti="元胎", limit=5)
        self.assertTrue(r["ok"])
        for item in r["results"]:
            self.assertIn("元胎", item["keti"])

    def test_output_contract_for_three_compare(self):
        """返回要有 书名(src/book)、类神、断语质量与断语正文（旧的 duan 是质量标签，已改名）。"""
        r = tools_zhanli.zhanli_find(category="科名", limit=10)
        self.assertTrue(r["ok"])
        by = {x["case"]: x for x in r["results"]}
        self.assertIn("占验6", by)
        x = by["占验6"]
        self.assertEqual(x["book"], "壬占汇选")
        self.assertEqual(x["duan_quality"], "complete")
        self.assertIn("duan_text", x)
        self.assertNotIn("duan", x)
        self.assertTrue(any(x.get("leishen") for x in r["results"]))

    def test_rank_and_compare(self):
        """给 rank_* 后按相关性排序并算三比：占验6（甲子日、辰巳午、三奇）应排第一。"""
        r = tools_zhanli.zhanli_find(category="科名", limit=5,
                                     rank_keti="三奇,干奇", rank_trio="辰酉寅",
                                     rank_day="甲子")
        self.assertTrue(r["ok"] and r["ranked"])
        top = r["results"][0]
        self.assertEqual(top["case"], "占验6")
        self.assertIn("day", top["matched"])
        self.assertTrue(top["compare"]["keti"])
        self.assertIn("compare_pass", top)
        self.assertIn("can_cite", top)
        self.assertGreaterEqual(top["score"], 5)

    def test_trio_filter_is_exact(self):
        r = tools_zhanli.zhanli_find(trio="辰酉寅", limit=20)
        self.assertTrue(r["ok"])
        for item in r["results"]:
            self.assertEqual("".join(item["trio"]), "辰酉寅")

    def test_absent_trio_is_not_counted(self):
        """书未载三传（absent）不能用推盘三传凑三比；partial 仍可作参考计通过。"""
        r = tools_zhanli.zhanli_find(category="科名", limit=50, rank_trio="辰酉寅",
                                     rank_keti="三奇", rank_day="壬申")
        rows = {x["case"]: x for x in r["results"]}
        self.assertIn("占验89", rows)
        self.assertEqual(rows["占验89"]["compare"]["trio"], "unusable(absent)")
        self.assertFalse(rows["占验89"]["can_cite"])
        self.assertEqual(rows["占验6"]["compare"]["trio"], "partial")
        self.assertTrue(rows["占验6"]["can_cite"])


class TestStatus(unittest.TestCase):
    def test_status(self):
        r = tools_cite.library_status(detail=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["mode"], "repo")
        self.assertGreater(r["books_index"]["bytes"], 1_000_000)
        self.assertEqual(len(r["tools"]), 7)
        self.assertIn("duanke", r["tools"])
        self.assertTrue(r["files"]["bifa_rules.json"]["exists"])
        self.assertEqual(r.get("bifa_lines"), 100)


if __name__ == "__main__":
    unittest.main()
