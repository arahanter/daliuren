# -*- coding: utf-8 -*-
"""回归闸门测试：把报告里的数字变成测试断言。

`tools/gates.py` 里的阈值就是这条测试的期望；任一闸门退步，本测试失败。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from gates import run_gates                      # noqa: E402


class GatesTest(unittest.TestCase):
    def test_all_gates_pass(self):
        results = run_gates(quiet=True)
        bad = [r for r in results if not r["ok"]]
        msg = "；".join("%s 实测 %r（判据 %s %r）" % (r["gate"], r["value"], r["op"], r["threshold"])
                       for r in bad)
        self.assertEqual(bad, [], msg="回归闸门未过：" + msg)


if __name__ == "__main__":
    unittest.main(verbosity=2)
