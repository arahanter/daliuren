# -*- coding: utf-8 -*-
"""提示词与工具输出一致性核查（G20）。

背景：V10.3 草稿里的数字与课体清单是手抄的，工具一改就漂（曾出现
「91.71%／无盘 65」「24 个课体」「未入机判 40 名」与代码不符）。本脚本把
提示词里的每个数字、每条引文行号、每份清单都钉到工具输出上：

  P1 定稿态    标题不含「草稿」，修订段写明定稿
  P2 数字对账  课例／720 课／分级／汇选／语料／断语／索引／书库，逐项与 out\\*.json 相符
  P3 引文行号  判据表每条「《大全》L行号」都能在原书该行读到对应关键字
  P4 名单一致  已入机判 ≡ src\\pan.py 实现的标签；未入机判与已实现零交集
  P5 工具清单  附录 A 每条命令指向的脚本真实存在
  P6 占类清单  21 类与 tools\\check_yinzheng.py 的 DRAFT_CATS 一致
  P7 陈旧串    不含已被取代的旧数字／旧口径
  P8 副本一致  正本、生效版（Documents）、技能副本三者 sha256 相同
  P9 闸门全绿  tools\\gates.py 全部闸门 + 本项（道数以当次输出为准）

用法：
    python tools\\verify_prompt.py                 # 默认正本
    python tools\\verify_prompt.py --file <路径>   # 指定文件
    python tools\\verify_prompt.py --json          # 机器可读
    python tools\\verify_prompt.py --raise         # 失败抛 AssertionError
"""
import argparse
import collections
import glob
import hashlib
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))

PROMPT_MAIN = os.path.abspath(os.path.join(ROOT, "..", "大六壬提示词V10.3.md"))
PROMPT_DOCS = os.path.join(os.path.expanduser("~"), "Documents", "大六壬提示词V10.3.md")
PROMPT_SKILL = os.path.join(os.path.expanduser("~"), ".agents", "skills", "daliuren-bifa",
                            "prompts", "大六壬提示词V10.3.md")

# 判据表引文：(书, 行号, 该行必须含有的字串)
CITE_ROWS = [
    ("六壬大全", 7444, "涉害深者"),
    ("六壬大全", 7781, "陽順陰逆"),
    ("六壬大全", 7844, "克克照常"),
    ("六壬大全", 7850, "無遙克"),
    ("六壬大全", 8770, "卯加庚"),
    ("六壬大全", 9197, "魁罡加日辰"),
    ("六壬大全", 9245, "罡塞鬼戶"),
    ("六壬大全", 9717, "三傳俱得四仲"),
    ("六壬大全", 9911, "初傳卯酉"),
    ("六壬大全", 10172, "蕪淫"),
    ("六壬大全", 10239, "三上克下"),
    ("六壬大全", 11629, "天乙立卯酉"),
    ("六壬大全", 11955, "三傳四季"),
    ("六壬大全", 11991, "孟神發用"),
    ("六壬大全", 12119, "間位作三傳"),
    ("六壬大全", 8713, "鑄印課"),
    ("六壬大全", 13640, "地盤旬首上神"),
    ("六壬大全", 13654, "旬尾加旬首"),
    ("六壬大全", 13666, "閉口"),
    ("六壬大全", 8836, "引從"),
    ("六壬大全", 10301, "無祿"),
    ("六壬大全", 10320, "絕嗣"),
]

STALE = ["91.71%", "无盘 65", "24 个课体", "未入机判 40 名", "草稿", "20 道全绿", "主库 228", "孤证 58", "主库 233", "孤证 53", "六个工具", "6 个工具", "协议 27 项",
         "85.43%", "1143/1338", "379/567", "96.69%", "90.97%", "756/831", "33 个标签", "34 名"]


