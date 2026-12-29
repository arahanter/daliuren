# -*- coding: utf-8 -*-
"""课体判据锁定测试（v0.3 新增的 8 个课体）。

用例全部取自 `out/keti_regress.json` 实跑结果，盘由 `stress_test.build_pan`
按「时支卯 + 月将」确定性重建，因此可复现。

运行：
    python tests\\test_keti_pan.py
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from pan import detect_keti            # noqa: E402
from stress_test import build_pan     # noqa: E402


def _keti(day, yuejiang):
    p, _ = build_pan(day, "卯", "卯", "子", yuejiang)
    return detect_keti(p)


def test_yuandai():
    # 大全卷九 L11991「凡孟神發用，傳皆四孟」；甲子日伏吟（月将卯）
    assert "元胎" in _keti("甲子日", "卯")


def test_zhanguan():
    # 大全卷七 L9197「魁罡加日辰發用」；戊申日 k=5 干上戌 / 初传戌
    tags = _keti("戊申日", "申")
    assert "斩关" in tags


def test_jianchuan():
    # 大全卷九 L12119「凡課間位作三傳」；甲子日 辰午申
    assert "间传" in _keti("甲子日", "巳")


def test_sanjiao():
    # 大全卷八 L9717《曾门》「三傳俱得四仲」；甲子日 午卯子
    assert "三交" in _keti("甲子日", "子")


def test_duie():
    # 大全卷八 L10239「三上克下，或三下賊上」；甲子日 寅酉辰
    assert "度厄" in _keti("甲子日", "戌")


def test_jiaai():
    # 大全卷九 L11955《心镜》「三傳四季」；乙丑日 辰丑戌
    assert "稼穑" in _keti("乙丑日", "卯")


def test_zhuolun():
    # 大全卷七 L8770「卯加庚或加辛為用」；乙丑日 卯戌巳
    assert "斫轮" in _keti("乙丑日", "戌")


def test_xiumu():
    # 大全卷十 L13027「斫輪課中，卯為空亡者」；戊申日 卯加申而卯空
    tags = _keti("戊申日", "申")
    assert "斫轮" in tags and "朽木难雕" in tags


def test_zhuyin():
    # 大全卷七 L8713「戌加巳中傳」；丁卯日 巳戌卯
    assert "铸印" in _keti("丁卯日", "申")


def test_bikou():
    # 大全卷十 L13666「但旬尾加旬首即有閉口之意」；甲子日（旬首子、旬尾酉）月将丑
    assert "闭口" in _keti("甲子日", "丑")


def test_lide():
    # 大全卷九 L11629「凡天乙立卯酉，為勵德課」；甲子日月将丑，贵人临卯
    assert "励德" in _keti("甲子日", "丑")


def test_wuyin():
    # 大全卷八 L10172「蕪淫乃干支上神互克下」；甲子日 干上被支上神克、支上被干上神克
    assert "芜淫" in _keti("甲子日", "亥")


def test_jieli():
    # 大全卷八 L10172「解離乃干支互克上神」；甲子日月将未
    assert "解离" in _keti("甲子日", "未")


def test_yinyi():
    # 大全卷八 L9911「初傳卯酉為用，將乘後合」；乙丑日月将未，卯发用乘六合
    assert "淫泆" in _keti("乙丑日", "未")


def test_buque_dedupe():
    # 四课重复（不备之课）时同一处贼克只算一次：甲子日月将丑，
    # 支上戌、第三课亦戌，书判元首三传戌申午（《集应钤》甲子日第三课）
    p, _ = build_pan("甲子日", "卯", "卯", "子", "丑")
    assert p.sk[1].zhi == p.sk[2].zhi == "戌"
    assert "".join(e.zhi for e in p.sc) == "戌申午"
    from pan import classify_ke
    assert classify_ke(p) == "元首"


def test_fuyin_mo_chong():
    # 伏吟末传刑回初传时取中传之冲：大全卷六 L8023「若遇自刑，更用沖處也」
    # 书例 丁卯日/己卯日第一课「卯子午」，非「卯子卯」
    for day in ("丁卯日", "己卯日"):
        p, _ = build_pan(day, "卯", "卯", "子", "卯")
        assert "".join(e.zhi for e in p.sc) == "卯子午", day


def test_sanqi():
    # 大全卷六 L8312「得旬日之奇發用或入傳」；甲子旬奇丑，月将子三传午卯子（卯为干奇）
    tags = _keti("甲子日", "子")
    assert "三奇" in tags


def test_liuyi():
    # 大全卷六 L8404「旬首之儀發用或入傳」；甲子日旬首子，月将子三传午卯子
    assert "六仪" in _keti("甲子日", "子")


def test_longzhan():
    # 大全卷八 L11224「其餘日卯酉上發用者，亦是龍戰卦」；甲午日 月将戌 初传酉
    assert "龙战" in _keti("甲午日", "戌")


def test_tianwang():
    # 大全卷八 L10965「占時與用神同克日，為天網課」；戊子日 月将子 占时卯与初传寅皆木克土
    assert "天网" in _keti("戊子日", "子")


def test_jiuchou():
    # 大全卷九 L11455「乙卯…四仲時占，醜臨日加四仲上發用」；乙卯日 月将子 初传丑
    assert "九丑" in _keti("乙卯日", "子")


def test_youzi():
    # 大全卷八 L9538「三傳皆土，遇旬丁天馬為用」；乙巳日 月将子 三传丑戌未
    assert "游子" in _keti("乙巳日", "子")


def test_tianyu():
    # 大全卷八 L10835「囚死墓神發用」；乙丑日 月将午 初传未（木墓）
    assert "天狱" in _keti("乙丑日", "午")


def test_bazhuan_youke_yong_changfa():
    # 卷六 L7844《订讹》「八專…克克照常，以克、賊、比、涉等項論」
    # 甲寅日（干支同位）月将巳：干上辰、支上辰，两课皆下贼上，取涉害复等得辰，
    # 中末依天盘相因 → 辰午申（《集应钤》甲寅日第十一课同）
    from stress_test import build_pan as _bp
    p, r = _bp("甲寅日", "卯", "卯", "子", "巳")
    assert (r["chu"], r["zhong"], r["mo"]) == ("辰", "午", "申"), r
    assert "八专" not in r["men"]


def test_bazhuan_ming_classify():
    # 八专日有克者不名「八专」：classify_ke 应给 涉害／重审／元首
    from pan import classify_ke
    p, _ = build_pan("甲寅日", "卯", "卯", "子", "巳")
    assert classify_ke(p) != "八专", classify_ke(p)


class KetiPanTest(unittest.TestCase):
    """把上面每个 test_* 函数显式注册成用例。

    这样 `python -m unittest discover -s tests` 能收集到它们——
    此前这些函数不是 TestCase 方法，discover 只跑到 test_bifa.py 的 17 条，
    课体测试等于没进测试门禁。
    """


def _bind(fn):
    def _t(self):
        fn()
    _t.__doc__ = fn.__doc__
    return _t


for _n, _f in sorted(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(KetiPanTest, _n, _bind(_f))


if __name__ == "__main__":
    unittest.main(verbosity=2)
