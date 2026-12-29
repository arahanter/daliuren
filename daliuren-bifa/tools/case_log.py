# -*- coding: utf-8 -*-
"""个人命例档：把每次 `duanke` 的 JSON 归档，并可事后回填应验（供灵验性回测）。

目录：cases/real/  —  <时间戳>_<占类>.json 留档 + log.jsonl（摘要+应验）
用法：
    python tools\\case_log.py add out\\duanke.json --note "占xx" --verdict 待验
    python tools\\case_log.py list
    python tools\\case_log.py verdict <id> --verdict 中 --note "应验情况"
（verdict 取值：待验 / 中 / 部分中 / 不中；只记人判，机器不判灵验。）
"""
import argparse
import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "cases", "real")
LOG = os.path.join(DIR, "log.jsonl")


def _load(path):
    with io.open(path, encoding="utf-8") as fh:
        return json.load(fh)


def add(args):
    d = _load(args.json)
    if not d.get("ok"):
        print("duanke JSON 不 ok：%s" % d.get("error"))
        return 2
    os.makedirs(DIR, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    cid = "real_" + ts
    fn = os.path.join(DIR, "%s_%s.json" % (ts, d.get("input", {}).get("category") or "未分类"))
    io.open(fn, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1))
    rec = {
        "id": cid, "file": os.path.relpath(fn, ROOT), "created": ts,
        "day": (d.get("plate") or {}).get("day"),
        "question": (d.get("input") or {}).get("question"),
        "category": (d.get("input") or {}).get("category"),
        "keti": (d.get("keti") or {}).get("labels"),
        "trio": "".join(x.get("zhi") or "" for x in ((d.get("plate") or {}).get("san_chuan") or [])),
        "hits": [h.get("id") for h in ((d.get("rules") or {}).get("hits") or [])],
        "verdict": args.verdict, "note": args.note or "",
    }
    with io.open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("logged %s → %s" % (cid, rec["file"]))
    return 0


def list_(args):
    if not os.path.exists(LOG):
        print("（尚无命例）")
        return 0
    rows = [json.loads(l) for l in io.open(LOG, encoding="utf-8") if l.strip()]
    for r in rows:
        print("%s | %s | %s | %s | hits=%s | %s | %s" % (
            r.get("id"), r.get("created"), r.get("day"), r.get("category"),
            r.get("hits"), r.get("verdict"), (r.get("note") or "")[:30]))
    return 0


def verdict(args):
    rows = [json.loads(l) for l in io.open(LOG, encoding="utf-8") if l.strip()]
    hit = 0
    for r in rows:
        if r.get("id") == args.id:
            r["verdict"] = args.verdict
            if args.note:
                r["note"] = args.note
            hit += 1
    if not hit:
        print("未找到 %s" % args.id)
        return 2
    with io.open(LOG, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("updated %s → %s" % (args.id, args.verdict))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="个人命例档")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("json"); a.add_argument("--note", default=""); a.add_argument("--verdict", default="待验")
    sub.add_parser("list")
    v = sub.add_parser("verdict"); v.add_argument("id"); v.add_argument("--verdict", required=True); v.add_argument("--note", default="")
    args = ap.parse_args(argv)
    return {"add": add, "list": list_, "verdict": verdict}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
