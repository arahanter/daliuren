# -*- coding: utf-8 -*-
"""九宗门取传推导（用于取传核对与压力测试）。

以《大六壬提示词 V10.2》第五章为准则，并保留《六壬大全》涉害计数法（不含所临宫）作对照。
本模块只做辅助核对：断课仍以排盘软件三传为准。
"""
from pan import (
    ZHI, ZHI_WX, ZHI_YINYANG, GAN, GAN_WX, GAN_YINYANG, JIGONG,
    wx_relation, liuqin,
)

# 十干六合
GAN_HE = {"甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛",
          "辛": "丙", "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊"}

# 地支相刑（含方向）
XING = {
    "子": "卯", "卯": "子",
    "寅": "巳", "巳": "申", "申": "寅",
    "丑": "戌", "戌": "未", "未": "丑",
    "辰": "辰", "午": "午", "酉": "酉", "亥": "亥",
}


def _jigong_gans(zhi):
    """某地盘宫所寄天干（可多个）。"""
    return [g for g, z in JIGONG.items() if z == zhi]


def _up_down_relations(pan):
    """四课上下克：返回 (zei列表, ke列表)，每项为课序 0-3。

    四课重复（同地盘同上神）只计一次，理由见 pan._ke_relations。
    """
    zei, ke = [], []
    seen = set()
    for i, e in enumerate(pan.sk):
        xia = e.note
        key = (e.zhi, xia)
        if key in seen:
            continue
        seen.add(key)
        xwx = GAN_WX[xia] if xia in GAN_WX else ZHI_WX[xia]
        swx = ZHI_WX[e.zhi]
        rel = wx_relation(swx, xwx)   # 上 对 下
        if rel == "克":
            ke.append(i)
        elif rel == "被克":
            zei.append(i)
    return zei, ke


def _same_yinyang(zhi, day_gan):
    return ZHI_YINYANG[zhi] == GAN_YINYANG[day_gan]


def _shihai_depth(pan, up_zhi, include_start=True):
    """涉害深浅：上神自所临地盘宫起（或次宫起），顺行回本家，数沿途受克重数。"""
    dipan = pan.tianpan2dipan[up_zhi]
    start = ZHI.index(dipan)
    end = ZHI.index(up_zhi)
    up_wx = ZHI_WX[up_zhi]
    depth = 0
    step = 0
    pos = start
    while True:
        if include_start or step > 0:
            zp = ZHI[pos]
            if wx_relation(ZHI_WX[zp], up_wx) == "克":
                depth += 1
            for g in _jigong_gans(zp):
                if wx_relation(GAN_WX[g], up_wx) == "克":
                    depth += 1
        if pos == end:
            break
        pos = (pos + 1) % 12
        step += 1
        if step > 12:
            break
    return depth


def _shihai(pan, candidates):
    """涉害取用：返回 (上神, 说明)。"""
    depths = []
    for i in candidates:
        up = pan.sk[i].zhi
        depths.append((_shihai_depth(pan, up, True), _shihai_depth(pan, up, False), up, i))
    # 本门：含所临宫
    top = max(d[0] for d in depths)
    best = [d for d in depths if d[0] == top]
    if len(best) == 1:
        return best[0][2], "涉害：%s受克%d重最深" % (best[0][2], top)
    # 临孟（寅申巳亥）
    meng = [b for b in best if ZHI.index(pan.tianpan2dipan[b[2]]) in (2, 8, 5, 11)]
    if len(meng) == 1:
        return meng[0][2], "涉害见机：%s临孟" % meng[0][2]
    if len(meng) > 1:
        best = meng
    else:
        zh = [b for b in best if ZHI.index(pan.tianpan2dipan[b[2]]) in (0, 6, 3, 9)]
        if len(zh) == 1:
            return zh[0][2], "涉害察微：%s临仲" % zh[0][2]
        if zh:
            best = zh
    # 复等：阳日取干上神，阴日取支上神
    pick = pan.sk[0].zhi if GAN_YINYANG[pan.day_gan] == "阳" else pan.sk[2].zhi
    return pick, "涉害复等：%d处深浅相等，阳日取干上/阴日取支上，得%s" % (len(best), pick)


