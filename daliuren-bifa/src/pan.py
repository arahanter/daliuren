# -*- coding: utf-8 -*-
"""六壬课盘解析与基础计算（标准库实现）。

输入为易兑「袖中金」横排版排盘文本，解析出四课、三传、天地盘、天将、遁干，
并派生毕法赋规则库所需的全部基础事实（五行、六亲、旬空、长生十二宫、禄马、贵神、神煞等）。

仅用 Python 标准库，兼容 Python 3.8+。
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keti_vocab

# ---------------------------------------------------------------------------
# 基础常量
# ---------------------------------------------------------------------------

ZHI = list("子丑寅卯辰巳午未申酉戌亥")

ZHI_WX = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}
ZHI_YINYANG = {z: ("阳" if i % 2 == 0 else "阴") for i, z in enumerate(ZHI)}

# 四孟（四生）/ 四仲（四正）/ 四季（四库）
SI_MENG = ("寅", "申", "巳", "亥")
SI_ZHONG = ("子", "午", "卯", "酉")
SI_JI = ("辰", "戌", "丑", "未")

GAN = list("甲乙丙丁戊己庚辛壬癸")
GAN_WX = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
GAN_YINYANG = {g: ("阳" if i % 2 == 0 else "阴") for i, g in enumerate(GAN)}

# 十干寄宫
JIGONG = {
    "甲": "寅", "乙": "辰", "丙": "巳", "丁": "未", "戊": "巳",
    "己": "未", "庚": "申", "辛": "戌", "壬": "亥", "癸": "丑",
}

# 十干禄
LU = {
    "甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
    "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子",
}

# 五行：我(WX) 相对 其他
def wx_relation(wx_a, wx_b):
    """a 对 b 的五行关系：生（a生b）、克（a克b）、同。"""
    SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
    KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
    if wx_a == wx_b:
        return "同"
    if SHENG[wx_a] == wx_b:
        return "生"
    if KE[wx_a] == wx_b:
        return "克"
    # 反向关系用被生/被克表示
    if SHENG[wx_b] == wx_a:
        return "被生"
    return "被克"


def liuqin(day_gan, zhi):
    """地支五行相对日干的六亲。"""
    rel = wx_relation(GAN_WX[day_gan], ZHI_WX[zhi])
    return {
        "同": "兄弟", "生": "子孙", "被生": "父母",
        "克": "妻财", "被克": "官鬼",
    }[rel]


# 五行长生十二宫（土同火：长生在寅，胎在子，墓在戌）
STAGE_NAMES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
STAGE_START = {"木": "亥", "火": "寅", "土": "寅", "金": "巳", "水": "申"}


def stage_of(base_wx, zhi):
    """zhi 是 base_wx 五行的十二长生第几宫。"""
    start = ZHI.index(STAGE_START[base_wx])
    idx = (ZHI.index(zhi) - start) % 12
    return STAGE_NAMES[idx]


def stage_zhi(base_wx, stage_name):
    start = ZHI.index(STAGE_START[base_wx])
    return ZHI[(start + STAGE_NAMES.index(stage_name)) % 12]


# 五行旺神（帝旺位；土旺四季，不在午）
WANG_SHEN = {"木": {"卯"}, "火": {"午"}, "金": {"酉"}, "水": {"子"},
             "土": {"辰", "戌", "丑", "未"}}

# 三合局
SANHE = [("申", "子", "辰"), ("亥", "卯", "未"), ("寅", "午", "戌"), ("巳", "酉", "丑")]
SANHE_WX = {"申子辰": "水", "亥卯未": "木", "寅午戌": "火", "巳酉丑": "金"}
SANHE_BY_ZHI = {}
for _g in SANHE:
    for _z in _g:
        SANHE_BY_ZHI[_z] = _g

# 六合 / 六冲 / 六害 / 六破
LIUHE = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
LIUCHONG = [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]
LIUHAI = [("子", "未"), ("丑", "午"), ("寅", "巳"), ("卯", "辰"), ("申", "亥"), ("酉", "戌")]
LIUPO = [("子", "酉"), ("午", "卯"), ("巳", "申"), ("寅", "亥"), ("辰", "丑"), ("戌", "未")]

# 三刑（方向性）：子刑卯、卯刑子；寅刑巳、巳刑申、申刑寅；丑刑戌、戌刑未、未刑丑；辰午酉亥自刑
XING_PAIRS = {
    ("子", "卯"), ("卯", "子"),
    ("寅", "巳"), ("巳", "申"), ("申", "寅"),
    ("丑", "戌"), ("戌", "未"), ("未", "丑"),
}
ZIXING = {"辰", "午", "酉", "亥"}

# 十二天将及其五行、固定顺序
JIANG = ["贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙", "天空", "白虎", "太常", "玄武", "太阴", "天后"]
JIANG_ALIAS = {
    "贵": "贵人", "贵神": "贵人", "天乙": "贵人", "蛇": "螣蛇", "螣": "螣蛇",
    "朱": "朱雀", "雀": "朱雀", "合": "六合", "勾": "勾陈", "龙": "青龙",
    "空": "天空", "虎": "白虎", "常": "太常", "玄": "玄武", "武": "玄武",
    "阴": "太阴", "后": "天后",
}
JIANG_WX = {
    "贵人": "土", "螣蛇": "火", "朱雀": "火", "六合": "木", "勾陈": "土",
    "青龙": "木", "天空": "土", "白虎": "金", "太常": "土", "玄武": "水",
    "太阴": "金", "天后": "水",
}
JIANG_ORDER = {j: i for i, j in enumerate(["贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙",
                                           "天空", "白虎", "太常", "玄武", "太阴", "天后"])}

# 天乙贵人：日干 -> (昼贵, 夜贵)
GUI_DAY = {
    "甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
    "乙": ("子", "申"), "己": ("子", "申"),
    "丙": ("亥", "酉"), "丁": ("亥", "酉"),
    "辛": ("午", "寅"),
    "壬": ("巳", "卯"), "癸": ("巳", "卯"),
}
# 昼占：卯至申；夜占：酉至寅
def is_day_hour(hour_zhi):
    return ZHI.index(hour_zhi) in range(3, 9)  # 卯辰巳午未申


# 驿马（日支三合局之马）
YIMA_BY_GROUP = {("申", "子", "辰"): "寅", ("寅", "午", "戌"): "申",
                 ("巳", "酉", "丑"): "亥", ("亥", "卯", "未"): "巳"}


def yima_of(zhi):
    for g, m in YIMA_BY_GROUP.items():
        if zhi in g:
            return m
    return None


# 旬
def xun_info(ganzhi):
    """返回 (旬首, 旬尾, 空亡两字, 旬序0-5)。"""
    g, z = ganzhi[0], ganzhi[1]
    gi, zi = GAN.index(g), ZHI.index(z)
    xun_start_zhi = (zi - gi) % 12
    start_gz = GAN[0] + ZHI[xun_start_zhi] if xun_start_zhi in (0, 10) else None
    # 旬首固定为甲X
    xunshou = "甲" + ZHI[xun_start_zhi]
    xunwei = "癸" + ZHI[(xun_start_zhi + 9) % 12]
    kong = (ZHI[(xun_start_zhi + 10) % 12], ZHI[(xun_start_zhi + 11) % 12])
    return xunshou, xunwei, kong, (xun_start_zhi // 2) % 6


# 六十甲子纳音/序
def ganzhi_index(gz):
    g, z = gz[0], gz[1]
    gi, zi = GAN.index(g), ZHI.index(z)
    for i in range(60):
        if i % 10 == gi and i % 12 == zi:
            return i
    raise ValueError("非法干支: %s" % gz)


# 神煞
def tianma_of(month_zhi):
    """天马：正月起午，顺行六阳。"""
    return ZHI[(2 * (ZHI.index(month_zhi) - 2) + 6) % 12]


def shengqi_of(month_zhi):
    """月内生气：月建逆二辰（正月子在子）。"""
    return ZHI[(ZHI.index(month_zhi) - 2) % 12]


def siqi_of(month_zhi):
    """月内死气：生气对冲。"""
    return ZHI[(ZHI.index(month_zhi) + 4) % 12]


def yueyan_of(month_zhi):
    """月厌：正月起戌，逆行十二辰。"""
    return ZHI[(12 - ZHI.index(month_zhi)) % 12]


def tianxi_of(month_zhi):
    """天喜（逐季养神）：春戌、夏丑、秋辰、冬未。"""
    m = ZHI.index(month_zhi)
    if m in (2, 3, 4):
        return "戌"
    if m in (5, 6, 7):
        return "丑"
    if m in (8, 9, 10):
        return "辰"
    return "未"


def huogui_of(month_zhi):
    """火鬼：春午、夏酉、秋子、冬卯。"""
    m = ZHI.index(month_zhi)
    if m in (2, 3, 4):
        return "午"
    if m in (5, 6, 7):
        return "酉"
    if m in (8, 9, 10):
        return "子"
    return "卯"


YOU_DU = {"甲": "丑", "己": "丑", "乙": "子", "庚": "子", "丙": "寅", "辛": "寅",
          "丁": "巳", "壬": "巳", "戊": "申", "癸": "申"}


def wangxiang(wx, month_zhi):
    """旺相休囚死：返回 旺/相/休/囚/死。"""
    mwx = ZHI_WX[month_zhi]
    rel = wx_relation(mwx, wx)   # 月令 对 目标五行
    if rel == "同":
        return "旺"
    if rel == "生":        # 月令生目标
        return "相"
    if rel == "被生":      # 目标生月令
        return "休"
    if rel == "被克":      # 目标克月令
        return "囚"
    return "死"            # 月令克目标


# ---------------------------------------------------------------------------
# 解析
# ---------------------------------------------------------------------------

GWZ = r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])"
GAN_CHARS = set(GAN)
ZHI_CHARS = set(ZHI)


class Entity:
    """课盘上的一个位置/神。"""

    __slots__ = ("name", "zhi", "gan", "jiang", "dungan", "dipan", "kong_day",
                 "kong_hour", "kind", "note")

    def __init__(self, name, zhi=None, gan=None, jiang=None, dungan=None,
                 dipan=None, kong_day=False, kong_hour=False, kind="zhi", note=""):
        self.name = name
        self.zhi = zhi
        self.gan = gan
        self.jiang = jiang
        self.dungan = dungan
        self.dipan = dipan
        self.kong_day = kong_day
        self.kong_hour = kong_hour
        self.kind = kind
        self.note = note

    @property
    def wx(self):
        if self.gan and self.kind in ("gan", "ganzhi"):
            return GAN_WX[self.gan]
        if self.zhi:
            return ZHI_WX[self.zhi]
        return None

    @property
    def zhi_for_rel(self):
        """用于合冲刑害等支关系：日干取寄宫。"""
        if self.kind == "gan" and self.gan:
            return JIGONG[self.gan]
        return self.zhi

    def __repr__(self):
        return "<%s %s%s%s>" % (self.name, self.zhi or "", self.gan or "", self.jiang or "")


class Pan:
    def __init__(self):
        self.raw = ""
        self.meta = {}
        self.gz = {}            # year/month/day/hour -> 干支
        self.day_gan = self.day_zhi = None
        self.hour_zhi = self.hour_gan = None
        self.month_zhi = self.month_gan = None
        self.year_gan = self.year_zhi = None
        self.yuejiang = None
        self.keti = []
        self.kong_day = ()
        self.kong_hour = ()
        self.xunshou = self.xunwei = None
        self.sc = []            # 三传 Entity 列表（初/中/末）
        self.sk = []            # 四课 Entity 列表（上神，附下神 + 天将 + 遁干）
        self.layout = {}        # 地盘 -> dict(tianpan, jiang, dungan)
        self.tianpan2dipan = {} # 天盘支 -> 地盘宫
        self.benming = None     # 本命干支或支
        self.xingnian = None    # 行年
        self.warnings = []
        self.event = ""         # 占事（若文件中有）
        self.extra = {}         # 其他未识别行

    # -- 便捷属性 ---------------------------------------------------------
    @property
    def day_gz(self):
        return self.gz.get("day")

    @property
    def hour_gz(self):
        return self.gz.get("hour")

    def get(self, name):
        """把实体名称解析成 Entity；未知返回 None。"""
        name = str(name).strip()
        p = self
        if name in ("日干", "干"):
            return Entity("日干", zhi=JIGONG[p.day_gan], gan=p.day_gan, kind="gan")
        if name in ("日支", "支"):
            return Entity("日支", zhi=p.day_zhi, kind="zhi")
        if name in ("干上神", "日干上神", "第一课上神"):
            e = p.sk[0] if len(p.sk) > 0 else None
            return e
        if name in ("干阴神", "第二课上神"):
            return p.sk[1] if len(p.sk) > 1 else None
        if name in ("支上神", "日支上神", "第三课上神"):
            return p.sk[2] if len(p.sk) > 2 else None
        if name in ("支阴神", "第四课上神"):
            return p.sk[3] if len(p.sk) > 3 else None
        if name == "初传":
            return p.sc[0] if len(p.sc) > 0 else None
        if name == "中传":
            return p.sc[1] if len(p.sc) > 1 else None
        if name == "末传":
            return p.sc[2] if len(p.sc) > 2 else None
        if name in ("年命", "本命"):
            if not p.benming:
                return None
            g = p.benming[0] if p.benming[0] in GAN_CHARS and len(p.benming) >= 2 else None
            z = p.benming[1] if g else p.benming[0]
            return Entity("年命", zhi=z, gan=g, kind="ganzhi" if g else "zhi")
        if name in ("年命上神", "本命上神"):
            bm = p.get("年命")
            if not bm:
                return None
            return p.entity_on_dipan(bm.zhi, "年命上神")
        if name == "行年":
            if not p.xingnian:
                return None
            return Entity("行年", zhi=p.xingnian[-1], gan=(p.xingnian[0] if len(p.xingnian) >= 2 and p.xingnian[0] in GAN_CHARS else None))
        if name == "行年上神":
            xy = p.get("行年")
            if not xy:
                return None
            return p.entity_on_dipan(xy.zhi, "行年上神")
        if name in ("太岁", "岁君"):
            return Entity("太岁", zhi=p.year_zhi, kind="zhi")
        if name == "太岁上神":
            return p.entity_on_dipan(p.year_zhi, "太岁上神")
        if name in ("月将", "太阳"):
            return Entity("月将", zhi=p.yuejiang, kind="zhi")
        if name in ("昼贵", "夜贵"):
            day_g, night_g = GUI_DAY[p.day_gan]
            z = day_g if name == "昼贵" else night_g
            return p.entity_on_tianpan(z, name)
        if name in ("旬首",):
            return Entity("旬首", zhi=p.xunshou[1], kind="zhi")
        if name in ("旬尾",):
            return Entity("旬尾", zhi=p.xunwei[1], kind="zhi")
        j = JIANG_ALIAS.get(name, name if name in JIANG else None)
        if j:
            # 天将所乘的天盘支
            for dp, pos in p.layout.items():
                if pos["jiang"] == j:
                    return p.entity_on_tianpan(pos["tianpan"], j)
            return None
        # 直接给地支
        if name in ZHI_CHARS:
            return p.entity_on_tianpan(name, name) if name in p.tianpan_set() else Entity(name, zhi=name)
        return None

    def tianpan_set(self):
        return {v["tianpan"] for v in self.layout.values()}

    def entity_on_dipan(self, dipan, label=None):
        """地盘某宫上的天盘神（实体）。"""
        pos = self.layout.get(dipan)
        if not pos:
            return None
        xia = self.sk_xia_by_dipan.get(dipan)
        return Entity(label or ("%s上神" % dipan), zhi=pos["tianpan"], jiang=pos["jiang"],
                      dungan=pos["dungan"], dipan=dipan,
                      kong_day=pos["tianpan"] in self.kong_day,
                      kong_hour=pos["tianpan"] in self.kong_hour)

    def entity_on_tianpan(self, tianpan, label=None, dipan=None):
        dp = dipan or self.tianpan2dipan.get(tianpan)
        if dp is None:
            return Entity(label or tianpan, zhi=tianpan, kind="zhi")
        pos = self.layout[dp]
        return Entity(label or ("%s上神" % dp), zhi=tianpan, jiang=pos["jiang"],
                      dungan=pos["dungan"], dipan=dp,
                      kong_day=tianpan in self.kong_day,
                      kong_hour=tianpan in self.kong_hour)


    # -- 派生事实 ---------------------------------------------------------
    def day_xun(self):
        return xun_info(self.gz["day"])

    def hour_xun(self):
        return xun_info(self.gz["hour"])

    def is_fuyin(self):
        return all(v["tianpan"] == dp for dp, v in self.layout.items())

    def is_fanyin(self):
        return all((ZHI.index(v["tianpan"]) - ZHI.index(dp)) % 12 == 6 for dp, v in self.layout.items())

    def is_bazhuan(self):
        return JIGONG[self.day_gan] == self.day_zhi

    def kong_of(self, zhi, kind="day"):
        if kind == "day":
            return zhi in self.kong_day
        if kind == "hour":
            return zhi in self.kong_hour
        return zhi in self.kong_day or zhi in self.kong_hour

    def guiren_kind(self):
        """昼占/夜占。"""
        return "昼" if is_day_hour(self.hour_zhi) else "夜"

    def guiren_zhi(self, kind=None):
        kind = kind or self.guiren_kind()
        day, night = GUI_DAY[self.day_gan]
        return day if kind == "昼" else night

    def describe(self):
        return "%s日 %s时 月将%s" % (self.gz["day"], self.hour_zhi, self.yuejiang)


# ---------------------------------------------------------------------------
# 解析器
# ---------------------------------------------------------------------------

KEY_ALIASES = {
    "三传天将": "sc_jiang", "三传六亲": "sc_liuqin", "三传遁干": "sc_dungan",
    "三传": "sc", "四课天将": "sk_jiang", "四课": "sk",
    "十二天将": "layout_jiang", "十二遁干": "layout_dungan",
    "十二天盘支": "layout_tianpan", "十二天盘": "layout_tianpan",
    "十二地盘支": "layout_dipan", "十二地盘": "layout_dipan",
    "日空": "kong_day", "时空": "kong_hour", "旬首": "xunshou", "旬尾": "xunwei",
    "月将": "yuejiang", "干支": "ganzhi", "课体": "keti",
    "西历": "solar", "农历": "lunar", "占事": "event", "问事": "event",
    "年命": "benming", "本命": "benming", "占人年命": "benming",
    "行年": "xingnian", "太岁": "taisui",
}

RE_GAN = re.compile(r"([甲乙丙丁戊己庚辛壬癸])")
RE_ZHI = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])")


def _split_tokens(s):
    s = s.strip()
    s = re.sub(r"^[：:\s]+", "", s)
    parts = re.split(r"[,，、\s　]+", s)
    return [x for x in parts if x]


def _norm_key(k):
    k = k.strip().replace(" ", "").replace("　", "")
    k = k.replace("（", "(").replace("）", ")")
    for suf in ("：", ":"):
        if k.endswith(suf):
            k = k[:-1]
    return k


def parse_file(path):
    with open(path, encoding="utf-8") as f:
        return parse_text(f.read())


def parse_text(text):
    p = Pan()
    p.raw = text
    raw_lines = text.split("\n")
    rows = {}
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        # 一行可含多组「标签：值」（如「本命：戊子　行年：甲子」）。按标签位置
        # 切片取值：旧版只取第一组，导致同一行的行年/占事被吞进上一个值里。
        marks = list(re.finditer(r"([^\s：:]{1,8})[：:]", line))
        for i, mk in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(line)
            k, v = _norm_key(mk.group(1)), line[mk.end():end].strip()
            if not k:
                continue
            key = KEY_ALIASES.get(k)
            if key:
                rows.setdefault(key, []).append(v)
            else:
                p.extra[k] = v
    # 干支
    gz_text = " ".join(rows.get("ganzhi", []))
    pairs = re.findall(r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])([年月日时])", gz_text)
    for gz, unit in pairs:
        p.gz[{"年": "year", "月": "month", "日": "day", "时": "hour"}[unit]] = gz
    if "day" not in p.gz:
        raise ValueError("未找到日干支（干支行）")
    p.day_gan, p.day_zhi = p.gz["day"][0], p.gz["day"][1]
    if "hour" in p.gz:
        p.hour_gan, p.hour_zhi = p.gz["hour"][0], p.gz["hour"][1]
    else:
        raise ValueError("未找到时干支（干支行）")
    if "month" in p.gz:
        p.month_gan, p.month_zhi = p.gz["month"][0], p.gz["month"][1]
    else:
        raise ValueError("未找到月干支（干支行）")
    p.year_gan, p.year_zhi = (p.gz.get("year") or "甲子")[0], (p.gz.get("year") or "甲子")[1]
    if "year" not in p.gz:
        # 干支行没写年：按子年（甲子）推定。必须打「推定」标记，否则依赖年月的
        # 9 条 auto 规则会当成年份已知照常断言（rules.run_match 只认 p.extra 的「推定」）。
        p.extra["推定"] = "干支行未给年支，按子年（甲子）推定；依赖年月的规则已降为提示"
        p.warnings.append("干支行未给年支，已按子年（甲子）推定；依赖年月的规则（第 19/20/39/60/65/71/72/89/92 法）降为提示")

    # 天地盘
    tp = _split_tokens(rows.get("layout_tianpan", [""])[0])
    dp = _split_tokens(rows.get("layout_dipan", [""])[0])
    jj = _split_tokens(rows.get("layout_jiang", [""])[0])
    dg = _split_tokens(rows.get("layout_dungan", [""])[0])
    if not (len(tp) == 12 and len(dp) == 12 and len(jj) == 12 and len(dg) == 12):
        raise ValueError("天地盘行不完整：天盘%s 地盘%s 天将%s 遁干%s" % (len(tp), len(dp), len(jj), len(dg)))
    # 地盘行应为十二支，否则按地盘位置映射
    if set(dp) == set(ZHI) and len(set(dp)) == 12:
        for i, d in enumerate(dp):
            p.layout[d] = {"tianpan": tp[i], "jiang": _norm_jiang(jj[i]), "dungan": dg[i]}
    else:
        raise ValueError("地盘行不是十二支顺序，无法对齐：%s" % dp)
    for z in ZHI:
        if z not in p.layout:
            raise ValueError("地盘缺%s" % z)
    p.tianpan2dipan = {v["tianpan"]: k for k, v in p.layout.items()}

    # 日空 / 时空 / 旬首旬尾
    try:
        x1, x2, kong, _ = xun_info(p.gz["day"])
        p.xunshou, p.xunwei = x1, x2
        p.kong_day = kong
        if rows.get("kong_day"):
            kv = "".join(RE_ZHI.findall("".join(rows["kong_day"])))
            if len(kv) >= 2 and set(kv[:2]) != set(kong):
                p.warnings.append("日空输入%s与日干支推得%s不符，以推得为准" % (kv[:2], "".join(kong)))
        hx1, hx2, hkong, _ = xun_info(p.gz["hour"])
        p.kong_hour = hkong
        if rows.get("kong_hour"):
            kv = "".join(RE_ZHI.findall("".join(rows["kong_hour"])))
            if len(kv) >= 2 and set(kv[:2]) != set(hkong):
                p.warnings.append("时空输入%s与时干支推得%s不符，以推得为准" % (kv[:2], "".join(hkong)))
        if rows.get("xunshou") and p.xunshou not in "".join(rows["xunshou"]):
            p.warnings.append("旬首输入与日干支推得%s不符" % p.xunshou)
        if rows.get("xunwei") and p.xunwei not in "".join(rows["xunwei"]):
            p.warnings.append("旬尾输入与日干支推得%s不符" % p.xunwei)
    except Exception as e:
        p.kong_day = tuple("".join(RE_ZHI.findall("".join(rows.get("kong_day", [""]))))[:2])
        p.kong_hour = tuple("".join(RE_ZHI.findall("".join(rows.get("kong_hour", [""]))))[:2])
        p.warnings.append("旬空推导异常：%s" % e)

    # 月将
    if rows.get("yuejiang"):
        m = RE_ZHI.search("".join(rows["yuejiang"]))
        p.yuejiang = m.group(1) if m else None
    if not p.yuejiang:
        raise ValueError("缺少月将")

    # 课体
    p.keti = [x.strip() for x in re.split(r"[,，、\s]+", "".join(rows.get("keti", [""]))) if x.strip()]

    # 三传
    sc_zhi = _split_tokens(rows.get("sc", ["", "", ""])[0])
    sc_zhi = [z for z in sc_zhi if z in ZHI_CHARS]
    if len(sc_zhi) < 3:
        # 可能是 "未 子 巳" 或 "未子巳"
        joined = "".join(sc_zhi)
        sc_zhi = list(joined) if len(joined) >= 3 else sc_zhi
    if len(sc_zhi) != 3:
        raise ValueError("三传解析失败：%s" % rows.get("sc"))
    sc_jiang = [_norm_jiang(x) for x in _split_tokens(rows.get("sc_jiang", [""])[0])]
    sc_dung = _split_tokens(rows.get("sc_dungan", [""])[0])
    sc_liuq = _split_tokens(rows.get("sc_liuqin", [""])[0])
    for i, z in enumerate(sc_zhi):
        pos = p.layout[p.tianpan2dipan[z]]
        j = sc_jiang[i] if len(sc_jiang) > i else pos["jiang"]
        if len(sc_jiang) > i and j and pos["jiang"] and j != pos["jiang"]:
            p.warnings.append("三传第%d传天将输入%s与天地盘%s不符，以天地盘为准" % (i + 1, j, pos["jiang"]))
            j = pos["jiang"]
        d = sc_dung[i] if len(sc_dung) > i else pos["dungan"]
        if len(sc_dung) > i and pos["dungan"] and d != pos["dungan"]:
            p.warnings.append("三传第%d传遁干输入%s与天地盘%s不符，以天地盘为准" % (i + 1, d, pos["dungan"]))
            d = pos["dungan"]
        e = Entity("初传中末"[i] + "传" if False else ["初传", "中传", "末传"][i],
                   zhi=z, jiang=j, dungan=d, dipan=p.tianpan2dipan[z],
                   kong_day=z in p.kong_day, kong_hour=z in p.kong_hour)
        lq = liuqin(p.day_gan, z)
        LQ_MAP = {"父": "父母", "子": "子孙", "官": "官鬼", "财": "妻财", "兄": "兄弟",
                  "父母": "父母", "子孙": "子孙", "官鬼": "官鬼", "妻财": "妻财", "兄弟": "兄弟"}
        if len(sc_liuq) > i and sc_liuq[i]:
            got = LQ_MAP.get(sc_liuq[i], sc_liuq[i])
            if got and got != lq:
                p.warnings.append("三传%s六亲输入%s与计算%s不符（以计算为准）" % (e.name, sc_liuq[i], lq))
        e.note = lq
        p.sc.append(e)
    # 四课
    sk_raw = _split_tokens(rows.get("sk", [""])[0])
    if len(sk_raw) < 4:
        raise ValueError("四课解析失败：%s" % rows.get("sk"))
    sk_jiang = [_norm_jiang(x) for x in _split_tokens(rows.get("sk_jiang", [""])[0])]
    raw_pairs = []
    for x in sk_raw[:4]:
        if len(x) < 2:
            raise ValueError("四课格式异常：%s" % x)
        if x[0] in GAN_CHARS and x[1] in ZHI_CHARS:
            raw_pairs.append((x[0], x[1]))      # 下神是干（正常序）
        elif x[0] in ZHI_CHARS and x[1] in GAN_CHARS:
            raw_pairs.append((x[0], x[1]))      # 可能为「上神在前」写法
        elif x[0] in ZHI_CHARS and x[1] in ZHI_CHARS:
            raw_pairs.append((x[0], x[1]))
        else:
            raise ValueError("四课格式异常：%s" % x)
    if raw_pairs[0][0] in ZHI_CHARS and raw_pairs[0][1] in GAN_CHARS:
        # 第一课写成「上神+日干」，判定整行为上神在前
        pairs = [(b, a) for a, b in raw_pairs]
        p.warnings.append("四课按「上神在前」写法解读（已自动翻转）。")
    else:
        pairs = raw_pairs
    # 判断是否上下颠倒
    def score(ps):
        s = 0
        for i, (xia, shang) in enumerate(ps):
            dj = JIGONG[p.day_gan] if (i == 0 and xia == p.day_gan) else xia
            if dj in p.layout and p.layout[dj]["tianpan"] == shang:
                s += 1
        return s
    if score(pairs) < 2 and score([(b, a) for a, b in pairs]) >= 3:
        pairs = [(b, a) for a, b in pairs]
        p.warnings.append("四课按「上神在前」解读（已自动翻转）。")
    p.sk_xia_by_dipan = {}
    for i, (xia, shang) in enumerate(pairs):
        dj = JIGONG[p.day_gan] if (i == 0 and xia == p.day_gan) else xia
        if dj not in p.layout:
            raise ValueError("四课第%d课下神%s不在十二支内" % (i + 1, xia))
        pos = p.layout[dj]
        if pos["tianpan"] != shang:
            p.warnings.append("四课第%d课「%s」与天地盘不符（地盘%s上为%s）" % (i + 1, xia + shang, dj, pos["tianpan"]))
        j = pos["jiang"]
        if len(sk_jiang) > i and sk_jiang[i] and sk_jiang[i] != j:
            p.warnings.append("四课第%d课天将输入%s与天地盘%s不符" % (i + 1, sk_jiang[i], j))
        e = Entity(["第一课", "第二课", "第三课", "第四课"][i], zhi=shang, jiang=j,
                   dungan=pos["dungan"], dipan=dj,
                   kong_day=shang in p.kong_day, kong_hour=shang in p.kong_hour,
                   note=xia)
        p.sk.append(e)
        p.sk_xia_by_dipan[dj] = xia
    # 四课内部核对：第二课下神应=第一课上神
    if p.sk[1].note != p.sk[0].zhi:
        p.warnings.append("第二课下神(%s)≠第一课上神(%s)，请核对四课行" % (p.sk[1].note, p.sk[0].zhi))

    # 贵人昼夜核对
    day_g, night_g = GUI_DAY[p.day_gan]
    kind = "昼" if is_day_hour(p.hour_zhi) else "夜"
    expect = day_g if kind == "昼" else night_g
    actual = None
    for dp_, pos in p.layout.items():
        if pos["jiang"] == "贵人":
            actual = pos["tianpan"]
            break
    if actual and actual != expect:
        other = night_g if kind == "昼" else day_g
        if actual == other:
            p.warnings.append("按占时推为%s占，但盘上贵人乘%s（%s贵），已按盘面认定%s占" % (kind, actual, ("昼" if other == day_g else "夜"), ("夜" if kind == "昼" else "昼")))
        else:
            p.warnings.append("盘上贵人乘%s，与昼夜贵神（昼%s夜%s）均不合，请核对天将" % (actual, day_g, night_g))

    # 年命
    bm = "".join(rows.get("benming", [""]))
    if bm:
        m = re.search(GWZ, bm)
        if m:
            p.benming = m.group(1)
        else:
            m = RE_ZHI.search(bm)
            if m:
                p.benming = m.group(1)
            else:
                m = RE_GAN.search(bm)
    xy = "".join(rows.get("xingnian", [""]))
    if xy:
        m = re.search(GWZ, xy) or RE_ZHI.search(xy)
        p.xingnian = m.group(1) if m else None
    p.event = "".join(rows.get("event", []))
    return p


def _norm_jiang(s):
    s = s.strip()
    if not s:
        return s
    return JIANG_ALIAS.get(s, s)


# ---------------------------------------------------------------------------
# 课体识别（基础结构）
# ---------------------------------------------------------------------------

def detect_keti(p):
    """返回附加课体标签集合（不依赖软件课体名）。"""
    tags = set()
    if p.is_fuyin():
        tags.add("伏吟")
    if p.is_fanyin():
        tags.add("返吟")
    if p.is_bazhuan():
        tags.add("八专")
    # 三传连茹 / 退茹
    try:
        idx = [ZHI.index(e.zhi) for e in p.sc]
        if (idx[1] - idx[0]) % 12 == 1 and (idx[2] - idx[1]) % 12 == 1:
            tags.add("连茹")
            tags.add("连珠")      # 课经正名（连茹/进茹为别名）
            # 旬空只有二支，三传连茹必有第三支不空；注文例皆初二传空
            if p.sc[0].kong_day and p.sc[1].kong_day:
                tags.add("连茹空")
        if (idx[0] - idx[1]) % 12 == 1 and (idx[1] - idx[2]) % 12 == 1:
            tags.add("退茹")
            tags.add("连珠")      # 逆连亦属连珠课
            if p.sc[0].kong_day and p.sc[1].kong_day:
                tags.add("退茹空")
    except Exception:
        pass
    # 三合局（正名按《大全》卷九·全局课：曲直/炎上/从革/润下）
    z3 = [e.zhi for e in p.sc]
    for g in SANHE:
        if set(z3) == set(g):
            tags.add("三合局")
            tags.add("三合局" + SANHE_WX["".join(g)])
            nm = keti_vocab.sanhe_name(g)
            if nm:
                tags.add(nm)      # 全局课正名
    # 三刑传
    if set(z3) == {"寅", "巳", "申"} or set(z3) == {"丑", "戌", "未"}:
        tags.add("三刑传")
    # ------------------------------------------------------------------
    # 课经五体（判据均出《六壬大全》原文，见 library/ 与 03-课体回归报告）
    # ------------------------------------------------------------------
    zs = set(z3)
    # 元胎：大全卷九 L11991「凡孟神發用，傳皆四孟，為元胎課」；卷十《訂訛》「四孟神作三傳」
    if zs <= set(SI_MENG):
        tags.add("元胎")
    # 三交：大全卷八 L9717「四仲複加四仲，三傳俱得四仲亦為三交也」
    if zs <= set(SI_ZHONG):
        tags.add("三交")
    # 间传：大全卷九 L12119「凡課間位作三傳，為間傳課」（顺/逆各位隔一位）
    try:
        s1 = (idx[1] - idx[0]) % 12
        s2 = (idx[2] - idx[1]) % 12
        if s1 == s2 == 2:
            tags.add("间传")
            tags.add("顺间传")
        elif s1 == s2 == 10:
            tags.add("间传")
            tags.add("逆间传")
    except Exception:
        pass
    # 斩关：大全卷七 L9197「凡卦魁罡加日辰發用，為斬關課」
    #   正格：魁罡（辰/戌）临日干寄宫或日支，且发用即魁罡（例 L9219「甲寅日…戌加寅為用」）
    #   集应钤课名把「魁罡临日辰」一律称斩关（实测 28 例中 27 例干上/支上为辰戌），
    #   故此处出两个标签：斩关（临日辰）／斩关发用（正格）
    try:
        sha_lin = (p.sk[0].zhi in ("辰", "戌")) or (p.sk[2].zhi in ("辰", "戌"))
        if sha_lin:
            tags.add("斩关")
            if p.sc and p.sc[0].zhi in ("辰", "戌") and p.sc[0].dipan in (JIGONG.get(p.day_gan), p.day_zhi):
                tags.add("斩关发用")
    except Exception:
        pass
    # 稼穑：大全卷九 L11955《心镜》「三傳四季合斯文，此名稼穡緣從土」——三传皆辰戌丑未
    if zs <= set(SI_JI):
        tags.add("稼穑")
        tags.add("五坟")      # 《指要》L11960「遊子稼穡，亦名五墳卦」
    # 斫轮：大全卷七 L8770「凡課卯加庚或加辛為用，曰斫輪課」
    #   庚寄申、辛寄戌，故判据＝初传卯而其地盘为申或戌（例 L13029「庚戌日卯加申」「辛亥日卯加辛」）
    try:
        if p.sc and p.sc[0].zhi == "卯" and p.sc[0].dipan in ("申", "戌"):
            tags.add("斫轮")
            if p.sc[0].kong_day:
                tags.add("朽木难雕")   # 大全卷十 L13027「斫輪課中，卯為空亡者」
    except Exception:
        pass
    # 铸印：大全卷七 L8713「凡課得戌加巳中傳，為鑄印課」
    try:
        if len(p.sc) >= 2 and p.sc[1].zhi == "戌" and p.sc[1].dipan == "巳":
            tags.add("铸印")
    except Exception:
        pass
    # 度厄：大全卷八 L10239「凡四課內三上克下，或三下賊上，為度厄課」
    #   三上克下＝幼度厄；三下贼上＝长度厄（同卷《订讹》L10262）
    #   注意按「四课逐课（不去重）」计数：四上俱克下属无禄（L10300），四下俱贼上属绝嗣（L10310），
    #   不归三上/三下之度厄。去重计数只用于取传（比用/涉害），见 _ke_relations 注释。
    try:
        raw = _raw_ke_rels(p)
        n_ke = raw.count("上克下")
        n_zei = raw.count("下克上")
        if n_ke == 3 and n_zei == 0:
            tags.add("度厄")
            tags.add("幼度厄")
        elif n_zei == 3 and n_ke == 0:
            tags.add("度厄")
            tags.add("长度厄")
        elif n_ke == 3 or n_zei == 3:
            tags.add("度厄")
    except Exception:
        pass
    # 无克无遥 -> 昴星；四课不备 -> 别责
    ke_type = classify_ke(p)
    tags.add(ke_type)
    if ke_type == "比用":
        tags.add("知一")          # 九宗门正名
    # 遥克细分：上神克日干为蒿矢，日干克上神为弹射（二者兼见以蒿矢为主）
    if ke_type == "遥克":
        ups = [e.zhi for e in p.sk]
        sheng_ke_ri = any(wx_relation(ZHI_WX[z], GAN_WX[p.day_gan]) == "克" for z in ups)
        ri_ke_sheng = any(wx_relation(GAN_WX[p.day_gan], ZHI_WX[z]) == "克" for z in ups)
        if sheng_ke_ri:
            tags.add("蒿矢")
            if ri_ke_sheng:
                tags.add("弹射")
        elif ri_ke_sheng:
            tags.add("弹射")
    # 闭口：大全卷十 L13636「閉口卦體兩般推」——二般并立：
    #   ① L13640「地盤旬首上神乘元武者」：地盘旬首位的上神乘玄武；
    #   ② L13654「旬尾加旬首為發用者例」、L13666「但旬尾加旬首即有閉口之意」：
    #      初传为旬尾且临地盘旬首。
    #   （「祿作閉口」L13667 另是一格，不并入）
    try:
        xun = xun_info(p.day_gan + p.day_zhi)
        shou = xun[0][1]          # 旬首之支
        wei = xun[1][1]           # 旬尾之支
        pos = p.layout.get(shou) or {}
        wei_jia_shou = bool(p.sc) and p.sc[0].zhi == wei and p.sc[0].dipan == shou
        # 通例：卷十 L13666「但旬尾加旬首即有閉口之意，六旬中皆有」——
        #   天盘旬尾临地盘旬首（不限发用）
        wei_fu_shou = pos.get("tianpan") == wei
        # 变格：旬首临于旬尾之上（「旬首尾相临」的另一读法，见 L13666「但旬尾加旬首即有閉口之意」）
        shou_jia_wei = (p.layout.get(wei) or {}).get("tianpan") == shou
        if pos.get("jiang") == "玄武" or wei_jia_shou or wei_fu_shou or shou_jia_wei:
            tags.add("闭口")
    except Exception:
        pass
    # 励德：大全卷九 L11629「凡天乙立卯酉，為勵德課」——天乙（贵人所临地盘）在卯或酉
    try:
        for d, v in p.layout.items():
            if v.get("jiang") == "贵人" and d in ("卯", "酉"):
                tags.add("励德")
                break
    except Exception:
        pass
    # 芜淫：大全卷八 L10172「蕪淫乃干支上神互克下」；
    #   卷十一 L13998「幹被支上神克，支卻被幹上神克者，為蕪淫卦」
    try:
        g_up = p.sk[0].zhi        # 干上神
        z_up = p.sk[2].zhi        # 支上神
        if (wx_relation(ZHI_WX[z_up], GAN_WX[p.day_gan]) == "克"
                and wx_relation(ZHI_WX[g_up], ZHI_WX[p.day_zhi]) == "克"):
            tags.add("芜淫")
    except Exception:
        pass
    # 解离：大全卷八 L10172「解離乃干支互克上神」——干克支上神、支克干上神
    try:
        if (wx_relation(GAN_WX[p.day_gan], ZHI_WX[z_up]) == "克"
                and wx_relation(ZHI_WX[p.day_zhi], ZHI_WX[g_up]) == "克"):
            tags.add("解离")
    except Exception:
        pass
    # 淫泆：大全卷八 L9911「凡課初傳卯酉為用，將乘後合，為淫泆課」——卯酉发用且乘天后/六合
    try:
        if p.sc and p.sc[0].zhi in ("卯", "酉") and p.sc[0].jiang in ("天后", "六合"):
            tags.add("淫泆")
    except Exception:
        pass
    # ------------------------------------------------------------------
    # 第二批课体（判据原文同在《六壬大全》，行号为底本行号）
    # ------------------------------------------------------------------
    # 三奇：大全卷六 L8312「凡課得旬日之奇發用或入傳，為三奇課」——
    #   旬奇：甲子/甲戌旬用丑、甲申/甲午旬用子、甲辰/甲寅旬用亥；
    #   干奇（日奇）：甲午、乙巳、丙辰、丁卯、戊寅、己丑、庚未、辛申、壬酉、癸戌；
    #   卷六 L8326「或逢亥子醜兼全，為三奇聯珠」
    try:
        xun = p.day_xun()
        xun_shou_zhi = xun[0][1]
        XUN_QI = {"子": "丑", "戌": "丑", "申": "子", "午": "子", "辰": "亥", "寅": "亥"}
        GAN_QI = {"甲": "午", "乙": "巳", "丙": "辰", "丁": "卯", "戊": "寅",
                  "己": "丑", "庚": "未", "辛": "申", "壬": "酉", "癸": "戌"}
        qi_xun = XUN_QI.get(xun_shou_zhi)
        qi_gan = GAN_QI.get(p.day_gan)
        if (qi_xun and qi_xun in zs) or (qi_gan and qi_gan in zs):
            tags.add("三奇")
        if qi_xun and qi_xun in zs:
            tags.add("旬奇")
        if qi_gan and qi_gan in zs:
            tags.add("干奇")
        if {"亥", "子", "丑"} <= zs:
            tags.add("三奇联珠")
    except Exception:
        pass
    # 六仪：大全卷六 L8404「凡課得旬首之儀發用或入傳，為六儀課」——
    #   甲子旬用子…甲寅旬用寅，即旬首之支入三传（《订讹》L8430 另立支仪，不并入）
    try:
        if p.day_xun()[0][1] in zs:
            tags.add("六仪")
    except Exception:
        pass
    # 龙战：大全卷八 L11185「凡卯酉日占，卯酉為用，人年立卯酉，為龍戰課」；
    #   L11224「其餘日卯酉上發用者，亦是龍戰卦也」——年命不入机判，只取初传卯酉
    try:
        if p.sc and p.sc[0].zhi in ("卯", "酉"):
            tags.add("龙战")
    except Exception:
        pass
    # 天网：大全卷八 L10965「凡課占時與用神同克日，為天網課」——时支与初传同克日干
    try:
        ke_ri = lambda z: wx_relation(ZHI_WX[z], GAN_WX[p.day_gan]) == "克"
        if p.sc and ke_ri(p.sc[0].zhi) and ke_ri(p.hour_zhi):
            tags.add("天网")
    except Exception:
        pass
    # 九丑：大全卷九 L11455「凡戊子、戊午、壬子、壬午、乙卯、乙酉、己卯、己酉、辛卯、
    #   辛酉十日，為九醜日。如四仲時占，醜臨日加四仲上發用，為九醜課」
    try:
        JIU_CHOU = {"戊子", "戊午", "壬子", "壬午", "乙卯", "乙酉",
                    "己卯", "己酉", "辛卯", "辛酉"}
        if (p.day_gan + p.day_zhi) in JIU_CHOU and p.hour_zhi in SI_ZHONG \
                and p.sc and p.sc[0].zhi == "丑":
            tags.add("九丑")
    except Exception:
        pass
    # 游子：大全卷八 L9538「凡課三傳皆土，遇旬丁天馬為用，曰遊子課」——
    #   三传皆辰戌丑未（《订讹》L9561 同）且三传带旬丁（天马需月建，月将不代，暂不判）
    try:
        if set(z3) <= set(SI_JI) and any(getattr(e, "dungan", None) == "丁" for e in p.sc):
            tags.add("游子")
    except Exception:
        pass
    # 天狱：大全卷八 L10835「凡課囚死墓神發用，鬥系日本，為天獄卦」——
    #   此处只取「墓神发用＋囚死」一格：初传为日干五行之墓，且其五行于月建囚死
    #   （月建取农历月干支；缺月建时退用月将，属近似）
    try:
        MU = {"甲": "未", "乙": "未", "丙": "戌", "丁": "戌", "戊": "辰",
              "己": "辰", "庚": "丑", "辛": "丑", "壬": "辰", "癸": "辰"}
        chu = p.sc[0]
        mj = p.month_zhi or p.yuejiang
        if chu.zhi == MU.get(p.day_gan) and wangxiang(ZHI_WX[chu.zhi], mj) in ("囚", "死"):
            tags.add("天狱")
    except Exception:
        pass
    # 引从：大全卷七 L8836「凡課日辰干支前後上神發用為初末傳，曰引從課」
    #   以地盘为「前后」：前一位＝地盘顺行下一位；初传＝日干寄宫或日支前一位之上神，
    #   末传＝日干寄宫或日支后一位之上神（同用干或同用支，即「拱天干」/「拱地支」）。
    #   书例：庚辰日干上丑，初传寅加酉（地盘酉＝申前）末传子加未（未＝申后）；甲午日初传子
    #   居支前、末传戌居支后（拱地支）。
    try:
        if len(p.sc) >= 3:
            g_i = ZHI.index(JIGONG[p.day_gan])
            z_i = ZHI.index(p.day_zhi)
            up = lambda i: p.layout[ZHI[i % 12]]["tianpan"]
            chu, mo = p.sc[0].zhi, p.sc[2].zhi
            gong_gan = (chu == up(g_i + 1) and mo == up(g_i - 1))
            gong_zhi = (chu == up(z_i + 1) and mo == up(z_i - 1))
            if gong_gan or gong_zhi:
                tags.add("引从")
    except Exception:
        pass
    # 无禄绝嗣：大全卷八 L10300「無祿絕嗣課」、L10301「凡課四上俱克下，為無祿課」、
    #   L10320「凡四下俱賊上，乃為絕嗣之格」——四课逐课（不去重）全为上克下（无禄）或全为下克上（绝嗣）。
    try:
        raw = _raw_ke_rels(p)
        if len(raw) == 4 and raw.count("上克下") == 4:
            tags.add("无禄绝嗣")
            tags.add("无禄")
        elif len(raw) == 4 and raw.count("下克上") == 4:
            tags.add("无禄绝嗣")
            tags.add("绝嗣")
    except Exception:
        pass
    return tags


def _raw_ke_rels(p):
    """四课逐课（不去重）的上下克关系列表：'上克下' / '下克上' / ''。

    与 `_ke_relations` 的区别：后者对重复的四课去重（供取传/度厄三课计数用），
    本函数保留四课原样（供「四上俱克下＝无禄、四下俱贼上＝绝嗣」这类四课全数判据用）。
    """
    out = []
    for e in p.sk:
        xia = e.note
        xwx = GAN_WX[xia] if xia in GAN_CHARS else ZHI_WX[xia]
        rel = wx_relation(ZHI_WX[e.zhi], xwx)
        out.append("上克下" if rel == "克" else ("下克上" if rel == "被克" else ""))
    return out


def _ke_relations(p):
    """四课上下克的情况：返回 [(课序, '上克下'/'下克上', 上神, 下神)]

    四课重复（同一地盘同一上神，即「不备」之课）只计一次：书例甲子日
    月将丑，第二、三课同为「戌临子」，书以元首论（一处上克下），
    若按课序计两次会误落比用/涉害，进而取错初传（见 F2 诊查）。
    """
    out, seen = [], set()
    for i, e in enumerate(p.sk):
        xia = e.note
        shang = e.zhi
        key = (shang, xia)
        if key in seen:
            continue
        seen.add(key)
        xwx = GAN_WX[xia] if xia in GAN_CHARS else ZHI_WX[xia]
        swx = ZHI_WX[shang]
        rel = wx_relation(swx, xwx)  # 上 对 下
        if rel == "克":
            out.append((i, "上克下", shang, xia))
        elif rel == "被克":
            out.append((i, "下克上", shang, xia))
    return out


def classify_ke(p):
    """基础课体判定（只判结构课与无克课，用于部分毕法条目）。"""
    if p.is_fuyin():
        rel = _ke_relations(p)
        if rel:
            return "伏吟有克"
        return "伏吟自任" if GAN_YINYANG[p.day_gan] == "阳" else "伏吟自信"
    # 八专日：有克者依常法论（卷六 L7844《订讹》「八專…克克照常，以克、賊、比、涉等項論」），
    # 唯无克又无遥克才归八专（L7781「凡干支同位無克，取陽順陰逆三神為用」）
    rel = _ke_relations(p)
    if not rel:
        # 遥克
        has_yao = False
        for e in p.sk:
            swx = ZHI_WX[e.zhi]
            if wx_relation(swx, GAN_WX[p.day_gan]) == "克":
                has_yao = True
            if wx_relation(GAN_WX[p.day_gan], swx) == "克":
                has_yao = True
        if has_yao:
            return "遥克"
        if p.is_bazhuan():
            return "八专"
        # 四课备否：上下神重复计
        ups = {e.zhi for e in p.sk}
        if len(ups) == 4:
            return "昴星"
        return "别责"
    zei = [r for r in rel if r[1] == "下克上"]
    ke = [r for r in rel if r[1] == "上克下"]
    if zei and len(zei) == 1:
        return "重审"
    if not zei and len(ke) == 1:
        return "元首"
    # 多克：比用 / 涉害
    pool = zei if zei else ke
    same = [r for r in pool if ZHI_YINYANG[r[2]] == GAN_YINYANG[p.day_gan]]
    if len(same) == 1:
        return "比用"
    return "涉害"
