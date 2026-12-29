# 大六壬 · MCP 服务 & AI 技能

[English](README.md) | **简体中文**

[![python](https://img.shields.io/badge/python-%E2%89%A5%203.10-blue.svg)](https://www.python.org/)
[![tests](https://img.shields.io/badge/tests-172%20passing-brightgreen.svg)](#回归与质量闸门)
[![gates](https://img.shields.io/badge/regression%20gates-23%2F23-brightgreen.svg)](#回归与质量闸门)
[![license](https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY%204.0-lightgrey.svg)](#许可与免责声明)

一套**确定性、逐条带出处**的**大六壬**引擎——一台用时间、空间与人事做运算的古代符号状态机——同时以三种形态交付：

- **MCP 服务**（7 个工具）：让任意 AI 智能体（Claude、OpenCode、Cursor、DeepSeek Harness…）能起课、断课；
- **AI 技能**（`SKILL.md` + 39KB 取证规则人设）：告诉模型怎样用、怎样不编造；
- **本地知识库**：21 部古籍/今人著作（25,784 段带物理行号，SQLite FTS5）、《毕法赋》100 法规则引擎、35 个课体判据、1,278 条占例索引。

输出里每一条判断都能落到**书名 + 物理行号**。

---

## 大六壬是什么（一句话版）

**大六壬**是中国传统「三式」（与奇门遁甲、太乙神数并列）之一，汉唐传承的按时占术：以**时间**起盘（月将加时、十二天将），得**四课三传**，依《毕法赋》**100 法**与约 **35 个课体**的明文规则断事，并用数百条历史占例互证。**同一时间必得同一盘**——不是随机抽签，规则与出处都可机读、可审计。

> 本项目是传统文化/研究工具。输出属于传统术数解读，不构成医疗、法律、投资或人生建议。

### 给西方/英文读者的三层说法（README.md 里有完整英文版）

- **硬件**：地心时空坐标系——太阳黄经（二十四节气）＋地球自转（时辰），月将加时成 12×12 天地盘；**同一时刻必得同一盘**，时间戳是「索引」不是「原因」。
- **软件**：荣格「共时性（Synchronicity）」的高分辨率计算版——他在英文版《易经》序言里用的正是这个概念；大六壬把它推到可计算的精度。
- **输出**：一台符号状态机——**四课**＝4 个诊断向量（我方的显性/隐性 × 环境的表层/深层），**三传**＝三阶段时间轴（触发 → 拐点 → 稳态），**十二天将**＝12 种情境原型（贵人=资源/权威、腾蛇=波动、朱雀=放大/传播、六合=结盟、勾陈=摩擦、青龙=势能、天空=空变量、白虎=破坏、太常=常规、玄武=盲区、太阴=暗线、天后=庇护）。
- 一句话：*"You don't have to believe in magic to find it fascinating — it is one of humanity's earliest attempts to turn human dynamics, timing and psychology into a computable architecture."*

---

## 快速开始（60 秒）

```bash
git clone https://github.com/arahanter/daliuren.git
cd daliuren

# 唯一运行依赖：zhconv（+ setuptools，Python≥3.12 venv 需要）
python3 -m pip install -r daliuren-bifa/requirements.txt

# 只给公历时间也能起盘（推算值会明确标注须核对）
python3 daliuren-bifa/duanke.py \
  --when "2026-10-25 19:14" --question "占女儿艺术高考" --category 科名 --compact
```

也可以直接给参数，或贴排盘软件导出的原文：

```bash
python3 daliuren-bifa/duanke.py --day 壬申 --hour 戌 --yuejiang 卯 --category 科名
python3 daliuren-bifa/duanke.py --case daliuren-bifa/cases/anchors/case_20261025_renshen_yikao.txt --category 科名
```

一次调用返回一份 JSON：盘面、课体（含九宗门取传复核）、一百法三层（`hits`/`hints`/`manual`）、**带书名与行号的引证**、同类占例（带三比 `compare`/`can_cite`）、必须遵守的 `warnings`，外加一段可直接贴的 `digest`：

```text
盘面｜壬申日 戌时 月将卯 日空戌亥 课体三奇/元首/天网/干奇/斩关/斩关发用
取传｜九宗门推得：元首（上克下）；与盘面三传一致
命中(3)｜第59法 华盖覆日人昏晦 — 干上神（辰）为日干之墓；初传同为辰；… 第86法 将逢内战所谋危 — 初传乘天后；第88法 干支乘墓各昏迷 — 干支上神皆墓
提示(1)｜第68法 制鬼之位乃良醫
待人工核(7)｜第56、93、96、97、98、99、100 法
引证｜《六壬大全》卷十一 L13946-13950；卷十一 L14431-14443；卷十一 L14466-14471
占例｜占验274（主库，L5350，三比过可引）；占验6（主库，L930，三比过可引）
warnings｜起盘参数中 日 壬申、时 戌、月将 卯、午年、戌月 由公历时间推算（…非排盘软件输出，须核对）／ hints 只作参考，manual 必须人工核…
```

---

## 作为 MCP 服务使用

stdio 为主（也支持 streamable-http），只依赖标准库 + 官方 `mcp` 包。

```bash
python3 -m pip install "mcp>=1.29,<2"           # 只有跑 MCP 服务需要（在 mcp 1.29.x 验证；2.x 暂不支持）
python3 daliuren-bifa/mcp_server/server.py      # stdio（默认）
python3 daliuren-bifa/mcp_server/server.py --check            # 自检，退出码即结论
python3 daliuren-bifa/mcp_server/server.py --print-config --client claude|opencode|dsh
```

**七个工具**

| 工具 | 作用 |
|---|---|
| `duanke` | **一键入口**：盘面＋课体（含九宗门）＋一百法三层＋引证行号＋同类占例（三比）＋`warnings`＋`digest`。可给日干支/占时/月将、`case_text` 排盘原文、或 `when` 公历时间 |
| `paipan` | 只起盘（参数 / 原文 / `when`） |
| `bifa_judge` | 《毕法赋》100 法三层机判：命中 / 提示 / 待人工核 |
| `cite_book` | 21 部书库全文检索（25,784 段），必带书名+行号，单条引文 ≤200 字 |
| `zhanli_find` | 占例索引（1,278 条）按占类/课体/日干支/三传查；给 `rank_*` 时按三比打分并出 `compare`/`can_cite` |
| `keti_lookup` | 课体查询：别名归一、是否已入机判、原文出处、同类占例 |
| `library_status` | 自检与数据版本 |

**资源 / 提示模板**：`daliuren://prompt/v10.3`（39KB 人设全文），分段资源 `…/core`、`…/tables`，prompt `duanke_brief`。

**客户端配置**（具体路径用 `--print-config` 生成，解释器要用**绝对路径**）：

```jsonc
// Claude Desktop / Claude Code
{
  "mcpServers": {
    "daliuren": {
      "command": "/usr/bin/python3",
      "args": ["/abs/path/daliuren/daliuren-bifa/mcp_server/server.py"],
      "env": { "DLR_MCP_ROOT": "/abs/path/daliuren/daliuren-bifa", "PYTHONIOENCODING": "utf-8" }
    }
  }
}
```

```jsonc
// OpenCode: ~/.config/opencode/opencode.json → "mcp"
{
  "mcp": {
    "daliuren": {
      "type": "local", "enabled": true,
      "command": ["/usr/bin/python3", "/abs/path/daliuren/daliuren-bifa/mcp_server/server.py"],
      "env": { "DLR_MCP_ROOT": "/abs/path/daliuren/daliuren-bifa", "PYTHONIOENCODING": "utf-8" }
    }
  }
}
```

---

## 作为 AI 技能使用

[`daliuren-bifa/skill/daliuren-bifa/SKILL.md`](daliuren-bifa/skill/daliuren-bifa/SKILL.md) 是可直接装载的技能（旁边放 39KB 人设）：

```bash
mkdir -p ~/.claude/skills/daliuren-bifa
cp -r daliuren-bifa/skill/daliuren-bifa/. ~/.claude/skills/daliuren-bifa/
# OpenCode: ~/.config/opencode/skills/daliuren-bifa/  •  其它宿主放各自的 skills 目录
```

技能会强制模型：**先跑 `duanke`** 并贴结果（整份 JSON 或 `digest`）；只从 `citations` 引原文（必带书名+行号，≤200 字）；`hits` 可引、`hints` 只作参考、`manual` 必须人工核；查不到就说查不到，绝不编行号。

---

## 里面有什么

| 组件 | 数字 |
|---|---|
| 《毕法赋》规则引擎 | **100 法**：71 auto（命中）/ 23 hint / 6 manual；每条含原文、原注、白话、机判条件与 `machine_note` 范围声明 |
| 课体判据（引擎标签） | **35 个标签**（九宗门 / 结构课体 / 神煞格 / 条件格） |
| 百法 → 原书行号映射 | **100/100**（`data/bifa_lines.json`） |
| 书库 | **21 部**（甲类原典 11 + 乙类今人 10），**25,784 段**带物理行号，SQLite FTS5 |
| 占例索引 | **1,278 条**：汇选 341（主库 234／孤证 52／未定类 55）+ 集应钤 562 + 汇选残案 196 + 断案 179 |
| 占例语料 | **537 条**，21 占类全部已标（未标 0） |
| 测试 / 闸门 | **172** 条单测、**23** 道回归闸门、40 项 MCP 协议探针、9 项提示词核查 |

---

## 凭什么「敢给结论」

- **三层纪律**：只有盘面可直接判定的才算 `hit`；需要占事语境的进 `hint`；需要断课者判断的进 `manual`。提示词禁止把 hint/manual 当结论。
- **无出处不引用**：每条引文必带「书名 + 物理行号」（如《六壬大全》卷十一 L13946-13950）且 ≤200 字；检索不到就写「未检得」，不许编造。
- **占例准入（三比）**：只有课体、三传（尤重初末）、类神三项中**占两项**才可引；一案不得定吉凶；书载三传不全/不符的案不得拿三传凑数。
- **不确定性显式输出**：`warnings` 会明说「未给年月 → 9 条依赖年月的规则降为提示」「九宗门推得三传与盘面不一致，以盘面为准」「该课体未入机判 → 依原文人工核」等。
- **确定性可复现**：同输入同输出（JSON 含规则库/人设 sha256）。

**与历史记载的吻合度（回归基线，不挑数据）**

| 口径 | 结果 |
|---|---|
| 567 课例 课名 vs 书课名 | **85.80 %**（1,148 / 1,338）；**结构可判子集 97.21 %**（940 / 967） |
| 集应钤 720 课语料 | **91.46 %**（760 / 831） |
| 残余漏判 | structural 27 例，逐例核对见 `daliuren-bifa/out/structural_miss_review.md`（多为书内口径差/缺年月占时） |

已知边界一并公开：`out/zero_hit_audit.md`、`out/structural_miss_review.md`、`out/shadow_leishen_v2.md` 等报告随仓库可查。

---

## 仓库结构

```
.
├─ README.md / README.zh-CN.md
├─ LICENSE（MIT，代码）· LICENSE-DATA（CC BY 4.0，文档与数据）· NOTICE.md
├─ 大六壬提示词V10.3.md            ← V10.3 人设/取证规则（39KB）
├─ 提示词存档/                      ← V10.1 / V10.2 / 草稿（历史版本）
├─ daliuren-bifa/                  ← 引擎 + MCP + 技能 + 测试
│  ├─ src/          pan.py · qichuan.py · engine.py · rules.py · keti_vocab.py · solar_time.py
│  ├─ mcp_server/   server.py · core.py · compose.py · tools_pan/cite/zhanli.py
│  ├─ tools/        回归/闸门/构建/抽取脚本 70+
│  ├─ data/         根下的 bifa_rules.json；data/ 里 bifa_lines.json、keti_dep.json…
│  ├─ out/          yin_index.json · zhanli_corpus.jsonl · duan_an_index.json · 各类审计报告
│  ├─ cases/        anchors · huixuan(341) · jiyingqian(562)
│  ├─ library/      index.sqlite(FTS5) · cite.py · build_library.py · meta/
│  ├─ tests/        172 条单测
│  ├─ skill/        daliuren-bifa/SKILL.md + prompts/
│  ├─ docs/         SCHEMA · 校勘说明 · 百法拆解
│  └─ README.md · VERSION.md        ← 工程文档（中文）
└─ 古籍/                           ← 21 部文本（11 原典 + 今人/ 10 种）+ 00–23 号工程报告
```

`daliuren-bifa/..` 即数据根：引擎默认到 `../古籍` 与 `../大六壬提示词V10.3.md` 找语料，当前布局开箱即用（挪动可设 `DLR_BOOKS`）。

---

## 回归与质量闸门

```bash
cd daliuren-bifa
python3 -m unittest discover -s tests -t .     # 172 条
python3 tools/gates.py                         # 23 道（退出码即结论）
python3 tools/verify_prompt.py                 # 9 项提示词核查
```

闸门冻结了实测基线（课名/课级吻合率、索引分级数、断语质量分布、提示词↔工具一致、CLI≡库函数、技能副本哈希、文档数字）。发 PR 前请先跑。

---

## 语料来源与合理使用

- **古籍原典**（《六壬大全》《大六壬指南》《大六壬心镜》《六壬断案》《六壬粹言》《大六壬说约》《壬学琐记》《一字诀玉连环》《大六壬苗公射覆鬼撮脚》《大六壬集应钤》《壬占汇选》）为公版作品。本库的全文为 OCR 转录（来自公开数字资源），**讹字照录、不静默改字**，引文一律带物理行号便于回查。
- **今人著作**（`古籍/今人/`，北海闲人 10 种）版权归原作者所有，**仅作非商业研究与学习**，单列证据层（`[C]`，不得作原典依据）；如权利人要求，会应请求即时移除（开 issue 即可）。
- 本项目生成的索引/规则库/抽取语料取 **CC BY 4.0**；代码取 **MIT**。详见 `LICENSE`、`LICENSE-DATA`、`NOTICE.md`。

---

## 路线与已知边界

- 32 个课体名尚未入机判（多为罕见名或书内标签 alias 级）——提示词要求标「依原文人工核」，不硬断。
- 已公开的边界：720 课中 37 课无法重建盘；151 条占例文本因页面切断止于半句等。
- 计划：神煞表扩充（《指南》卷五）、余下占类类神定义、OCR 规范化检索、截断断语跨页拼接、人工评分的「灵验性回测」工作表（`out/huice_worksheet.md`）。

---

## 许可与免责声明

- **代码**：MIT（见 [`LICENSE`](LICENSE)）；**文档与生成数据**：CC BY 4.0（见 [`LICENSE-DATA`](LICENSE-DATA)）；**第三方原文**：见 [`NOTICE.md`](NOTICE.md)。
- **免责**：本项目是传统文化/研究工具，输出为传统术数解读，**不得**作为医疗、法律、金融、心理或人生决策依据。
