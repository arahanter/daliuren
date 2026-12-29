# 大六壬《毕法赋》规则库

面向 **大六壬提示词 V10.3（九宗圭臬·正本·定稿）** 的本地规则库（V10.2 已被取代，第四章第六步接口不变）：读取「易兑·袖中金」横排版排盘文本，
自动匹配《毕法赋》一百法，输出 **命中 / 提示 / 待人工核** 三层结果，供断课 AI 引入辨证与断语。

- 规则库：`bifa_rules.json`（100 法齐全；机判 71 条 auto、23 条 hint、6 条 manual，含原文、白话、原注摘录、机判条件）
- 主程序：`bifa_check.py`（纯标准库，无需安装依赖）
- 规则编写规范：[`docs/SCHEMA.md`](docs/SCHEMA.md)
- 底本校勘：[`docs/校勘说明.md`](docs/校勘说明.md)
- 现行人设：`..\大六壬提示词V10.3.md`（定稿；生效副本 `C:\Users\Administrator\Documents\大六壬提示词V10.3.md`，技能副本 `.agents\skills\daliuren-bifa\prompts\`）
- V10.2 接入说明：[`docs/V10.2接入说明.md`](docs/V10.2接入说明.md)
- 百法拆解：[`docs/毕法赋百法拆解.md`](docs/毕法赋百法拆解.md)（由规则库生成）

## 快速开始

### 一键入口（推荐先跑这个）

```bash
cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"

# 给排盘文本 + 占事 + 占类，一次拿到：盘面 / 课体 / 100 法三层 / 引文行号 / 同类占例 / 纪律警告
python duanke.py --case 排盘.txt --question "占女儿艺术高考" --category 科名 --out out/duanke.json

# 也可以直接给参数（无需排盘文件；年、月缺省会标「推定」并自动降级 9 条依赖规则）
python duanke.py --day 壬申 --hour 戌 --yuejiang 卯 --year 午 --month 戌 --benming 戊子 --xingnian 甲子

# 只给公历时间：推算日干支/时支/月将/月建/年支（**推算值，非排盘软件，须核对**）
python duanke.py --when "2026-10-25 19:14" --question "占女儿艺术高考" --category 科名
`
返回里另有 digest（可直接贴的短摘要）、keti.quchuan（九宗门取传与复核）、
zhanli.cases[].compare/can_cite（三比自动比对）。``
MCP 客户端里对应工具名 `duanke`。CLI 与 MCP 共用同一份 `mcp_server/compose.py`，
并有闸门 G23 守着「CLI 与库函数逐字段一致」，所以不会出现两套结果。

### 单件工具

```bash
cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"

# 断一课（把排盘文本存成 txt，格式同 cases/ 下样例）
python bifa_check.py cases/case_20261019_bingyin.txt

# 年命/行年单独给出时，可用参数传入（也可写进排盘文本「年命：壬戌」）
python bifa_check.py cases/case_20261014_xinyou.txt --benming 壬戌 --xingnian 丙寅

# JSON 输出（便于程序或 AI 解析）
python bifa_check.py 排盘.txt --json --out out/result.json

# 规则库自检（标准两课）
python bifa_check.py --selftest
```

### 自检与回归闸门

改过规则、课体判据或抽课工具后，跑下面两条就够（Windows）：

```powershell
# 一键：装依赖 → 172 条单元测试 → 23 道回归闸门（退出码即结论）
powershell -ExecutionPolicy Bypass -File setup.ps1

# 只跑闸门（约 8 秒），看哪一项退步
python tools\gates.py

