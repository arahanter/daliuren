# -*- coding: utf-8 -*-
"""毕法赋规则匹配引擎（标准库实现）。

规则以 JSON 描述，conditions 为嵌套谓词表达式：

    {"all": [ <节点>, ... ]}          全部成立
    {"any": [ <节点>, ... ]}          任一成立
    {"not": <节点>}                   取反
    {"p": "<谓词名>", "args": {...}}   叶子谓词

集合类谓词（all_of / any_of / none_of / count_of）的 cond 中，
target 写 "@" 表示当前遍历到的实体。

本模块不依赖任何第三方库。
"""

from pan import (
    Pan, Entity, ZHI, ZHI_WX, ZHI_YINYANG, GAN, GAN_WX, GAN_YINYANG, JIGONG, LU,
    liuqin, wx_relation, stage_of, stage_zhi, WANG_SHEN, SANHE, SANHE_WX,
    LIUHE, LIUCHONG, LIUHAI, LIUPO, XING_PAIRS, ZIXING, JIANG, JIANG_WX,
    GUI_DAY, is_day_hour, yima_of, tianma_of, shengqi_of, siqi_of, yueyan_of,
    tianxi_of, huogui_of, YOU_DU, wangxiang, detect_keti, classify_ke,
)


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def rget(pan, ref):
    if isinstance(ref, Entity):
        return ref
    return pan.get(ref)


def zhi_of(e):
    return e.zhi_for_rel if e else None


def wx_of(e):
    return e.wx if e else None


def rel_zhi(a, b):
    """地支关系集合：返回 {'合','冲','害','刑','破','同'} 的子集。"""
    za, zb = zhi_of(a), zhi_of(b)
    if not za or not zb:
        return set()
    out = set()
    if za == zb:
        out.add("同")
    if any({za, zb} == set(p) for p in LIUHE):
        out.add("合")
    if any({za, zb} == set(p) for p in LIUCHONG):
        out.add("冲")
    if any({za, zb} == set(p) for p in LIUHAI):
        out.add("害")
    if (za, zb) in XING_PAIRS or (za == zb and za in ZIXING):
        out.add("刑")
    if any({za, zb} == set(p) for p in LIUPO):
        out.add("破")
    return out


def sanhe_group(zhi):
    for g in SANHE:
        if zhi in g:
            return g
    return None


def same_sanhe(a, b):
    ga, gb = sanhe_group(zhi_of(a)), sanhe_group(zhi_of(b))
    return bool(ga) and ga == gb


def month_zhi(pan):
    return pan.month_zhi


def sui_zhi(pan):
    return pan.year_zhi


def she_sha(pan, name, zhi):
    """神煞判断：给定支是否等于某神煞所在支。"""
    m = pan.month_zhi
    if name == "驿马":
        return zhi == yima_of(pan.day_zhi)
    if name == "天马":
        return zhi == tianma_of(m)
    if name == "禄":
        return zhi == LU[pan.day_gan]
    if name == "昼贵":
        return zhi == GUI_DAY[pan.day_gan][0]
    if name == "夜贵":
        return zhi == GUI_DAY[pan.day_gan][1]
    if name == "生气":
        return zhi == shengqi_of(m)
    if name == "死气":
        return zhi == siqi_of(m)
    if name == "月厌":
        return zhi == yueyan_of(m)
    if name == "天喜":
        return zhi == tianxi_of(m)
    if name == "火鬼":
        return zhi == huogui_of(m)
    if name == "游都":
        return zhi == YOU_DU[pan.day_gan]
    if name == "病符":
        return zhi == ZHI[(ZHI.index(sui_zhi(pan)) - 1) % 12]
    if name == "丧门":
        return zhi == ZHI[(ZHI.index(sui_zhi(pan)) + 2) % 12]
    if name == "吊客":
        return zhi == ZHI[(ZHI.index(sui_zhi(pan)) - 2) % 12]
    if name == "旬首":
        return zhi == pan.xunshou[1]
    if name == "旬尾":
        return zhi == pan.xunwei[1]
    if name == "月将":
        return zhi == pan.yuejiang
    if name == "关神":
        m = ZHI.index(m)
        if m in (2, 3, 4):
            return zhi == "丑"
        if m in (5, 6, 7):
            return zhi == "辰"
        if m in (8, 9, 10):
            return zhi == "未"
        return zhi == "戌"
    if name == "丁神":
        return zhi in ding_shen_zhi(pan)
    return False