def _load(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def _json(name):
    with io.open(os.path.join(ROOT, "out", name), encoding="utf-8") as fh:
        return json.load(fh)


def _book_lines(name):
    cand = [os.path.join(BOOKS, name + ".txt"),
            os.path.join(BOOKS, name + ".md"),
            os.path.join(BOOKS, "《" + name + "》.md")]
    for c in cand:
        if os.path.exists(c):
            return _load(c).splitlines()
    raise IOError("找不到底本：%s" % name)


def _book_of(book):
    cand = [book, "《%s》" % book]
    for b in cand:
        for ext in (".txt", ".md"):
            p = os.path.join(BOOKS, b + ext)
            if os.path.exists(p):
                return p
    raise IOError("找不到底本：%s" % book)


# ---------------------------------------------------------------- checks
def c1_final(text):
    lines = text.splitlines()
    title = lines[0] if lines else ""
    if "草稿" in title:
        return False, "标题仍写「草稿」：%s" % title
    head = "\n".join(lines[:10])
    if "定稿" not in head:
        return False, "文件头未写「定稿」"
    return True, "定稿态：%s" % title.strip("# ")


def c2_numbers(text):
    """每个数字都与工具输出重算比对。"""
    out = []
    # 课例 567
    import regress_cases
    c = regress_cases.run(quiet=True)
    expects = [
        ("567 课例", "%d" % c["files"], 567),
        ("名义命中", "1148/1338", 1148),
        ("课级全中", "382/567", 382),
    ]
    if c["files"] != 567:
        return False, "课例数 %d ≠ 567" % c["files"]
    if abs(c["name_rate"] - 1148 / 1338.0) > 0.0015:
        return False, "名义命中率 %.4f 与 1148/1338 不符" % c["name_rate"]
    if c["keti_ok"] != 382:
        return False, "课级全中 %d ≠ 382" % c["keti_ok"]
    # 720 课
    import keti_regress
    k = keti_regress.run(quiet=True)
    tag_total = k["tag_hit"] + k["tag_miss"]
    if (k["tag_hit"], tag_total) != (760, 831):
        return False, "720 课名 %d/%d ≠ 760/831" % (k["tag_hit"], tag_total)
    if k["no_pan"] != 37 or k["amb"] != 3 or k["ok"] != 602:
        return False, "720 课 no_pan/amb/ok = %d/%d/%d ≠ 37/3/602" % (
            k["no_pan"], k["amb"], k["ok"])
    # 分级
    dep = _json("keti_dep_stats.json")
    if dep["occ_all"] != 1338 or dep["occ_structural"] != 967:
        return False, "分级计数 %s/%s ≠ 1338/967" % (dep["occ_all"], dep["occ_structural"])
    if round(dep["rate_structural"], 4) != 0.9721:
        return False, "结构命中率 %.4f ≠ 97.21%%" % dep["rate_structural"]
    by = collections.Counter()
    for v in dep["per_name"].values():
        by[v["dep"]] += 1
    want_by = {"structural": 22, "alias": 6, "shensha": 3,
               "needs_month": 3, "needs_nianming": 1, "needs_hour": 1, "quyong": 1}
    if dict(by) != want_by:
        return False, "分级名数 %s ≠ %s" % (dict(by), want_by)
    # 汇选
    hx = _json("huixuan_index.json")
    st = hx["stats"]
    if st["ok"] != 341 or st["trio_agree"] != 69 or st["trio_diff"] != 9:
        return False, "汇选 341/69/9 实际 %s/%s/%s" % (st["ok"], st["trio_agree"], st["trio_diff"])
    tv = collections.Counter(x.get("trio_verify") for x in hx["cases"])
    if (tv.get("partial"), tv.get("absent")) != (190, 73):
        return False, "汇选 partial/absent %s/%s ≠ 190/73" % (tv.get("partial"), tv.get("absent"))
    if st["trio_partial"]["ok"] != 173:
        return False, "partial 对上 %s ≠ 173" % st["trio_partial"]["ok"]
    # 语料 / 占类
    zs = _json("zhanli_stats.json")
    if zs["total"] != 537:
        return False, "语料 %d ≠ 537" % zs["total"]
    other = zs["by_category"].get("其他", 0)
    labeled = zs["total"] - other
    if (labeled, other) != (537, 0):
        return False, "占类 已标/其他 = %d/%d ≠ 505/32" % (labeled, other)
    # 索引
    yin = _json("yin_index.json")["rows"]
    lv = collections.Counter(r["level"] for r in yin if r["src"] == "汇选")
    if (lv["主库"], lv["孤证"], lv["未定类"]) != (234, 52, 55):
        return False, "索引 主库/孤证/未定类 = %d/%d/%d" % (lv["主库"], lv["孤证"], lv["未定类"])
    jy = [r for r in yin if r["src"] == "集应钤"]
    if len(jy) != 562:
        return False, "集应钤索引 %d ≠ 562" % len(jy)
    # 集应钤占例
    link = _json("jiying_zhanli_link.json")
    lv2 = collections.Counter(r["level"] for r in link["rows"])
    if lv2.get("可引") != 46 or link["count"] != 65:
        return False, "集应钤占例 可引 %s / 共 %s ≠ 46/65" % (lv2.get("可引"), link["count"])
    # 断语
    du = _json("duan_check.json")["stats"]
    if du["status"] != {"complete": 341, "causal_missing": 139, "thin": 31, "no_duan": 26}:
        return False, "断语分布 %s" % du["status"]
    if du["cut"] != 151:
        return False, "截断 %s ≠ 151" % du["cut"]
    # 书库 / 推定
    with io.open(os.path.join(ROOT, "library", "meta", "00-manifest.json"),
                 encoding="utf-8") as _fh:
        man = json.load(_fh)
    if len(man) != 21:
        return False, "书库 %d ≠ 21" % len(man)
    audit = _json("assumption_audit.json")
    if len(audit["dependent_rules"]) != 9:
        return False, "推定依赖规则 %d ≠ 9" % len(audit["dependent_rules"])

    must = ["567", "1148/1338", "85.80%", "382/567", "30.29%",
            "760/831", "91.46%", "无盘 37", "多解 3", "602",
            "22 名", "967", "1338", "37 名", "940/967", "97.21%",
            "341", "69", "88.5%", "190", "173", "73",
            "537", "537", "0", "主库 234", "孤证 52", "未定类 55", "562",
            "可引 46", "完整 341", "139", "31", "26", "151", "21 本", "9 条"]
    missing = [m for m in must if m not in text]
    if missing:
        return False, "提示词缺数字：%s" % "、".join(missing)
    return True, "数字全对（课例/720/分级/汇选/语料/索引/断语/书库/推定）"


def c3_cites(text):
    if "行号为底本行号" not in text and "底本行号" not in text:
        return False, "判据表未声明行号口径"
    bad = []
    for book, line, kw in CITE_ROWS:
        try:
            lines = _book_lines(book)
        except IOError as e:
            return False, str(e)
        if line > len(lines):
            bad.append("%s L%d 超出行数 %d" % (book, line, len(lines)))
            continue
        s = lines[line - 1]
        if kw not in s:
            bad.append("%s L%d 无「%s」（该行为：%s）" % (book, line, kw, s[:40]))
    if bad:
        return False, "引文行号失配 %d 条：%s" % (len(bad), "；".join(bad[:5]))
    # 提示词里必须都出现这些行号
    miss = ["L%d" % ln for _b, ln, _k in CITE_ROWS if "L%d" % ln not in text]
    if miss:
        return False, "提示词未标行号：%s" % "、".join(miss)
    return True, "%d 条引文行号全部可在《大全》该行读到" % len(CITE_ROWS)


def _implemented_labels():
    t = _load(os.path.join(ROOT, "src", "pan.py"))
    names = ["元首", "重审", "知一", "涉害", "遥克", "蒿矢", "弹射", "昴星", "别责",
             "八专", "伏吟", "返吟", "元胎", "斩关", "间传", "三交", "度厄", "稼穑",
             "斫轮", "铸印", "连珠", "闭口", "励德", "芜淫", "解离", "淫泆", "三奇",
             "六仪", "龙战", "天网", "天狱", "九丑", "游子", "引从", "无禄绝嗣"]
    return [n for n in names if n in t]


def c4_lists(text):
    impl = _implemented_labels()
    m = re.search(r"\*\*未入机判的课体\*\*[^\n]*\n+([^\n]+)", text)
    if not m:
        return False, "找不到「未入机判的课体」清单"
    raw = m.group(1)
    names = [x.strip("（）() 　") for x in re.split(r"[、，]", raw) if x.strip()]
    names = [re.sub(r"（[^）]*）", "", n) for n in names]
    over = [n for n in names if n in impl]
    if over:
        return False, "未入机判清单混入已实现标签：%s" % "、".join(over)
    if len(names) != 32:
        return False, "未入机判 %d 名 ≠ 32 名（%s）" % (len(names), "、".join(names[:6]))
    if "35 个标签" not in text:
        return False, "未声明引擎已实现 35 个标签"
    for n in impl:
        if n not in text:
            return False, "已实现标签未在提示词出现：%s" % n
    return True, "未入机判 32 名与实现零交集；已实现 %d 标签全在文中" % len(impl)


def c5_tools(text):
    sec = text.split("附录 A")[-1].split("附录 B")[0]
    cmds = re.findall(r"`([^`]*python [^`]*)`", sec)
    if not cmds:
        return False, "附录 A 无命令"
    bad = []
    for cmd in cmds:
        for m in re.finditer(r"python\s+([^\s`]+\.py)", cmd):
            rel = m.group(1).replace("\\", os.sep)
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p):
                bad.append(rel)
    if bad:
        return False, "命令指向不存在的脚本：%s" % "、".join(sorted(set(bad)))
    return True, "附录 A %d 条命令的脚本均存在" % len(cmds)


