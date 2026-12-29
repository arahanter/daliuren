# 20 · 大六壬 MCP 服务改造计划（待审核）

> 状态：**计划稿，未动手**。请重点审 §4（工具契约）、§5（DSH 接入）、§11（四件待拍板）。
> 写完本稿后我自查了一遍，把 5 处原设想不成立的地方改了，见 §12。

---

## 1. 目标与非目标

**目标**：把现有 Python 工具链包成一个 MCP 服务，让 DSH 以及任何支持 MCP 的 harness（Claude Desktop、Cursor、Codex…）都能**直接调用**排盘、毕法机判、原文引证、占类取案，而不必依赖模型"记得去 shell 里敲哪条命令"。

**非目标**：
- 不做网页/服务端部署，不做多用户与鉴权；
- 不提供写操作（不重建索引、不改规则库、不落盘课例）——写活仍由人在本机跑脚本；
- 不替代技能：V10.3 人设与流程仍由 SKILL.md 承担，MCP 只负责"算"；
- 不解决灵验性——机判仍是"命中/提示/待人工核"三层，不是判吉凶的自动机。

## 2. 现状资产（全部可复用，不重写）

| 资产 | 位置 | 现状数字 |
|---|---|---|
| 规则引擎 | `src\rules.py::run_match(pan, rules, engine_cls)` | 100 法，71 auto / 23 hint / 6 manual |
| 排盘 | `tools\stress_test.py::build_pan(day_gz, hour_zhi, month_zhi, year_zhi, yuejiang, benming=None) -> (Pan, r)` | 60 日×12 课可算 |
| 课体 | `src\pan.py::detect_keti / classify_ke` | 33 标签；`data\keti_dep.json` 37 名分级 |
| 书库检索 | `library\cite.py`（FTS5，`library\index.sqlite` 52.2 MB） | 21 书、25,784 段，带书名+行号，tier A/C |
| 占类取案 | `out\yin_index.json` | 汇选 341：主库 228 / 孤证 58 / 未定类 55 |
| 真盘课例 | `cases\huixuan\`（341）、`cases\jiyingqian\`（562） | 三传核对 69 全同 / 9 不符 / 190 不全 / 73 未载 |
| 自检 | `tools\gates.py`（20 道）、`tests\`（100 条）、`tools\verify_prompt.py`（9 项） | 全绿 |

## 3. 形态选择

| 方案 | 优点 | 缺点 | 结论 |
|---|---|---|---|
| **stdio**（默认） | 无需端口、由客户端拉起、最通用（Claude Desktop/Cursor 都支持） | 每个客户端一个进程；冷启动 ~0.5–1.5s | **主方案** |
| streamable-http | 一份长驻服务，多客户端/远程（Mac 那台）共用；可绕开"子进程被沙箱限制" | 要管端口与生命周期，本机安全面变大 | **备选**（P0 若 stdio 起不来就转它） |

## 4. 对外契约（6 工具 + 1 资源 + 1 提示词）

统一约定：所有返回带 `data_vintage`（数据版本串）；所有引文带 `book`+`lines`；引文正文截断 ≤200 字并标 `truncated`；出错返回 `{ok:false, error:"...", hint:"..."}` 而不是抛异常。

### 4.1 `paipan` — 起盘
```json
in : {"day_gz":"壬申","hour_zhi":"戌","yuejiang":"卯","year_zhi":"午","month_zhi":"戌",
      "benming":"戊子","xingnian":"甲子","event":"科名"}
out: {"ok":true,
      "pan":{"si_ke":[{"ke":1,"top":"辰","bottom":"壬","tianjiang":"天后"},"..."],
             "san_chuan":[{"zhi":"辰","tianjiang":"天后","liuqin":"官","dungan":"戊"},"..."],
             "keti":["元首","斩关","三奇","天网"],"kong_day":["戌","亥"],
             "xunshou":"甲子","xunwei":"癸酉","yuejiang":"卯"},
      "warnings":[],"data_vintage":"v10.3/2026-10-25"}
