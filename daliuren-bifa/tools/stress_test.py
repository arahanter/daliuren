# -*- coding: utf-8 -*-
"""随机课压力测试：检验规则库在大量随机（但结构合法）课盘上的健壮性。

用途：
  1. 找「常驻命中」的过宽规则（任何盘都命中，说明条件过松）；
  2. 找出规则求值异常；
  3. 顺带检验九宗门取传推导在随机盘上不出错。

用法：
    python3 tools/stress_test.py --n 500
    python3 tools/stress_test.py --n 500 --rules data/rules_part_A.json
"""
import argparse
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from pan import (
    Pan, Entity, ZHI, GAN, ZHI_WX, GAN_WX, JIGONG, GUI_DAY, is_day_hour,
    JIANG, xun_info, liuqin,
)
import qichuan
from engine import Engine
from rules import load_rules


def dungan_map(day_gz):
    """返回 {天盘支: 遁干 or '空'}"""
    g, z = day_gz[0], day_gz[1]
    s = (ZHI.index(z) - GAN.index(g)) % 12
    m = {}
    for k in range(10):
        t = ZHI[(s + k) % 12]
        m[t] = GAN[k]
    for zz in ZHI:
        m.setdefault(zz, "空")
    return m


def hour_gan(day_gan, hour_zhi):
    """五鼠遁：日干定时干（甲己还加甲，乙庚丙作初，丙辛从戊起，丁壬庚子居，戊癸壬子）。

    修复前这里固定 `GAN[0]`（甲），导致「时空」整体错位（例：壬申日戌时应为
    庚戌、空寅卯，旧值算成甲戌、空申酉）。四课三传不受影响，但任何引用时空的
    规则都会跟着错，故按五鼠遁修正。
    """
    start = GAN.index(day_gan) % 5 * 2
    return GAN[(start + ZHI.index(hour_zhi)) % 10]


