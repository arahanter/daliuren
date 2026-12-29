# -*- coding: utf-8 -*-
"""课例回归：把 cases/ 下所有课例（手搓 + 集应钤抽课）跑一遍。

做三件事：
  1. 盘面自洽：parse_file 是否告警、三传是否与文件所写一致；
  2. 课体比对：`detect_keti` 现判 vs 课例头部「书课名：…」中扫出的课体名；
  3. 规则无崩：全 100 法跑一遍，统计命中/hint/manual 与规则求值异常。

用法：
    python tools\\regress_cases.py                  # 全部 cases/*.txt + cases/jiyingqian/*.txt
    python tools\\regress_cases.py --dir cases
    python tools\\regress_cases.py --out out/cases_regress.json --md out/cases_regress.md
    python tools\\regress_cases.py --strict 0.15    # 差异率超过 15% 时退出码 1

作为库使用（`tools/gates.py`、`tests/test_gates.py` 走这条路）：
    from regress_cases import run
    m = run(quiet=True)      # 返回指标 dict，不写 md 时可省
"""
import argparse
import collections
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import keti_vocab                                  # noqa: E402
from pan import parse_file, detect_keti            # noqa: E402
from rules import load_rules, run_match           # noqa: E402
from engine import Engine                         # noqa: E402

RE_BOOK_KETI = re.compile(r"书课名[：:]\s*([^\n]+)")
KNOWN = sorted(set(keti_vocab.CANON) | set(keti_vocab.ALIAS), key=len, reverse=True)

DEFAULT_DIRS = ("cases", os.path.join("cases", "jiyingqian"))


def scan_names(seg):
    """在课名串里扫已知课体（长名优先，归一为课经正名）。"""
    found, buf = [], seg
    for k in KNOWN:
        if k and k in buf:
            found.append(keti_vocab.normalize(k))
            buf = buf.replace(k, "　")
    out = []
    for f in found:
        if f not in out:
            out.append(f)
    return out


def book_keti(text):
    m = RE_BOOK_KETI.search(text)
    return scan_names(m.group(1)) if m else []


