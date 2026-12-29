# -*- coding: utf-8 -*-
"""《壬占汇选》真年月课例测试（v0.8 新增）。

这批课例的价值在于「年月日时将全为原文所载」，故测试重点：
  1. 干支补正（五虎遁月干、五鼠遁时干）算得对；
  2. 月将必须落在月建对应的中气范围内（正月亥、九月卯……）；
  3. 生成物可被 parse_file 读回，且带真实年干支、无「推定」标注；
  4. 年月神煞类规则（推定盘上被降级的那 9 条）在真盘上能正常命中。
"""
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pan as pan_mod                  # noqa: E402
import rules as rules_mod              # noqa: E402
import cases_from_huixuan as HX        # noqa: E402
from engine import Engine              # noqa: E402

CASE = os.path.join(ROOT, "cases", "huixuan", "hx_020_甲子寅巳.txt")
CASE60 = os.path.join(ROOT, "cases", "huixuan", "hx_031_乙丑未丑.txt")


def test_wuhu_dun():
    # 丁年正月壬寅、十一月壬子；甲年正月丙寅
    assert HX.month_gan("丁", "寅") == "壬"
    assert HX.month_gan("丁", "子") == "壬"
    assert HX.month_gan("甲", "寅") == "丙"
    assert HX.month_gan("乙", "卯") == "己"


def test_wushu_dun():
    assert HX.hour_gan("甲", "子") == "甲"
    assert HX.hour_gan("乙", "子") == "丙"
    assert HX.hour_gan("甲", "巳") == "己"


def test_jiang_range():
    # 十一月（子月）中气前后：寅/丑
    assert HX.jiang_ok(11, "寅") and HX.jiang_ok(11, "丑")
    assert not HX.jiang_ok(11, "午")
    # 九月（戌月）：辰/卯
    assert HX.jiang_ok(9, "卯") and HX.jiang_ok(9, "辰")
    assert not HX.jiang_ok(9, "午")


def test_case_year_real():
    p = pan_mod.parse_file(CASE)
    assert p.year_zhi == "卯" and p.year_gan == "丁", "年干支未按原文写入"
    assert p.month_gan == "壬" and p.month_zhi == "子"
    assert p.yuejiang == "寅" and p.hour_zhi == "巳"
    assert not any("推定" in k for k in p.extra), "真盘不该有推定标注"


def test_case60_fires_on_real_pan():
    # 甲戌日 子将戌时 十二月：太阳（月将子）临宅，太阳射宅屋光辉 应命中
    p = pan_mod.parse_file(CASE60)
    rs = rules_mod.load_rules(os.path.join(ROOT, "bifa_rules.json"))
    res = rules_mod.run_match(p, rs, Engine)
    ids = [it["id"] for it in res["hits"]]
    assert 60 in ids, "真盘上 #60 应正常命中"


def test_index_consistent():
    import json
    with io.open(os.path.join(ROOT, "out", "huixuan_index.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    st = meta["stats"]
    assert st["ok"] == len(meta["cases"]), "索引条数与统计不符"
    assert st["trio_agree"] >= 1


class HuixuanTest(unittest.TestCase):
    """把 test_* 函数动态注册成用例。"""


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(HuixuanTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
