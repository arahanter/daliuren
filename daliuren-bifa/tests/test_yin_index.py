# -*- coding: utf-8 -*-
"""P1「占类 → 可引案索引」的锁定测试。

索引是第八章取案的唯一入口：级别口径一漂，引证就会凭孤证定吉凶。
这里锁四件事——行数、级别分布、关键案的课体/三传、类神定义边界。
"""
import io
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "out", "yin_index.json")


def _load():
    with io.open(IDX, encoding="utf-8") as fh:
        return json.load(fh)


class YinIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = _load()
        cls.hx = [r for r in cls.d["rows"] if r["src"] == "汇选"]
        cls.jy = [r for r in cls.d["rows"] if r["src"] == "集应钤"]
        cls.by_case = {r["case"]: r for r in cls.d["rows"]}

    def test_row_counts(self):
        self.assertEqual(341, len(self.hx))
        self.assertEqual(562, len(self.jy))

    def test_level_distribution(self):
        c = {}
        for r in self.hx:
            c[r["level"]] = c.get(r["level"], 0) + 1
        # 2026-12 重跑基线：八专取传修正后 33 案课体/三传更新，主库 228→233→234、孤证 58→53→52（引从/无禄绝嗣入机判后 占验233 得度厄、占验530 升主库）
        self.assertEqual({"主库": 234, "孤证": 52, "未定类": 55}, c)

    def test_jy_only_side_evidence(self):
        self.assertEqual({"旁证", "未定类"}, {r["level"] for r in self.jy})

    def test_case500(self):
        """占验500：庚上卯空但初传戌，课体比用/知一/芜淫——是 #10 的反例。"""
        r = self.by_case["占验500"]
        self.assertEqual("官爵", r["category"])
        self.assertEqual(9068, r["line"])
        self.assertEqual(["戌", "巳", "子"], r["trio"])
        self.assertIn("比用", r["keti"])
        self.assertNotIn("斫轮", r["keti"])

    def test_case163_isolated(self):
        r = self.by_case["占验163"]
        self.assertEqual("谒见", r["category"])
        self.assertEqual("孤证", r["level"])
        self.assertEqual(["午", "辰", "寅"], r["trio"])

    def test_no_main_case_classes(self):
        """六类无主库可引：婚姻/逃亡/兵战/出行/射覆/寻人（八专修正后盗贼升主库、寻人落孤证）。"""
        main = {}
        for r in self.hx:
            if r["level"] == "主库":
                main[r["category"]] = main.get(r["category"], 0) + 1
        for cat in ("婚姻", "逃亡", "兵战", "出行", "射覆", "寻人"):
            self.assertNotIn(cat, main, "%s 不该有主库案" % cat)

    def test_leishen_only_six_classes(self):
        """草案明文只定义六类类神；其余类别的类神签名必须为空。"""
        six = {"求财", "疾病", "官讼", "科名", "婚姻", "行人"}
        for r in self.hx:
            if r["category"] not in six:
                self.assertEqual([], r["leishen"], "%s 未定义类神却给出签名" % r["case"])

    def test_jy_every_row_has_lesson_line(self):
        """集应钤 562 课必须条条指到课标题行，否则旁证也不可回溯。"""
        for r in self.jy:
            self.assertTrue(r["line"], "%s 缺行号" % r["case"])
        r = self.by_case["丙子日第十课"]
        self.assertEqual(8550, r["line"])
        self.assertEqual("旁证", r["level"])

    def test_new_sources_duanan_and_huixuan_residual(self):
        """v0.25：断案 179 条（旁证为主、含 5 主库）+ 汇选残案 196 条（无盘旁证）入索引。"""
        rows = self.d["rows"]
        da = [x for x in rows if x["src"] == "断案"]
        can = [x for x in rows if x["src"] == "汇选残案"]
        self.assertEqual(len(da), 179)
        self.assertTrue(all(x["level"] in ("主库", "孤证", "旁证", "未定类") for x in da))
        self.assertTrue(any(x["level"] == "主库" for x in da))
        self.assertEqual(len(can), 196)
        self.assertTrue(all(x["level"] in ("旁证", "未定类") for x in can))
        self.assertTrue(all(x["src"] == "汇选" for x in self.hx))   # 汇选 341 未受影响

    def test_trio_verify_column(self):
        """汇选每案都要带「书载三传」核对状态，且分布与 07/13 报告一致。"""
        c = {}
        for r in self.hx:
            tv = r.get("trio_verify")
            self.assertIn(tv, ("agree", "diff", "partial", "absent"), r["case"])
            c[tv] = c.get(tv, 0) + 1
        self.assertEqual({"agree": 69, "diff": 9, "partial": 190, "absent": 73}, c)


if __name__ == "__main__":
    unittest.main()