def run(dirs=None, rules_path=None, out=None, md=None, quiet=False):
    """跑一遍课例回归，返回指标 dict（不抛异常，异常记在 status 字段）。"""
    dirs = dirs or [os.path.join(ROOT, d) for d in DEFAULT_DIRS]
    rules_path = rules_path or os.path.join(ROOT, "bifa_rules.json")
    out = out or os.path.join(ROOT, "out", "cases_regress.json")
    md = md or os.path.join(ROOT, "out", "cases_regress.md")

    files = []
    for d in dirs:
        files += sorted(glob.glob(os.path.join(d, "*.txt")))
    rules = load_rules(rules_path)

    rows = []
    n_parse_bad = n_sc_bad = n_book = n_keti_ok = n_keti_bad = 0
    n_name_hit = n_name_total = 0
    rule_err = collections.Counter()
    miss_counter = collections.Counter()
    hit_dist = collections.Counter()

    for f in files:
        rel = os.path.relpath(f, ROOT)
        rec = {"file": rel}
        try:
            p = parse_file(f)
        except Exception as e:
            n_parse_bad += 1
            rec.update({"status": "parse_error", "why": str(e)})
            rows.append(rec)
            continue
        with io.open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        # 1) 三传自洽：文件里写的「三传：」与引擎按四课推的是否一致
        have = "".join(x.zhi for x in p.sc)
        declared = re.search(r"三传[：:]\s*([^\n]+)", text)
        declared = "".join(re.findall(r"[子丑寅卯辰巳午未申酉戌亥]", declared.group(1))) if declared else ""
        sc_ok = (not declared) or (declared[:3] == have)
        if not sc_ok:
            n_sc_bad += 1
        # 2) 课体比对
        bk = book_keti(text)
        mk = set(detect_keti(p))
        rec.update({"day": p.day_gan + p.day_zhi, "yuejiang": p.yuejiang,
                    "sc": have, "sc_declared": declared, "sc_ok": sc_ok,
                    "keti_machine": sorted(mk), "keti_book": bk,
                    "warnings": p.warnings})
        if bk:
            n_book += 1
            miss = [k for k in bk if k not in mk]
            n_name_total += len(bk)
            n_name_hit += len(bk) - len(miss)
            if miss:
                n_keti_bad += 1
                miss_counter.update(miss)
                rec["keti_miss"] = miss
            else:
                n_keti_ok += 1
        # 3) 规则跑一遍
        try:
            res = run_match(p, rules, Engine)
            rec["hits"] = [it["id"] for it in res["hits"]]
            rec["hints"] = [it["id"] for it in res["hints"]]
            rec["manual"] = len(res["manual"])
            hit_dist[len(rec["hits"])] += 1
            for it in res["manual"]:
                for r in it.get("_manual_reasons") or []:
                    if "异常" in r:
                        rule_err[r] += 1
        except Exception as e:
            rec["status"] = "match_error"
            rec["why"] = str(e)
        rows.append(rec)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump({"files": len(files), "rows": rows}, fh, ensure_ascii=False, indent=1)

    differ = (n_keti_bad / n_book) if n_book else 0.0
    name_rate = (n_name_hit / n_name_total) if n_name_total else 0.0
    m = {
        "files": len(files),
        "parse_bad": n_parse_bad,
        "sc_bad": n_sc_bad,
        "book_keti": n_book,
        "keti_ok": n_keti_ok,
        "keti_bad": n_keti_bad,
        "differ_rate": differ,
        "name_hit": n_name_hit,
        "name_total": n_name_total,
        "name_rate": name_rate,
        "rule_err": sum(rule_err.values()),
        "rule_err_detail": dict(rule_err),
        "miss_top": miss_counter.most_common(15),
        "hit_dist": dict(hit_dist),
        "out": out,
        "md": md,
    }

    lines = []
    lines.append("# 课例回归结果\n")
    lines.append("| 项目 | 值 |")
    lines.append("|---|---|")
    lines.append("| 课例文件 | %d |" % len(files))
    lines.append("| 解析失败 | %d |" % n_parse_bad)
    lines.append("| 三传与文件不符 | %d |" % n_sc_bad)
    lines.append("| 带书课名（可比对课体） | %d |" % n_book)
    lines.append("| 课级全中 | %d |" % n_keti_ok)
    lines.append("| 课级有漏 | %d |" % n_keti_bad)
    lines.append("| **课级差异率** | **%.1f%%** |" % (differ * 100))
    lines.append("| 课体名实例命中 | %d / %d = %.1f%% |" % (n_name_hit, n_name_total, name_rate * 100))
    lines.append("| 规则求值异常 | %d |" % sum(rule_err.values()))
    lines.append("")
    if miss_counter:
        lines.append("## 漏判课体 Top15\n")
        lines.append("| 课体 | 漏判次数 |")
        lines.append("|---|---|")
        for k, v in miss_counter.most_common(15):
            lines.append("| %s | %d |" % (k, v))
        lines.append("")
    lines.append("## 命中数分布（auto 命中个数 → 课例数）\n")
    lines.append("、".join("%d 条：%d 课" % (k, hit_dist[k]) for k in sorted(hit_dist)[:8]))
    with io.open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    if not quiet:
        print("课例 %d｜解析失败 %d｜三传不符 %d｜带书课名 %d｜课级全中 %d｜有漏 %d｜课级差异率 %.1f%%｜名义命中 %d/%d=%.1f%%"
              % (len(files), n_parse_bad, n_sc_bad, n_book, n_keti_ok, n_keti_bad,
                 differ * 100, n_name_hit, n_name_total, name_rate * 100))
        if miss_counter:
            print("漏判 Top10：" + "，".join("%s %d" % (k, v) for k, v in miss_counter.most_common(10)))
        if rule_err:
            print("规则求值异常：" + "；".join(list(rule_err)[:3]))
        print("→ %s\n→ %s" % (out, md))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", default=None,
                    help="可重复；默认 cases 与 cases/jiyingqian")
    ap.add_argument("--rules", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--md", default=None)
    ap.add_argument("--strict", type=float, default=0.0,
                    help="差异率上限，超过则退出码 1（0 = 不判）")
    args = ap.parse_args()

    dirs = args.dir or [os.path.join(ROOT, d) for d in DEFAULT_DIRS]
    m = run(dirs=dirs, rules_path=args.rules, out=args.out, md=args.md)
    if args.strict and m["differ_rate"] > args.strict:
        print("差异率 %.1f%% 超过阈值 %.1f%%" % (m["differ_rate"] * 100, args.strict * 100))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