def _by_zeike(pan, zei, ke):
    """贼克/比用/涉害取初传。"""
    pool = zei if zei else ke
    name = "重审（下贼上）" if zei else "元首（上克下）"
    if len(pool) == 1:
        return pan.sk[pool[0]].zhi, name
    same = [i for i in pool if _same_yinyang(pan.sk[i].zhi, pan.day_gan)]
    if len(same) == 1:
        return pan.sk[same[0]].zhi, "比用：多处贼克，取与日干同阴阳之%s" % pan.sk[same[0]].zhi
    cand = same if same else pool
    name = "涉害" if len(cand) >= 1 else name
    chuan, note = _shihai(pan, cand)
    return chuan, note


def _xiachuan(pan, chu):
    """相因：中传=地盘初传支之上的天盘神，末传类推。"""
    zhong = pan.layout[chu]["tianpan"]
    mo = pan.layout[zhong]["tianpan"]
    return zhong, mo


def _fuyin(pan):
    """伏吟课取三传。"""
    zei, ke = _up_down_relations(pan)
    if zei or ke:
        pool = zei if zei else ke
        # 伏吟有克：取受克/施克之寄宫支（第一课上下）
        chu = pan.sk[pool[0]].zhi
        men = "伏吟有克"
    else:
        if GAN_YINYANG[pan.day_gan] == "阳":
            chu = pan.sk[0].zhi
            men = "伏吟自任（阳日取干上）"
        else:
            chu = pan.sk[2].zhi
            men = "伏吟自信（阴日取支上）"
    # 中传取初传所刑
    zhong = XING[chu]
    if zhong == chu:  # 初传自刑
        if chu == pan.sk[0].zhi:
            zhong = pan.sk[2].zhi
        else:
            zhong = pan.sk[0].zhi
    mo = XING[zhong]
    if mo == zhong:  # 中传自刑取冲（卷六 L8023「次傳複自刑，則末傳取沖」）
        mo = ZHI[(ZHI.index(zhong) + 6) % 12]
    elif mo == chu:  # 末回初传（子卯互刑）亦取冲，书例丁卯/己卯日「卯子午」
        mo = ZHI[(ZHI.index(zhong) + 6) % 12]
    return chu, zhong, mo, men + "；中末依刑"


def _fanyin(pan):
    zei, ke = _up_down_relations(pan)
    if zei or ke:
        chu, note = _by_zeike(pan, zei, ke)
        zhong, mo = _xiachuan(pan, chu)
        return chu, zhong, mo, "返吟有克：" + note
    # 无克六日：取日支驿马（井栏射）
    from pan import yima_of
    chu = yima_of(pan.day_zhi)
    zhong = pan.sk[2].zhi
    mo = pan.sk[0].zhi
    return chu, zhong, mo, "返吟无克·井栏射（无亲）：取日支驿马%s" % chu


def _bazhuan(pan):
    zei, ke = _up_down_relations(pan)
    if zei or ke:
        chu, note = _by_zeike(pan, zei, ke)
        return chu, pan.sk[0].zhi, pan.sk[0].zhi, "八专有克：" + note + "；中末俱取干上"
    if GAN_YINYANG[pan.day_gan] == "阳":
        base = pan.sk[0].zhi
        chu = ZHI[(ZHI.index(base) + 2) % 12]
        men = "八专阳日：自干上神连本位顺数三位"
    else:
        base = pan.sk[3].zhi
        chu = ZHI[(ZHI.index(base) - 2) % 12]
        men = "八专阴日：自第四课上神连本位逆数三位"
    return chu, pan.sk[0].zhi, pan.sk[0].zhi, men + "；中末俱取干上"