# 只核提示词（9 项：定稿态/数字/引文/名单/工具/占类/陈旧串/副本/闸门）
python tools\verify_prompt.py
```

闸门基线（2026-12-26 实测，只准持平或变好）：

| 口径 | 指标 | 基线 |
|---|---|---|
| 课例 567 | 解析失败 / 三传不符 / 规则异常 | 0 / 0 / 0 |
| 课例 567 | 课级差异率 | ≤ 30.9%（当前 30.29%） |
| 课例 567 | 名义命中率 | ≥ 85.8%（当前 85.80%） |
| 课例 567 | 课级全中 | ≥ 382 |
| 集应钤 720 课 | 课名命中率（全量名相） | ≥ 91.4%（当前 91.46%，分母已含八专新解锁 28 课） |
| 集应钤 720 课 | 无盘 / 多解 | ≤ 37 / ≤ 3 |
| 书库 | 入库书数 | 21 本 |
| 课例来源 | 562 重建课例带「推定」标注 / 易兑课例不带 | 全部合规 |
| 推定依赖 | 9 条 auto 规则清单与审计一致 | 一致 |
| 汇选真盘 | 341 例（年月日时将全为原文），书三传核对一致率 | ≥ 85%（现 88.5%） |
| 占类索引 | 汇选 341（主库 234／孤证 52／未定类 55）、集应钤 562 旁证 | 一致 |
| 书载三传核对 | 汇选 341 例：全同 69／有异 9／不全 190（多重集对上 173）／未载 73 | 一致 |
| 断语完整性 | 537 条：完整 341／无因果语 139／不足 30 字 31／无断语 26；被页面切断 151 | 一致 |
| 集应钤占例↔课盘 | 65 条全接、可引 46、无三传冲突 | 一致 |
| 课名可判性分级 | 全量 85.80%（1148/1338）／仅结构 97.21%（940/967）／未分级 0 | 一致 |
| 提示词一致性 | V10.3 定稿：数字/引文行号/课体名单/工具清单/占类 21 类/无陈旧串/三副本同哈希 | 一致（8 项全过） |
| MCP 服务 | 7 工具 + 人设资源（含分段）+ 断课 prompt；协议 40 项 / 单元 172 条 | 一致 |
| 百法行号映射 | `data/bifa_lines.json` 100/100 法（`tools/build_bifa_lines.py`） | 一致 |
| 技能副本一致 | SKILL.md／人设同步到 WorkBuddy、Claude Code、仓库副本（`tools\sync_skills.py --check`） | 一致 |

v0.23（2026-12-25 续修）要点：
- 课体机判 +2 标签：**引从**（卷七 L8836）、**无禄绝嗣**（卷八 L10301/L10320；度厄改按四课逐课不去重计数）→ 35 标签；
  名义命中 1148/1338＝85.80%、课级全中 382、720 课 760/831＝91.46%；structural 未命中 32→27 例。
- 第 27 法「传财化鬼」条件修正：旧条件（逐传六亲皆妻财）在 8640 全组合不可满足；改按注文
  「三传成三合局为日之财 + 干上神官鬼」（`data/rules_part_B.json`、`bifa_rules.json`），567 课例命中 6。
- 类神 v2 **影子**（不替换口径）：`leishen_v2`（官爵/谒见/出行/田宅/婚姻，据《说约·类神说》），
  `python tools\shadow_leishen.py` 出 diff（有类神 68→148；影子下 2 条田宅 孤证→主库）。
- 诊断工具：`tools\audit_zero_rules.py`（零命中规则审计 → `out\zero_hit_audit.md`）、
  `tools\review_structural_miss.py`（structural 漏判逐例核对 → `out\structural_miss_review.md`）。
- 占类索引随引擎重跑：主库 234／孤证 52／未定类 55（占验233 得度厄、占验530 升主库）。

v0.25/v0.26 开矿要点：
- 《六壬断案》179 条入索引（`src=断案`：主库 5／孤证 1／旁证 154／未定类 19）+ 汇选残案 196 条（无盘旁证）
  → 索引 903→1278 行；`tools/extract_duan_an.py`。
- 「其他」占类 32 条按提案全部回填（`category_src=backfill_v2`）→ 语料 537 全标类（未标 0）；集应钤 4 条转旁证。
- 课名缺失反推提案 `out/keti_keming_backfill.md`；灵验性回测工作表 `out/huice_worksheet.md` +
  `out/huice_scores.csv`(+ `tools/make_huice_worksheet.py`)、个人命例档 `tools/case_log.py`。
- 仍未做：神煞表扩充、类神余下占类、OCR_FIX/页眉剥离、断语截断拼接。

占类引证取证先查表：`out\yin_index_huixuan.md`（按占类列案号/行号/课体/三传/类神/可比案/书传核对），
只从「主库」取案；六类无主库可引（婚姻、逃亡、兵战、出行、射覆、寻人）。口径见
`..\古籍\13-占类可引案索引.md`。

引证资格两条硬规矩（见 `..\古籍\14-书传核对与断语完整性.md`）：
`trio_verify=diff` 的案不得用「三传相同」凑三比；`absent` 只能靠课体＋类神。
断语 `causal_missing` 可引其断而须补引经法，`thin`/`no_duan` 不作主引，`cut` 者引时标「原文至此」。

规则第 10 法（朽木難雕）的课例与**反例**已锁定：`cases\case_jiyingqian_xinhai08.txt`
（斫轮＋初传卯空，命中）与 `cases\huixuan\hx_500_庚戌亥辰.txt`（庚上卯空而初传戌，
邵彦和自云「徒有斫轮虚名」，**不得命中**）。`bifa_check.py --selftest` 两课都查。

`cases\jiyingqian\` 的 562 课例是《集应钤》重建盘：四课三传为原文，**年、月、占时、月将
为推定值**，故依赖年月神煞的 9 条规则（见 `src\rules.py::ASSUMED_DEP_RULE_IDS`）在此类盘上
自动降为「提示」。详见 `..\古籍\08-课例数据说明.md`。

古籍目录默认取 `<仓库>\..\古籍`，换机器时可用环境变量覆盖：

```powershell
$env:DLR_BOOKS = "D:\我的古籍"; python tools\gates.py
```

### MCP 服务（可选，给任意支持 MCP 的客户端用）

同一套能力另有 MCP 形态，不必让模型记得跑哪条命令。仓库内直接跑：

```bash
python mcp_server/server.py                 # stdio（默认，推荐）
python mcp_server/server.py --check         # 自检数据与工具能否加载
python mcp_server/server.py --print-config --client dsh|opencode|claude  # 打印对应客户端配置片段
python mcp_server/server.py --http --port 8765   # streamable-http（常驻）
```

七个工具：`duanke`（一键入口：盘面＋课体＋三层＋引文行号＋占例一次成 JSON）、`paipan`（排盘/解析课盘）、
`bifa_judge`（一百法三层机判）、`cite_book`（原典引证，带书名与行号，单条引文 ≤200 字）、
`keti_lookup`（课体判据与出处）、`zhanli_find`（按占类/课体/三传查可引占例）、`library_status`（书库与版本状态）。
另附资源 `daliuren://prompt/v10.3`（另有分段 `/core`、`/tables`）与 prompt `duanke_brief`。
`duanke` 输出含 `digest`（可直接贴的短摘要）、`keti.quchuan`（九宗门取传与复核）、
`zhanli.cases[].compare/can_cite`（三比自动比对）；`paipan`/`duanke` 可传 `when` 只给公历时间起盘（推算值，须核对）。

