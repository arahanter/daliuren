# -*- coding: utf-8 -*-
"""课名可判性分级（G19）锁定测试：神煞格 / 课体格 边界。"""
import io
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = os.path.join(ROOT, "out", "keti_dep_stats.json")
TABLE = os.path.join(ROOT, "data", "keti_dep.json")


def _st():
    with io.open(STATS, encoding="utf-8") as fh:
        return json.load(fh)


def test_no_unknown():
    assert not _st()["unknown_names"]


def test_rate_all():
    st = _st()
    assert st["occ_all"] == 1338
    # v0.23：引从/无禄绝嗣入机判后 1143→1148
    assert round(st["rate_all"], 4) == 0.8580


def test_rate_structural():
    st = _st()
    assert st["occ_structural"] == 967
    # v0.23：结构口径 935→940 / 967
    assert round(st["rate_structural"], 4) == 0.9721


def test_alias_marked():
    """书内标签必须显式分级，不能混进结构课名。"""
    with io.open(TABLE, encoding="utf-8") as fh:
        names = json.load(fh)["names"]
    for n in ("淫泆", "九丑", "轩盖", "励德"):
        assert names[n]["dep"] == "alias", (n, names[n]["dep"])
    for n in ("天网", "天狱", "龙战"):
        assert names[n]["dep"] in ("needs_hour", "needs_month", "needs_nianming")


class KetiDepTest(unittest.TestCase):
    pass


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(KetiDepTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
