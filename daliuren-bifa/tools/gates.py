# -*- coding: utf-8 -*-
"""回归闸门：把「手工抄在报告里的数字」变成可断言的阈值。

背景：此前 75.2% / 88.6% / 38-40 这些数字只写在报告与汇报里，代码一改
没人知道有没有退；本脚本把它们固定成闸门，任一不过即 exit 1。

闸门（基线 = 2026-10-25 实测，只准持平或变好）：

  课例口径（cases/ 全部 567 课）
    G1  课例文件数        >= 567
    G2  解析失败          == 0
    G3  三传与文件不符    == 0
    G4  规则求值异常      == 0
    G5  课级差异率        <= 0.309     只准降（第二批课体 + 四课去重后）
    G6  名义命中率        >= 0.854
    G7  课级全中          >= 379

  720 课口径（集应钤全书）
    G8  课名命中率        >= 0.909
    G9  无盘课数          <= 65
    G10 多解课数          <= 3

  书库与数据来源
    G11 library/index.sqlite + manifest 存在，且 21 本
    G12 562 个集应钤重建课例均带「推定」标注，易兑真实课例不带
    G13 推定依赖规则清单（src/rules.py）与审计（out/assumption_audit.json）一致
    G14 汇选真年月课例（cases/huixuan）341 例可解析，书三传核对一致率 >= 0.85
    G15 占类→可引案索引（主库 234／孤证 52／未定类 55，集应钤 562 全有行号）
    G16 汇选 341 例 trio_verify 四态标注齐全
    G17 占例断语完整性（537 条，完整/无因果语/过短/无断语）
    G18 集应钤 65 条占例 ↔ 课盘已接通
    G19 课名可判性分级覆盖全、数字不漂
    G20 提示词与工具输出一致（V10.3 定稿 9 项核查）
    G21 MCP 服务（逻辑自检 + 真 JSON-RPC 协议）
    G22 技能副本一致（SKILL.md/人设同步到各本地 AI）
    G23 一键入口一致（duanke CLI 与库函数同结论）

用法：
    python tools\\gates.py              # 跑闸门，打印 PASS/FAIL
    python tools\\gates.py --quiet      # 只返回码
    python tools\\gates.py --json       # 机器可读（供 CI / 测试）
    python tools\\gates.py --raise      # 失败抛 AssertionError（供 unittest 直接用）
"""
import argparse
import glob
import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "src"))

from regress_cases import run as run_cases      # noqa: E402
from keti_regress import run as run_keti        # noqa: E402

BOOK_COUNT = 21


def _cmp(val, op, th):
    if op == "==":
        return val == th
    if op == ">=":
        return val >= th
    if op == "<=":
        return val <= th
    raise ValueError(op)


def _fmt(v):
    return ("%.4f" % v) if isinstance(v, float) else str(v)


def check_library():
    """G11：书库索引存在且书数与白名单一致。"""
    db = os.path.join(ROOT, "library", "index.sqlite")
    man = os.path.join(ROOT, "library", "meta", "00-manifest.json")
    if not os.path.exists(db):
        return False, "缺 library/index.sqlite"
    if not os.path.exists(man):
        return False, "缺 library/meta/00-manifest.json"
    try:
        with io.open(man, encoding="utf-8") as fh:
            n = len(json.load(fh))
    except Exception as e:
        return False, "manifest 不可读：%r" % e
    if n != BOOK_COUNT:
        return False, "入库 %d 本 ≠ %d（白名单被动过？）" % (n, BOOK_COUNT)
    return True, "%d 本" % n


