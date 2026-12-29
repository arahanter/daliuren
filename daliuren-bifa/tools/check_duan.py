# -*- coding: utf-8 -*-
"""断语完整性筛查（P1-9）。

第八章取案要求「断语完整（30 字以上、含因果语）」——这条原来只写在提示词里，
语料没打标，模型只能临场猜。本工具给 537 条占例逐条判：

  complete —— 有断语标记（曰）、断语 ≥30 字、含因果语（因／故／盖／所以／由是…）
  thin     —— 有断语但不足 30 字（只能述，不可作据）
  causal_missing —— 够长但没有因果语（结论型断语，可用但不讲成因）
  no_duan  —— 找不到「曰」，整段是占题＋课式（多为残文）
  cut      —— 结尾不是句末标点／含页眉残留，判定被截断

另外单独判 `cut`，因为 OCR 分页会把一条案切成两半，断在半句上最容易被误当完整。

产物：out/duan_check.json（stats + rows）、out/duan_check.md（残文清单，供人核）。

用法：
  python tools/check_duan.py
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "out", "zhanli_corpus.jsonl")
OUT_JSON = os.path.join(ROOT, "out", "duan_check.json")
OUT_MD = os.path.join(ROOT, "out", "duan_check.md")

CAUSAL = ("因", "故", "盖", "所以", "由是", "是以", "缘", "致", "遂使", "职是")
MIN_LEN = 30
END_OK = "。！？…」』”’）)"
RE_PAGE = re.compile(r"##\s*Page\s*\d+")
# 「曰」是通例；《集应钤》引经断语多作「占云」「断云」「斷云」，也要算断语起点
RE_YUE = re.compile(r"[曰斷断]|(?:占|斷|断)云")


def split_duan(text):
    """返回断语部分：取最后一个「曰」之后；没有则整段。

    占题里的「占曰」也在前 20 字内，优先取 20 字之后的那处；
    若整段只有前 20 字内一处（短占例），退回用最后一处。
    """
    pos = [m.start() for m in RE_YUE.finditer(text)]
    if not pos:
        return "", False
    later = [p for p in pos if p >= 20]
    best = later[-1] if later else pos[-1]
    tail = text[best + 1:]
    tail = tail.lstrip("」』”’：:，, \n")
    return tail.strip(), True


def judge(text):
    duan, has_mark = split_duan(text)
    cut = bool(RE_PAGE.search(text)) or (not text.rstrip().endswith(tuple(END_OK)))
    n = len(duan)
    causal = any(w in duan for w in CAUSAL)
    if not has_mark or n < 10:
        status = "no_duan"
    elif n < MIN_LEN:
        status = "thin"
    elif not causal:
        status = "causal_missing"
    else:
        status = "complete"
    return {"status": status, "duan_len": n, "causal": causal, "cut": cut,
            "duan_head": duan[:60]}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    counts = {}
    cut_n = 0
    with io.open(CORPUS, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln:
                continue
            r = json.loads(ln)
            j = judge(r["text"])
            cut_n += 1 if j["cut"] else 0
            counts[j["status"]] = counts.get(j["status"], 0) + 1
            rows.append({"source": r["source"], "line": r["line"],
                         "case": r.get("no") or (r.get("day", "") + "第" + str(r.get("seq") or "") + "课"),
                         "title": r.get("title") or "", "category": r["category"],
                         "len": r["len"], **j})
    stats = {"total": len(rows), "status": counts, "cut": cut_n}
    with io.open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump({"stats": stats, "rows": rows}, fh, ensure_ascii=False, indent=1)

    md = ["# 断语完整性筛查（537 条占例）", "",
          "口径见 `tools\\check_duan.py`：complete＝有「曰」＋断语≥30 字＋含因果语；"
          "thin＝不足 30 字；causal_missing＝够长无因果语；no_duan＝无断语标记；"
          "cut＝结尾未完或被页眉切断。", "",
          "| 状态 | 条数 |", "|---|---|"]
    for k in ("complete", "causal_missing", "thin", "no_duan"):
        md.append("| %s | %d |" % (k, counts.get(k, 0)))
    md += ["", "被截断（cut）%d 条。" % cut_n, "",
           "## 残文清单（cut 或 no_duan，前 40 条）", "",
           "| 来源 | 行号 | 占类 | 状态 | 开头 60 字 |", "|---|---|---|---|---|"]
    bad = [r for r in rows if r["cut"] or r["status"] == "no_duan"]
    for r in bad[:40]:
        head = "".join(r["duan_head"].split())[:60].replace("|", "／")
        md.append("| %s | L%s | %s | %s | %s |" % (r["source"], r["line"], r["category"],
                                                   r["status"] + ("·cut" if r["cut"] else ""), head))
    with io.open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print("537 条：%s；被截断 %d" % ("／".join("%s %d" % (k, counts.get(k, 0))
                                          for k in ("complete", "causal_missing", "thin", "no_duan")), cut_n))
    print("→ %s\n→ %s" % (OUT_JSON, OUT_MD))
    return 0


if __name__ == "__main__":
    sys.exit(main())
