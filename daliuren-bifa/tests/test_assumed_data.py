# -*- coding: utf-8 -*-
"""推定参数与规则降级测试（v0.7 新增）。

背景：`cases/jiyingqian/*.txt` 是《集应钤》课例的重建盘——原书只给日干支与
四课三传，年、月、占时是重建参数，月将也只是按「时支取卯」定的基准值。
它们能验四课三传、课体、日课类规则，不能验年月神煞类规则。

所以：
  1. 重建课例必须带「推定」行，易兑真实排盘课例不得带（G12）；
  2. 依赖年月/占时/月将的 9 条规则（src/rules.py::ASSUMED_DEP_RULE_IDS）
     在推定盘上只进 hints 并附 _caveat，不得进 hits（G13 管清单一致性）。
"""
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pan                              # noqa: E402
import rules as rules_mod               # noqa: E402
from engine import Engine               # noqa: E402

JY = os.path.join(ROOT, "cases", "jiyingqian", "jy_丁丑_01.txt")
CUR = os.path.join(ROOT, "cases", "case_20261023_renyin_lianru.txt")


def _match(path):
    p = pan.parse_file(path)
    rs = rules_mod.load_rules(os.path.join(ROOT, "bifa_rules.json"))
    return p, rules_mod.run_match(p, rs, Engine)


def test_jy_marked_assumed():
    p, _ = _match(JY)
    assert any("推定" in k for k in p.extra), "集应钤重建课例缺推定标注"


def test_curated_not_assumed():
    p, _ = _match(CUR)
    assert not any("推定" in k for k in p.extra), "易兑真实课例不该带推定标注"


def test_assumed_rule_goes_to_hints():
    # 丁丑日第一课：天马（#89）落在初传，规则条件成立，但本盘月建是推定值
    _p, res = _match(JY)
    ids_hit = [it["id"] for it in res["hits"]]
    ids_hint = {it["id"]: it for it in res["hints"]}
    assert 89 in ids_hint, "推定盘上 #89 天马 应降为提示"
    assert 89 not in ids_hit, "推定盘上 #89 不得进命中"
    assert ids_hint[89].get("_caveat"), "降级项必须带 _caveat 说明"


def test_real_case_rule_stays_hit():
    # 壬寅日连茹课：真实排盘，年月占时均来自易兑，同一批规则照常命中
    _p, res = _match(CUR)
    ids_hit = [it["id"] for it in res["hits"]]
    assert 92 in ids_hit and 60 in ids_hit, "真实盘上 #89/#60/#92 不应被降级"


def test_dep_ids_match_audit():
    import json
    with io.open(os.path.join(ROOT, "out", "assumption_audit.json"), encoding="utf-8") as fh:
        audit = json.load(fh)
    want = sorted(d["id"] for d in audit["dependent_rules"])
    assert want == sorted(rules_mod.ASSUMED_DEP_RULE_IDS), "规则清单与审计不一致，需重跑审计"


class AssumedDataTest(unittest.TestCase):
    """把上面每个 test_* 函数动态注册成用例（与 test_keti_pan.py 同法）。"""


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(AssumedDataTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
