# -*- coding: utf-8 -*-
"""占类语料核检：Top4 占类各抽 10 条，查「文本可回溯、讹符、句读完整、判类依据」。

产物 out/zhanli_check.md 供人工过目；同时给出机器判定摘要。

用法：
    python tools\\check_zhanli.py
    python tools\\check_zhanli.py --per-cat 10 --top 4 --seed 7
"""
import argparse
import io
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK_DIR = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
SRCS = {"集应钤": os.path.join(BOOK_DIR, "《大六壬集应钤》.md"),
        "壬占汇选": os.path.join(BOOK_DIR, "壬占汇选.md")}
# 常见 OCR 讹符（标点误识为主）
OCR_BAD = "、’°¨·〞〝―‐"
RE_TAIL_OK = re.compile(r"[。！？：；”』」]$")
CATS = ["疾病", "求财", "官讼", "科名"]


def book_text(src):
    from extract_zhanli import clean
    return clean(io.open(SRCS[src], encoding="utf-8", errors="replace").read())


def book_line(src, lineno):
    path = SRCS[src]
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for i, l in enumerate(fh, 1):
            if i == lineno:
                return l.rstrip("\n")
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cat", type=int, default=10)
    ap.add_argument("--top", type=int, default=4)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--corpus", default=os.path.join(ROOT, "out", "zhanli_corpus.jsonl"))
    ap.add_argument("--out", dest="out", default=os.path.join(ROOT, "out", "zhanli_check.md"))
    args = ap.parse_args()

    recs = [json.loads(x) for x in io.open(args.corpus, encoding="utf-8")]
    texts = {k: book_text(k).replace(" ", "") for k in SRCS}
    rnd = random.Random(args.seed)
    ok_trace = bad_trace = 0
    rows = []
    for cat in CATS[: args.top]:
        pool = [r for r in recs if r["category"] == cat]
        pick = rnd.sample(pool, min(args.per_cat, len(pool)))
        rows.append(("\n## %s（语料共 %d 条，抽 %d）\n" % (cat, len(pool), len(pick))))
        rows.append("| # | 来源·位置 | 全文回溯 | 行内 | 讹符 | 句末 | 开头 40 字 |")
        rows.append("|---|---|---|---|---|---|---|")
        for j, r in enumerate(pick, 1):
            src_line = book_line(r["source"], r["line"])
            head = r["text"][:20].replace(" ", "").replace("\u3000", "")
            trace = bool(head) and head in texts[r["source"]]
            from extract_zhanli import clean
            line_ok = bool(head) and head in clean(src_line)
            if trace:
                ok_trace += 1
            else:
                bad_trace += 1
            bad = sum(r["text"].count(c) for c in OCR_BAD)
            tail = "完整" if RE_TAIL_OK.search(r["text"]) else "疑截断"
            where = ("%s %s日第%s课 L%d" % (r["source"], r["day"], r["seq"], r["line"])
                     if r["source"] == "集应钤" else "%s 占验%s L%d" % (r["source"], r["no"], r["line"]))
            rows.append("| %d | %s | %s | %s | %d | %s | %s |"
                        % (j, where, "✓" if trace else "✗", "✓" if line_ok else "—", bad, tail,
                           r["text"][:40].replace("|", "｜")))

    md = ["# 占类语料核检（Top%d 各类 %d 条）\n" % (args.top, args.per_cat),
          "- 语料总条数：%d" % len(recs),
          "- 全文回溯：%d 条 ✓ / %d 条 ✗" % (ok_trace, bad_trace),
          "- 回溯口径：语料正文前 20 字（去空格）是否出现在原书全文；「行内」表示同时命中记录行号那一行",
          ""] + rows
    io.open(args.out, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("核检 %d 条：可回溯 %d，不可回溯 %d" % (ok_trace + bad_trace, ok_trace, bad_trace))
    print("→ %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
