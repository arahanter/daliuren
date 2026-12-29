---
name: daliuren-bifa
description: 大六壬断课：V10.3 人设 + 《毕法赋》一百法机判 + 古籍书库引证 + 占类占例引证。**断课前必须先跑一键入口 `python duanke.py`（或 MCP 工具 `duanke`）并把返回结果（整份 JSON 或其中的 `digest` 摘要）贴出**，再按「命中／提示／待人工核」三层取用。当用户发来六壬排盘（易兑「袖中金」横排版，或任意含干支/四课/三传/月将的课盘）、给出占事与年命、只给公历时间（可用 `--when` 推算起盘），或要求「按大六壬 V10.3／毕法赋／九宗圭臬断一课」「这一课命中毕法哪几条」「查某条毕法的原文出处」「找个同类占例」时使用。一律带书名与行号，禁止编造原文，禁止以记忆替代工具结果。
---

# 大六壬断课（V10.3 人设 + 毕法机判 + 书库与占例引证）

## 何时使用

- 用户贴六壬排盘（含 `干支：`、`四课：`、`三传：`、`十二天盘支：`、`月将：` 等行）；
- 用户说「按大六壬 V10.3 / 九宗圭臬 / 毕法赋断一课」；
- 用户问「这一课命中毕法哪几条」「第 23 法原文是什么」；
- 用户问「有没有同类占例」「这条断语的出处」；
- 用户只问规则库/书库用法，不必跑盘，直接查 `docs\` 与 `library\cite.py`。

## 第零步：一键入口（强制，先跑再断）

拿到排盘、占事与年命后，**第一步不是人脑审盘，而是跑一键入口并把 JSON 贴出来**：

```powershell
cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"
python duanke.py --case out\pan_20261025_2130.txt --question "占女儿艺术高考" --category 科名 --out out\duanke.json
```

或用 MCP 工具 `duanke`（参数同名 `case_text` / `question` / `category`）。也可直接给参数：`--day 壬申 --hour 戌 --yuejiang 卯 --year 午 --month 戌 --benming 戊子 --xingnian 甲子`。

它一次给出：盘面（四课/三传/天将/遁干/六亲/空亡）、课体标签、一百法三层（`hits`/`hints`/`manual`）、每条命中的**原文书名＋行号**、同类占例（已分级）、以及必须遵守的 `warnings`。

- 后续凡涉及机判、引文、占例，**一律以该 JSON 为准**，不得用记忆替代工具结果。
- 回复里贴整份 JSON 或其中的 `digest`（同一份结果的短摘要：盘面/取传/三层机判/引证/占例/warnings）都算贴了结果；`digest` 省 token。
- `warnings` 必须逐条在输出里落实（推定年月降级、`trio_verify=diff` 不得凑三比、非主库须声明等）。
- `keti.quchuan` 是九宗门取传与复核（`match=false` 时会进 warnings，须说明取传差异）；`zhanli.cases` 的 `compare`/`can_cite` 是算好的三比（占两项才 `can_cite=true`）。
- 只给公历时间（如「今天下午三点占…」）时：`python duanke.py --when "2026-10-25 19:14" --question "…" --category 科名`——推算日干支/时支/月将/月建/年支，**非排盘软件、须核对**，warnings 会写明。
- 既没排盘也没给时间：只能请用户提供排盘文本或「年月日时＋钟点」，**不得自造四课三传**。
- 跑不起来（无 Python／沙箱起不来）：**在回复开头声明「未跑一键入口」**，之后每处判断标「人工核」，不得假装跑过。

## 第一步：加载人设（按优先级）

1. `G:\Opencodeworkspace\deepseek\大六壬提示词V10.3.md` ← 现行定稿（四级信源、课体判据表、第八章占类引证、十条铁律）
2. `C:\Users\Administrator\Documents\大六壬提示词V10.3.md`（生效副本）或本技能自带副本 `prompts\大六壬提示词V10.3.md`
3. `C:\Users\Administrator\Documents\大六壬提示词V10.2.md` ← 旧版兜底（V10.3 三份都读不到时）
4. 全都读不到：用本技能「断课骨架」+ 引用铁律，并在回复开头明说「人设文件不可达，本次按内置原则断」。

严格照人设执行：角色口吻、审盘步骤、九宗门取传核对、输出结构、风格、引用铁律。**人设与本文冲突时，以人设为先，但本文的「引用铁律」「已知边界」不得违反。**

## 第二步：审盘、存盘、跑规则库

规则库与书库根目录：

```
G:\Opencodeworkspace\deepseek\daliuren-bifa
```

1. 把用户给的排盘**原样**写入 `out\pan_<日期时间>.txt`（UTF-8，不改干支、不重排）。
2. 年命/行年若原文给出，优先在文本末尾加 `年命：壬戌`；也可用参数：
   ```powershell
   cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"
   python bifa_check.py out\pan_20261025_2130.txt --benming 壬戌 --xingnian 丙寅 --event "占事原文"
   ```
3. 读输出：盘面校验提示（四课/天将/三传不符 → 要求用户核对重发，**不得猜测继续**）；三层结果；需要结构化加 `--json`，要过程加 `--explain`。

## 第三步：毕法三层取用（硬规则）

- **命中**（judge=auto）：逐条结合占事取舍。相关者写入辨证并注明「第X法」，引 `original`／`annotation`／`plain`；无关者略去，不硬套。
- **提示**（judge=hint）：只作参考，须说明「是否成格待人工确认」。
- **待人工核**（judge=manual 或缺年命）：按占事、年命、太岁、身份补断；不得把人工判断写成规则库原文。
- 每条规则的 `machine_note` 写明了只判主格、哪些子格未做——引用时不得把主格当成全部古法。

## 第四步：引证（原文与占例，必带行号）

查原文（书库 21 种，逐段带物理行号）：

```powershell
python library\cite.py 涉害 --book 六壬大全 --top 10
python library\cite.py 朽木 --json
```

引证格式与禁令：

- 一律写「《书名》卷X（L物理行号）：原文……」，**不写行号视为无出处**；`cite.py` 返回的 tier `[A]` 为原典、`[C]` 为今人（今人不得作典籍依据，除非用户明确授权）。
- `duanke` 的 `citations` 走预建《六壬大全》法号→行号表（`data\bifa_lines.json`，100/100 法，`source=bifa_lines`），连底本异文的法条也有行号；仍以返回为准。
- 只可引检索到的字句；检索不到就说「书库未见」，不得凭记忆补原文、补卷次、补古例干支。
- 断语被分页切断者，引文末标「（原文至此）」。

占类引证（人设第八章，四步）：

1. 定占类（21 类：疾病/求财/官讼/科名/婚姻/田宅/行人/出行/天时/兵战/官爵/盗贼/胎产/逃亡/射覆/寻人/终身/流年/来意/谒见/占梦）；原书未标事由者不作主库。
2. 取案：优先 `cases\huixuan\` 的 **341 例真年月盘**（`out\huixuan_index.json`，年月日时将俱全），1～3 条，事由明确、断语完整（≥30 字且含因果语）。
3. 三比：比课体、比三传（尤重初末）、比类神与天将（类神定义见人设第八章）。**占两项即可引**；只占一项标「孤证，可述不可断」；三项全无写「已查 N 条，三比俱不合」。
4. 禁：一案定吉凶、改写断语当本课结论、以占例补古法定义。

## 已知边界（必须主动说明，不许装作没有）

| 边界 | 事实 | 应答方式 |
|---|---|---|
| 第10法朽木难雕 | 正格＝斫轮（初传卯临申/戌）＋卯空；**庚上卯空而初传非卯不算**（占验500 邵彦和自云「徒有斫轮虚名」） | 不成格时只可作「象」提一句，不得写「命中第10法」 |
| 课体机判 | 567 课例名义命中 85.80%（1148/1338）、课级全中 382；引擎 35 标签；未入机判 32 名；`structural` 漏 8 名 27 例，经核对多为书内口径差（见 `out\structural_miss_review.md`） | 未入机判者一律写「依原文人工核」，不追命中率 |
| 书有讹字 | 集应钤 4035、汇选 2039 处 OCR 讹符（汉字率 73–82%） | 引文可疑时标注「底本 OCR 疑误」 |
| 推定参数 | `cases\jiyingqian\` 562 课的年、月、占时、月将为推定值，9 条依赖年月的规则在此类盘上降为提示 | 引此类课例必须注明「年月系推定」 |
| 占例覆盖 | 341 例：书载三传全同 69／不符 9／不全 190（对上 173）／未载 73 | 未载或不全者注明「不可机器复核」 |
| 排盘文本缺年 | 干支行没写年时按子年（甲子）推定，依赖年月的 9 条规则自动降为提示 | warnings 已写明「推定」，不得当命中引 |
| `--when` 公历起盘 | 由太阳黄经推算节气/中气（约 ±15 分钟）；23:00 起算子时换日；钟点可只写小时（「19点」按 19:00） | 交节前后 ±1 天必须与排盘软件核对；warnings 已注明；已显式给的参数优先、when 只补空缺 |
| 类神覆盖 | 现行口径（v1）只有 6 个占类（求财/疾病/官讼/科名/婚姻/行人）定义了类神；另有影子字段 `leishen_v2`（官爵/谒见/出行/田宅/婚姻，据《说约·类神说》）**未启用** | 未定义类神的占类不得硬造类神；`leishen_v2` 只作评估，不得当依据 |
| 沙箱会话 shell | workspace-write 模式前台 `pwsh` 会 `0xC0000142`（DLL 初始化失败，命令未执行） | 换 danger-full-access 会话，或该条命令加 `run_in_background`；别据此断定工具链坏了 |

## 断课骨架（人设不可达时兜底）

1. 审盘：四课（下神在前、上神在后）、三传、天地盘、天将、遁干、旬空；矛盾即停。
2. 取传：以软件三传为准，反推九宗门；不合如实报告。
3. 毕法：跑规则库，三层取用。
4. 占类引证：按第八章四步，宁缺勿凑。
5. 辨证：课体格局（结构/能量/时空）、用神、三传动静、人我状态、神将象意、风险机遇、博弈天平。
6. 裁断：结论、应期、趋吉避凶三策；古例只按铁律表述，不编干支。

## 排盘必需行（速查）

```
干支：丙午年 戊戌月 丙寅日 戊戌时
日空：戌亥　时空：辰巳
月将：辰
三传天将：龙, 后, 龙
三传遁干：丙, 壬, 丙
三传：寅, 申, 寅
四课天将：朱, 常, 后, 龙
四课：丙亥, 亥巳, 寅申, 申寅
十二天将 / 十二遁干 / 十二天盘支 / 十二地盘支
年命：壬戌        ← 可选，或用 --benming
```

## 参考文件

- 规则库总说明：`README.md`　｜　规则编写规范：`docs\SCHEMA.md`
- 百法拆解：`docs\毕法赋百法拆解.md`　｜　校勘：`docs\校勘说明.md`
- 书库与检索：`library\README.md`、`library\cite.py`
- 课例数据说明（推定参数）：`..\古籍\08-课例数据说明.md`
- 占类引证检验：`..\古籍\10-占类引证流程检验.md`

## 本机（Windows）注意事项

- 用 `python`，**不要用 `python3`**（Store 占位符）。
- 脚本已固定 UTF-8 输出；换机若报 `UnicodeEncodeError`，先设 `$env:PYTHONIOENCODING="utf-8"`。
- 命令分隔用 `;`（PowerShell）。
- 书库路径默认 `<仓库>\..\古籍`，可用 `$env:DLR_BOOKS` 覆盖。

## 自检

```powershell
cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"
python bifa_check.py --selftest          # 5 课：4 正例 + 1 反例（占验500 不得命中第10法）
python -m unittest discover -s tests -t .   # 172 条
python tools\gates.py                    # 23 道，约 8 秒
python tools\verify_prompt.py            # 提示词核查（gates G20 已含）
python tools\mcp_probe.py                # MCP 协议 40 项（需要 mcp 包；没装会提示）
python tools\build_bifa_lines.py --check # 百法行号映射 100/100
```

## MCP 形态（可选）

同一套能力另可当工具服务用：`python mcp_server\server.py`（stdio）或 `--print-config` 打配置片段。
七工具：`duanke`／`paipan`／`bifa_judge`／`cite_book`／`keti_lookup`／`zhanli_find`／`library_status`，
另资源 `daliuren://prompt/v10.3`、prompt `duanke_brief`。独立包 `..\dist\daliuren-mcp`，
说明见包内 `README-MCP.md` 与 `..\古籍\21-MCP服务交付与验收.md`。

**工具可见即优先，与宿主无关**：若本轮工具表里有 daliuren 的 MCP 工具（DSH 里叫 `mcp__daliuren__*`，OpenCode 等宿主命名不同），
首选 `duanke`（一键入口）、`library_status`（连通自检），其余五个按需补查；看不到工具就退回 `python duanke.py`。
两者结果同源（同一份 `mcp_server\compose.py`），以工具返回为准。
接入某客户端：`python mcp_server\server.py --print-config --client dsh|opencode|claude` 会打出对应配置片段。
本机现状：DSH desktop、OpenCode（`~/.config/opencode/opencode.json` 的 `mcp.daliuren`）已接；dsh headless/web 未接。
另有人设分段资源 `daliuren://prompt/v10.3/core`（常读核）与 `…/tables`（第五章判据表，按需读）。

不符或报错：如实告知用户，退回「只述大意、注明未核原文」的引用模式，不要假装跑过。