def c6_cats(text):
    src = _load(os.path.join(ROOT, "tools", "check_yinzheng.py"))
    m = re.search(r"DRAFT_CATS\s*=\s*[\[(](.*?)[\])]", src, re.S)
    cats = re.findall(r'"([^"]+)"', m.group(1))
    m2 = re.search(r"定占类\*\*：([^\n]+)", text)
    if not m2:
        return False, "找不到「定占类」清单"
    got = re.findall(r"[\u4e00-\u9fff]{2}", m2.group(1))
    got = [g for g in got if g in cats]
    if len(set(got)) != len(cats) or set(got) != set(cats):
        return False, "占类 %d 类与 DRAFT_CATS %d 类不一致：缺 %s" % (
            len(set(got)), len(cats), "、".join(sorted(set(cats) - set(got))))
    return True, "占类 %d 类与工具一致" % len(cats)


def c7_stale(text):
    hit = [s for s in STALE if s in text and s != "草稿"]
    if "草稿" in text:
        hit.append("草稿")
    if hit:
        return False, "残留旧口径：%s" % "、".join(hit)
    return True, "无旧数字／旧口径残留"


def c8_copies(path):
    def sha(p):
        with io.open(p, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    base = sha(path)
    missing, diff = [], []
    for p in (PROMPT_DOCS, PROMPT_SKILL):
        if not os.path.exists(p):
            missing.append(p)
        elif sha(p) != base:
            diff.append(p)
    if diff:
        return False, "副本与正本不一致：%s" % "；".join(diff)
    if missing:
        return False, "缺副本：%s" % "；".join(missing)
    return True, "正本／生效版／技能副本 sha256 一致（%s…）" % base[:12]


def c9_gates():
    import gates
    rs = gates.run_gates(quiet=True)
    bad = [r["gate"] for r in rs if not r["ok"]]
    if bad:
        return False, "闸门未过：%s" % "、".join(bad)
    return True, "%d 道闸门全绿" % len(rs)


def verify(path=None, do_raise=False, skip_gates=False):
    """skip_gates=True 供 gates.py 反向调用（避免递归）。"""
    path = path or PROMPT_MAIN
    if not os.path.exists(path):
        raise IOError("找不到提示词：%s" % path)
    text = _load(path)
    checks = [
        ("P1 定稿态", lambda: c1_final(text)),
        ("P2 数字对账", lambda: c2_numbers(text)),
        ("P3 引文行号", lambda: c3_cites(text)),
        ("P4 名单一致", lambda: c4_lists(text)),
        ("P5 工具清单", lambda: c5_tools(text)),
        ("P6 占类清单", lambda: c6_cats(text)),
        ("P7 陈旧串", lambda: c7_stale(text)),
        ("P8 副本一致", lambda: c8_copies(path)),
    ]
    if not skip_gates:
        checks.append(("P9 闸门全绿", c9_gates))
    out = []
    for name, fn in checks:
        try:
            ok, why = fn()
        except Exception as e:  # 核查脚本自身出错也算不通过
            ok, why = False, "核查异常：%r" % (e,)
        out.append({"check": name, "ok": ok, "detail": why})
        print("%s\t%s\t%s" % (name, "PASS" if ok else "FAIL", why))
    bad = [r for r in out if not r["ok"]]
    print("—— %d/%d PASS%s" % (len(out) - len(bad), len(out),
                               "" if not bad else "；FAIL：" + "、".join(r["check"] for r in bad)))
    if do_raise and bad:
        raise AssertionError("提示词核查未过：" + "；".join(
            "%s %s" % (r["check"], r["detail"]) for r in bad))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--raise", dest="do_raise", action="store_true")
    args = ap.parse_args()
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    res = verify(args.file, args.do_raise)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if all(r["ok"] for r in res) else 1


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.path.insert(0, os.path.join(ROOT, "src"))
    sys.exit(main())
