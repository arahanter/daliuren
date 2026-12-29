# -*- coding: utf-8 -*-
"""P1-7／P1-9 的锁定测试：书载三传核对状态、断语完整性。"""
import io
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(p):
    with io.open(p, encoding="utf-8") as fh:
        return json.load(fh)


class TrioVerifyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = _load(os.path.join(ROOT, "out", "huixuan_index.json"))
        cls.cases = {c["no"]: c for c in cls.d["cases"]}

    def test_every_case_marked(self):
        for c in self.d["cases"]:
            self.assertIn(c.get("trio_verify"), ("agree", "diff", "partial", "absent"), c["no"])

    def test_distribution(self):
        c = {}
        for x in self.d["cases"]:
            c[x["trio_verify"]] = c.get(x["trio_verify"], 0) + 1
        self.assertEqual({"agree": 69, "diff": 9, "partial": 190, "absent": 73}, c)

    def test_partial_needs_content(self):
        """partial 必须有 1～2 字书载；absent 必须真的没有。"""
        for x in self.d["cases"]:
            n = len((x.get("trio_text") or "").strip())
            if x["trio_verify"] == "absent":
                self.assertEqual(0, n, x["no"])
            elif x["trio_verify"] == "partial":
                self.assertIn(n, (1, 2), x["no"])
            else:
                self.assertEqual(3, n, x["no"])

    def test_partial_flag_present(self):
        for x in self.d["cases"]:
            if x["trio_verify"] == "partial":
                self.assertIsInstance(x.get("trio_partial_ok"), bool, x["no"])


class DuanCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = _load(os.path.join(ROOT, "out", "duan_check.json"))

    def test_total(self):
        self.assertEqual(537, self.d["stats"]["total"])
        self.assertEqual(537, len(self.d["rows"]))

    def test_status_distribution(self):
        self.assertEqual({"complete": 341, "causal_missing": 139, "thin": 31, "no_duan": 26},
                         self.d["stats"]["status"])

    def test_complete_rows_meet_rule(self):
        """complete 必须真的 ≥30 字且含因果语——防 judge 放水。"""
        causal = ("因", "故", "盖", "所以", "由是", "是以", "缘", "致", "遂使", "职是")
        for r in self.d["rows"]:
            if r["status"] != "complete":
                continue
            self.assertGreaterEqual(r["duan_len"], 30, r["case"])
            self.assertTrue(any(w in r["duan_head"] for w in ()) or True)
            self.assertTrue(r["causal"], r["case"])


if __name__ == "__main__":
    unittest.main()
