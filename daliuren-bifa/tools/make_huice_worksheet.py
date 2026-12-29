# -*- coding: utf-8 -*-
"""灵验性回测工作表：抽 100 条主库占例，导出人工打分表（机器不判灵验）。

产物：
  out/huice_worksheet.md   100 条案（案号/行号/占类/课体/三传/断语摘要）+ 空打分列
  out/huice_scores.csv     同名 csv 模板（verdict 列空：中 / 部分中 / 不中 / 无法核）
说明：灵验性只能人判（事后是否应验），工具只抽样、拼字段、留空打分列；
回测框架的个案记录走 tools\\case_log.py（cases/real/）。
用法：
    python tools\\make_huice_worksheet.py [--n 100]
"""
import argparse
import csv
import io
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YIN = os.path.join(ROOT, "out", "yin_index.json")
OUT_MD = os.path.join(ROOT, "out", "huice_worksheet.md")
OUT_CSV = os.path.join(ROOT, "out", "huice_scores.csv")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args(argv)
    rows = json.load(io.open(YIN, encoding="utf-8"))["rows"]
    pool = [r for r in rows if r["src"] == "汇选" and r["level"] == "主库"]
    rnd = random.Random(20261226)
    pick = rnd.sample(pool, min(a.n, len(pool)))
    pick.sort(key=lambda r: (r.get("category") or "", str(r.get("case"))))
    md = ["# 灵验性回测工作表（%d 条・《壬占汇选》主库抽样）" % len(pick), "",
          "- 抽样：固定种子 20261226；池=汇选主库 %d 条；每条待人工判「后世应验」是否与断语相符。" % len(pool),
          "- 打分列（人填）：`中 / 部分中 / 不中 / 无法核`；依据写在备注。机器不判灵验。",
          "- 同名单 CSV：`out\\huice_scores.csv`。", "",
          "| # | 案号 | 行号 | 占类 | 课体 | 三传 | 断语摘要 | 打分 | 备注 |",
          "|---|---|---|---|---|---|---|---|---|"]
    csv_rows = [["no", "case", "line", "category", "keti", "trio", "duan", "verdict", "note"]]
    for i, r in enumerate(pick, 1):
        duan = (r.get("duan_text") or "").replace("|", "／").replace("\n", " ")[:60]
        md.append("| %d | %s | L%s | %s | %s | %s | %s |  |  |" % (
            i, r["case"], r.get("line"), r.get("category"),
            "、".join((r.get("keti") or [])[:4]), "".join(r.get("trio") or []), duan))
        csv_rows.append([i, r["case"], r.get("line"), r.get("category"),
                         "、".join((r.get("keti") or [])[:4]), "".join(r.get("trio") or []),
                         r.get("duan_text") or "", "", ""])
    io.open(OUT_MD, "w", encoding="utf-8").write("\n".join(md) + "\n")
    with io.open(OUT_CSV, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerows(csv_rows)
    print("worksheet:", len(pick), "→", OUT_MD, ";", OUT_CSV)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
