# -*- coding: utf-8 -*-
"""百法 → 《六壬大全》行号映射（data/bifa_lines.json）的锁定测试。

之前 compose 用「歌诀前 8 字」FTS 检索，13/100 法因底本异文查不到行号；
这里锁住 100/100 覆盖与关键行的标定（锚点课 59/86/88）。
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mcp_server"))

PATH = os.path.join(ROOT, "data", "bifa_lines.json")


class BifaLinesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PATH, encoding="utf-8") as fh:
            cls.d = json.load(fh)
        cls.lines = cls.d["lines"]

    def test_full_coverage(self):
        self.assertEqual(self.d["count"], 100)
        self.assertEqual(self.d["missing"], [])
        missing = [i for i in range(1, 101)
                   if not (self.lines.get(str(i)) or {}).get("lines")]
        self.assertEqual(missing, [])

    def test_every_entry_has_quote_and_book(self):
        for k, v in self.lines.items():
            self.assertEqual(v["book"], "六壬大全", k)
            self.assertTrue(v["lines"], k)
            self.assertTrue(v["quote"], k)
            self.assertLessEqual(len(v["quote"]), 205, k)

    def test_anchor_rules_calibrated(self):
        self.assertEqual(self.lines["59"]["lines"], "13946-13950")
        self.assertEqual(self.lines["86"]["lines"], "14431-14443")
        self.assertEqual(self.lines["88"]["lines"], "14466-14471")

    def test_formerly_missing_rules_now_present(self):
        """这 13 法旧路线查不到（须/雖、逢/乘、相/皆、煞/殺 等异文），现在全部有行号。"""
        for rid in (12, 14, 16, 18, 20, 22, 28, 46, 47, 64, 84, 99, 100):
            v = self.lines.get(str(rid)) or {}
            self.assertTrue(v.get("lines"), "第%d法缺行号" % rid)
            self.assertTrue(v.get("quote"), "第%d法缺引文" % rid)


if __name__ == "__main__":
    unittest.main()