def check_provenance():
    """G12：集应钤重建课例必须带「推定」标注；易兑真实排盘课例不得带。

    《集应钤》只载日干支与四课三传，年、月、占时是重建参数（见
    `tools/cases_from_jiyingqian.py` 的 render 与 `古籍/08-课例数据说明.md`）。
    丢了这条标注，年月神煞类规则就会被当成可靠输入——正是本轮发现的隐患。
    """
    jy = glob.glob(os.path.join(ROOT, "cases", "jiyingqian", "*.txt"))
    cur = glob.glob(os.path.join(ROOT, "cases", "*.txt"))
    n_jy = 0
    for f in jy:
        with io.open(f, encoding="utf-8") as fh:
            if "推定：" in fh.read():
                n_jy += 1
    n_cur = 0
    for f in cur:
        with io.open(f, encoding="utf-8") as fh:
            if "推定：" in fh.read():
                n_cur += 1
    if n_cur:
        return False, "易兑真实课例被误标推定（%d 个）" % n_cur
    if n_jy != len(jy):
        return False, "推定标注缺失 %d/%d" % (len(jy) - n_jy, len(jy))
    return True, "%d 个重建课例均带标注" % n_jy


def check_assumed_rules():
    """G13：依赖推定参数的规则清单必须与审计结果一致。

    清单在 `src/rules.py::ASSUMED_DEP_RULE_IDS`，审计在
    `out/assumption_audit.json`（重跑方式见 `古籍/08-课例数据说明.md`）。
    规则库改动后清单会漂移，漂移即 FAIL，强制重审。
    """
    import rules as rules_mod
    path = os.path.join(ROOT, "out", "assumption_audit.json")
    try:
        with io.open(path, encoding="utf-8") as fh:
            audit = json.load(fh)
    except Exception as e:
        return False, "缺审计文件：%r" % e
    want = sorted(d["id"] for d in audit.get("dependent_rules") or [])
    have = sorted(rules_mod.ASSUMED_DEP_RULE_IDS)
    if want != have:
        return False, "清单漂移 审计%s ≠ 代码%s" % (want, have)
    return True, "%d 条" % len(have)


def check_huixuan():
    """G14：《壬占汇选》真年月课例可解析、规则可求值、书三传核对一致。

    这批课例与集应钤不同：年、月、日、月将、占时全为原文所载（见
    `tools/cases_from_huixuan.py`），是验证年月神煞类规则唯一的真盘语料。
    统计取 `out/huixuan_index.json`（生成器每跑一次即刷新）。
    """
    import pan as pan_mod
    import rules as rules_mod
    from engine import Engine
    d = os.path.join(ROOT, "cases", "huixuan")
    files = sorted(glob.glob(os.path.join(d, "*.txt")))
    if len(files) < 331:
        return False, "真年月课例仅 %d（基线 341）" % len(files)
    err = 0
    rs = rules_mod.load_rules(os.path.join(ROOT, "bifa_rules.json"))
    for f in files:
        try:
            p = pan_mod.parse_file(f)
            rules_mod.run_match(p, rs, Engine)
        except Exception:
            err += 1
    if err:
        return False, "%d 个课例解析/求值失败" % err
    idx = os.path.join(ROOT, "out", "huixuan_index.json")
    if not os.path.exists(idx):
        return False, "缺 out/huixuan_index.json（先跑 cases_from_huixuan.py）"
    with io.open(idx, encoding="utf-8") as fh:
        meta = json.load(fh)
    ag = meta["stats"]["trio_agree"]
    df = meta["stats"]["trio_diff"]
    rate = ag / float(ag + df) if (ag + df) else 0.0
    if rate < 0.85:
        return False, "书三传核对一致率 %.3f < 0.85" % rate
    # 行号唯一性：引证必须能指到各自原文，不允许两条课例共用同一行
    lines = [x.get("line") for x in meta.get("cases", [])]
    dup = len(lines) - len(set(lines))
    if dup:
        return False, "索引行号重复 %d 处（先跑 tools/fix_index_lines.py）" % dup
    return True, "%d 例，三传核对 %d/%d，行号唯一" % (len(files), ag, ag + df)