```
实现：`build_pan` + `detect_keti`（与 `bifa_check.py` 同一条路），**不起子进程**。

### 4.2 `bifa_judge` — 毕法机判
```json
in : {"case":{同 paipan 入参}}            // 或 {"pan_id":"<paipan 返回的短句柄>"}
out: {"hits":[{"id":59,"name":"華蓋覆日","level":"auto","evidence":"...","src":"六壬大全 L…"}],
      "hints":[{"id":3,"name":"簾幕貴人","why":"需年命核对"}],
      "manual":[{"id":12,"name":"...","why":"需人工（无课例支撑）"}],
      "counts":{"hit":3,"hint":2,"manual":6}}
```
实现：`run_match`，规则源固定 `bifa_rules.json`（与 CLI 同源，sha256 随响应回传）。

### 4.3 `cite_book` — 原文引证
```json
in : {"query":"涉害","book":"六壬大全","tier":"A","top":5}
out: [{"id":"六壬大全#01034","book":"六壬大全","tier":"A","volume":"卷六",
       "lines":"7340-7354","text":"如正月丁卯日丑時亥將占…","truncated":true}]
```
`top` 上限 20；`tier` 仅 `A`/`C`；C 类（今人）返回里固定 `"note":"今人著作，不作典籍依据"`。

### 4.4 `zhanli_find` — 占类取案
```json
in : {"category":"科名","keti":"斩关","limit":5}
out: {"level_counts":{"main":52,"alone":3,"undefined":0},
      "rows":[{"case":"占验500","lines":"9066","keti":"元首/知一/芜淫","san_chuan":"戌…",
               "trio_verify":"agree","compare":["课体","三传"],"level":"main"}]}
```

### 4.5 `keti_lookup` — 课体名实与判据
```json
in : {"name":"斫轮"}
out: {"canon":"斫轮","aliases":[],"dep":"structural","implemented":true,
      "evidence":[{"book":"六壬大全","lines":"8770","text":"凡課卯加庚或加辛為用…"}],
      "cases":12,"note":"…"}
```

### 4.6 `library_status` — 数据体检（给模型判断"数据是不是最新的"）
```json
out: {"prompt_sha256":"d36eb33e…","rules_sha256":"…","books":21,"cases":567,
      "zhanli":537,"huixuan":341,"gates":"20/20","selftest":"5 课 ✓（只读，不在此执行）",
      "out_mtimes":{"yin_index.json":"2026-10-25T…"}}
```

### 4.7 资源与提示词
- Resource `daliuren://prompt/v10.3`：V10.3 全文（36,231 B），供客户端按需挂载。
- Prompt `daliuren_duanke`：一句"按 V10.3 断课：先 paipan → bifa_judge → cite_book 取原文 → zhanli_find 取案，引必带书名行号"，让新客户端一次接入就有正确姿势。

## 5. DSH 接入方案（本机）

**实测事实**：`@deepseek-ai/dsh-mcp-client` v0.2.1-rc.2 已随 app.asar 内置（配置键 `serverName`/`transport`/`command`/`args`/`env`/`cwd`/`failOnStartupError`），但 profile 的 node_modules 里**没有**它 → 不能"改个配置就生效"，要走**配置型 bundle**（`plugin_manager` 安装）。工具会以 `mcp__<serverName>__<tool>` 暴露。

目标形态（serverName 取 `daliuren`，工具名短）：

```yaml
# bundle/cordis.patch.yml（草案，字段名待 P0 用 Config.listConfigs 校准）
- insert:
    - id: daliuren-mcp
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: daliuren
        transport: stdio
        command: 'C:\Users\Administrator\AppData\Local\Python\pythoncore-3.14-64\python.exe'
        args: ['-X','utf8','G:\Opencodeworkspace\deepseek\daliuren-bifa\mcp_server\server.py']
        cwd: 'G:\Opencodeworkspace\deepseek\daliuren-bifa'
        env: {DLR_HOME: 'G:\Opencodeworkspace\deepseek'}
        failOnStartupError: true
```

