# -*- coding: utf-8 -*-
"""毕法赋规则库测试。

运行：
    cd bifa && python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from pan import parse_file, parse_text, liuqin, detect_keti, xun_info, stage_of, yima_of   # noqa: E402
from engine import Engine                                                    # noqa: E402
from rules import load_rules, run_match                                      # noqa: E402

CASE1 = os.path.join(ROOT, "cases", "case_20261014_xinyou.txt")
CASE2 = os.path.join(ROOT, "cases", "case_20261019_bingyin.txt")
CASE3 = os.path.join(ROOT, "cases", "case_20261023_renyin_lianru.txt")   # 合成：73 法正格
CASE4 = os.path.join(ROOT, "cases", "case_20261023_gengchen_fanyin.txt")  # 合成：73 法子格
EXAMPLES = os.path.join(ROOT, "data", "rules_example.json")


class TestPan(unittest.TestCase):
    def test_case1_parse(self):
        p = parse_file(CASE1)
        self.assertEqual(p.day_gan, "辛")
        self.assertEqual(p.day_zhi, "酉")
        self.assertEqual(p.hour_zhi, "亥")
        self.assertEqual(p.month_zhi, "戌")
        self.assertEqual(p.yuejiang, "辰")
        self.assertEqual(p.kong_day, ("子", "丑"))
        self.assertEqual(p.kong_hour, ("辰", "巳"))
        self.assertEqual([e.zhi for e in p.sc], ["未", "子", "巳"])
        self.assertEqual([e.jiang for e in p.sc], ["白虎", "朱雀", "玄武"])
        self.assertEqual([e.note for e in p.sc], ["父母", "子孙", "官鬼"])
        self.assertEqual(p.sk[0].zhi, "卯")
        self.assertEqual(p.sk[2].zhi, "寅")
        self.assertEqual(p.guiren_kind(), "夜")
        self.assertEqual(p.warnings, [])
        # 四课三下贼上 → 兼度厄课（大全卷八 L10239「凡四課內三上克下，或三下賊上，為度厄課」）
        # v0.4：补励德（大全卷九 L11629 天乙立卯酉）、解离（卷八 L10172 干支互克上神）
        self.assertEqual(detect_keti(p), {"涉害", "度厄", "励德", "解离"})

    def test_case2_parse(self):
        p = parse_file(CASE2)
        self.assertEqual(p.day_gan, "丙")
        self.assertEqual(p.day_zhi, "寅")
        self.assertEqual(p.benming, "壬戌")
        self.assertEqual(p.benming and p.get("年命上神").zhi, "辰")
        self.assertEqual(p.get("年命上神").jiang, "白虎")
        self.assertEqual([e.zhi for e in p.sc], ["寅", "申", "寅"])
        self.assertEqual(p.sk[0].zhi, "亥")
        self.assertEqual(p.sk[2].zhi, "申")
        self.assertEqual(p.guiren_zhi(), "酉")
        self.assertIn("返吟", detect_keti(p))

    def test_case3_parse(self):
        """第73法正格用例：壬寅日 辰巳午 连茹、辰巳旬空。"""
        p = parse_file(CASE3)
        self.assertEqual(p.warnings, [])
        self.assertEqual([e.zhi for e in p.sc], ["辰", "巳", "午"])
        self.assertEqual(p.kong_day, ("辰", "巳"))
        self.assertIn("连茹空", detect_keti(p))

    def test_case4_parse(self):
        """第73法子格用例：庚辰日 返吟，初传寅两受克。"""
        p = parse_file(CASE4)
        self.assertEqual(p.warnings, [])
        self.assertEqual([e.zhi for e in p.sc], ["寅", "寅", "寅"])
        self.assertIn("返吟", detect_keti(p))

    def test_tables(self):
        self.assertEqual(liuqin("辛", "未"), "父母")
        self.assertEqual(liuqin("丙", "申"), "妻财")
        self.assertEqual(stage_of("金", "寅"), "绝")
        self.assertEqual(stage_of("火", "亥"), "绝")
        self.assertEqual(stage_of("火", "戌"), "墓")
        self.assertEqual(yima_of("寅"), "申")
        self.assertEqual(xun_info("辛酉")[0], "甲寅")
        self.assertEqual(set(xun_info("辛酉")[2]), {"子", "丑"})


class TestInputVariants(unittest.TestCase):
    def _text(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_reversed_sike_autofix(self):
        """四课若写成「上神在前」，程序应自动翻转并给出提示。"""
        t = self._text(CASE2)
        old = "　　四课：丙亥, 亥巳, 寅申, 申寅"
        assert old in t
        swapped = "　　四课：亥丙, 巳亥, 申寅, 寅申"
        p = parse_text(t.replace(old, swapped))
        self.assertTrue(any("翻转" in w for w in p.warnings), p.warnings)
        self.assertEqual(p.sk[0].zhi, "亥")
        self.assertEqual(p.sk[0].note, "丙")

    def test_missing_line_raises(self):
        t = self._text(CASE1)
        broken = "\n".join(l for l in t.split("\n") if not l.startswith("十二天盘支"))
        with self.assertRaises(ValueError):
            parse_text(broken)


class TestEngine(unittest.TestCase):
    def setUp(self):
        with open(EXAMPLES, encoding="utf-8") as f:
            self.rules = {r["id"]: r for r in json.load(f)}
        self.p1 = parse_file(CASE1)
        self.p2 = parse_file(CASE2)

    def check(self, rid, pan, expect):
        ok, ev = Engine(pan).eval(self.rules[rid]["conditions"])
        self.assertEqual(ok, expect, "第%d法：%s" % (rid, ev))

    def test_case1_expected(self):
        for rid, exp in [(25, True), (32, True), (37, True)]:
            self.check(rid, self.p1, exp)
        for rid in (21, 63, 76, 79):
            self.check(rid, self.p1, False)

    def test_case2_expected(self):
        for rid in (21, 63, 76, 79):
            self.check(rid, self.p2, True)
        for rid in (25, 32, 37):
            self.check(rid, self.p2, False)


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "bifa_rules.json")), "规则库尚未生成")
class TestRuleLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_rules(os.path.join(ROOT, "bifa_rules.json"))
        cls.p1 = parse_file(CASE1)
        cls.p2 = parse_file(CASE2)

    def test_complete(self):
        self.assertEqual([r["id"] for r in self.rules], list(range(1, 101)))

    def test_required_fields(self):
        req = ["id", "name", "name_simp", "original", "plain", "category",
               "judge", "conditions", "evidence_note", "annotation",
               "machine_note", "needs"]
        for r in self.rules:
            for f in req:
                self.assertIn(f, r, "第%d法缺字段 %s" % (r["id"], f))
            self.assertIn(r["judge"], {"auto", "hint", "manual"})
            if r["judge"] != "manual":
                self.assertIsNotNone(r["conditions"], "第%d法缺条件" % r["id"])

    def test_no_eval_errors(self):
        for r in self.rules:
            if r["judge"] == "manual":
                continue
            for pan in (self.p1, self.p2):
                try:
                    Engine(pan).eval(r["conditions"])
                except Exception as e:
                    self.fail("第%d法求值异常：%s" % (r["id"], e))

    def test_regression_hits(self):
        res1 = run_match(self.p1, self.rules, Engine)
        got1 = {r["id"] for r in res1["hits"]}
        self.assertTrue({25, 32, 37} <= got1, "20261014 课应命中 25/32/37，实际 %s" % sorted(got1))
        res2 = run_match(self.p2, self.rules, Engine)
        got2 = {r["id"] for r in res2["hits"]}
        self.assertTrue({21, 63, 76, 79} <= got2, "20261019 课应命中 21/63/76/79，实际 %s" % sorted(got2))

    def test_rule73_auto_positive(self):
        """连茹空＋六处官鬼 为正格，第73法已由 hint 升为 auto。"""
        pan = parse_file(CASE3)
        res = run_match(pan, self.rules, Engine)
        self.assertIn(73, {r["id"] for r in res["hits"]})

    def test_rule73_no_false_positive(self):
        for path in (CASE1, CASE2):
            pan = parse_file(path)
            res = run_match(pan, self.rules, Engine)
            self.assertNotIn(73, {r["id"] for r in res["hits"]},
                             "%s 不应命中第73法" % os.path.basename(path))

    def test_rule73_subcase_documented_not_hit(self):
        """「克处回归又受克」注文自云「还似」，只作子格：丙寅、庚辰两课满条件而不入命中。"""
        r73 = [r for r in self.rules if r["id"] == 73][0]
        self.assertEqual(len(r73.get("subcases") or []), 1)
        sub = r73["subcases"][0]["conditions"]
        for path in (CASE2, CASE4):
            pan = parse_file(path)
            self.assertTrue(Engine(pan).eval(sub)[0],
                            "%s 应满足第73法子格条件" % os.path.basename(path))
            self.assertFalse(Engine(pan).eval(r73["conditions"])[0],
                             "%s 不应命中第73法正格" % os.path.basename(path))

    def test_rule10_positive(self):
        """集应钤辛亥日第八课：斫轮（卯临申）＋初传卯空 → 第10法命中。"""
        pan = parse_file(os.path.join(ROOT, "cases", "case_jiyingqian_xinhai08.txt"))
        res = run_match(pan, self.rules, Engine)
        self.assertIn(10, {r["id"] for r in res["hits"]})

    def test_rule10_counter_example(self):
        """占验500：庚上神卯空而初传戌，邵彦和自云「徒有斫轮虚名」，非正格，不得命中。"""
        pan = parse_file(os.path.join(ROOT, "cases", "huixuan", "hx_500_庚戌亥辰.txt"))
        res = run_match(pan, self.rules, Engine)
        self.assertNotIn(10, {r["id"] for r in res["hits"]},
                         "占验500 不成斫轮格，不应命中第10法")
        r10 = [r for r in self.rules if r["id"] == 10][0]
        self.assertIn("cases/huixuan/hx_500_庚戌亥辰.txt", (r10.get("cases") or {}).get("counter", []))

    def test_renshen_yikao_hits(self):
        """壬申日戌时占艺考：华盖覆日/将逢内战/干支乘墓 三条命中必须同时成立。

        该课原注正举「如壬申、壬辰二日辰加壬为用」，是用例中最没争议的一条；
        立此锚点，防止只列提示条（第3法）而漏报命中条。
        """
        pan = parse_file(os.path.join(ROOT, "cases", "anchors", "case_20261025_renshen_yikao.txt"))
        res = run_match(pan, self.rules, Engine)
        got = {r["id"] for r in res["hits"]}
        self.assertTrue({59, 86, 88} <= got, "缺命中条：%s" % sorted({59, 86, 88} - got))

    def test_renshen_yikao_hints(self):
        """同课：帘幕贵人（第3）与制鬼之位（第68）只应为提示，不得升为命中。"""
        pan = parse_file(os.path.join(ROOT, "cases", "anchors", "case_20261025_renshen_yikao.txt"))
        res = run_match(pan, self.rules, Engine)
        hints = {r["id"] for r in res["hints"]}
        hits = {r["id"] for r in res["hits"]}
        self.assertTrue({3, 68} <= hints, "缺提示条：%s" % sorted({3, 68} - hints))
        self.assertFalse({3, 68} & hits, "提示条不得进命中层：%s" % sorted({3, 68} & hits))

    def test_renshen_yikao_benming(self):
        """年命录全（戊子）时第3法应有据可查；未录年命时不应凭干支上神误判。"""
        pan = parse_file(os.path.join(ROOT, "cases", "anchors", "case_20261025_renshen_yikao.txt"))
        self.assertEqual(pan.benming, "戊子")
        res = run_match(pan, self.rules, Engine)
        hint3 = [r for r in res["hints"] if r["id"] == 3][0]
        self.assertIn("年命上神", hint3.get("_evidence", ""))

    def test_guiben_predicate(self):
        ok2, ev2 = Engine(self.p2).eval({"p": "guiben", "args": {"target": "初传", "op": "克"}})
        ok1, _ = Engine(self.p1).eval({"p": "guiben", "args": {"target": "初传", "op": "克"}})
        self.assertTrue(ok2, ev2)
        self.assertFalse(ok1)


if __name__ == "__main__":
    unittest.main()