def check_yin_index():
    """G15：占类→可引案索引（P1）可用。

    第八章取案靠这张表：主库可引、孤证只能作旁证、未定类不进池。
    统计口径见 `tools/build_yin_index.py`；数字变动必须同步改这里与
    `古籍/13-占类可引案索引.md`，否则视为漂移。
    """
    path = os.path.join(ROOT, "out", "yin_index.json")
    if not os.path.exists(path):
        return False, "缺 out/yin_index.json（先跑 tools/build_yin_index.py）"
    with io.open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    rows = d.get("rows") or []
    hx = [r for r in rows if r.get("src") == "汇选"]
    jy = [r for r in rows if r.get("src") == "集应钤"]
    if len(hx) != 341:
        return False, "汇选行数 %d ≠ 341" % len(hx)
    if len(jy) != 562:
        return False, "集应钤行数 %d ≠ 562" % len(jy)
    import collections
    c = collections.Counter(r.get("level") for r in hx)
    want = {"主库": 234, "孤证": 52, "未定类": 55, "不可用": 0}
    for k, v in want.items():
        if c.get(k, 0) != v:
            return False, "汇选 %s %d ≠ %d（索引漂移，重跑 build_yin_index.py 后同步基线）" % (
                k, c.get(k, 0), v)
    bad_lv = {r.get("level") for r in jy} - {"旁证", "未定类"}
    if bad_lv:
        return False, "集应钤出现非法级别：%s" % "、".join(sorted(bad_lv))
    empty = [r for r in hx if not r.get("keti") and not r.get("trio")]
    if empty:
        return False, "%d 条汇选案既无课体也无三传" % len(empty)
    nol = [r for r in jy if not r.get("line")]
    if nol:
        return False, "%d 条集应钤案缺课标题行号" % len(nol)
    # 断语列必须真有内容——按行号 join 时会整列「未入语料」，是静默失败，故锁住
    known = [r for r in hx if r.get("duan") not in (None, "", "unknown")]
    if len(known) != 276:
        return False, "汇选断语状态覆盖 %d ≠ 276（join 键应为占验号，不是行号）" % len(known)
    return True, "汇选 341（主库 234／孤证 52／未定类 55），集应钤 562 旁证，行号齐，断语覆盖 276"


def check_trio_verify():
    """G16：汇选 341 例的「书载三传核对状态」已标且分布不漂。

    引证时若把 73 例「书未载」说成「三传已核」，就是把没核的当核的；
    分布一旦变动，说明 cases_from_huixuan.py 的抽取口径变了，必须重审。
    """
    path = os.path.join(ROOT, "out", "huixuan_index.json")
    if not os.path.exists(path):
        return False, "缺 out/huixuan_index.json"
    with io.open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    cases = d.get("cases") or []
    tv = [c.get("trio_verify") for c in cases]
    miss = sum(1 for x in tv if not x)
    if miss:
        return False, "%d 例未标 trio_verify（先跑 tools/mark_trio_verify.py）" % miss
    import collections
    c = collections.Counter(tv)
    want = {"agree": 69, "diff": 9, "partial": 190, "absent": 73}
    for k, v in want.items():
        if c.get(k, 0) != v:
            return False, "%s %d ≠ %d（分布漂移）" % (k, c.get(k, 0), v)
    par = d.get("stats", {}).get("trio_partial") or {}
    if par.get("ok") != 173 or par.get("bad") != 17:
        return False, "部分核对 %s/%s ≠ 173/17" % (par.get("ok"), par.get("bad"))
    return True, "全同 69／不符 9／不全 190（对上 173）／未载 73"


def check_duan():
    """G17：断语完整性筛查结果不漂（P1-9）。

    第八章要求「断语 30 字以上且含因果语」；标了才知道哪些案能作主引。
    数字一变动，说明 judge 口径或语料变了，须重审。
    """
    path = os.path.join(ROOT, "out", "duan_check.json")
    if not os.path.exists(path):
        return False, "缺 out/duan_check.json（先跑 tools/check_duan.py）"
    with io.open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    st = d.get("stats") or {}
    if st.get("total") != 537:
        return False, "筛查条数 %s ≠ 537" % st.get("total")
    want = {"complete": 341, "causal_missing": 139, "thin": 31, "no_duan": 26}
    c = st.get("status") or {}
    for k, v in want.items():
        if c.get(k, 0) != v:
            return False, "%s %d ≠ %d" % (k, c.get(k, 0), v)
    if st.get("cut") != 151:
        return False, "截断 %s ≠ 151" % st.get("cut")
    return True, "完整 341／无因果语 139／不足 30 字 31／无断语 26；截断 151"