调用效果：`mcp__daliuren__paipan`、`mcp__daliuren__bifa_judge`…

**Mac 侧**：同一份 bundle，只改 `command`（`/usr/bin/python3` 或 venv 路径）与路径；或改用 http 连回这台机器。

## 6. 其他 harness 接入（写进 README）

```jsonc
// Claude Desktop: claude_desktop_config.json
{"mcpServers":{"daliuren":{
  "command":"python","args":["-X","utf8","/path/daliuren-bifa/mcp_server/server.py"],
  "env":{"DLR_HOME":"/path/to/daliuren"}}}}
```
Cursor / Codex 同形（`mcpServers` + stdio）。http 模式：`python server.py --http 127.0.0.1:8765`，客户端填 url。

## 7. 工程结构

```
daliuren-bifa/mcp_server/
  __init__.py
  server.py       # FastMCP 实例 + 启动参数（--http / --print-config）
  core.py         # 路径解析(DLR_HOME)、规则/索引加载、UTC-8、错误包装、pan_id 短句柄缓存
  tools_pan.py    # paipan / bifa_judge
  tools_cite.py   # cite_book / keti_lookup / library_status
  tools_zhanli.py # zhanli_find
  schema.py       # 入参 Pydantic 模型（FastMCP 自动出 JSON Schema）
```
测试：`tests\test_mcp_tools.py`（直接调函数，比对金值）、`tools\mcp_probe.py`（真子进程 + stdio 协议冒烟，不依赖 DSH）、闸门 `G21`。

## 8. 分阶段实施

| 阶段 | 内容 | 产出 | 门禁（不通过不进入下一阶段） | 估时 |
|---|---|---|---|---|
| **P0 可行性** | 建配置型 bundle → 装 → 起 stdio server（先只放 1 个 `ping` 工具）→ DSH 里调 `mcp__daliuren__ping`；并测 http 通道 | 一页实测记录 + 结论（stdio 可用？） | DSH 能列出并调用工具，`failOnStartupError` 无报错 | 0.5d |
| **P1 核心** | `core.py` + `paipan` + `bifa_judge` + 金值测试 | 两工具可用、与 CLI 逐字段一致 | `renshen_yikao`/`xinhai08`/`hx_500` 三例一致 | 1d |
| **P2 引证** | `cite_book` + `zhanli_find` + `keti_lookup` + `library_status` + 资源/提示词 | 六工具齐 | 引文行号与 `cite.py` 完全一致；限长生效 | 1d |
| **P3 测试闸门** | `mcp_probe.py` + `test_mcp_tools.py` + `G21` + 性能基线 | 可回归 | 100+新增 tests 全绿；20→21 闸门全绿 | 0.5d |
| **P4 打包文档** | `requirements-mcp.txt`、`setup_mcp.ps1`、`MCP.md`（三客户端配置）、Mac 说明补充 | 可交付 | 干净目录实跑通过 | 0.5d |

合计 **3.5 个工作日**（不含 Mac 真机联调）。

## 9. 验收标准（可判定）

1. `mcp_probe.py` 一次跑通：`initialize` → `tools/list` 得 6 个 → 6 次 `tools/call` 全成功，总耗时 < 5s。
2. 三例金值：壬申日戌时 → hits {59,86,88}、hints {3,68}；辛亥日第八课 → hits 含 10；hx_500 → hits **不含** 10。
3. `cite_book("涉害", book="六壬大全", top=3)` 的 `lines` 与 `python library\cite.py 涉害 --book 六壬大全 --top 3 --json` 完全一致。
4. `zhanli_find("科名")` 返回 ≥1 条主库，行号 ∈ 341 例行号集合，且无重复。
5. 中文全程不乱码；任何引文必带书名+行号；正文 ≤200 字并标 `truncated`。
6. 性能：冷启动 ≤2s；`bifa_judge` 连跑 50 次 p95 ≤300ms。
7. 存量不回归：`unittest` 100 条、`gates.py` 20 道、`verify_prompt.py` 9 项仍全绿；新增 G21。
8. 只读：服务对 repo 无写操作（除读 `out\*`），跑完 `git status` 类检查应为干净。

