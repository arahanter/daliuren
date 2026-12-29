# -*- coding: utf-8 -*-
"""公历时间 → 起盘参数（src/solar_time.py）的锁定测试。

锚点来自 `cases/anchors/case_20261025_renshen_yikao.txt`：
二〇二六年十月二十五日十九时十四分 = 丙午年 戊戌月 壬申日 庚戌时 · 月将卯。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import solar_time as st  # noqa: E402


class SolarTimeTest(unittest.TestCase):
    def test_anchor_datetime(self):
        r = st.at("2026-10-25 19:14")
        self.assertEqual(r["day_gz"], "壬申")
        self.assertEqual(r["hour_zhi"], "戌")
        self.assertEqual(r["yuejiang"], "卯")
        self.assertEqual(r["year_zhi"], "午")
        self.assertEqual(r["month_zhi"], "戌")
        self.assertFalse(r["time_defaulted"])

    def test_other_ganzhi_days(self):
        self.assertEqual(st.day_ganzhi(2026, 10, 14), "辛酉")
        self.assertEqual(st.day_ganzhi(2026, 10, 19), "丙寅")
        self.assertEqual(st.day_ganzhi(2026, 10, 25), "壬申")

    def test_late_zi_switches_day(self):
        r = st.at("2026-10-25 23:30")
        self.assertEqual(r["day_gz"], "癸酉")
        self.assertEqual(r["hour_zhi"], "子")

    def test_formats(self):
        a = st.at("2026年10月25日 19时14分")
        b = st.at("2026/10/25 19:14")
        c = st.at("2026-10-25 19:14")
        for k in ("day_gz", "hour_zhi", "yuejiang", "year_zhi", "month_zhi"):
            self.assertEqual(a[k], c[k])
            self.assertEqual(b[k], c[k])

    def test_no_time_defaults_noon(self):
        r = st.at("2026-10-25")
        self.assertTrue(r["time_defaulted"])
        self.assertEqual(r["hour_zhi"], "午")

    def test_hour_only_forms(self):
        """只写小时（19点/19时/19/T19）必须当 19:00 戌时，不再跌回 12:00 午时。"""
        for s in ("2026-10-25 19点", "2026-10-25 19时", "2026-10-25 19", "2026-10-25T19"):
            r = st.at(s)
            self.assertEqual(r["when"], "2026-10-25 19:00", s)
            self.assertEqual(r["hour_zhi"], "戌", s)
            self.assertFalse(r["time_defaulted"], s)

    def test_invalid_date_chinese_error(self):
        with self.assertRaises(ValueError) as ctx:
            st.at("2026-02-30 10:00")
        self.assertIn("日期不存在", str(ctx.exception))
        with self.assertRaises(ValueError):
            st.at("2025-02-29 10:00")

    def test_lichun_year_boundary(self):
        before = st.at("2026-02-03 10:00")
        after = st.at("2026-02-05 10:00")
        self.assertEqual(before["year_zhi"], "巳")
        self.assertEqual(after["year_zhi"], "午")

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            st.at("随便写的字")
        with self.assertRaises(ValueError):
            st.at("2026-13-40 99:99")


if __name__ == "__main__":
    unittest.main()