def check_jiying_link():
    """G18：集应钤 65 条占例必须全部钉到课盘上（P1#8）。

    join 靠 (日, 课序)；562 索引未收的课回落 720 课全集，标「旁证（该书无盘）」，
    因此不允许「未接」。可引条数也会随占类回填与盘修正变动，故一并锁。
    """
    path = os.path.join(ROOT, "out", "jiying_zhanli_link.json")
    if not os.path.exists(path):
        return False, "缺 out/jiying_zhanli_link.json（先跑 tools/link_jiying_zhanli.py）"
    with io.open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    rows = d.get("rows") or []
    if len(rows) != 65:
        return False, "占例 %d ≠ 65" % len(rows)
    un = [r for r in rows if not r.get("linked")]
    if un:
        return False, "未接 %d 条（先查 (日,课序) 是否对得上）" % len(un)
    from collections import Counter
    lv = Counter(r.get("level") for r in rows)
    if lv.get("可引", 0) != 46:
        return False, "可引 %d ≠ 46" % lv.get("可引", 0)
    bad = [r for r in rows if r.get("trio_ok") is False]
    if bad:
        return False, "引擎三传与书不合 %d 条" % len(bad)
    return True, "65 条全接；可引 46／旁证(占类未定) %d／旁证(无盘) %d／旁证 %d" % (
        lv.get("旁证（占类未定）", 0), lv.get("旁证（该书无盘）", 0), lv.get("旁证", 0))


def check_keti_dep():
    """G19：课名可判性分级必须覆盖全部课名、数字不漂。

    「神煞格 / 课体格」边界一旦混用，命中率会被书内标签稀释（85.8% vs 97.2%），
    这个闸门锁住两个口径与分级覆盖。
    """
    path = os.path.join(ROOT, "out", "keti_dep_stats.json")
    if not os.path.exists(path):
        return False, "缺 out/keti_dep_stats.json（先跑 tools/keti_dep.py）"
    with io.open(path, encoding="utf-8") as fh:
        st = json.load(fh)
    if st.get("unknown_names"):
        return False, "未分级课名 %s" % "、".join(st["unknown_names"])
    if st.get("occ_all") != 1338:
        return False, "课名出现 %s ≠ 1338" % st.get("occ_all")
    if st.get("occ_structural") != 967:
        return False, "结构可判出现 %s ≠ 967" % st.get("occ_structural")
    if round(st.get("rate_structural", 0), 4) < 0.972:
        return False, "结构课名命中率 %.4f < 0.966" % st.get("rate_structural", 0)
    if round(st.get("rate_all", 0), 4) < 0.858:
        return False, "全量课名命中率 %.4f < 0.854" % st.get("rate_all", 0)
    return True, "全量 %.2f%%(1148/1338)／结构 %.2f%%(940/967)／未分级 0" % (
        st["rate_all"] * 100, st["rate_structural"] * 100)


def check_prompt():
    """G20：提示词与工具输出一致（V10.3 定稿核查）。

    提示词里的数字、课体清单、引文行号、工具命令一旦与代码/数据漂移，模型就会
    照旧数字断课。核查逻辑在 `tools/verify_prompt.py`（P1~P8；P9 由本闸门替代，
    避免递归）。改提示词后必须重跑，不过即 FAIL。
    """
    import io as _io
    import contextlib as _ctx
    import verify_prompt
    _buf = _io.StringIO()
    with _ctx.redirect_stdout(_buf):   # 表格已在 verify_prompt 里打印过，这里只要结果
        res = verify_prompt.verify(skip_gates=True)
    bad = [r for r in res if not r["ok"]]
    if bad:
        return False, "提示词核查 %d 项未过：%s" % (len(bad), "；".join(
            "%s %s" % (r["check"], r["detail"]) for r in bad[:3]))
    return True, "%d 项全过（定稿态／数字／引文／名单／工具／占类／陈旧串／副本）" % len(res)