def build_pan(day_gz, hour_zhi, month_zhi, year_zhi, yuejiang, benming=None):
    p = Pan()
    hg = hour_gan(day_gz[0], hour_zhi)
    p.gz = {"day": day_gz, "hour": hg + hour_zhi, "month": GAN[0] + month_zhi,
            "year": GAN[0] + year_zhi}
    p.day_gan, p.day_zhi = day_gz[0], day_gz[1]
    p.hour_gan, p.hour_zhi = hg, hour_zhi
    p.month_gan, p.month_zhi = GAN[0], month_zhi
    p.year_gan, p.year_zhi = GAN[0], year_zhi
    p.yuejiang = yuejiang
    x1, x2, kong, _ = xun_info(day_gz)
    p.xunshou, p.xunwei, p.kong_day = x1, x2, kong
    p.kong_hour = xun_info(p.gz["hour"])[2]
    p.benming = benming
    # 天地盘：月将加时
    offset = (ZHI.index(yuejiang) - ZHI.index(hour_zhi)) % 12
    dm = dungan_map(day_gz)
    p.layout = {}
    for i, dp in enumerate(ZHI):
        tp = ZHI[(i + offset) % 12]
        p.layout[dp] = {"tianpan": tp, "jiang": None, "dungan": dm[tp]}
    p.tianpan2dipan = {v["tianpan"]: k for k, v in p.layout.items()}
    # 天将：贵人定位 + 顺逆
    day_or_night = "昼" if is_day_hour(hour_zhi) else "夜"
    gzhi = GUI_DAY[p.day_gan][0 if day_or_night == "昼" else 1]
    gdipan = p.tianpan2dipan[gzhi]
    gi = ZHI.index(gdipan)
    step = 1 if gi in (11, 0, 1, 2, 3, 4) else -1
    for k in range(12):
        pos = (gi + step * k) % 12
        p.layout[ZHI[pos]]["jiang"] = JIANG[k]
    # 四课
    p.sk = []
    ups_gan = p.layout[JIGONG[p.day_gan]]["tianpan"]
    pairs = [(p.day_gan, ups_gan)]
    pairs.append((pairs[0][1], p.layout[pairs[0][1]]["tianpan"]))
    ups_zhi = p.layout[p.day_zhi]["tianpan"]
    pairs.append((p.day_zhi, ups_zhi))
    pairs.append((pairs[2][1], p.layout[pairs[2][1]]["tianpan"]))
    for i, (xia, shang) in enumerate(pairs):
        dj = JIGONG[p.day_gan] if i == 0 else xia
        pos = p.layout[dj]
        e = Entity(["第一课", "第二课", "第三课", "第四课"][i], zhi=shang,
                   jiang=pos["jiang"], dungan=pos["dungan"], dipan=dj,
                   kong_day=shang in p.kong_day, kong_hour=shang in p.kong_hour,
                   note=xia)
        p.sk.append(e)
    p.sk_xia_by_dipan = {}
    # 三传（本程序推导）
    r = qichuan.derive(p)
    p.sc = []
    for i, z in enumerate([r["chu"], r["zhong"], r["mo"]]):
        dp = p.tianpan2dipan[z]
        pos = p.layout[dp]
        e = Entity(["初传", "中传", "末传"][i], zhi=z, jiang=pos["jiang"],
                   dungan=pos["dungan"], dipan=dp,
                   kong_day=z in p.kong_day, kong_hour=z in p.kong_hour)
        p.sc.append(e)
    p.event = ""
    p.warnings = []
    p.keti = []
    return p, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261022)
    ap.add_argument("--rules", default=os.path.join(ROOT, "bifa_rules.json"))
    ap.add_argument("--threshold", type=float, default=0.5,
                    help="命中率超过该值视为过宽（默认 0.5）")
    args = ap.parse_args()

    if not os.path.exists(args.rules):
        print("✗ 找不到规则库（先用 tools/build_rules.py 合并）：%s" % args.rules)
        return 2
    rules = load_rules(args.rules)
    active = [r for r in rules if r.get("judge") in ("auto", "hint") and r.get("conditions")]
    rnd = random.Random(args.seed)
    day_gzs = []
    for i in range(60):
        day_gzs.append(GAN[i % 10] + ZHI[i % 12])
    stats = {r["id"]: 0 for r in active}
    errors = {}
    derive_men = {}
    for _ in range(args.n):
        day_gz = rnd.choice(day_gzs)
        hour = rnd.choice(ZHI)
        month = rnd.choice(ZHI)
        year = rnd.choice(ZHI)
        yj = rnd.choice(ZHI)
        bm = (rnd.choice(day_gzs) if rnd.random() < 0.5 else None)
        pan, d = build_pan(day_gz, hour, month, year, yj, bm)
        derive_men[d["men"].split("：")[0]] = derive_men.get(d["men"].split("：")[0], 0) + 1
        eng = Engine(pan)
        for r in active:
            try:
                ok, _ = eng.eval(r["conditions"])
            except Exception as e:
                errors.setdefault(r["id"], str(e))
                continue
            if ok:
                stats[r["id"]] += 1
    total = args.n
    print("随机课 %d 盘，规则 %d 条（auto/hint）" % (total, len(active)))
    print("\n取传门类分布：")
    for k, v in sorted(derive_men.items(), key=lambda x: -x[1]):
        print("  %-28s %d" % (k, v))
    if errors:
        print("\n✗ 求值异常：")
        for k, v in errors.items():
            print("  第%d法：%s" % (k, v))
    broad = [(rid, cnt) for rid, cnt in stats.items() if cnt / total > args.threshold]
    zero = [rid for rid, cnt in stats.items() if cnt == 0]
    print("\n命中率最高（>20%% 才列出）：")
    for rid, cnt in sorted(stats.items(), key=lambda x: -x[1]):
        if cnt / total > 0.2:
            print("  第%3d法 %5.1f%%  (%d/%d)%s" % (
                rid, 100.0 * cnt / total, cnt, total,
                "  ← 过宽?" if cnt / total > args.threshold else ""))
    print("\n从未命中的条目：%s" % zero)
    if broad:
        print("\n⚠ 疑似过宽：%s" % [b[0] for b in broad])
        return 1
    if errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