独立数据包：`python tools\build_mcp_pack.py` 生成 `..\dist\daliuren-mcp\`（含源码、书库索引、
规则库、三份索引、人设，约 56 MB），包内 `README-MCP.md` 有客户端配置与排错。
包内跑 `python mcp_server/server.py --check` 与 `python tools/mcp_probe.py --root .` 可自证。
数据包版本 1.4.1（`PACK.json`）。分发 zip：`..\dist\daliuren-mcp-v1.4.1.zip`；历史 `v1.4.0` / `v1.3.1` / `v1.3.0` / `v1.2.1` / `v1.1.0` / `v1.0.0` 保留作对照。

验收与已知边界：`..\古籍\21-MCP服务交付与验收.md`。

### 给本地别的 AI 用（WorkBuddy / Claude Code / 任意 MCP 客户端）

数据不搬家：别的 AI 通过 MCP 或技能目录指向本仓库的 `cases\`、`library\`、`古籍\`。
技能副本同步（单一来源 = DSH 技能目录）：

```powershell
python tools\sync_skills.py           # 复制到 .workbuddy\skills、.claude\skills、仓库 skill\
python tools\sync_skills.py --check   # 只比对；有差异退码 1（闸门 G22 就是跑它）
```

完整接入方案（三条路线、配置片段、排错表）：`..\古籍\22-本地AI接入指南.md`。

### 排盘文本要求

即「易兑-袖中金」复制的完整横排版文本，必须含以下行：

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
```

四课按「下神在前、上神在后」读（V10.2 规定）。若文本是「上神在前」写法，
程序会自动识别并整体翻转，同时在「盘面校验提示」中注明。
年命可写 `年命：壬戌` 一行；行年写 `行年：…`。也可用命令行参数传入：`--benming 壬戌`、`--xingnian 丙寅`。
占事可写 `占事：…` 或 `--event "……"`（仅作记录，不参与机判）。

## 与 V10.2 提示词配合