def _yaoke(pan):
    """遥克：上神遥克日干为蒿矢，日干遥克上神为弹射。"""
    pan_gan_wx = GAN_WX[pan.day_gan]
    up_ke = []
    gan_ke = []
    for i, e in enumerate(pan.sk):
        wx = ZHI_WX[e.zhi]
        if wx_relation(wx, pan_gan_wx) == "克":
            up_ke.append(i)
        if wx_relation(pan_gan_wx, wx) == "克":
            gan_ke.append(i)
    pool = up_ke if up_ke else gan_ke
    if not pool:
        return None
    kind = "蒿矢" if up_ke else "弹射"
    same = [i for i in pool if _same_yinyang(pan.sk[i].zhi, pan.day_gan)]
    pick = same[0] if same else pool[0]
    return pan.sk[pick].zhi, "遥克·%s：%s遥克日干" % (kind, pan.sk[pick].zhi)


def _maoxing(pan):
    if GAN_YINYANG[pan.day_gan] == "阳":
        chu = pan.layout["酉"]["tianpan"]
        zhong, mo = pan.sk[2].zhi, pan.sk[0].zhi
        men = "昴星·虎视（阳日取地盘酉上神）"
    else:
        chu = pan.tianpan2dipan["酉"]
        zhong, mo = pan.sk[0].zhi, pan.sk[2].zhi
        men = "昴星·冬蛇掩目（阴日取天盘酉所临地盘）"
    return chu, zhong, mo, men


def _bieze(pan):
    if GAN_YINYANG[pan.day_gan] == "阳":
        he = GAN_HE[pan.day_gan]
        chu = pan.layout[JIGONG[he]]["tianpan"]
        men = "别责阳日：取日干合干寄宫上神"
    else:
        # 日支三合前一辰
        group = None
        for g in (("申", "子", "辰"), ("亥", "卯", "未"), ("寅", "午", "戌"), ("巳", "酉", "丑")):
            if pan.day_zhi in g:
                group = g
                break
        idx = group.index(pan.day_zhi)
        chu = group[(idx + 1) % 3]
        men = "别责阴日：取日支三合前一辰"
    return chu, pan.sk[0].zhi, pan.sk[0].zhi, men + "；中末俱取干上"


def derive(pan):
    """推导三传。返回 dict(chu, zhong, mo, men, notes)。"""
    if pan.is_fuyin():
        chu, zhong, mo, men = _fuyin(pan)
        return {"chu": chu, "zhong": zhong, "mo": mo, "men": men,
                "match": [chu, zhong, mo] == [e.zhi for e in pan.sc]}
    zei, ke = _up_down_relations(pan)
    if pan.is_fanyin():
        chu, zhong, mo, men = _fanyin(pan)
    elif pan.is_bazhuan() and not (zei or ke):
        # 卷六 L7844《订讹》「八專，四課缺二，止有兩課，克克照常，以克、賊、比、涉等項論」；
        # L7781「凡干支同位無克，取陽順陰逆三神為用」——故有克者依常法，无克才用顺逆三神，
        # 且无克而先遥克（L7850「八專無克又無遙克」方用顺逆数）。
        yao = _yaoke(pan)
        if yao:
            chu, men = yao
            zhong, mo = _xiachuan(pan, chu)
        else:
            chu, zhong, mo, men = _bazhuan(pan)
    elif zei or ke:
        chu, men = _by_zeike(pan, zei, ke)
        zhong, mo = _xiachuan(pan, chu)
    else:
        yao = _yaoke(pan)
        if yao:
            chu, men = yao
            zhong, mo = _xiachuan(pan, chu)
        else:
            ups = [e.zhi for e in pan.sk]
            bu_bei = len(set(ups)) < 4
            if bu_bei:
                chu, zhong, mo, men = _bieze(pan)
            else:
                chu, zhong, mo, men = _maoxing(pan)
    return {"chu": chu, "zhong": zhong, "mo": mo, "men": men,
            "match": [chu, zhong, mo] == [e.zhi for e in pan.sc]}
