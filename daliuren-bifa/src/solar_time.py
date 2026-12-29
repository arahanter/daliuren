# -*- coding: utf-8 -*-
"""公历时间 → 六壬起盘参数（日干支 / 占时支 / 月将 / 月建 / 年支）。

用途：用户只报「某年某月某日某时占某事」时，省去手工查万年历。算完仍须
与排盘软件核对——本模块是**推算**，不是排盘软件输出（交节前后 ±1 天尤须复核）。

口径：
- 时区固定北京时间（UTC+8）；
- 日干支按儒略日连续计数（锚点 2026-10-25 = 壬申日）；23:00 起算子时换日
  （六壬/排盘软件通例；如用晚子时不换日的流派，请以软件为准）；
- 月将把月按「中气」划分：大寒后子将、雨水后亥将……冬至后丑将（月将加时）；
- 月建按「节气」划分：立春后寅月、惊蛰后卯月……小寒后丑月；
- 年支按立春换年；
- 太阳视黄经用 Meeus 低精度公式（误差约 0.01°，折合交节约 15 分钟内）。

用法（自测）：
    python src\\solar_time.py "2026-10-25 19:14"
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"

# 锚点：2026-10-25 为壬申日（卦例锚点课、也是 calibrate 用过的公历日期）
ANCHOR_DATE = (2026, 10, 25)
ANCHOR_DAY_NO = 8            # 壬申 → 甲子=0 起算第 8 位（壬=8, 申=8）

# 中气：太阳黄经 → 月将（每 30° 一换，自大寒 300° 起）
JIANG_AT = ["子", "亥", "戌", "酉", "申", "未", "午", "巳", "辰", "卯", "寅", "丑"]
# 节气：太阳黄经 → 月建（自立春 315° 起）
JIAN_AT = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]


def jdn(y: int, m: int, d: int) -> int:
    """公历日期的儒略日数（整数，格里历）。"""
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


_OFFSET = (ANCHOR_DAY_NO - jdn(*ANCHOR_DATE)) % 60


def day_ganzhi(y: int, m: int, d: int, advance: bool = False) -> str:
    """公历日期 → 日干支；advance=True 时进一日（23:00 后子时换日）。"""
    n = (jdn(y, m, d) + _OFFSET + (1 if advance else 0)) % 60
    return GAN[n % 10] + ZHI[n % 12]


def hour_zhi_of(h: int, mi: int = 0) -> str:
    """钟点 → 时支（23:00–00:59 子，1–2:59 丑，……）。"""
    return ZHI[((h + 1) // 2) % 12]


def _jd_from_local(y, m, d, h, mi) -> float:
    """北京时间 → 儒略日（UTC）。"""
    # 先按 UTC+8 折算成 UTC 的日期时间（不依赖平台时区库）
    dt_utc = datetime(y, m, d, tzinfo=timezone(timedelta(hours=8))) + timedelta(hours=h, minutes=mi)
    dt_utc = dt_utc.astimezone(timezone.utc)
    jdn0 = jdn(dt_utc.year, dt_utc.month, dt_utc.day)
    frac = (dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0) / 24.0
    return jdn0 - 0.5 + frac


def solar_longitude(jd: float) -> float:
    """太阳视黄经（度，0–360）。Meeus 低精度（约 0.01°）。"""
    t = (jd - 2451545.0) / 36525.0
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = 357.52911 + 35999.05029 * t - 0.0001537 * t * t
    c = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(math.radians(m))
         + (0.019993 - 0.000101 * t) * math.sin(math.radians(2 * m))
         + 0.000289 * math.sin(math.radians(3 * m)))
    lam = l0 + c
    omega = 125.04 - 1934.136 * t
    lam = lam - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    return lam % 360.0


def yuejiang_of(lon: float) -> str:
    """月将：中气后换将。大寒(300°)后子将、雨水(330°)后亥将、春分(0°后=360°)后戌将……"""
    k = int(((lon - 300.0) % 360.0) // 30) % 12
    return JIANG_AT[k]


def month_jian_of(lon: float) -> str:
    """月建：节气后换月。立春(315°)后寅月、惊蛰(345°)后卯月、清明(15°)后辰月……"""
    k = int(((lon - 315.0) % 360.0) // 30) % 12
    return JIAN_AT[k]


def year_zhi_of(y: int, lon: float) -> str:
    """年支：立春换年（1 月 1 日至立春前按上一年）。"""
    yy = y - 1 if 280.0 <= lon < 315.0 else y
    return ZHI[(yy - 4) % 12]


_DATE_RE = re.compile(r"(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})\s*日?")
# 钟点三种写法：19:14 / 19时14分 / 19点（分钟可省，缺省按 0 分；只给钟点不再当「没给时间」）
_TIME_RE = re.compile(r"(?<!\d)(\d{1,2})\s*[:：时点]\s*(\d{1,2})?")
# 日期后只跟一个裸小时（如「2026-10-25 19」或「…T19」）
_BARE_HOUR_RE = re.compile(r"^\s*[Tt]?\s*(\d{1,2})\s*$")


def parse_when(text: str):
    """解析「2026-10-25 19:14」「2026年10月25日 19点」「2026/10/25 19」「2026/10/25」等。

    返回 (y, mo, d, h, mi, has_time)；完全没写钟点时才按 12:00（午时）计并标 has_time=False。
    钟点只写小时（「19点」「19时」「19」）→ 分钟按 0 计，has_time=True。
    """
    s = str(text or "").strip()
    m = _DATE_RE.search(s)
    if not m:
        raise ValueError("时间格式无法识别：%r（例：2026-10-25 19:14）" % (text,))
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    rest = s[m.end():]
    tm = _TIME_RE.search(rest)
    has_time = tm is not None
    if tm:
        h = int(tm.group(1))
        mi = int(tm.group(2)) if tm.group(2) is not None else 0
    else:
        bm = _BARE_HOUR_RE.match(rest)
        if bm:
            has_time, h, mi = True, int(bm.group(1)), 0
        else:
            h, mi = 12, 0
    if not (1 <= mo <= 12 and 0 <= h <= 23 and 0 <= mi <= 59):
        raise ValueError("时间越界：%r" % (text,))
    try:
        import datetime as _dt
        _dt.date(y, mo, d)          # 校验公历日期真实存在（2 月 30 日之类）
    except ValueError:
        raise ValueError("日期不存在：%04d-%02d-%02d（请检查月份天数/闰年）" % (y, mo, d))
    return y, mo, d, h, mi, has_time


def at(when: str) -> dict:
    """公历时间 → 起盘参数。返回 day_gz / hour_zhi / yuejiang / year_zhi / month_zhi 等。"""
    y, mo, d, h, mi, has_time = parse_when(when)
    jd = _jd_from_local(y, mo, d, h, mi)
    lon = solar_longitude(jd)
    return {
        "when": "%04d-%02d-%02d %02d:%02d" % (y, mo, d, h, mi),
        "day_gz": day_ganzhi(y, mo, d, advance=(h >= 23)),
        "hour_zhi": hour_zhi_of(h, mi),
        "yuejiang": yuejiang_of(lon),
        "year_zhi": year_zhi_of(y, lon),
        "month_zhi": month_jian_of(lon),
        "solar_lon": round(lon, 2),
        "time_defaulted": not has_time,
        "note": "公历时间推算，非排盘软件输出；交节前后 ±1 天请与排盘软件核对"
                + ("" if has_time else "；未给钟点，默认按 12:00 午时"),
    }


def main(argv=None):
    import sys
    a = argv if argv is not None else sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    import json
    r = at(a[0])
    r.pop("time_defaulted", None)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
