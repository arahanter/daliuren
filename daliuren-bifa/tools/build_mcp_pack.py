#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打「独立数据包」：dist/daliuren-mcp/ —— 拷到任何机器上都能自证的 MCP 服务。

设计取舍
--------
- **只拷运行期真正需要的文件**：`src/` 里 5 个模块（pan/qichuan/rules/engine/
  keti_vocab）、`tools/stress_test.py`（起盘）、`library/{cite.py,index.sqlite,meta/}`、
  `data/`、`out/` 两份索引、`bifa_rules.json`、`prompt/V10.3.md`、`mcp_server/`。
- 不拷 `cases/`（543 份课例，20MB+）与 `tests/`：MCP 服务不需要，验证用
  `--check` 与 `tools/mcp_probe.py` 即可。
- `PACK.json` 记录 sha256 与计数，换机后先跑 `--check` 对账。
- 打包完**当场自检两次**：`server.py --check`（工具逻辑）与 `mcp_probe.py
  --root <pack>`（真 JSON-RPC），任一失败即非零退出，不留「看起来打好了」的包。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.abspath(os.path.join(ROOT, "..", "dist"))
PACK_NAME = "daliuren-mcp"
VERSION = "1.4.1"

SRC_MODULES = ["pan.py", "qichuan.py", "rules.py", "engine.py", "keti_vocab.py",
               "solar_time.py"]
SERVER_FILES = ["core.py", "compose.py", "tools_pan.py", "tools_cite.py",
                "tools_zhanli.py", "server.py"]

REQ = """# 大六壬 MCP 服务依赖（数据包版）
# Python >= 3.10
mcp>=1.29.0
zhconv>=1.4.3
setuptools>=68
"""

