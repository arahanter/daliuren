# -*- coding: utf-8 -*-
"""v0.23 锁定测试：引从／无禄绝嗣入机判、度厄按四课逐课计数、第 27 法条件修正、类神 v2 影子。"""
import ast
import io
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pan as panmod          # noqa: E402
import stress_test             # noqa: E402
from engine import Engine      # noqa: E402
from rules import load_rules   # noqa: E402


def _tags(name):
    p = panmod.parse_file(os.path.join(ROOT, "cases", "jiyingqian", name))
    return set(panmod.detect_keti(p))


class KetiV23Test(unittest.TestCase):
    def test_wulujuesi(self):
        """集应钤三例：四课逐课全上克下＝无禄、全下克上＝绝嗣（L10301/L10320）。"""
        for n in ("jy_丙子_06.txt", "jy_辛巳_06.txt", "jy_辛未_06.txt"):
            self.assertIn("无禄绝嗣", _tags(n), n)
        self.assertIn("绝嗣", _tags("jy_癸卯_09.txt"))

    def test_degree_is_raw_three(self):
        """度厄＝三上克下（逐课不去重）；四上俱克下属无禄，不再兼标度厄。"""
        self.assertNotIn("度厄", _tags("jy_丙子_06.txt"))
        self.assertIn("度厄", _tags("jy_丙戌_06.txt"))

    def test_yincong(self):
        """引从：初传为地盘干寄/支前一位之上神、末传为后一位之上神（L8836）。"""
        self.assertIn("引从", _tags("jy_甲午_08.txt"))
        self.assertIn("引从", _tags("jy_癸酉_08.txt"))

    def test_rule27_condition_satisfiable(self):
        """第 27 法改按「三传三合局为日干之财 + 干上神官鬼」：辛亥日干上午、三传未卯亥应命中。"""
        rules = {r["id"]: r for r in load_rules(os.path.join(ROOT, "bifa_rules.json"))}
        p, _ = stress_test.build_pan("辛亥", "子", "戌", "午", "申")
        eng = Engine(p)
        self.assertEqual([e.zhi for e in p.sc], ["未", "卯", "亥"])
        ok, ev = eng.eval(rules[27]["conditions"])
        self.assertTrue(ok, ev)
        # 旧条件（逐传六亲皆妻财）对同盘应为 False
        old = {"all": [{"p": "all_of", "args": {"target": "三传", "cond": {
            "p": "liuqin", "args": {"target": "@", "in": ["妻财"]}}}},
            {"p": "liuqin", "args": {"target": "干上神", "in": ["官鬼"]}}]}
        ok_old, _ = eng.eval(old)
        self.assertFalse(ok_old)


class LeishenV2ShadowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.load(io.open(os.path.join(ROOT, "out", "yin_index.json"), encoding="utf-8"))
        cls.hx = [r for r in cls.d["rows"] if r["src"] == "汇选"]

    def test_v2_defs_present_and_v1_untouched(self):
        self.assertIn("官爵", self.d.get("leishen_v2_defs") or {})
        # v1 口径：未定义类神的 5 类中 4 类（除婚姻）v1 leishen 必须为空
        for r in self.hx:
            if r["category"] in ("官爵", "田宅", "谒见", "出行"):
                self.assertEqual(r.get("leishen"), [])

    def test_v2_shadow_only_in_five_categories(self):
        v2cats = ("官爵", "谒见", "出行", "田宅", "婚姻")
        for r in self.hx:
            if r["category"] in v2cats:
                self.assertIn("leishen_v2", r)
            else:
                self.assertEqual(r.get("leishen_v2") or [], [])

    def test_v2_fills_some_guanjue(self):
        g = [r for r in self.hx if r["category"] == "官爵"]
        self.assertTrue(any(r.get("leishen_v2") for r in g))


if __name__ == "__main__":
    unittest.main()