def ding_shen_zhi(pan):
    """本旬旬内丁神所对应的天盘支：看十二遁干为丁的大盘支。"""
    out = set()
    for dp, pos in pan.layout.items():
        if pos["dungan"] == "丁":
            out.add(pos["tianpan"])
    return out


def kong(e, kind="日"):
    if e is None:
        return False
    if kind in ("日", "day"):
        return e.kong_day
    if kind in ("时", "hour"):
        return e.kong_hour
    return e.kong_day or e.kong_hour


# ---------------------------------------------------------------------------
# 谓词实现
# ---------------------------------------------------------------------------

KE_ALIAS = {"第一课": "干上神", "第二课": "干阴神", "第三课": "支上神", "第四课": "支阴神"}


def _name_of(e):
    if not e:
        return "（缺）"
    if e.name in KE_ALIAS:
        return "%s(%s)" % (KE_ALIAS[e.name], e.name)
    return e.name


def p_gan_in(eng, args, item=None):
    g = eng.pan.day_gan
    return (g in args["gans"], "日干为%s" % g)


def p_zhi_in(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None:
        return (False, "%s缺" % args["target"])
    z = zhi_of(e)
    ok = z in args["in"]
    return (ok, "%s为%s%s" % (_name_of(e), z, "" if ok else "，不在%s中" % "/".join(args["in"])))


def p_liuqin(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None or not e.zhi:
        return (False, "%s缺" % args["target"])
    lq = liuqin(eng.pan.day_gan, e.zhi)
    ok = lq in args["in"]
    return (ok, "%s（%s）为%s" % (_name_of(e), e.zhi, lq))


def p_jiang(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None:
        return (False, "%s缺" % args["target"])
    j = e.jiang
    ok = j in args["in"]
    return (ok, "%s乘%s" % (_name_of(e), j))


def p_dungan(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None:
        return (False, "%s缺" % args["target"])
    d = e.dungan
    ok = d in args["in"]
    return (ok, "%s遁干%s" % (_name_of(e), d))


def p_kong(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None:
        return (False, "%s缺" % args["target"])
    kind = args.get("kind", "日")
    ok = kong(e, kind)
    label = {"日": "旬空", "时": "时空", "任一": "空亡"}[kind]
    return (ok, "%s（%s）%s%s" % (_name_of(e), e.zhi, "" if ok else "不", label))


def p_same(eng, args, item=None):
    a = eng.ent(args["a"], item)
    b = eng.ent(args["b"], item)
    if a is None or b is None:
        return (False, "实体缺")
    ok = zhi_of(a) == zhi_of(b)
    return (ok, "%s与%s同为%s" % (_name_of(a), _name_of(b), zhi_of(a)))


def p_wx(eng, args, item=None):
    a = eng.ent(args["a"], item)
    b = eng.ent(args["b"], item)
    if a is None or b is None or not wx_of(a) or not wx_of(b):
        return (False, "实体缺")
    rel = wx_relation(wx_of(a), wx_of(b))
    want = args["op"]
    ok = rel == want
    alias = {"克": "克", "生": "生", "同": "比和", "被克": "被克", "被生": "被生"}
    return (ok, "%s(%s)%s%s(%s)" % (_name_of(a), wx_of(a), alias.get(rel, rel), _name_of(b), wx_of(b)))


def p_zhi(eng, args, item=None):
    a = eng.ent(args["a"], item)
    b = eng.ent(args["b"], item)
    if a is None or b is None:
        return (False, "实体缺")
    rels = rel_zhi(a, b)
    want = args["op"]
    if want == "邻":
        gap = (ZHI.index(zhi_of(a)) - ZHI.index(zhi_of(b))) % 12
        ok = gap in args.get("steps", [1])
    else:
        ok = want in rels
    return (ok, "%s%s与%s%s%s" % (_name_of(a), zhi_of(a),
                                  "" if ok else "不", want, _name_of(b) + zhi_of(b)))


def p_stage(eng, args, item=None):
    e = eng.ent(args["target"], item)
    base = eng.ent(args["base"], item)
    if e is None or base is None or not e.zhi:
        return (False, "实体缺")
    bwx = wx_of(base)
    st = stage_of(bwx, e.zhi)
    ok = st in args["in"]
    return (ok, "%s（%s）为%s之%s" % (_name_of(e), e.zhi, args["base"], st))


def p_month(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None or not e.zhi:
        return (False, "实体缺")
    s = wangxiang(ZHI_WX[e.zhi], eng.pan.month_zhi)
    ok = s in args["in"]
    return (ok, "%s（%s）于%s月%s" % (_name_of(e), e.zhi, eng.pan.month_zhi, s))


def p_shensha(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None or not e.zhi:
        return (False, "实体缺")
    names = args["name"] if isinstance(args["name"], list) else [args["name"]]
    hit = [n for n in names if she_sha(eng.pan, n, e.zhi)]
    ok = bool(hit)
    return (ok, "%s（%s）%s%s" % (_name_of(e), e.zhi, "为" if ok else "非", "/".join(hit or names)))


def p_structural(eng, args, item=None):
    tags = detect_keti(eng.pan)
    kind = args["kind"]
    ok = kind in tags
    return (ok, "课体%s%s" % ("含" if ok else "不含", kind))


def p_keti(eng, args, item=None):
    names = args["in"]
    # 输入课体（袖中金「课体：」行）∪ 本引擎现判课体（pan.detect_keti）。
    # 后者使「课体」类规则不再依赖排盘软件是否给出课体，且判据可追溯。
    got = set(eng.pan.keti or [])
    try:
        from pan import detect_keti
        got |= set(detect_keti(eng.pan))
    except Exception:
        pass
    ok = any(k in got for k in names)
    return (ok, "课体%s%s" % ("含" if ok else "不含", "/".join(names)))


def p_all_of(eng, args, item=None):
    lst = eng.items(args["target"], item)
    cond = args["cond"]
    evs = []
    ok = True
    for it in lst:
        good, ev = eng.eval(cond, it)
        evs.append(("%s：%s" % (it.name, ev)) if good else ("%s：%s" % (it.name, ev)))
        if not good:
            ok = False
            break
    return (ok, "；".join(evs))


def p_any_of(eng, args, item=None):
    lst = eng.items(args["target"], item)
    cond = args["cond"]
    evs = []
    for it in lst:
        good, ev = eng.eval(cond, it)
        if good:
            evs.append("%s：%s" % (it.name, ev))
    return (bool(evs), "；".join(evs) if evs else "无一符合")


def p_none_of(eng, args, item=None):
    lst = eng.items(args["target"], item)
    cond = args["cond"]
    for it in lst:
        good, ev = eng.eval(cond, it)
        if good:
            return (False, "%s：%s" % (it.name, ev))
    return (True, "均无")


def p_count_of(eng, args, item=None):
    lst = eng.items(args["target"], item)
    cond = args["cond"]
    n = 0
    evs = []
    for it in lst:
        good, ev = eng.eval(cond, it)
        if good:
            n += 1
            evs.append("%s：%s" % (it.name, ev))
    ok = True
    if "gte" in args:
        ok = ok and n >= args["gte"]
    if "lte" in args:
        ok = ok and n <= args["lte"]
    if "eq" in args:
        ok = ok and n == args["eq"]
    return (ok, "命中%d处：%s" % (n, "；".join(evs) if evs else "无"))


def p_dipan_rel(eng, args, item=None):
    e = eng.ent(args["target"], item)
    base = eng.ent(args["base"], item)
    if e is None or base is None:
        return (False, "实体缺")
    if e.dipan is None:
        return (False, "%s无地盘" % _name_of(e))
    bz = zhi_of(base)
    gap = (ZHI.index(e.dipan) - ZHI.index(bz)) % 12
    steps = args.get("steps", [1])
    want = args.get("dir", "前")
    if want == "前":
        ok = gap in steps
    else:
        ok = gap in [(-s) % 12 for s in steps]
    return (ok, "%s临地盘%s，在%s（区%s）%s%s%s位" % (
        _name_of(e), e.dipan, _name_of(base), bz,
        "顺" if want == "前" else "逆", gap, "位") if ok else
        "%s临地盘%s，不在%s第%s位" % (_name_of(e), e.dipan, _name_of(base), steps))


def p_daynight(eng, args, item=None):
    kind = eng.pan.guiren_kind()
    ok = kind == args["kind"]
    return (ok, "占时%s，%s占" % (eng.pan.hour_zhi, kind))


def p_dipan_in(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None or not e.dipan:
        return (False, "%s缺地盘" % args["target"])
    ok = e.dipan in args["in"]
    return (ok, "%s临地盘%s%s" % (_name_of(e), e.dipan, "" if ok else "，不在" + "/".join(args["in"])))


def p_on_kong_dipan(eng, args, item=None):
    e = eng.ent(args["target"], item)
    if e is None or not e.dipan:
        return (False, "%s缺地盘" % args["target"])
    kind = args.get("kind", "日")
    ks = eng.pan.kong_day if kind == "日" else eng.pan.kong_hour
    ok = e.dipan in ks
    return (ok, "%s临地盘%s%s（%s空：%s）" % (
        _name_of(e), e.dipan, "为" if ok else "非", kind, "".join(ks)))


def p_wang_of(eng, args, item=None):
    """target 之支是否为 base 五行的旺神（帝旺；土旺四季：辰戌丑未）。"""
    e = eng.ent(args["target"], item)
    b = eng.ent(args["base"], item)
    if e is None or b is None or not e.zhi or not b.wx:
        return (False, "实体缺")
    ok = e.zhi in WANG_SHEN[b.wx]
    return (ok, "%s（%s）为%s（%s）之旺神%s" % (
        _name_of(e), e.zhi, _name_of(b), b.wx, "" if ok else "否"))


def p_wx_to_jiang(eng, args, item=None):
    """实体五行 对 其所乘天将五行 的关系（op 取 生/克/同）。"""
    e = eng.ent(args["target"], item)
    if e is None or not e.jiang or not e.wx:
        return (False, "%s缺天将或五行" % args["target"])
    jwx = JIANG_WX[e.jiang]
    rel = wx_relation(e.wx, jwx)
    ok = rel == args["op"]
    return (ok, "%s（%s）乘%s（%s）：%s%s" % (
        _name_of(e), e.wx, e.jiang, jwx, e.wx, rel + "天将" if ok else rel))


def p_jiang_wx(eng, args, item=None):
    """实体所乘天将的五行属于给定集合。"""
    e = eng.ent(args["target"], item)
    if e is None or not e.jiang:
        return (False, "%s缺天将" % args["target"])
    jwx = JIANG_WX[e.jiang]
    ok = jwx in args["in"]
    return (ok, "%s乘%s（%s）" % (_name_of(e), e.jiang, jwx))


def p_on_dipan_of(eng, args, item=None):
    """target 所临地盘宫，是否等于 other 之支（如昼贵坐地盘夜贵）。"""
    e = eng.ent(args["target"], item)
    o = eng.ent(args["other"], item)
    if e is None or o is None or not e.dipan:
        return (False, "实体缺")
    ok = e.dipan == o.zhi
    return (ok, "%s临地盘%s，%s为%s" % (_name_of(e), e.dipan, _name_of(o), o.zhi))


def p_dipan_wx(eng, args, item=None):
    """target 所临地盘之五行 对 target 五行 的关系（op 取 克/生/同）。"""
    e = eng.ent(args["target"], item)
    if e is None or not e.dipan:
        return (False, "%s缺地盘" % args["target"])
    dwx = ZHI_WX[e.dipan]
    rel = wx_relation(dwx, e.wx)
    ok = rel == args["op"]
    return (ok, "%s（%s）临地盘%s（%s），地盘%s%s%s" % (
        _name_of(e), e.wx, e.dipan, dwx,
        "" if ok else "不", args["op"], _name_of(e)))


def p_on_dipan(eng, args, item=None):
    """target 是否坐在指定地盘宫上（如辰加寅）。"""
    e = eng.ent(args["target"], item)
    if e is None:
        return (False, "%s缺" % args["target"])
    want = args["dipan"]
    ok = e.dipan == want
    return (ok, "%s临地盘%s%s" % (_name_of(e), e.dipan or "?", "" if ok else "，非%s" % want))


def p_guiben(eng, args, item=None):
    """归本宫：target 之支回归地盘本家宫，该宫上神对 target 的关系（op 取 克/生/同）。

    对应《毕法赋》「初传被下克，继归地盘之本宫，又被上神所克」（第73法）。
    本宫 = 地盘与 target 同支之宫；上神 = 该宫之上的天盘神。
    """
    e = eng.ent(args["target"], item)
    if e is None or not zhi_of(e) or not e.wx:
        return (False, "%s缺支或五行" % args["target"])
    z = zhi_of(e)
    up = eng.pan.entity_on_dipan(z, "本宫上神")
    if up is None or not up.wx:
        return (False, "%s本宫（地盘%s）无上神" % (_name_of(e), z))
    rel = wx_relation(up.wx, e.wx)
    ok = rel == args["op"]
    rel_txt = {"克": "克%s", "生": "生%s", "被克": "被%s克",
               "被生": "被%s生", "同": "与%s同"}.get(rel, rel)
    return (ok, "%s归本宫（地盘%s），上神%s（%s）%s" % (
        _name_of(e), z, up.zhi, up.wx, rel_txt % _name_of(e)))


def p_jiaoche(eng, args, item=None):
    """交车：日支 vs 干上神、日干(寄宫) vs 支上神。kind: 合/三合/害/刑/冲/克/长生/财/脱/空"""
    pan = eng.pan
    a = pan.get("干上神")
    b = pan.get("支上神")
    if a is None or b is None:
        return (False, "四课不全")
    kind = args["kind"]
    zha, zgb = ZHI.index(pan.day_zhi), ZHI.index(JIGONG[pan.day_gan])
    za, zb = ZHI.index(a.zhi), ZHI.index(b.zhi)
    # 日支-干上神、干寄宫-支上神
    def rel_ok(z1, z2, kind_):
        if kind_ == "合":
            return any({ZHI[z1], ZHI[z2]} == set(p) for p in LIUHE)
        if kind_ == "三合":
            return sanhe_group(ZHI[z1]) == sanhe_group(ZHI[z2])
        if kind_ == "害":
            return any({ZHI[z1], ZHI[z2]} == set(p) for p in LIUHAI)
        if kind_ == "刑":
            return (ZHI[z1], ZHI[z2]) in XING_PAIRS or (ZHI[z1] == ZHI[z2] and ZHI[z1] in ZIXING)
        if kind_ == "冲":
            return (z1 - z2) % 12 == 6
        if kind_ == "克":
            return wx_relation(ZHI_WX[ZHI[z1]], ZHI_WX[ZHI[z2]]) == "克"
        if kind_ == "多":
            return False
        return False
    if kind in ("合", "三合", "害", "刑", "冲", "克"):
        ok = rel_ok(zha, za, kind) and rel_ok(zgb, zb, kind)
        return (ok, "交车%s：日支%s与干上神%s、干寄%s与支上神%s" % (
            kind, pan.day_zhi, a.zhi, JIGONG[pan.day_gan], b.zhi))
    if kind == "长生":
        ok = (stage_of(wx_of(a), pan.day_zhi) == "长生" and
              stage_of(ZHI_WX[pan.day_zhi], JIGONG[pan.day_gan]) == "长生")
        return (ok, "交车长生：干上神%s、支上神%s" % (a.zhi, b.zhi))
    if kind == "空":
        ok = kong(a) or kong(b) or kong(pan.get("日支"))
        return (ok, "交车见空：干上神%s%s、支上神%s%s" % (
            a.zhi, "空" if kong(a) else "不空", b.zhi, "空" if kong(b) else "不空"))
    return (False, "未实现交车子格")


def p_tri_chain(eng, args, item=None):
    """三传递生 / 递克。kind: 递生 / 递克。"""
    pan = eng.pan
    sc = pan.sc
    if len(sc) < 3:
        return (False, "三传缺")
    kind = args["kind"]
    f = lambda a, b: wx_relation(wx_of(a), wx_of(b)) if (wx_of(a) and wx_of(b)) else None
    if kind == "递生":
        ok = (f(sc[0], sc[1]) == "生" and f(sc[1], sc[2]) == "生"
              and f(sc[2], pan.get("日干")) == "生")
        rev = (f(sc[2], sc[1]) == "生" and f(sc[1], sc[0]) == "生"
               and f(sc[0], pan.get("日干")) == "生")
        return (ok or rev, "三传%s→%s→%s%s日干（%s）" % (
            sc[0].zhi, sc[1].zhi, sc[2].zhi, "递生日干" if (ok or rev) else "非递生", kind))
    if kind == "递克":
        ok = (f(sc[0], sc[1]) == "克" and f(sc[1], sc[2]) == "克"
              and f(sc[2], pan.get("日干")) == "克")
        rev = (f(sc[2], sc[1]) == "克" and f(sc[1], sc[0]) == "克"
               and f(sc[0], pan.get("日干")) == "克")
        return (ok or rev, "三传递克日干" if (ok or rev) else "三传非递克")
    return (False, "未知")


def p_sanhe_sc(eng, args, item=None):
    """三传三合局；args.wx 可选限定局之五行。"""
    pan = eng.pan
    zs = [e.zhi for e in pan.sc]
    for g in SANHE:
        if set(zs) == set(g):
            wx = SANHE_WX["".join(g)]
            ok = (args.get("wx") in (None, wx))
            return (ok, "三传成%s局（%s）" % (wx, "".join(g)))
    return (False, "三传不成三合局")


def p_liuru(eng, args, item=None):
    pan = eng.pan
    zs = [e.zhi for e in pan.sc]
    idx = [ZHI.index(z) for z in zs]
    d = args.get("dir", "连")
    if d == "连":
        ok = (idx[1] - idx[0]) % 12 == 1 and (idx[2] - idx[1]) % 12 == 1
    else:
        ok = (idx[0] - idx[1]) % 12 == 1 and (idx[1] - idx[2]) % 12 == 1
    return (ok, "三传%s茹（%s）" % ("连" if d == "连" else "退", "、".join(zs)))


def p_sanxing(eng, args, item=None):
    target = args.get("target", "三传")
    if target == "三传":
        zs = [e.zhi for e in eng.pan.sc]
    else:
        zs = [e.zhi for e in eng.pan.sk]
    ok = set(zs) == {"寅", "巳", "申"} or set(zs) == {"丑", "戌", "未"}
    return (ok, "%s构成三刑（%s）" % (target, "、".join(zs)))


def p_xing_pairs(eng, args, item=None):
    """四课/上神出现成对相刑（子卯、寅巳申、丑戌未或自刑）。"""
    target = args.get("target", "四课上神")
    lst = eng.items(target)
    zs = [zhi_of(e) for e in lst]
    for i in range(len(zs)):
        for j in range(i + 1, len(zs)):
            if (zs[i], zs[j]) in XING_PAIRS or (zs[i] == zs[j] and zs[i] in ZIXING):
                return (True, "%s%s与%s相刑" % (target, zs[i], zs[j]))
    return (False, "%s无相刑" % target)


def p_has_jiang(eng, args, item=None):
    """某天将是否出现在指定位置集合（默认三传+四课上神）。"""
    names = args["in"]
    target = args.get("target", "三传")
    lst = eng.items(target)
    hit = [it for it in lst if it.jiang in names]
    return (bool(hit), "%s见%s" % (target, "、".join("%s乘%s" % (h.name, h.jiang) for h in hit)) if hit else "%s不见%s" % (target, "/".join(names)))


def p_jiangs_all(eng, args, item=None):
    names = args["in"]
    target = args.get("target", "四课上神")
    lst = eng.items(target)
    ok = bool(lst) and all(it.jiang in names for it in lst)
    return (ok, "%s天将：%s" % (target, "、".join(it.jiang or "?" for it in lst)))


def p_custom(eng, args, item=None):
    fn = CUSTOM.get(args["name"])
    if fn is None:
        return (False, "自定义谓词缺失：%s" % args["name"])
    return fn(eng, args, item)


# ---------------------------------------------------------------------------
# 引擎
# ---------------------------------------------------------------------------

class Engine:
    def __init__(self, pan):
        self.pan = pan
        self._keti_tags = None

    def items(self, target, item=None):
        pan = self.pan
        if target == "三传":
            return list(pan.sc)
        if target == "四课":
            return list(pan.sk)
        if target == "四课上神":
            return list(pan.sk)
        if target == "干支上神":
            return [x for x in (pan.get("干上神"), pan.get("支上神")) if x]
        if target == "六处":
            out = list(pan.sc) + [pan.get("干上神"), pan.get("支上神")]
            nm = pan.get("年命上神")
            if nm:
                out.append(nm)
            return [x for x in out if x]
        if target == "四课上下神":
            out = []
            for e in pan.sk:
                out.append(pan.get("干上神") if e.name == "第一课" else e)
            return out
        raise KeyError("未知集合：%s" % target)

    def ent(self, ref, item=None):
        if ref == "@":
            return item
        if isinstance(ref, Entity):
            return ref
        return self.pan.get(ref)

    def eval(self, node, item=None):
        if not isinstance(node, dict):
            return (False, "非法条件")
        if "all" in node:
            evs = []
            for sub in node["all"]:
                good, ev = self.eval(sub, item)
                if not good:
                    return (False, ev)
                evs.append(ev)
            return (True, "；".join(evs))
        if "any" in node:
            evs = []
            for sub in node["any"]:
                good, ev = self.eval(sub, item)
                if good:
                    evs.append(ev)
            return (bool(evs), "；".join(evs) if evs else "（均不成立）")
        if "not" in node:
            good, ev = self.eval(node["not"], item)
            return (not good, "非（%s）" % ev)
        p = node.get("p")
        fn = PREDICATES.get(p)
        if fn is None:
            return (False, "未知谓词：%s" % p)
        return fn(self, node.get("args", {}), item)


# ---------------------------------------------------------------------------
# 自定义谓词（复杂条目用）
# ---------------------------------------------------------------------------

CUSTOM = {}


def custom(name):
    def deco(fn):
        CUSTOM[name] = fn
        return fn
    return deco


# ---------------------------------------------------------------------------
# 谓词注册
# ---------------------------------------------------------------------------

PREDICATES = {
    "gan_in": p_gan_in,
    "zhi_in": p_zhi_in,
    "liuqin": p_liuqin,
    "jiang": p_jiang,
    "dungan": p_dungan,
    "kong": p_kong,
    "same": p_same,
    "wx": p_wx,
    "zhi": p_zhi,
    "stage": p_stage,
    "month": p_month,
    "shensha": p_shensha,
    "structural": p_structural,
    "keti": p_keti,
    "all_of": p_all_of,
    "any_of": p_any_of,
    "none_of": p_none_of,
    "count_of": p_count_of,
    "dipan_rel": p_dipan_rel,
    "on_dipan": p_on_dipan,
    "on_dipan_of": p_on_dipan_of,
    "wang_of": p_wang_of,
    "wx_to_jiang": p_wx_to_jiang,
    "jiang_wx": p_jiang_wx,
    "dipan_wx": p_dipan_wx,
    "guiben": p_guiben,
    "daynight": p_daynight,
    "dipan_in": p_dipan_in,
    "on_kong_dipan": p_on_kong_dipan,
    "jiaoche": p_jiaoche,
    "tri_chain": p_tri_chain,
    "sanhe_sc": p_sanhe_sc,
    "liuru": p_liuru,
    "sanxing": p_sanxing,
    "xing_pairs": p_xing_pairs,
    "has_jiang": p_has_jiang,
    "jiangs_all": p_jiangs_all,
    "custom": p_custom,
}
