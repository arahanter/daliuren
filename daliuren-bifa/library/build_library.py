#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段0+1：数据治理 + 切片 + 引文库(FTS5 bigram)。

用法:
  python build_library.py            # 全量重建
  python build_library.py --check    # 只做验收统计
"""
import io, os, re, json, sys, sqlite3, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 书库目录可用环境变量 DLR_BOOKS 覆盖；默认取仓库同级的「古籍」
G = os.environ.get("DLR_BOOKS") or os.path.abspath(os.path.join(ROOT, "..", "古籍"))
OUT = os.path.join(ROOT, "library")

# 白名单：文件名 -> (规范书名, tier)
WHITELIST = {
    "六壬大全.txt": ("六壬大全", "A"),
    "大六壬指南.txt": ("大六壬指南", "A"),
    "六壬粹言.txt": ("六壬粹言", "A"),
    "大六壬心镜.txt": ("大六壬心镜", "A"),
    "大六壬说约.txt": ("大六壬说约", "A"),
    "六壬断案.txt": ("六壬断案", "A"),
    "壬学琐记.txt": ("壬学琐记", "A"),
    "一字诀玉连环.txt": ("一字诀玉连环", "A"),
    "大六壬苗公射覆鬼撮脚.txt": ("苗公射覆鬼撮脚", "A"),
    "《大六壬集应钤》.md": ("大六壬集应钤", "A"),
    "壬占汇选.md": ("壬占汇选", "A"),
    "北海闲人_《毕法赋全解》.md": ("毕法赋全解", "C"),
    "北海闲人_《大六壬断法述要》.md": ("大六壬断法述要", "C"),
    "北海闲人_《大六壬理法易简》.md": ("大六壬理法易简", "C"),
    "北海闲人_《大六壬指南诠解》.md": ("大六壬指南诠解", "C"),
    "北海闲人_《大六壬指南占验今诠》.md": ("大六壬指南占验今诠", "C"),
    "北海闲人_《六壬金针》.md": ("六壬金针", "C"),
    "北海闲人_大六壬九大类象系统.md": ("大六壬九大类象系统", "C"),
    "北海闲人《大六壬64课经解注》.txt": ("大六壬64课经解注", "C"),
    "北海闲人大六壬特训班讲义.md": ("大六壬特训班讲义", "C"),
    "北海闲人－六壬神将释.md": ("六壬神将释", "C"),
}
JINREN_DIR = os.path.join(G, "今人")

RE_PAGE = re.compile(r"^\s*##\s*Page\s+\d+\s*$|^\s*#\s*Page\s+\d+\s*$")
RE_IMG = re.compile(r"^\s*<div[^>]*>\s*<img|<img\s|^\s*</div>\s*$")
RE_JUAN = re.compile(r"^#{0,4}\s*(卷[之第]?[一二三四五六七八九十百0-9]+|卷[上下]|[上下]卷|卷之[一二三四五六七八九十]+)")
RE_JUAN2 = re.compile(r"^[^，。；、]{0,12}卷(?:[之第]?[一二三四五六七八九十]+|[上下]|第?[0-9]+)(?![0-9])")
RE_FIN = re.compile(r"卷(?:[之第]?[一二三四五六七八九十]+)[終终]")
RE_JVOL = re.compile(r"卷(?:[之第]?[一二三四五六七八九十]+|[上下]|第?[0-9]+)")
NUM = "一二三四五六七八九十"


KNOWN_JUAN = {
    "六壬大全": ["卷%d" % i for i in range(1, 13)],
    "大六壬指南": ["卷一", "卷二", "卷三", "卷四", "卷五"],
    "六壬粹言": ["卷%d" % i for i in range(1, 13)],
    "六壬金针": ["卷之一", "卷之二", "卷之三", "卷之四"],
    "大六壬理法易简": ["卷之一", "卷之二", "卷之三", "卷之四", "卷之五", "卷之六"],
    "大六壬指南诠解": ["卷之一", "卷之二", "卷之三", "卷之四", "卷之五"],
    "大六壬心镜": ["卷%d" % i for i in range(1, 9)],
    "大六壬说约": ["卷上", "卷下"],
    "苗公射覆鬼撮脚": ["上卷"],
    "壬占汇选": ["卷之一", "卷之二", "卷之三", "卷之四", "卷之五", "卷之六"],
}


def clean_juan(v, book=None):
    v = (v or "").replace(" ", "").replace("　", "")
    if book in KNOWN_JUAN:
        vv = v.replace("卷之", "卷")
        for lab in sorted(KNOWN_JUAN[book], key=len, reverse=True):
            if vv.startswith(lab.replace("卷之", "卷")):
                return lab
    m = re.search(r"卷(?:[之第]?[一二三四五六七八九十]+|[上下])", v)
    return m.group(0) if m else v


def next_juan(v):
    """卷X終 -> 卷(X+1)"""
    m = re.search(r"([一二三四五六七八九十]+)$", v)
    if not m:
        return v
    s = m.group(1)
    if s == "十":
        return v[:-1] + "十一"
    if s.startswith("十"):
        rest = s[1:]
        if rest == "九":
            return v[:-len(s)] + "二十"
        return v[:-len(s)] + "十" + NUM[NUM.index(rest) + 1]
    i = NUM.index(s) if s in NUM else -1
    if i < 0 or i >= 9:
        return v
    return v[:-1] + NUM[i + 1]


RE_HEAD = re.compile(r"^(#{1,4})\s+(\S.{0,60})$")
RE_LESSON = re.compile(r"^(#{1,4})\s*(.{1,4}日)(第[一二三四五六七八九十]{1,3}课)")
RE_CASE = re.compile(r"^(#{0,4})\s*(占验\s*\d+)")
RE_OCR = re.compile(r"[\u2019\u00B0\u201C\u201D]")
CJK = re.compile(r"[\u4e00-\u9fff]")


try:
    import zhconv
    def to_simp(t):
        return zhconv.convert(t, "zh-cn")
except Exception:
    def to_simp(t):
        return t


def bigram(s):
    s = to_simp(s)
    s = re.sub(r"\s+", "", s)
    if len(s) < 2:
        return s
    return " ".join(s[i:i + 2] for i in range(len(s) - 1))


def read_lines(path):
    return io.open(path, encoding="utf-8", errors="replace").read().split("\n")


def clean_line(l):
    l = l.replace("\u3000", " ").rstrip()
    return l


def slice_book(path, book, tier):
    """返回 units 列表。段落为单位，保留原始行号。"""
    raw = io.open(path, encoding="utf-8", errors="replace").read()
    lines = raw.split("\n")
    units, buf, buf_start = [], [], None
    cur_juan, cur_head, cur_lesson, cur_case = "", "", "", ""

    def flush(end_1based):
        nonlocal buf, buf_start
        text = "\n".join(buf).strip()
        if text:
            units.append({
                "book": book, "tier": tier, "volume": clean_juan(cur_juan, book),
                "heading": cur_head, "lesson": cur_lesson, "case": cur_case,
                "line_start": buf_start + 1, "line_end": end_1based,
                "text": text, "chars": len(text),
                "ocr": len(RE_OCR.findall(text)),
            })
        buf, buf_start = [], None

    for i, l in enumerate(lines):
        c = clean_line(l)
        if not c.strip():
            if buf:
                flush(i)
            continue
        if RE_PAGE.match(c) or RE_IMG.search(c):
            if buf:
                flush(i)
            continue
        # 结构性标题行：自身成段，同时更新上下文
        if RE_FIN.match(c) and len(c) <= 24:
            if buf:
                flush(i)
            cur_juan = next_juan(RE_JVOL.search(c).group(0))
            cur_head = cur_juan
            cur_lesson, cur_case = "", ""
            units.append({
                "book": book, "tier": tier, "volume": clean_juan(cur_juan, book),
                "heading": cur_head, "lesson": "", "case": "",
                "line_start": i + 1, "line_end": i + 1,
                "text": c.strip(), "chars": len(c), "unit_type": "heading",
                "ocr": len(RE_OCR.findall(c)),
            })
            continue
        if RE_JUAN2.match(c) and len(c) <= 24:
            if buf:
                flush(i)
            mj = RE_JVOL.search(c)
            if mj:
                cur_juan = mj.group(0)
            cur_head = c.strip("# ")
            cur_lesson, cur_case = "", ""
            units.append({
                "book": book, "tier": tier, "volume": clean_juan(cur_juan, book),
                "heading": cur_head, "lesson": "", "case": "",
                "line_start": i + 1, "line_end": i + 1,
                "text": c.strip(), "chars": len(c), "unit_type": "heading",
                "ocr": len(RE_OCR.findall(c)),
            })
            continue
        if l.startswith("#"):
            if buf:
                flush(i)
            m = RE_LESSON.match(c)
            if m:
                cur_lesson = f"{m.group(2)}{m.group(3)}"
            elif RE_CASE.match(c):
                cur_case = RE_CASE.match(c).group(2)
            elif RE_JUAN.match(c):
                mj2 = RE_JVOL.search(c)
                cur_juan = mj2.group(0) if mj2 else c.strip("# ")
                cur_lesson, cur_case = "", ""
            mh = RE_HEAD.match(c)
            if mh:
                cur_head = mh.group(2).strip()
            units.append({
                "book": book, "tier": tier, "volume": clean_juan(cur_juan, book),
                "heading": cur_head, "lesson": cur_lesson, "case": cur_case,
                "line_start": i + 1, "line_end": i + 1,
                "text": c.strip(), "chars": len(c), "unit_type": "heading",
                "ocr": len(RE_OCR.findall(c)),
            })
            continue
        if RE_JUAN.match(c):
            if buf:
                flush(i)
            cur_juan = c.strip().lstrip("# ").strip()
            cur_head = cur_juan
            continue
        # 普通正文
        if buf_start is None:
            buf_start = i
        buf.append(c)
        cur_len = sum(len(x) for x in buf)
        if cur_len > 1200 or c.endswith(("。", "！", "？", "”")):
            flush(i + 1)
    if buf:
        flush(len(lines))

    # 合并过短段落（<40 字）到前一段，避免碎片
    merged = []
    for u in units:
        if merged and u.get("unit_type") != "heading" and merged[-1].get("unit_type") != "heading" \
                and u["chars"] < 40 and merged[-1]["chars"] < 2000 and u["heading"] == merged[-1]["heading"]:
            p = merged[-1]
            p["text"] = p["text"] + "\n" + u["text"]
            p["chars"] = len(p["text"])
            p["line_end"] = u["line_end"]
            p["ocr"] += u["ocr"]
        else:
            merged.append(u)
    for k, u in enumerate(merged):
        u["id"] = f"{book}#{k:05d}"
        u.setdefault("unit_type", "paragraph")
    return merged


def main(write=True):
    os.makedirs(os.path.join(OUT, "units"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "meta"), exist_ok=True)
    manifest, all_units = [], []
    for fname, (book, tier) in WHITELIST.items():
        path = os.path.join(JINREN_DIR, fname) if tier == "C" else os.path.join(G, fname)
        if not os.path.exists(path):
            print(f"[MISS] {fname}", file=sys.stderr)
            continue
        data = io.open(path, "rb").read()
        sha = hashlib.sha256(data).hexdigest()
        raw = data.decode("utf-8", "replace")
        us = slice_book(path, book, tier)
        all_units.extend(us)
        rec = {
            "book": book, "tier": tier, "file": path, "sha256": sha,
            "bytes": len(data), "lines": raw.count("\n") + 1,
            "cjk": len(CJK.findall(raw)),
            "units": len(us),
            "unit_chars": sum(u["chars"] for u in us),
            "ocr_hits": sum(u["ocr"] for u in us),
            "lesson_units": sum(1 for u in us if u.get("lesson")),
            "case_units": sum(1 for u in us if u.get("case")),
        }
        manifest.append(rec)
        if write:
            with io.open(os.path.join(OUT, "units", book + ".jsonl"), "w", encoding="utf-8", newline="\n") as f:
                for u in us:
                    f.write(json.dumps(u, ensure_ascii=False) + "\n")
            head = [x for x in raw.split("\n") if x.strip()][:12]
            with io.open(os.path.join(OUT, "meta", book + ".md"), "w", encoding="utf-8", newline="\n") as f:
                f.write(f"# {book}（{tier}）\n\n")
                f.write(f"- 文件：`{path}`\n- sha256：`{sha}`\n- 字节：{len(data)}\n- 行数：{rec['lines']}\n")
                f.write(f"- 汉字：{rec['cjk']}\n- units：{rec['units']}\n- 讹符：{rec['ocr_hits']}\n\n## 篇首\n\n```\n")
                f.write("\n".join(head))
                f.write("\n```\n")

    if write:
        with io.open(os.path.join(OUT, "meta", "00-manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1)
        db = os.path.join(OUT, "index.sqlite")
        if os.path.exists(db):
            os.remove(db)
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE units(id TEXT PRIMARY KEY, book TEXT, tier TEXT, volume TEXT, heading TEXT, "
                    "lesson TEXT, ccase TEXT, unit_type TEXT, line_start INT, line_end INT, chars INT, ocr INT, text TEXT)")
        con.execute("CREATE VIRTUAL TABLE fts USING fts5(id UNINDEXED, bg, tokenize='unicode61')")
        for u in all_units:
            con.execute("INSERT INTO units VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (u["id"], u["book"], u["tier"], u["volume"], u["heading"], u["lesson"],
                         u.get("case", ""), u.get("unit_type", "paragraph"), u["line_start"],
                         u["line_end"], u["chars"], u["ocr"], u["text"]))
            con.execute("INSERT INTO fts(id,bg) VALUES(?,?)", (u["id"], bigram(u["text"])))
        con.execute("CREATE INDEX i_book ON units(book)")
        con.execute("CREATE INDEX i_lesson ON units(lesson)")
        con.commit()
        con.close()

    print(f"{'book':<18}{'tier':<5}{'units':>7}{'汉字':>9}{'UTF字节':>10}{'讹符':>7}{'课':>6}{'案':>5}")
    for r in manifest:
        print(f"{r['book']:<18}{r['tier']:<5}{r['units']:>7}{r['cjk']:>9}{r['bytes']:>10}{r['ocr_hits']:>7}{r['lesson_units']:>6}{r['case_units']:>5}")
    print(f"合计 units={len(all_units)} 书={len(manifest)}")


if __name__ == "__main__":
    main(write="--check" not in sys.argv)