完整接入说明见 [`docs/V10.2接入说明.md`](docs/V10.2接入说明.md)（第六步已于 2026-10-22 按该说明替换进 V10.2 提示词）。

V10.2 第四章第六步「毕法赋匹配」：

```bash
cd "G:\Opencodeworkspace\deepseek\daliuren-bifa"; python bifa_check.py <排盘文件>
```

输出三层，对应提示词的分工：

| 输出 | 含义 | V10.2 中的用法 |
| --- | --- | --- |
| **命中** | `judge=auto` 且条件成立 | 逐条结合占事取舍，相关的写入辨证并注明「第X法」，可引该条 `原文`、`annotation`（注文摘录）、`plain`（白话） |
| **提示** | `judge=hint` 且条件成立 | 只作参考，需人工确认是否成格，再决定是否采用 |
| **待人工核** | `judge=manual`，或缺年命/行年等所需信息 | 由断课者按占事、年命、太岁、身份手工检核后补入 |

程序读年命（排盘文本写「年命：壬戌」）与太岁（取年柱）；未录年命时凡需年命的条目自动归入「待人工核」。

引用铁律（与 V10.2 一致）：AI 只能引用 `bifa_rules.json` 中该条的原文与注文摘录/白话大意，
不得自行编造注文；命中条目要写明「第X法」。程序不读占事与身份，涉及「占婚」「占病」「有官人」
等前提的条目只能作提示，由断课者判断。

### 输出示例（节选）

```
日课：丙寅日 戌时（夜占）　月将：辰　旬：甲子旬，空戌亥
四课：朱雀亥加丙｜太常巳加亥｜天后申加寅｜青龙寅加申
三传：寅（青龙·遁丙·父母） → 申（天后·遁壬·妻财） → 寅（青龙·遁丙·父母）
课体：软件「无依、元胎、比用、察微」；结构判定「比用、返吟」
年命：壬戌

── 命中（4）──
第21法　交車相合交關利（交车相合交关利）
  原文：交車相合交關利。
  依据：交车合：日支寅与干上神亥、干寄巳与支上神申
  断语：干支上神交互相合，交关之事易成，忌占散事。
  原注：交車合者，十等論。……此例如六十日内，除甲寅、庚申、丁未、巳未、癸丑五日係八専日，干支不分，交車無合，其餘五十五日，每日一課。
```

## 目录结构

```
bifa/
├── bifa_check.py            # 主程序（命令行）
├── bifa_rules.json          # 规则库（100 法，唯一数据文件）
├── src/
│   ├── pan.py               # 排盘解析 + 干支五行/六亲/旬空/长生/禄马/贵神/神煞
│   ├── engine.py            # 谓词库 + 条件求值引擎
│   └── rules.py             # 规则加载与匹配调度
├── data/
│   ├── bifa_100.json        # 百法法名、底本一百句、校记
│   ├── rules_source/        # 每法注文（底本 OCR 全文，编写规则的唯一依据）
│   ├── rules_example.json   # 已验收示例规则（回归测试用）
│   ├── rules_part_A..D.json # 分段编写的规则（合并后写入 bifa_rules.json）
│   ├── source_100ju.txt     # 底本一百句原文
│   ├── source_full_commentary.txt
│   └── pages/               # 爬取的《六壬大全》卷九、卷十原始页面
├── cases/                   # 已验课例 + 合成回归课例（562 个集应钤重建课在 cases/jiyingqian/，341 个汇选真年月课在 cases/huixuan/）
│   └── anchors/             # 标定锚点课例（不参与书课名回归；供 --selftest 与单测钉行为）
├── tests/test_bifa.py       # 单元测试
├── tools/
│   ├── validate_rules.py    # 规则文件校验（语法、谓词、实体、标准课试跑）
│   ├── build_rules.py       # 合并分段规则 → bifa_rules.json
│   └── gen_docs.py          # 生成校勘说明与百法拆解
├── docs/                    # SCHEMA / 校勘说明 / 百法拆解
└── out/                     # 运行输出
```

## 数据来源与校勘

- **底本**：识典古籍《六壬大全》（题「钦定四库全书」本，影印 OCR），卷九「毕法赋上」（第 1—50 法）、
  卷十「毕法赋下」（第 51—100 法）。网址：<https://www.shidianguji.com/book/SK1599>
