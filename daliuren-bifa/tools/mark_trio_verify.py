# -*- coding: utf-8 -*-
"""给《壬占汇选》341 例标「书载三传核对状态」（P1-7）。

问题：341 例里只有 78 例书载完整三传（3 字），另有 117 例只载两字、73 例只载一字、
73 例根本没抄三传。引证时若一律说「已核对三传」，就是把没核过的当核过的。

口径（写回 `out/huixuan_index.json` 每案的 `trio_verify`）：
  agree   —— 书载三传 3 字且与重建盘完全一致
  diff    —— 书载 3 字但与重建盘不一致（引证时须注明分歧，不可隐去）
  partial —— 书载 1～2 字（只够核初传/初中），另记 `trio_prefix_ok`
  absent  —— 书未载三传，仅能凭重建盘（须标「书未载三传，不可机器复核」）

`trio_partial_ok`：partial 时，书载的 1～2 字是否都出现在重建盘三传里（不计顺序）。
    实测书例省略方式至少有三种：只抄初末（「辰午」对 辰巳午）、只抄末传（「寅」对
    申亥寅）、倒抄末中（「未卯」对 亥卯未），所以顺序与位置都不能预设，只能查字是否在场。

用法：
  python tools/mark_trio_verify.py
"""
import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "out", "huixuan_index.json")


def chars_in(book, sc):
    """book 里每个字是否都能在 sc 里找到（多重集包含）。"""
    have = collections.Counter(sc)
    need = collections.Counter(book)
    return all(have[ch] >= n for ch, n in need.items())


def classify(c):
    book = (c.get("trio_text") or "").strip()
    sc = c.get("sc") or []
    k = len(book)
    if k == 0:
        return "absent", None
    if k >= 3:
        return ("agree" if c.get("trio_agree") else "diff"), None
    return "partial", (bool(sc) and chars_in(book, sc))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with io.open(IDX, encoding="utf-8") as fh:
        d = json.load(fh)
    counts = {}
    prefix = {"ok": 0, "bad": 0}
    for c in d["cases"]:
        tv, pok = classify(c)
        c["trio_verify"] = tv
        if tv == "partial":
            c["trio_partial_ok"] = bool(pok)
            prefix["ok" if pok else "bad"] += 1
        else:
            c.pop("trio_partial_ok", None)
        counts[tv] = counts.get(tv, 0) + 1
    d["stats"]["trio_verify"] = counts
    d["stats"]["trio_partial"] = prefix
    tmp = IDX + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, IDX)
    print("341 例书载三传核对状态：%s" % "／".join("%s %d" % (k, counts.get(k, 0))
                                              for k in ("agree", "diff", "partial", "absent")))
    print("部分核对（1～2 字）：字面可对上 %d／对不上 %d" % (prefix["ok"], prefix["bad"]))
    print("→ %s" % IDX)
    return 0


if __name__ == "__main__":
    sys.exit(main())