## 10. 风险与对策

| # | 风险 | 对策 |
|---|---|---|
| R1 | **0xC0000142**：若 DSH 用受限令牌拉起 MCP 子进程，stdio 会照样起不来（10-25 已证沙箱前台 shell 全挂） | P0 先测；起不来**立刻转 http**，不硬磕；结论写进文档 |
| R2 | `dsh-mcp-client` 未在 profile 中安装，`plugin_manager` 对内置包是否买账未知 | P0 用 `list_bundles`/`Config.listConfigs` 确认；退路：`dsh plugin add` 指本地路径或 http 直连 |
| R3 | 绝对路径散落（Windows/Mac） | `server.py --print-config` 生成配置；文档给两平台模板 |
| R4 | Windows 控制台 GBK 导致 JSON-RPC 乱码 | `python -X utf8` + `sys.stdout.reconfigure(encoding="utf-8")` + probe 用中文用例 |
| R5 | `out\*.json` 由批处理生成，可能过期 | `library_status` 暴露 mtime+sha；G21 断言键存在与计数 |
| R6 | 52 MB 索引并发只读 | 每请求新连接，`file:...?mode=ro`；限 `top` |
| R7 | 返回体积失控 | `cite top≤20`、`zhanli limit≤10`、单段 ≤200 字 |
| R8 | 模型跳过人设直接当"算命机" | 工具响应带 `next_step`；提供 `daliuren_duanke` prompt；`library_status.selftest` 只报状态不执行 |

## 11. 需要你拍板的四件事

- **D1 传输**：stdio 单跑（推荐）／只做 http／两者都做（+0.5d）。
- **D2 人设暴露**：是否把 V10.3 作为 MCP prompt+resource 一起暴露（推荐是，本机与 Mac 都能一键挂）。
- **D3 数据策略**：默认引用本机 repo（推荐，零复制）／打独立数据包（+1d，可整包给别人，含 52 MB 索引则包体 ~55 MB）。
- **D4 双轨**：保留技能（SKILL.md）作为人设与流程入口（推荐保留），MCP 只做计算层。

## 12. 复核：写完后我自查出的问题（已改进本稿）

1. **原以为"改配置即可启用"——不成立**：`dsh-mcp-client` 虽随 asar 内置，但 profile 未安装，且 `--dump-config-schema` 里没有 mcp 键 → 必须走配置型 bundle，且字段名要 P0 用 `Config.listConfigs` 校准。已改写 §5 并加 R2。
2. **原计划用 CLI 子进程包装**（`python bifa_check.py ...`）——不必要且慢（每调一次起一个 Python）：`run_match` 是纯函数，直接在进程内调，几十毫秒。已改写 §4.2、§7。
3. **原计划暴露 `--selftest`**——会让模型跑 5 课并触发副作用，改为只报状态（§4.6）。
4. **规则库有两份**（根 `bifa_rules.json`、`data\bifa_100.json`）——必须固定用根那份（与 CLI 同源）并在响应里回 sha256，否则版本混淆（§4.2）。
5. **0xC0000142 的教训要前置**：原稿默认 stdio 一定可用；现在把"起不来就转 http"写成 P0 门禁的一部分，避免又走一遍"以为是代码问题"的弯（R1）。
6. 顺手确认了 FastMCP（mcp 1.29.0）的 `run(transport="stdio"|"streamable-http")`、`tool/resource/prompt` 装饰器都在，Python 3.14.4 下 import 正常——不存在"要降 Python 版本"的隐患。