def check_mcp():
    """G21：MCP 服务可用 —— 逻辑自检 + 真 JSON-RPC 协议两层都过。

    只跑逻辑自检不够：stdio 通道脏输出、工具未注册、资源读不出来，都是自检
    看不见、真客户端一接就废的问题。故同时跑 tools/mcp_probe.py（真子进程）。
    """
    py = sys.executable
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    srv = os.path.join(ROOT, "mcp_server", "server.py")
    probe = os.path.join(ROOT, "tools", "mcp_probe.py")
    for p in (srv, probe):
        if not os.path.exists(p):
            return False, "缺 %s" % os.path.relpath(p, ROOT)
    try:
        r1 = subprocess.run([py, "-X", "utf8", srv, "--check"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            env=env, cwd=ROOT, timeout=180)
    except subprocess.TimeoutExpired:
        return False, "server.py --check 超时"
    if r1.returncode != 0 or '"pass": true' not in (r1.stdout or ""):
        tail = (r1.stdout or r1.stderr or "").strip().splitlines()[-1:]
        return False, "自检不过 rc=%s %s" % (r1.returncode, tail)
    try:
        r2 = subprocess.run([py, "-X", "utf8", probe], capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            env=env, cwd=ROOT, timeout=240)
    except subprocess.TimeoutExpired:
        return False, "协议冒烟超时"
    if r2.returncode != 0 or "== RESULT: PASS" not in (r2.stdout or ""):
        fails = [ln for ln in (r2.stdout or "").splitlines() if ln.startswith("FAIL")]
        return False, "协议冒烟失败 %s" % (fails[:3] or (r2.stderr or "")[-120:])
    n = (r2.stdout or "").count("PASS  ")
    # SKILL.md 的自检数字必须与实测一致（否则技能里写的行数是旧账）
    try:
        with io.open(os.path.join(ROOT, "skill", "daliuren-bifa", "SKILL.md"),
                     encoding="utf-8") as fh:
            skill_txt = fh.read()
        if ("MCP 协议 %d 项" % n) not in skill_txt:
            return False, "SKILL.md 写的 MCP 协议项数不是 %d（实测 PASS %d 项）" % (n, n)
    except Exception as e:
        return False, "读 SKILL.md 失败：%s" % e
    return True, "自检 ok；协议 %d 项 PASS" % n


def _count_tests():
    """数 tests/ 下 test_* 方法（ast，不跑测试）。"""
    import ast
    total = 0
    for p in glob.glob(os.path.join(ROOT, "tests", "test_*.py")):
        try:
            with io.open(p, encoding="utf-8-sig") as fh:   # test_bifa.py 带 BOM
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and node.name.startswith("test_"):
                    total += 1
        except Exception:
            continue
    return total


def check_skills():
    """G22：技能副本一致 —— 同一份 SKILL.md/人设同步到各本地 AI，别让它们漂移。

    只看「目标目录确实存在」的副本；没同步过的目标跳过（换机器/新克隆时不误报）。
    """
    sync = os.path.join(ROOT, "tools", "sync_skills.py")
    if not os.path.exists(sync):
        return False, "缺 tools/sync_skills.py"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", sync, "--check"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, cwd=ROOT, timeout=120)
    except subprocess.TimeoutExpired:
        return False, "同步比对超时"
    out = r.stdout or ""
    if r.returncode != 0:
        bad = [ln for ln in out.splitlines() if ln.startswith(("DIFF", "MISS"))]
        return False, "技能副本有差异 %s" % (bad[:3] or (r.stderr or "")[-120:])
    ok = []
    skip = []
    for ln in out.splitlines():
        if ln.startswith("OK"):
            t = ln.split()[1]
            if t not in ok:
                ok.append(t)
        elif ln.startswith("SKIP"):
            skip.append(ln.split()[1])
    # SKILL.md 的自检数字对账：单测条数（ast 计数）必须在 SKILL 里写对
    try:
        with io.open(os.path.join(ROOT, "skill", "daliuren-bifa", "SKILL.md"),
                     encoding="utf-8") as fh:
            skill_txt = fh.read()
        nt = _count_tests()
        if ("# %d 条" % nt) not in skill_txt:
            return False, "SKILL.md 写的单测条数不是 %d（tests/ 实测）" % nt
        # 文档数字对账：README / SKILL / 包 README 不得残留旧基准数字
        readme = io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        pack_src = io.open(os.path.join(ROOT, "tools", "build_mcp_pack.py"),
                           encoding="utf-8").read()
        stale = ["85.43%", "1143/1338", "379/567", "34 个课体", "159 条单元测试"]
        bad = []
        if ("%d 条单元测试" % nt) not in readme:
            bad.append("README 单测条数≠%d" % nt)
        if "85.80%" not in readme:
            bad.append("README 名义命中率")
        if "85.80%" not in skill_txt:
            bad.append("SKILL 名义命中率")
        if "85.80%" not in pack_src:
            bad.append("包 README 名义命中率")
        for s in stale:
            if s in readme:
                bad.append("README 残留「%s」" % s)
            if s in pack_src:
                bad.append("包 README 残留「%s」" % s)
            if s in skill_txt:
                bad.append("SKILL 残留「%s」" % s)
        if bad:
            return False, "文档数字对账：%s" % "；".join(bad)
    except Exception as e:
        return False, "读文档失败：%s" % e
    return True, "一致 %s%s；自检数字与文档数字对账 ok" % (
        "/".join(ok) or "无", ("；跳过 " + "/".join(skip)) if skip else "")


def check_compose():
    """G23：一键入口一致 —— CLI 与库函数必须是同一结论。

    这个闸门防的是「一键入口变成第二套实现」：有人改了 CLI 的拼装、或者只在
    MCP 侧加了逻辑，就会在这里红。检查四件事：
    ① 锚点课机判 59/86/88 + 提示 3/68 与标定一致；
    ② 命中条文能查到「书名 + 行号」；
    ③ CLI（真子进程）输出与库函数逐字段一致；
    ④ 输出里不得出现本机绝对路径（换机/分发包必须自洽）。
    """
    sys.path.insert(0, os.path.join(ROOT, "mcp_server"))
    try:
        import compose as compose_mod
    except Exception as e:
        return False, "导入 mcp_server/compose.py 失败：%s" % e
    args = dict(day_gz="壬申", hour_zhi="戌", yuejiang="卯", year_zhi="午",
                month_zhi="戌", benming="戊子", xingnian="甲子",
                event="占女儿艺术高考", category="科名")
    try:
        lib = compose_mod.compose(**args)
    except Exception as e:
        return False, "compose 抛异常：%s: %s" % (type(e).__name__, e)
    if not lib.get("ok"):
        return False, "compose 返回失败：%r" % (lib.get("error"),)
    hits = [i["id"] for i in lib["rules"]["hits"]]
    hints = [i["id"] for i in lib["rules"]["hints"]]
    if hits != [59, 86, 88] or hints != [3, 68]:
        return False, "机判 %r/%r ≠ 59/86/88 + 3/68" % (hits, hints)
    if lib.get("citations_found", 0) < 3:
        return False, "引证只查到 %s 条行号" % lib.get("citations_found")
    if any(not c.get("lines") for c in lib["citations"] if c.get("found")):
        return False, "有引证缺行号"
    # ④ 百法行号映射 100/100（预建 data/bifa_lines.json），锚点课引证须走该表
    try:
        import core as core_mod
        bl = core_mod.bifa_lines()
    except Exception as e:
        return False, "读取 data/bifa_lines.json 失败：%s" % e
    miss_lines = [str(i) for i in range(1, 101)
                  if not (bl.get(str(i)) or {}).get("lines")]
    if miss_lines:
        return False, "百法行号映射缺 %d 条：%s（先跑 tools/build_bifa_lines.py）" % (
            len(miss_lines), ",".join(miss_lines[:8]))
    if any(c.get("source") != "bifa_lines" for c in lib["citations"]):
        return False, "锚点课引证未走预建行号表（source≠bifa_lines）"
    # ⑤ case_text 干支行缺年：须与参数模式一致（推定子年；第 60 法降为提示）
    try:
        b = core_mod.build("甲子", "子", "卯", None, "戌")
        p = b["pan"]
        order = list("子丑寅卯辰巳午未申酉戌亥")
        txt = "\n".join([
            "干支：%s月 %s日 %s时" % (p.month_gan + p.month_zhi, p.gz["day"], p.gz["hour"]),
            "日空：%s" % "".join(p.kong_day), "时空：%s" % "".join(p.kong_hour),
            "月将：%s" % p.yuejiang,
            "三传天将：" + ",".join(e.jiang or "" for e in p.sc),
            "三传遁干：" + ",".join(e.dungan or "" for e in p.sc),
            "三传：" + ",".join(e.zhi for e in p.sc),
            "四课天将：" + ",".join(e.jiang or "" for e in p.sk),
            "四课：" + ",".join((e.note or "") + e.zhi for e in p.sk),
            "十二天将：" + ",".join(p.layout[z]["jiang"] for z in order),
            "十二遁干：" + ",".join(p.layout[z]["dungan"] for z in order),
            "十二天盘支：" + ",".join(p.layout[z]["tianpan"] for z in order),
            "十二地盘支：" + ",".join(order),
        ])
        r2 = compose_mod.compose(case_text=txt, category="求财")
    except Exception as e:
        return False, "缺年一致性检查异常：%s: %s" % (type(e).__name__, e)
    if not r2.get("ok") or r2.get("input", {}).get("assumed") != ["年"]:
        return False, "case_text 缺年未标推定：assumed=%r" % (
            r2.get("input", {}).get("assumed"),)
    if 60 in [i["id"] for i in r2["rules"]["hits"]]:
        return False, "case_text 缺年时第 60 法仍在 hits（应降为提示）"
    if 60 not in [i["id"] for i in r2["rules"]["hints"]]:
        return False, "case_text 缺年时第 60 法不在提示（推定降级没生效）"
    blob = json.dumps(lib, ensure_ascii=False)
    if ROOT in blob or "\\\\" in blob:
        return False, "输出含本机绝对路径（不可移植）"

    cli = os.path.join(ROOT, "duanke.py")
    if not os.path.exists(cli):
        return False, "缺 duanke.py"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, "-X", "utf8", "-W", "ignore", cli,
           "--day", "壬申", "--hour", "戌", "--yuejiang", "卯", "--year", "午",
           "--month", "戌", "--benming", "戊子", "--xingnian", "甲子",
           "--question", "占女儿艺术高考", "--category", "科名"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, cwd=ROOT, timeout=180)
    except subprocess.TimeoutExpired:
        return False, "CLI 超时"
    if r.returncode != 0:
        return False, "CLI rc=%s %s" % (r.returncode, (r.stderr or "")[-160:])
    try:
        got = json.loads(r.stdout)
    except Exception:
        return False, "CLI 输出不是 JSON：%r" % (r.stdout or "")[:120]
    if [i["id"] for i in got["rules"]["hits"]] != hits:
        return False, "CLI 命中 %r ≠ 库函数 %r" % (
            [i["id"] for i in got["rules"]["hits"]], hits)
    if got.get("citations_found") != lib.get("citations_found"):
        return False, "CLI 引证数 %s ≠ 库函数 %s" % (
            got.get("citations_found"), lib.get("citations_found"))
    if [c["case"] for c in (got["zhanli"].get("cases") or [])] != \
            [c["case"] for c in (lib["zhanli"].get("cases") or [])]:
        return False, "CLI 占例与库函数不一致"
    return True, "命中 59/86/88；引证 %d 条带行号；百法行号 100/100；缺年推定一致；CLI 与库函数一致" % lib["citations_found"]


