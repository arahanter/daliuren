# -*- coding: utf-8 -*-
"""占类引证流程检验（V10.3 第八章）的锁定测试。"""
import io
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import check_yinzheng as cy  # noqa: E402


class YinZhengTest(unittest.TestCase):
    def test_category_table_covers_draft(self):
        # 草案列 16 类 + 2026-10-25 检验后补的五类
        self.assertEqual(len(cy.DRAFT_CATS), 21)
        for c in ("终身", "流年", "来意", "谒见", "占梦"):
            self.assertIn(c, cy.DRAFT_CATS)

    def test_three_flags_all_set(self):
        a = {"keti": {"元首"}, "trio": ["子", "寅", "辰"], "lq": ["父母"],
             "chu": "子", "mo": "辰", "jiang": ["青龙"]}
        b = {"keti": {"元首", "间传"}, "trio": ["子", "寅", "辰"], "lq": ["父母"],
             "chu": "子", "mo": "辰", "jiang": ["青龙"]}
        s, why, flags = cy.score(a, b)
        self.assertEqual(flags, (True, True, True))
        self.assertGreaterEqual(s, 2)

    def test_flag_trio_only(self):
        a = {"keti": {"元首"}, "trio": ["子", "寅", "辰"], "lq": ["父母"],
             "chu": "子", "mo": "辰", "jiang": []}
        b = {"keti": {"返吟"}, "trio": ["子", "午", "辰"], "lq": ["官鬼"],
             "chu": "子", "mo": "未", "jiang": []}
        _, _, flags = cy.score(a, b)
        self.assertEqual(flags, (False, True, False))

    def test_flag_none_when_unrelated(self):
        a = {"keti": {"元首"}, "trio": ["子", "寅", "辰"], "lq": ["父母"],
             "chu": "子", "mo": "辰", "jiang": []}
        b = {"keti": {"涉害"}, "trio": ["卯", "巳", "未"], "lq": ["妻财"],
             "chu": "卯", "mo": "未", "jiang": []}
        s, why, flags = cy.score(a, b)
        self.assertEqual(flags, (False, False, False))
        self.assertEqual(s, 0)

    def test_index_lines_unique(self):
        p = os.path.join(ROOT, "out", "huixuan_index.json")
        with io.open(p, encoding="utf-8") as f:
            cases = json.load(f)["cases"]
        lines = [c["line"] for c in cases]
        self.assertEqual(len(lines), len(set(lines)), "索引行号有重复，先跑 fix_index_lines.py")

    def test_case_count(self):
        self.assertGreaterEqual(len(cy.load_cases()), 341)


if __name__ == "__main__":
    unittest.main()
