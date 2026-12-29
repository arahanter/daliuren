# -*- coding: utf-8 -*-
"""MCP 服务公共层：路径解析、数据装载、排盘与机判的进程内调用。

设计约束
--------
1. 同一份代码在「仓库模式」与「数据包模式」下都能跑。两种根的**目录布局刻意
   保持一致**（`bifa_rules.json` / `data/` / `out/` / `library/` / `src/` /
   `tools/` 都在根下），因此只需解析一次 ROOT：
   环境变量 `DLR_MCP_ROOT`（或 `DLR_MCP_DATA`）可覆盖。
2. 本模块**不 import mcp**。FastMCP 只出现在 `server.py`，这样 `tools_*.py`
   可以被回归闸门与单元测试直接调用，不依赖 MCP SDK 是否安装。
3. 任何失败都返回 `{"ok": False, "error": ..., "hint": ...}`，不把异常抛给模型
   ——异常在 JSON-RPC 层会变成 `isError`，模型只能看到一句 traceback。
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import os
import re
import sys
import threading
from typing import Any

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_ROOT = os.path.dirname(SERVER_DIR)
_LOCK = threading.RLock()
_CACHE: dict[str, Any] = {}

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
HEX_RE = re.compile(r"^[0-9a-f]{64}$")

QUOTE_LIMIT = 200          # 单条引文展示上限（提示词铁律：≤200 字）
TOOL_NAMES = ["duanke", "paipan", "bifa_judge", "cite_book", "zhanli_find",
              "keti_lookup", "library_status"]


# ---------------------------------------------------------------- 路径与装载

def root() -> str:
    """数据/代码根目录：数据包根，或开发仓库根。"""
    env = os.environ.get("DLR_MCP_ROOT") or os.environ.get("DLR_MCP_DATA")
    return os.path.abspath(env) if env else _DEFAULT_ROOT


def mode() -> str:
    return "pack" if os.path.exists(os.path.join(root(), "PACK.json")) else "repo"


def pack_info() -> dict:
    p = os.path.join(root(), "PACK.json")
    if not os.path.exists(p):
        return {}
    try:
        return _load_json(p)
    except Exception:
        return {}


def _ensure_path() -> None:
    with _LOCK:
        if _CACHE.get("_path_ready"):
            return
        r = root()
        for p in (os.path.join(r, "src"), os.path.join(r, "tools"), r):
            if p not in sys.path:
                sys.path.insert(0, p)
        _CACHE["_path_ready"] = True


def _mod(name: str):
    _ensure_path()
    with _LOCK:
        m = _CACHE.get("mod:" + name)
        if m is None:
            m = importlib.import_module(name)
            _CACHE["mod:" + name] = m
        return m


def _load_json(path: str) -> Any:
    """带 mtime/size 缓存地读 JSON（长驻服务下数据被重建也能看到新内容）。"""
    st = os.stat(path)
    key = "json:" + path
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and hit[0] == (st.st_mtime_ns, st.st_size):
            return hit[1]
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    with _LOCK:
        _CACHE[key] = ((st.st_mtime_ns, st.st_size), data)
    return data


def rules():
    return _mod("rules").load_rules(os.path.join(root(), "bifa_rules.json"))


def keti_dep() -> dict:
    path = os.path.join(root(), "data", "keti_dep.json")
    if not os.path.exists(path):
        return {}
    return _load_json(path).get("names") or {}


def keti_cites() -> dict:
    path = os.path.join(root(), "data", "keti_cites.json")
    return _load_json(path) if os.path.exists(path) else {}


def yin_index() -> dict:
    return _load_json(os.path.join(root(), "out", "yin_index.json"))


def huixuan_index() -> dict:
    path = os.path.join(root(), "out", "huixuan_index.json")
    return _load_json(path) if os.path.exists(path) else {}


def bifa_lines() -> dict:
    """百法 → 《六壬大全》卷次/行号 的预建映射（data/bifa_lines.json）。

    由 tools/build_bifa_lines.py 生成：按《大全》自身「歌诀 + 第X」标题行定位，
    覆盖 100/100 法（不再依赖「歌诀前 8 字」FTS 检索——底本异文会漏 13%）。
    """
    path = os.path.join(root(), "data", "bifa_lines.json")
    if not os.path.exists(path):
        return {}
    try:
        return _load_json(path).get("lines") or {}
    except Exception:
        return {}


def cite_mod():
    """按路径加载 library/cite.py（数据包里它和 index.sqlite 同级）。"""
    _ensure_path()
    path = os.path.join(root(), "library", "cite.py")
    if not os.path.exists(path):
        raise FileNotFoundError("找不到 library/cite.py：%s" % path)
    key = "cite:" + path
    with _LOCK:
        m = _CACHE.get(key)
        if m is not None:
            return m
    spec = importlib.util.spec_from_file_location("dlr_cite", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    with _LOCK:
        _CACHE[key] = m
    return m


def prompt_path() -> str:
    """V10.3 定稿的位置：数据包内 `prompt/V10.3.md`，仓库模式退到同级/用户目录。"""
    cands = [
        os.path.join(root(), "prompt", "V10.3.md"),
        os.path.abspath(os.path.join(root(), "..", "大六壬提示词V10.3.md")),
        os.path.join(os.path.expanduser("~"), "Documents", "大六壬提示词V10.3.md"),
        os.path.join(os.path.expanduser("~"), ".agents", "skills", "daliuren-bifa",
                     "prompts", "大六壬提示词V10.3.md"),
        os.path.join(os.path.expanduser("~"), ".claude", "skills", "daliuren-bifa",
                     "prompts", "大六壬提示词V10.3.md"),
    ]
    for p in cands:
        if os.path.exists(p):
            return p
    return ""


def prompt_text() -> str:
    """V10.3 定稿全文（找不到返回空串，由调用方给出明确提示）。"""
    p = prompt_path()
    if not p:
        return ""
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def sha256_file(path: str) -> str:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def vintage() -> dict:
    """数据版本串：让模型知道"这批数字是什么时候的"。"""
    info = pack_info()
    out = {
        "mode": mode(),
        "root": root(),
        "prompt_sha256": sha256_file(prompt_path()),
        "rules_sha256": sha256_file(os.path.join(root(), "bifa_rules.json")),
    }
    if info:
        out.update({k: info[k] for k in ("pack", "built_at", "counts", "source")
                    if k in info})
    return out


# ---------------------------------------------------------------- 输入校验

def _err(msg: str, hint: str = "") -> dict:
    return {"ok": False, "error": msg, "hint": hint}


def _check_gz(v: str, label: str) -> str:
    v = (v or "").strip()
    if len(v) != 2 or v[0] not in GAN or v[1] not in ZHI:
        raise ValueError("%s 应为干支两字（如 壬申），收到 %r" % (label, v))
    return v


def _check_zhi(v: str, label: str) -> str:
    v = (v or "").strip()
    if len(v) != 1 or v not in ZHI:
        raise ValueError("%s 应为单地支（如 戌），收到 %r" % (label, v))
    return v


def _check_ming(v: str | None, label: str) -> str | None:
    if not v:
        return None
    v = v.strip()
    if len(v) == 1 and v in ZHI:
        return v
    if len(v) == 2 and v[0] in GAN and v[1] in ZHI:
        return v
    raise ValueError("%s 应为干支（壬戌）或单地支（戌），收到 %r" % (label, v))


# ---------------------------------------------------------------- 起盘与机判

def build(day_gz: str, hour_zhi: str, yuejiang: str,
          year_zhi: str | None = None, month_zhi: str | None = None,
          benming: str | None = None, xingnian: str | None = None,
          event: str | None = None, case_text: str | None = None,
          when: str | None = None) -> dict:
    """起盘（也接受整段「袖中金」排盘文本走原文解析，保证与 CLI 一致）。

    `when`（公历时间，如 "2026-10-25 19:14"）：只给时间时按 `src/solar_time.py`
    推算日干支/时支/月将/月建/年支（**推算值，非排盘软件**，会在 compose 的
    warnings 里明示）；已显式给出的参数优先，不被推算值覆盖。
    """
    from_time = None
    try:
        if when and not case_text:
            try:
                _ft = _mod("solar_time").at(when)
            except ValueError as e:
                return _err(str(e), "when 例：2026-10-25 19:14（北京时间）")
            # 只补「调用方没给」的字段，并记下实际取用了哪些（compose 的 warning 只报取用部分）
            used = []
            if not (day_gz or "").strip():
                day_gz = _ft["day_gz"]; used.append("day")
            if not (hour_zhi or "").strip():
                hour_zhi = _ft["hour_zhi"]; used.append("hour")
            if not (yuejiang or "").strip():
                yuejiang = _ft["yuejiang"]; used.append("yuejiang")
            if not (year_zhi or "").strip():
                year_zhi = _ft["year_zhi"]; used.append("year")
            if not (month_zhi or "").strip():
                month_zhi = _ft["month_zhi"]; used.append("month")
            from_time = dict(_ft)
            from_time["used"] = used
        day_gz = _check_gz(day_gz, "日干支") if not case_text else (day_gz or "").strip()
        if case_text:
            pan_mod = _mod("pan")
            p = pan_mod.parse_text(case_text)
            # 排盘文本可能缺「年」（干支行只写 月日时）——parse_text 会标 p.extra['推定']，
            # 这里必须把 assumed 回填，否则 compose 的推定 warning 与 input.assumed 会漏报。
            assumed = ["年"] if any("推定" in k for k in (p.extra or {})) else []
            # 软件三传已给出，仍用九宗门反推一遍：不符时告警，由断课者说明（多解课/取传差异）。
            try:
                derived = _mod("qichuan").derive(p)
            except Exception:
                derived = None
        else:
            hour_zhi = _check_zhi(hour_zhi, "占时")
            yuejiang = _check_zhi(yuejiang, "月将")
            if year_zhi:
                _check_zhi(year_zhi, "年支")
            if month_zhi:
                _check_zhi(month_zhi, "月建")
            assumed = []
            if not year_zhi:
                year_zhi = "子"
                assumed.append("年")
            if not month_zhi:
                month_zhi = "子"
                assumed.append("月")
            pan_mod = _mod("pan")
            p, derived = _mod("stress_test").build_pan(
                day_gz, hour_zhi, month_zhi, year_zhi, yuejiang)
            if derived is not None:
                # build_pan 里 derive 是在填 p.sc 之前跑的，match 恒 False——此处按已定三传重算
                derived["match"] = ([derived.get("chu"), derived.get("zhong"), derived.get("mo")]
                                    == [e.zhi for e in p.sc])
            if assumed:
                p.extra["推定"] = ("未提供%s，按子%s计（只有天地盘偏移可靠）；"
                                 "依赖年月的规则已降为提示" % ("、".join(assumed),
                                                    "年" if assumed == ["年"] else "月"))
        # 只覆盖显式传入的值：case_text 里已解析出的本命/行年/占事不能被空参数抹掉
        bm = _check_ming(benming, "本命")
        if bm:
            p.benming = bm
        xn = _check_ming(xingnian, "行年")
        if xn:
            p.xingnian = xn
        if event:
            p.event = (event or "").strip()
        if not p.benming:
            p.benming = None
        tags = sorted(_mod("pan").detect_keti(p))
        return {"ok": True, "pan": p, "tags": tags, "derived": derived,
                "assumed": assumed, "from_time": from_time}
    except ValueError as e:
        return _err(str(e), "示例：day_gz=壬申, hour_zhi=戌, yuejiang=卯")
    except Exception as e:  # 解析/起盘异常
        return _err("起盘失败：%s: %s" % (type(e).__name__, e),
                    "若传 case_text，请贴完整「袖中金」排盘文本")


def pan_dict(p, tags: list[str]) -> dict:
    pan_mod = _mod("pan")
    try:
        guiren = p.guiren_kind()
    except Exception:
        guiren = ""
    assumed = [k for k in (p.extra or {}) if "推定" in k]
    return {
        "day": p.gz.get("day"), "hour_zhi": p.hour_zhi, "yuejiang": p.yuejiang,
        "day_gan": p.day_gan, "day_zhi": p.day_zhi,
        "year_zhi": p.year_zhi, "month_zhi": p.month_zhi,
        "xunshou": p.xunshou, "xunwei": p.xunwei,
        "kong_day": list(p.kong_day), "kong_hour": list(p.kong_hour),
        "guiren": guiren,
        "benming": p.benming, "xingnian": p.xingnian, "event": p.event,
        "si_ke": [{"ke": e.name, "xia": e.note, "shang": e.zhi,
                   "jiang": e.jiang, "dungan": e.dungan,
                   "kong_day": bool(e.kong_day)} for e in p.sk],
        "san_chuan": [{"chuan": e.name, "zhi": e.zhi, "jiang": e.jiang,
                       "dungan": e.dungan,
                       "liuqin": pan_mod.liuqin(p.day_gan, e.zhi),
                       "kong_day": bool(e.kong_day)} for e in p.sc],
        "keti": tags,
        "assumed": assumed,
        "warnings": list(p.warnings or []),
    }


def _trim(s: str, limit: int = 160) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= limit else s[:limit] + "……"


def judge(p) -> dict:
    res = _mod("rules").run_match(p, rules(), _mod("engine").Engine)

    def fmt(items):
        out = []
        for it in items:
            out.append({
                "id": it.get("id"), "name": it.get("name"),
                "name_simp": it.get("name_simp"), "judge": it.get("judge"),
                "original": _trim(it.get("original"), 120),
                "evidence": _trim(it.get("_evidence"), 160),
                "note": _trim(it.get("machine_note"), 160),
                "caveat": _trim(it.get("_caveat"), 160) or None,
                "reasons": it.get("_manual_reasons") or None,
            })
        return out

    hits, hints, manual = fmt(res["hits"]), fmt(res["hints"]), fmt(res["manual"])
    return {"hits": hits, "hints": hints, "manual": manual,
            "counts": {"hit": len(hits), "hint": len(hints), "manual": len(manual)}}


# ---------------------------------------------------------------- 工具辅助

def truncate_quote(text: str, limit: int = QUOTE_LIMIT) -> tuple[str, bool]:
    t = re.sub(r"[ \t]+", " ", text or "").strip()
    if len(t) <= limit:
        return t, False
    return t[:limit] + "……", True


def normalise_keti(name: str) -> str:
    name = (name or "").strip()
    try:
        return _mod("keti_vocab").normalize(name) or name
    except Exception:
        return name


def implemented_keti() -> set[str]:
    """从 src/pan.py 实际产出标签处扫出已入机判的课体（而不是另抄一份清单）。

    用 ast 定位 `detect_keti`（结构/神煞格标签）与 `classify_ke`（九宗门本名）
    两个函数体，收集其中的字符串常量——不依赖「def xxx」的字面写法；只认
    keti_dep 里登记过的课体名，避免把「斩关发用」这类子标签误判成未实现课体。
    两个函数若被改名，退回全文扫（仍只认登记名），不至于整张表突然变空。
    """
    import ast
    with _LOCK:
        if "_impl" in _CACHE:
            return _CACHE["_impl"]
    path = os.path.join(root(), "src", "pan.py")
    got: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        names = set(keti_dep().keys())
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and \
                    node.name in ("detect_keti", "classify_ke"):
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str) \
                            and sub.value in names:
                        got.add(sub.value)
        if not got:
            got = {m for m in re.findall(r"[\"']([^\n\"']{2,5})[\"']", src)
                   if m in names}
    except Exception:
        got = set()
    with _LOCK:
        _CACHE["_impl"] = got
    return got


def status() -> dict:
    info = pack_info()
    try:
        stats = yin_index().get("stats") or {}
    except Exception:
        stats = {}
    hx = {}
    try:
        hxi = huixuan_index()
        hx = hxi.get("stats") or {}
    except Exception:
        pass
    db = os.path.join(root(), "library", "index.sqlite")
    return {
        "mode": mode(), "root": root(),
        "pack": info.get("pack"), "built_at": info.get("built_at"),
        "counts": info.get("counts") or {},
        "books_index": {"path": db, "exists": os.path.exists(db),
                        "bytes": os.path.getsize(db) if os.path.exists(db) else 0},
        "rules_sha256": sha256_file(os.path.join(root(), "bifa_rules.json")),
        "prompt_sha256": sha256_file(prompt_path()),
        "bifa_lines": len(bifa_lines()),
        "yin_categories": len(stats),
        "trio_verify": {k: hx.get(k) for k in
                        ("trio_agree", "trio_diff", "trio_partial", "trio_absent")
                        if k in hx},
        "tools": TOOL_NAMES,
        "selftest": "未在此执行（闸门见 tools/gates.py）",
    }
