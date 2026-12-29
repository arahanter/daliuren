# -*- coding: utf-8 -*-
"""课体正名 / 别名 / 三合局 / 遥克细分 的单元测试。

跑法：
    python -m pytest tests/test_keti_vocab.py -q
或（无 pytest 时）：
    python tests/test_keti_vocab.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import keti_vocab as kv
import pan as panmod
from pan import Entity, Pan, JIGONG, xun_info
from stress_test import build_pan


def test_alias():
    assert kv.normalize("反吟") == "返吟"
    assert kv.normalize("比用") == "知一"
    assert kv.normalize("虎视") == "昴星"
    assert kv.normalize("玄胎") == "元胎"
    assert kv.normalize("洗女") == "淫泆"
    assert kv.normalize("杜塞") == "间传"
    assert kv.normalize("无禄") == "无禄绝嗣"
    assert kv.normalize("元首") == "元首"      # 正名不动


def test_normalize_set():
    assert kv.normalize_set(["比用", "知一", "虎视", ""]) == ["知一", "昴星"]


def test_sanhe_name():
    assert kv.sanhe_name(("亥", "卯", "未")) == "曲直"
    assert kv.sanhe_name(("寅", "午", "戌")) == "炎上"
    assert kv.sanhe_name(("巳", "酉", "丑")) == "从革"
    assert kv.sanhe_name(("申", "子", "辰")) == "润下"
    assert kv.sanhe_name(("子", "丑", "寅")) is None


def _pan_with_sk(day_gz, offset, hour_zhi="卯"):
    """按偏移造盘，只用到四课（天将随意）。"""
    from pan import ZHI, GAN
    p = Pan()
    p.day_gan, p.day_zhi = day_gz[0], day_gz[1]
    p.hour_gan, p.hour_zhi = GAN[0], hour_zhi
    p.yuejiang = ZHI[(ZHI.index(hour_zhi) + offset) % 12]
    x1, x2, kong, _ = xun_info(day_gz)
    p.xunshou, p.xunwei, p.kong_day = x1, x2, kong
    p.kong_hour = kong
    p.layout = {}
    for i, dp in enumerate(ZHI):
        p.layout[dp] = {"tianpan": ZHI[(i + offset) % 12], "jiang": None, "dungan": ""}
    p.tianpan2dipan = {v["tianpan"]: k for k, v in p.layout.items()}
    p.sk = []
    ups = p.layout[JIGONG[p.day_gan]]["tianpan"]
    pairs = [(p.day_gan, ups)]
    pairs.append((ups, p.layout[ups]["tianpan"]))
    uz = p.layout[p.day_zhi]["tianpan"]
    pairs.append((p.day_zhi, uz))
    pairs.append((uz, p.layout[uz]["tianpan"]))
    for i, (xia, shang) in enumerate(pairs):
        dipan = JIGONG[p.day_gan] if i == 0 else xia
        p.sk.append(Entity("第%d课" % (i + 1), zhi=shang, jiang=None, dungan="",
                           dipan=dipan, kong_day=shang in kong, kong_hour=False, note=xia))
    p.sc = []
    p.keti = []
    p.warnings = []
    p.event = ""
    return p


def test_sanhe_tag_for_zhengming():
    """三合局要同时给出「三合局+五行」与课经正名。"""
    found = {}
    for day in ("甲子", "丙寅", "庚午", "壬申"):
        for off in range(12):
            p = build_pan(day, "卯", "卯", "子", __import__("pan").ZHI[(3 + off) % 12])[0]
            tags = panmod.detect_keti(p)
            for nm in ("曲直", "炎上", "从革", "润下"):
                if nm in tags:
                    found.setdefault(nm, 0)
                    found[nm] += 1
            assert not ("三合局" in tags and not ({"曲直", "炎上", "从革", "润下"} & tags))
    assert found, "样本中未出现三合局，测试无效"


def test_yaoke_split():
    """遥克要细分蒿矢（上神克日）/弹射（日克上神）。"""
    hit = {}
    for gan in "甲乙丙丁戊己庚辛壬癸":
        for zhi in "子丑寅卯辰巳午未申酉戌亥":
            day = gan + zhi
            for off in range(12):
                p = _pan_with_sk(day, off)
                if "遥克" not in panmod.classify_ke(p):
                    continue
                tags = panmod.detect_keti(p)
                assert "蒿矢" in tags or "弹射" in tags, (day, off, tags)
                hit["蒿矢" if "蒿矢" in tags else "弹射"] = hit.get("蒿矢" if "蒿矢" in tags else "弹射", 0) + 1
    assert hit.get("蒿矢") and hit.get("弹射"), "蒿矢/弹射未各自出现：%r" % hit


def test_lianzhu_alias():
    """连茹/退茹都要给「连珠」正名。"""
    for day in ("甲子", "乙丑", "丙寅"):
        for off in range(12):
            p = build_pan(day, "卯", "卯", "子", __import__("pan").ZHI[(3 + off) % 12])[0]
            tags = panmod.detect_keti(p)
            if "连茹" in tags or "退茹" in tags:
                assert "连珠" in tags, (day, off, tags)


class KetiVocabTest(unittest.TestCase):
    """把函数式用例注册进 unittest（否则 discover 收集不到）。"""


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(KetiVocabTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
