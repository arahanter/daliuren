# Da Liu Ren (大六壬) · MCP Server & AI Skill

**English** | [简体中文](README.zh-CN.md)

[![python](https://img.shields.io/badge/python-%E2%89%A5%203.10-blue.svg)](https://www.python.org/)
[![tests](https://img.shields.io/badge/tests-172%20passing-brightgreen.svg)](#regression--quality-gates)
[![gates](https://img.shields.io/badge/regression%20gates-23%2F23-brightgreen.svg)](#regression--quality-gates)
[![license](https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY%204.0-lightgrey.svg)](#license)

A deterministic, citation-grounded **Da Liu Ren (大六壬)** engine — an ancient symbolic state machine for time, space and human affairs — that ships as

- an **MCP server** (7 tools) so any AI agent (Claude, OpenCode, Cursor, DeepSeek Harness, …) can cast and read a chart,
- an **AI skill** (`SKILL.md` + a 39 KB rule-of-evidence prompt) that tells the model exactly how to use it without hallucinating, and
- a **local knowledge base**: 21 classical & modern Chinese texts (25,784 line-numbered passages, SQLite FTS5), a 100-rule *Bi Fa Fu* rule engine, 35 chart-pattern detectors and a 1,278-case precedent index.

Every claim produced with this tool is traceable to a **book name + physical line number**.

---

## What is Da Liu Ren (大六壬)?

Ask most educated Westerners about Chinese divination and they will name the **I Ching**. **Da Liu Ren** (大六壬; pinyin *Dà Liù Rén*; literally *"Great Six Ren"*; older romanization *Ta Liu Jen*) is its lesser-known — and far more granular — sibling: the system that sat at the top of the practical hierarchy in imperial China, where it was known as the **"King of Human Affairs" (人事之王)**. It was used not by fortune-tellers at fairs but by court advisers and military strategists for risk assessment and timing.

If you strip away a thousand years of poetic metaphor, it does not look like fortune-telling at all. It looks like an **ancient symbolic state machine** built on two layers:

### The hardware — a geocentric space-time coordinate system

Unlike coin-tossing or tarot draws, which lean on random entropy, Da Liu Ren anchors every chart in **exact physical parameters**: the Sun's ecliptic longitude (the 24 solar terms) and the Earth's rotation (the exact hour of the question). A 12×12 heaven/earth matrix is constructed — the "month general" (月将) placed over the hour branch — and a 12-fold field of "generals" is assigned across it. Nothing about the cast is stochastic: **the same moment in time always produces the same chart.** The timestamp is not a cause; it is an *index* — a coordinate system for the moment when your question was asked.

### The software — what Carl Jung called Synchronicity, at high resolution

Carl Jung proposed that events sharing a moment in time carry a shared structural signature — an *acausal connecting principle* — and he used exactly this idea in his famous commentary on the *I Ching*. Da Liu Ren takes that intuition and pushes it to an extreme computational resolution. It doesn't "predict the future" by magic; it renders the **hidden geometry of a situation** — the variables, the latent motives, the resistances, and the timing.

Each cast yields a compact, structured readout:

| Layer | Classical term | Modern reading |
|---|---|---|
| **Four diagnostic vectors** | 四课 (*sì kè*) | a 2×2 matrix: the questioner's explicit state and hidden/shadow state, and the environment's (or counterparty's) surface reaction and deeper structural root |
| **Three-phase timeline** | 三传 (*sān chuán*) | state transition: **Trigger → Inflection point → Equilibrium** — what initiates the chain reaction, where friction and escalation occur, and how the system settles |
| **Twelve situational archetypes** | 十二天将 (*shí'èr tiānjiàng*) | twelve "operational modes" laid over the matrix — e.g. *Patron* (authority, core resource), *Volatility* (anxiety, noise), *Amplifier* (communication, publicity), *Alliance* (coalition, contract), *Friction* (bottleneck, deadlock), *Momentum* (growth asset), *Hollow Variable* (hype, unbacked promise), *Disruption* (acute risk), *Maintenance* (routine), *Blind Spot* (opacity, hidden loss), *Stealth* (backchannel), *Sanctuary* (support, buffer) |

### The rulebook — an explicit, auditable corpus

The chart is then matched against a written corpus of rules — most famously the **100 rules of the *Bi Fa Fu*** (《毕法赋》, Song dynasty) and **~35 named chart patterns (课体)** — each with its original text, commentary and dialectical conditions. In this repository that corpus is machine-readable, so every conclusion can be **traced to a book and a physical line number** and checked by anyone.

> You don't have to believe in magic to find this fascinating. At its core, Da Liu Ren is one of humanity's earliest attempts to turn the messy chaos of human dynamics, timing and psychology into a **computable architecture** — and this project makes that architecture legible to machines and auditable by people.

**Common questions**

- *"Isn't this just pseudoscience / the Barnum effect?"* Fair — and it absolutely applies to vague horoscopes. But the Barnum effect lives on flattering statements that are true for everyone; a Da Liu Ren chart forces sharp, testable structural claims ("the real resistance is internal, not external", "the momentum peaks now and decays after the turning point"). This project does **not** ask anyone to treat it as physics: it exposes the rules and sources so that it can be used as a **structured heuristic model** — a disciplined way to surface blind spots in complex decisions.
- *"How could the Sun's position possibly affect my business deal?"* It doesn't — and anyone claiming mystical rays are hitting your contract is missing the point. The timestamp is an **index, not a cause**; a clock doesn't make the train arrive, it tells you when things meet.
- *"If it works so well, why don't Wall Street or Google use it?"* Modern quants optimize for data-rich environments with millions of samples. Da Liu Ren was built for **data-poor, high-uncertainty** environments — politics, negotiations, crises — where there is no clean spreadsheet. Different tools for different kinds of fog.

> This is research / cultural-heritage software. Its output is a traditional divination reading, not medical, legal, financial or life advice.

---

## Quick start (60 seconds)

```bash
git clone https://github.com/arahanter/daliuren.git
cd daliuren

# The only runtime dependency is zhconv (+ setuptools for Python ≥3.12 venvs)
python3 -m pip install -r daliuren-bifa/requirements.txt

# Cast from a date & time (everything else is optional)
python3 daliuren-bifa/duanke.py \
  --when "2026-10-25 19:14" --question "占女儿艺术高考" --category 科名 --compact
```

You can also pass the chart directly, or paste a chart text exported from any 大六壬 app:

```bash
python3 daliuren-bifa/duanke.py --day 壬申 --hour 戌 --yuejiang 卯 --category 科名
python3 daliuren-bifa/duanke.py --case daliuren-bifa/cases/anchors/case_20261025_renshen_yikao.txt --category 科名
```

A single call returns one JSON object — plate, chart patterns, rule hits/hints, citations with line numbers, precedent cases with a three-way comparison, and mandatory `warnings` — plus a `digest` ready to be pasted into a chat:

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

*(The text is Chinese because the sources and the art are in Chinese; the JSON keys are English-readable, and `digest` is meant for the agent to restate in the user's language.)*

---

## Use it as an MCP server

The server speaks MCP over **stdio** (and optionally streamable HTTP) using only the Python standard library + the official `mcp` package.

```bash
python3 -m pip install "mcp>=1.29,<2"           # required for the MCP server only (tested on mcp 1.29.x; mcp 2.x not yet supported)
python3 daliuren-bifa/mcp_server/server.py      # stdio (default)
python3 daliuren-bifa/mcp_server/server.py --check          # self-test, exit code = verdict
python3 daliuren-bifa/mcp_server/server.py --print-config --client claude|opencode|dsh
```

**7 tools**

| tool | what it does |
|---|---|
| `duanke` | **One-shot entry point**: plate + chart patterns (incl. 九宗门 derivation check) + 100-rule three-layer result + citations (book + line numbers) + precedent cases with three-way comparison + `warnings` + `digest`. It accepts `day_gz/hour_zhi/yuejiang` or `case_text` or `when` (a civil timestamp). |
| `paipan` | Cast a chart only (parameters, pasted chart text, or `when`). |
| `bifa_judge` | The 100 *Bi Fa Fu* rules → three layers: **hit** / **hint** / **manual**. |
| `cite_book` | Full-text search over the 21-book library (25,784 passages); always returns book + line numbers and caps quotes at 200 characters. |
| `zhanli_find` | Precedent index (1,278 rows) by category / chart pattern / day / transmissions; with `rank_*` params it scores relevance and returns the three-way comparison (`compare`, `can_cite`). |
| `keti_lookup` | Chart-pattern lookup: alias normalization, whether it is machine-implemented, source citation, same-pattern cases. |
| `library_status` | Self-check: mode, book counts, hashes, index sizes. |

**Resources / prompt**: `daliuren://prompt/v10.3` (the full 39 KB prompt), plus split resources `…/core` (everyday rules) and `…/tables` (ch. 5 pattern tables), and prompt template `duanke_brief`.

**Client configuration** (get exact paths from `--print-config`, use an **absolute** python path):

```jsonc
// Claude Desktop / Claude Code: ~/.claude/claude_desktop_config.json (or ~/.claude.json)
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
// OpenCode: ~/.config/opencode/opencode.json  →  "mcp"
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

The server's own usage instructions tell the model to call `duanke` first, then cite only what `citations` returned.

---

## Use it as an AI skill

[`daliuren-bifa/skill/daliuren-bifa/SKILL.md`](daliuren-bifa/skill/daliuren-bifa/SKILL.md) is a ready-made agent skill (with the 39 KB prompt next to it) for hosts that load skills from a directory:

```bash
mkdir -p ~/.claude/skills/daliuren-bifa
cp -r daliuren-bifa/skill/daliuren-bifa/. ~/.claude/skills/daliuren-bifa/
# OpenCode: ~/.config/opencode/skills/daliuren-bifa/   •  other hosts: their own skills folder
```

The skill tells the model: **always run `duanke` first** (MCP tool or `python3 duanke.py`), paste the result (or its `digest`), quote only from `citations` with book + line numbers, treat `hits` as usable, `hints` as reference only, `manual` as pending human review — and to say "not found" rather than invent a line number.

---

## What's inside

| Component | Numbers |
|---|---|
| *Bi Fa Fu* rule engine (《毕法赋》) | **100 rules** — 71 auto (hit), 23 hint, 6 manual; each with original text, annotation, plain reading, machine condition & `machine_note` scope warning |
| Chart-pattern detectors (课体) | **35 labels** (9-school derivation, structural patterns, gods & spirits, conditioned patterns) |
| Rule → source line map | **100/100** rules mapped to 《六壬大全》 physical line numbers (`data/bifa_lines.json`) |
| Text library | **21 books** (11 classical originals + 10 modern commentaries), **25,784** line-numbered passages, SQLite FTS5 |
| Precedent index | **1,278 cases** — 341 real-dated *Ren Zhan Hui Xuan* cases (234 main / 52 isolated / 55 unclassified), 562 *Ji Ying Qian* reconstructions, 196 residual Hui Xuan cases, 179 *Liu Ren Duan An* (Shao Yanhe) cases |
| Case corpus | **537** excerpted case records, all categorized across the 21 divination classes (占类) |
| Tests / gates | **172** unit tests, **23** regression gates, 40-item MCP protocol probe, 9 prompt checks |

---

## Why you can trust the answers

This is the part most "AI + divination" projects skip. The engine enforces:

- **Three-layer honesty.** A rule is reported as `hit` only if its condition is objectively satisfied by the chart; rules needing the question's context go to `hint`; rules needing the diviner's judgement go to `manual`. The prompt forbids promoting `hint`/`manual` to conclusions.
- **Citations or it didn't happen.** Every quote must carry `book + physical line number` (e.g. 《六壬大全》卷十一 L13946-13950) and at most 200 characters. A quote that cannot be found is reported as "not found", never fabricated.
- **Admissibility of precedents.** A precedent may be cited only when at least **2 of 3** comparisons match — chart pattern, transmissions (especially first/last), significator — and a lone precedent may never decide the reading. Cases whose book text is missing transmissions are explicitly marked as not usable for the transmission comparison.
- **Uncertainty is a first-class output.** `warnings` lists things like: "year/month were not supplied — the 9 month/year-dependent rules were downgraded to hints", "the 9-school derivation disagrees with the pasted chart — the chart prevails", "this chart pattern is not machine-implemented — verify manually against the primary text".
- **Deterministic & reproducible.** Same inputs → byte-identical JSON; the output carries `vintage` hashes of the rule base and the prompt.

**Measured agreement with the historical record** (regression suite, no cherry-picking):

| Benchmark | Result |
|---|---|
| 567 historical cases — chart-pattern names vs. book labels | **85.80 %** (1,148 / 1,338) — and **97.21 %** (940 / 967) on the structurally decidable subset |
| 720-lesson *Ji Ying Qian* corpus | **91.46 %** (760 / 831) |
| Residual misses | 27 structurally-classified misses — audited case by case in `daliuren-bifa/out/structural_miss_review.md`; most are naming differences where the book's own labels differ from the classic's criteria (`alias`), or need data the book omits (year/month/hour) |

Known boundaries are printed, not hidden — see [`已有边界` in the prompt] and `daliuren-bifa/out/` reports (`zero_hit_audit.md`, `structural_miss_review.md`, `shadow_leishen_v2.md`).

---

## Repository layout

```
.
├─ README.md / README.zh-CN.md     ← you are here
├─ LICENSE (MIT, code) · LICENSE-DATA (CC BY 4.0, docs & data) · NOTICE.md
├─ 大六壬提示词V10.3.md            ← the V10.3 rule-of-evidence prompt (39 KB)
├─ 提示词存档/                      ← earlier prompt versions (V10.1 / V10.2 / draft)
├─ daliuren-bifa/                  ← the engine + MCP server + skill + tests
│  ├─ src/          pan.py · qichuan.py · engine.py · rules.py · keti_vocab.py · solar_time.py
│  ├─ mcp_server/   server.py · core.py · compose.py · tools_pan/cite/zhanli.py
│  ├─ tools/        regressions, gates, builders, extractors (70+ scripts)
│  ├─ data/         bifa_rules.json (at repo sub-root) · bifa_lines.json · keti_dep.json …
│  ├─ out/          yin_index.json · zhanli_corpus.jsonl · duan_an_index.json · audit reports
│  ├─ cases/        anchors · huixuan (341) · jiyingqian (562)
│  ├─ library/      index.sqlite (FTS5) · cite.py · build_library.py · meta/
│  ├─ tests/        172 unit tests
│  ├─ skill/        daliuren-bifa/SKILL.md + prompts/
│  ├─ docs/         SCHEMA · collation notes · pattern catalog
│  └─ README.md · VERSION.md        ← engineering documentation (Chinese)
└─ 古籍/                           ← 21 texts (11 classical originals + 今人/ 10 commentaries) + 00–23 engineering reports
```

`daliuren-bifa/..` is the data root: the engine finds `../古籍` and `../大六壬提示词V10.3.md` automatically, so the layout works out of the box. Override with `DLR_BOOKS=/path/to/古籍` if you move the texts.

---

## Regression & quality gates

```bash
cd daliuren-bifa
python3 -m unittest discover -s tests -t .     # 172 tests
python3 tools/gates.py                         # 23 regression gates (exit code = verdict)
python3 tools/verify_prompt.py                 # 9 prompt-consistency checks
```

The gates freeze the measured baselines (name agreement, case-level agreement, index class counts, evidence-quality distributions, prompt ↔ tool consistency, CLI ≡ library equivalence, skill copy hashes, document numbers). Please run them before opening a PR.

---

## Data sources, provenance & fair use

- **Classical texts** (《六壬大全》《大六壬指南》《大六壬心镜》《六壬断案》《六壬粹言》《大六壬说约》《壬学琐记》《一字诀玉连环》《大六壬苗公射覆鬼撮脚》《大六壬集应钤》《壬占汇选》) are public-domain works. The full texts here are OCR transcriptions (from public digital sources) — OCR errors exist and are **not silently corrected**; citations keep physical line numbers so anyone can check the source.
- **Modern commentaries** under `古籍/今人/` (10 titles by 北海闲人) remain the property of their author. They are included **for non-commercial research and study only**, are tagged as a separate evidence tier (`[C]`, never usable as a primary citation), and will be removed promptly on request by the rights holder (open an issue).
- The generated data (indexes, rule base, extracted cases, audits) is released under **CC BY 4.0**; the code under **MIT**. See `LICENSE`, `LICENSE-DATA`, `NOTICE.md`.

---

## Roadmap & known boundaries

- 32 chart-pattern names are not yet machine-implemented (mostly rare or `alias`-level names) — the prompt tells the model to mark them "manual check against primary text".
- Known accuracy boundaries are documented: 34 pattern names unimplemented in the book corpus, 37 of 720 lessons lack a rebuildable chart, 151 case records end mid-sentence due to page cuts, etc.
- Next planned work: full spirit-table (神煞) expansion from 《指南》卷五, significator (类神) definitions for the remaining divination classes, OCR normalisation for search, cross-page stitching of truncated case texts, and a human-scored "did the classical forecast hold?" worksheet (`out/huice_worksheet.md`).

---

## License & disclaimer

- **Code**: MIT — see [`LICENSE`](LICENSE).
- **Documentation & generated data**: CC BY 4.0 — see [`LICENSE-DATA`](LICENSE-DATA).
- **Third-party source texts**: see [`NOTICE.md`](NOTICE.md).
- **Disclaimer**: this software is a cultural-heritage / research tool for the classical *Da Liu Ren* divination system. Its outputs are traditional interpretations and **must not** be used as medical, legal, financial, psychological or life advice.