def run_gates(quiet=False, out_md=None, do_raise=False):
    c = run_cases(quiet=True)
    k = run_keti(quiet=True)

    checks = [
        ("课例文件数", c["files"], ">=", 567),
        ("解析失败", c["parse_bad"], "==", 0),
        ("三传与文件不符", c["sc_bad"], "==", 0),
        ("规则求值异常", c["rule_err"], "==", 0),
        ("课级差异率", c["differ_rate"], "<=", 0.309),
        ("名义命中率", c["name_rate"], ">=", 0.8575),
        ("课级全中", c["keti_ok"], ">=", 382),
        # v0.13：八专日「有克照常」修正后，盘可重建 574→602（无盘 65→37），
        # 新解锁的 28 课带来 28 处课名比对，命中率 0.917→0.910，故基线随之下调并锁定新覆盖。
        # v0.23：引从（2）/无禄绝嗣（3）入机判 → 名义 85.80%、课级 382、720 课 760/831=91.46%。
        ("课名命中率(720课)", k["tag_rate"], ">=", 0.914),
        ("无盘课数(720课)", k["no_pan"], "<=", 37),
        ("多解课数(720课)", k["amb"], "<=", 3),
    ]
    results = [{"gate": d, "value": v, "op": op, "threshold": th, "ok": _cmp(v, op, th)}
               for d, v, op, th in checks]
    ok11, why11 = check_library()
    results.append({"gate": "书库索引", "value": why11, "op": "==",
                    "threshold": "ok", "ok": ok11})
    ok12, why12 = check_provenance()
    results.append({"gate": "课例推定标注", "value": why12, "op": "==",
                    "threshold": "ok", "ok": ok12})
    ok13, why13 = check_assumed_rules()
    results.append({"gate": "推定依赖规则清单", "value": why13, "op": "==",
                    "threshold": "ok", "ok": ok13})
    ok14, why14 = check_huixuan()
    results.append({"gate": "汇选真年月课例", "value": why14, "op": "==",
                    "threshold": "ok", "ok": ok14})
    ok15, why15 = check_yin_index()
    results.append({"gate": "占类可引案索引", "value": why15, "op": "==",
                    "threshold": "ok", "ok": ok15})
    ok16, why16 = check_trio_verify()
    results.append({"gate": "书载三传核对状态", "value": why16, "op": "==",
                    "threshold": "ok", "ok": ok16})
    ok17, why17 = check_duan()
    results.append({"gate": "断语完整性", "value": why17, "op": "==",
                    "threshold": "ok", "ok": ok17})
    ok18, why18 = check_jiying_link()
    results.append({"gate": "集应钤占例↔课盘", "value": why18, "op": "==",
                    "threshold": "ok", "ok": ok18})
    ok19, why19 = check_keti_dep()
    results.append({"gate": "课名可判性分级", "value": why19, "op": "==",
                    "threshold": "ok", "ok": ok19})
    ok20, why20 = check_prompt()
    results.append({"gate": "提示词一致性", "value": why20, "op": "==",
                    "threshold": "ok", "ok": ok20})
    ok21, why21 = check_mcp()
    results.append({"gate": "MCP 服务", "value": why21, "op": "==",
                    "threshold": "ok", "ok": ok21})
    ok22, why22 = check_skills()
    results.append({"gate": "技能副本一致", "value": why22, "op": "==",
                    "threshold": "ok", "ok": ok22})
    ok23, why23 = check_compose()
    results.append({"gate": "一键入口一致性", "value": why23, "op": "==",
                    "threshold": "ok", "ok": ok23})

    bad = [r for r in results if not r["ok"]]
    if not quiet:
        print("闸门\t实测\t判据\t结果")
        for r in results:
            print("%s\t%s\t%s %s\t%s" % (r["gate"], _fmt(r["value"]), r["op"],
                                         _fmt(r["threshold"]), "PASS" if r["ok"] else "FAIL"))
        print("—— %d/%d PASS%s" % (len(results) - len(bad), len(results),
                                   "" if not bad else "；FAIL：" + "、".join(r["gate"] for r in bad)))

    if out_md:
        lines = ["# 回归闸门结果\n", "| 闸门 | 实测 | 判据 | 结果 |", "|---|---|---|---|"]
        for r in results:
            lines.append("| %s | %s | %s %s | %s |" % (
                r["gate"], _fmt(r["value"]), r["op"], _fmt(r["threshold"]),
                "PASS" if r["ok"] else "FAIL"))
        os.makedirs(os.path.dirname(out_md), exist_ok=True)
        with io.open(out_md, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")

    if do_raise and bad:
        raise AssertionError("闸门未过：" + "；".join(
            "%s 实测 %s" % (r["gate"], _fmt(r["value"])) for r in bad))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--raise", dest="do_raise", action="store_true")
    ap.add_argument("--md", default=None)
    args = ap.parse_args()
    results = run_gates(quiet=args.quiet, out_md=args.md, do_raise=args.do_raise)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
