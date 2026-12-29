# -*- coding: utf-8 -*-
"""G18 锁定测试：集应钤 65 条占例必须全部钉到课盘上（P1#8）。"""
import json
import os
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = os.path.join(ROOT, "out", "jiying_zhanli_link.json")


def _rows():
    with open(LINK, encoding="utf-8") as fh:
        return json.load(fh)["rows"]


def test_count():
    assert len(_rows()) == 65


def test_all_linked():
    bad = [r for r in _rows() if not r.get("linked")]
    assert not bad, bad[:3]


def test_levels():
    lv = Counter(r["level"] for r in _rows())
    assert lv["可引"] == 46, lv
    assert lv["旁证（该书无盘）"] == 10, lv


def test_trio_no_conflict():
    bad = [r for r in _rows() if r.get("trio_ok") is False]
    assert not bad, bad[:3]


class JiyingLinkTest(unittest.TestCase):
    pass


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(JiyingLinkTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