README = """# 大六壬 V10.3 · MCP 服务（独立数据包）

这是一个**自带数据**的 MCP 服务：不依赖仓库、不依赖古籍目录，解压即可跑。

## 0. 环境
- Python ≥ 3.10（`python3 --version` 确认）
- 依赖：`pip install -r requirements-mcp.txt`

## 1. 自检（先跑这个）
```bash
python mcp_server/server.py --check
```
输出 `{"pass": true, ...}` 且退出码 0 = 工具逻辑、书库、规则库、索引都正常。
再做一层协议冒烟（真子进程 + 真 JSON-RPC）：
```bash
python tools/mcp_probe.py --root .
```
`== RESULT: PASS` 且退出码 0 = stdio 通道、工具注册、资源与提示模板都正常。

## 2. 给 DSH 用（stdio）
```bash
python mcp_server/server.py --print-config            # DSH（cordis patch 行）
python mcp_server/server.py --print-config --client opencode   # opencode.json 的 mcp 段
python mcp_server/server.py --print-config --client claude     # mcpServers 写法
```
把输出的 `config` 写进 `cordis.patch.yml`（`~/.dsh/profiles/<profile>/cordis.patch.yml`）：
```yaml
- insert:
    - id: mcp-daliuren
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: daliuren
        transport: stdio
        command: /path/to/python3
        args: ['/path/to/daliuren-mcp/mcp_server/server.py']
        env:
          DLR_MCP_ROOT: /path/to/daliuren-mcp
          PYTHONIOENCODING: utf-8
        failOnStartupError: true
```
`command` 必须是**绝对路径的解释器**（DSH 不继承 shell 的 PATH）；`args[0]`
是 `server.py` 的绝对路径。重启 DSH 后应出现
`mcp__daliuren__duanke` / `paipan` 等 **7 个工具**。

## 3. 给其它 MCP 客户端用
OpenCode（`~/.config/opencode/opencode.json` 的 `mcp` 段，一条 local 服务）：
```json
{"mcp": {"daliuren": {"type": "local", "enabled": true,
  "command": ["/path/to/python3", "/path/to/daliuren-mcp/mcp_server/server.py"],
  "env": {"DLR_MCP_ROOT": "/path/to/daliuren-mcp", "PYTHONIOENCODING": "utf-8"}}}}
```
Claude Desktop / Codex 等通用 `mcpServers` 写法：
```json
{"mcpServers": {"daliuren": {
  "command": "/path/to/python3",
  "args": ["/path/to/daliuren-mcp/mcp_server/server.py"],
  "env": {"DLR_MCP_ROOT": "/path/to/daliuren-mcp", "PYTHONIOENCODING": "utf-8"}}}}
```

## 4. 七个工具
| 工具 | 作用 |
|---|---|
| `duanke` | **一键入口**：盘面＋课体（含九宗门）＋100 法三层＋引文行号＋占例三比＋warnings＋digest，一次成 JSON |
| `paipan` | 起课盘：日干支/占时/月将、贴「袖中金」排盘原文、或只给公历时间 `when`（推算） |
| `bifa_judge` | 《毕法赋》一百法机判：命中 / 提示 / 待人工核 |
| `cite_book` | 古籍书库引证（21 种，25,784 段），必带书名+行号 |
| `zhanli_find` | 占类→可引案索引（903 条：主库/孤证/旁证/未定类）；带 `rank_*` 时按三比打分并给 `compare`/`can_cite` |
| `keti_lookup` | 课体查询：别名归一、是否入机判、原文出处、同类占例（`case_total` 为全量） |
| `library_status` | 自检与数据版本 |

资源：`daliuren://prompt/v10.3`（V10.3 人设全文约 39KB）；另有分段资源
`daliuren://prompt/v10.3/core`（常读核）与 `…/tables`（第五章判据表）。
提示模板：`duanke_brief`（断课开场：先读人设资源，先调 duanke，再按第八章取案）。
`duanke` 输出含 `digest`（可直接贴的短摘要）、`keti.quchuan`（九宗门取传与复核）、
`zhanli.cases[].compare/can_cite`（三比自动比对）。

## 5. 使用纪律（不遵守就别用）
1. 先读 `daliuren://prompt/v10.3`，再按 V10.3 的流程断课。
2. `hits` 可引，`hints` 只作参考，`manual` 必须人工核；带 `caveat` 的条目
   （如依赖推定年月）**不得当命中引用**。
3. 引原文必带书名+行号，单条 ≤200 字；查不到就说查不到，禁止编造。
4. 占例引证：孤证不作定断；三比（课体/三传/类神）占两项才可引。

## 6. 数据更新
在开发仓库里重打：
```bash
python tools/build_mcp_pack.py --out <目标目录>
```
`PACK.json` 里有 `counts` 与关键文件 sha256；换机后对账即可。

## 7. 已知边界
- 课名/占例数字来自本机实测：名义命中 1148/1338＝85.80%、课级全中 382/567；720 课 760/831＝91.46%；
  structural 口径 940/967＝97.21%。
- 引擎 35 标签；登记课体表（37 名）内未实现 8 名、提示「未入机判」清单 32 名，只能「依原文人工核」。
- 书库为 OCR 底本（集应钤 4,035、汇选 2,039 处讹符），引文可能有讹字，以行号为准。
- `stdio` 模式下 **stdout 是协议通道**，任何调试输出只能写 stderr。
"""


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def copy(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def count_units(db: str) -> tuple[int, int]:
    con = sqlite3.connect(db)
    try:
        n = con.execute("SELECT COUNT(*) FROM units").fetchone()[0]
        books = con.execute("SELECT COUNT(DISTINCT book) FROM units").fetchone()[0]
        return int(n), int(books)
    finally:
        con.close()


def build_keti_cites(pack: str) -> int:
    """为 37 个课体预取原文行号，避免运行时每次去查 FTS。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "dlr_cite_build", os.path.join(ROOT, "library", "cite.py"))
    cite = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cite)
    dep = json.load(open(os.path.join(ROOT, "data", "keti_dep.json"), encoding="utf-8"))
    names = list((dep.get("names") or {}).keys())
    out: dict = {}
    for name in names:
        try:
            rows = cite.search(name, book="六壬大全", top=2)
        except Exception:
            rows = []
        entries = []
        for r in rows:
            entries.append({"book": r["book"], "line": r["line_start"],
                            "text": r["text"][:400]})
        if entries:
            out[name] = {"cites": entries}
    write(os.path.join(pack, "data", "keti_cites.json"),
          json.dumps(out, ensure_ascii=False, indent=1))
    return len(out)


def run(cmd: list[str], env_extra: dict | None = None, cwd: str | None = None) -> tuple[int, str]:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    if env_extra:
        env.update(env_extra)
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       env=env, cwd=cwd)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main() -> int:
    ap = argparse.ArgumentParser(description="打大六壬 MCP 独立数据包")
    ap.add_argument("--out", default=os.path.join(DIST, PACK_NAME))
    ap.add_argument("--force", action="store_true", help="目标已存在时覆盖")
    a = ap.parse_args()

    pack = os.path.abspath(a.out)
    if os.path.exists(pack):
        marker = os.path.join(pack, "PACK.json")
        if not (a.force or os.path.exists(marker)):
            sys.stderr.write("目标已存在且不是本工具打的包，拒绝删除：%s\n" % pack)
            return 2
        shutil.rmtree(pack)
    os.makedirs(pack, exist_ok=True)

    # 1) 源码
    for m in SRC_MODULES:
        copy(os.path.join(ROOT, "src", m), os.path.join(pack, "src", m))
    copy(os.path.join(ROOT, "tools", "stress_test.py"),
         os.path.join(pack, "tools", "stress_test.py"))
    copy(os.path.join(ROOT, "tools", "mcp_probe.py"),
         os.path.join(pack, "tools", "mcp_probe.py"))
    for f in SERVER_FILES:
        copy(os.path.join(ROOT, "mcp_server", f), os.path.join(pack, "mcp_server", f))

    # 2) 数据
    copy(os.path.join(ROOT, "bifa_rules.json"), os.path.join(pack, "bifa_rules.json"))
    copy(os.path.join(ROOT, "library", "cite.py"), os.path.join(pack, "library", "cite.py"))
    copy(os.path.join(ROOT, "library", "index.sqlite"),
         os.path.join(pack, "library", "index.sqlite"))
    meta_dir = os.path.join(ROOT, "library", "meta")
    if os.path.isdir(meta_dir):
        shutil.copytree(meta_dir, os.path.join(pack, "library", "meta"))
    for f in ("keti_dep.json", "bifa_100.json", "bifa_lines.json"):
        src = os.path.join(ROOT, "data", f)
        if os.path.exists(src):
            copy(src, os.path.join(pack, "data", f))
    for f in ("yin_index.json", "huixuan_index.json", "keti_regress.json"):
        src = os.path.join(ROOT, "out", f)
        if os.path.exists(src):
            copy(src, os.path.join(pack, "out", f))

    prompt_src = ""
    for cand in (os.path.join(ROOT, "..", "大六壬提示词V10.3.md"),
                 os.path.join(os.path.expanduser("~"), "Documents", "大六壬提示词V10.3.md")):
        if os.path.exists(cand):
            prompt_src = cand
            break
    if not prompt_src:
        sys.stderr.write("找不到 V10.3 提示词，数据包不完整\n")
        return 2
    copy(prompt_src, os.path.join(pack, "prompt", "V10.3.md"))

    # 3) 文档与依赖
    write(os.path.join(pack, "requirements-mcp.txt"), REQ)
    write(os.path.join(pack, "README-MCP.md"), README)

    # 4) 预取课体引文 + 计数 + PACK.json
    n_cites = build_keti_cites(pack)
    units, books = count_units(os.path.join(pack, "library", "index.sqlite"))
    rules = json.load(open(os.path.join(pack, "bifa_rules.json"), encoding="utf-8"))
    rules_n = len(rules.get("rules", rules)) if isinstance(rules, dict) else len(rules)
    yin = json.load(open(os.path.join(pack, "out", "yin_index.json"), encoding="utf-8"))
    rows = len(yin.get("rows") or [])

    key_files = ["bifa_rules.json", "library/index.sqlite", "library/cite.py",
                 "out/yin_index.json", "out/huixuan_index.json",
                 "prompt/V10.3.md", "data/keti_dep.json", "data/keti_cites.json",
                 "mcp_server/server.py", "mcp_server/core.py",
                 "mcp_server/compose.py"]
    pack_info = {
        "pack": PACK_NAME, "version": VERSION,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "built_by": "tools/build_mcp_pack.py",
        "counts": {"books": books, "units": units, "rules": rules_n,
                   "yin_rows": rows, "keti_dep": len(json.load(
                       open(os.path.join(pack, "data", "keti_dep.json"),
                            encoding="utf-8")).get("names") or {}),
                   "keti_cites": n_cites},
        "source": {"repo": ROOT,
                   "prompt_sha256": sha256(os.path.join(pack, "prompt", "V10.3.md")),
                   "rules_sha256": sha256(os.path.join(pack, "bifa_rules.json"))},
        "sha256": {f: sha256(os.path.join(pack, f)) for f in key_files
                   if os.path.exists(os.path.join(pack, f))},
    }
    write(os.path.join(pack, "PACK.json"), json.dumps(pack_info, ensure_ascii=False, indent=1))

    # 5) 当场自检（逻辑层 + 协议层）
    env = {"DLR_MCP_ROOT": pack}
    rc1, out1 = run([sys.executable, "-X", "utf8",
                     os.path.join(pack, "mcp_server", "server.py"), "--check"],
                    env_extra=env, cwd=pack)
    rc2, out2 = run([sys.executable, "-X", "utf8",
                     os.path.join(pack, "tools", "mcp_probe.py"), "--root", pack],
                    env_extra=env, cwd=pack)
    total = 0
    for base, _dirs, files in os.walk(pack):
        total += sum(os.path.getsize(os.path.join(base, f)) for f in files)

    print(json.dumps({
        "pack": pack, "bytes": total,
        "files": sum(len(fs) for _, _, fs in os.walk(pack)),
        "counts": pack_info["counts"],
        "check": {"rc": rc1, "tail": out1.strip().splitlines()[-1:] if out1 else []},
        "probe": {"rc": rc2, "tail": out2.strip().splitlines()[-1:] if out2 else []},
    }, ensure_ascii=False, indent=2))
    if rc1 != 0 or rc2 != 0:
        print(out1[-2000:])
        print(out2[-2000:])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