- **一百句**：见 `data/source_100ju.txt`；**注文**：见 `data/rules_source/`（每法一篇）。
- **维基文库、ctext**：本机网络均不可达（连接超时／反爬），未能取第二种独立底本；
  改用同书内部互校（一百句 × 卷内标题）+ 文义定夺，合并异文 30 余处，详见 `docs/校勘说明.md`。
  已标「待核」者，待日后取得第二底本复核。
- 注文 OCR 讹字照录不改，规则库 `annotation` 字段同样照录；条件所据注文均可在 `rules_source` 中查到原文。

## 规则库设计

- **三层判定**：`auto`（命中）／`hint`（提示）／`manual`（待人工核）。
  只有条件可从盘面直接算出的条目才可 `auto`；依赖占事、身份、年命而程序拿不到的，降为 `hint/manual`。
- **主格优先**：注文中大量「又例/子格」不逐条实现；确属明文且易判的最多收 3 个子格。
  每条 `machine_note` 写明「只判主格」及限制，避免断课 AI 误以为已穷尽古法。
- **条件表达式**：JSON 嵌套谓词（all/any/not/集合谓词/叶子谓词），谓词全表见 `docs/SCHEMA.md`。
  新增规则只需写 JSON，不必改代码；只有新条件类型才需扩 `src/engine.py` 的谓词库。
- **六亲与长生**：六亲按日干五行生克；十二长生按五行（火土同宫：土长生寅、胎子、墓戌），
  与《毕法赋》注文用例（乙未日生亥墓未、戊己日胎财在子、辛日墓丑）自洽。
- **课体**：程序自动判结构课（伏吟、返吟、八专、昴星、别责、遥克、三合局、连茹、三刑）及
  软件所标课体（知一、度厄、励德、元胎、无依、察微等）；不依赖课体名的条目一律按盘面关系判。

## 已验证结果

两课与既有 AI 断课结论对照，命中一致：

| 课 | 日课 | 命中 |
| --- | --- | --- |
| 2026-10-14 成考课 | 辛酉日 亥时 | 第25法金日逢丁、第32法三传互克、第37法末助初 |
| 2026-10-19 未接来电课 | 丙寅日 戌时 | 第21法交车相合、第63法彼此全伤、第76法彼此猜忌、第79法干支值绝 |

另有**合成回归课例**（为验收规则而构造，非实际占例，文件首行已注明）：

| 用例 | 日课 | 用途 |
| --- | --- | --- |
| `cases/case_20261023_renyin_lianru.txt` | 壬寅日 寅时，三传辰巳午、辰巳空 | 第73法正格（连茹空＋六处官鬼），升 auto 后应命中 |
| `cases/case_20261023_gengchen_fanyin.txt` | 庚辰日 子时，返吟，初传寅两受克 | 第73法子格「克处回归又受克」，应满足条件但不入命中 |

回归测试：

```bash
python -m unittest discover -s tests -v
python bifa_check.py --selftest
```

## 已知限制

1. 程序不读占事、占人身份；「占婚」「占病」「有官人/常人」类条目只作提示。
2. 年命、行年未录时，凡需年命的条目列入「待人工核」；太岁取年柱（可判病符、丧门、吊客）。
3. 课体仅判结构课；《课经》六十四课体（如斫轮、度厄、励德）未逐一实现，相关条目降级处理。
4. 涉害取传只作辅助核对；三传一律以排盘软件为准（V10.2 第五章规则）。
5. 注文子格未全做；`machine_note` 会注明本条机判范围。
6. 底本为 OCR，个别注文存在缺字讹字；凡注文不可通读的条目，不强行编码。

## 扩展

**增加新经典**（后续《六壬大全》课经、《心镜》、《指南》、《断案》等）：

1. 把原文 md 放进 `data/`（建议 `data/classic/<书名>/`）；
2. 沿用本库规则格式写独立规则文件（如 `data/rules_<书名>.json`），条件沿用现有谓词；
3. 在 `bifa_check.py` 或新入口加载多库，输出时按经典分组；
4. 若需新课体/新神煞，先在 `src/pan.py` 加计算、在 `src/engine.py` 加谓词、在 `docs/SCHEMA.md` 登记。

**日常维护命令**：

```bash
python tools/validate_rules.py data/rules_part_A.json --expect   # 校验分段规则
python tools/build_rules.py                                     # 合并 → bifa_rules.json
python tools/gen_docs.py                                        # 重生成校勘/拆解文档
python -m unittest discover -s tests -v                         # 测试
python bifa_check.py --selftest                                 # 规则库自检
```
