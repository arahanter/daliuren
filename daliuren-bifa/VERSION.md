# 毕法赋规则库 v1.3（2026-10-24）
## 存货开矿续 v0.26（2026-12-26，规则库未动）

- **「其他」32 条占类回填（backfill_v2）**：`tools/apply_other_backfill.py` 把
  `out/zhanli_other_proposals.md` 的中/低置信 32 条按（来源,行号）回填 `out/zhanli_corpus.jsonl`
  （category=提案、`category_src=backfill_v2`、原判 `category_v1=其他`）→ **其他 32→0，已标 505→537**；
  `zhanli_stats.json` 重算。索引随之重跑：集应钤 旁证 44→48／未定类 518→514；汇选残案 未定类 9→0（旁证 196）；
  汇选 341 与断案不变。提示词/verify_prompt 的 505/32 数字同步为 537/0。
- **灵验性回测工作表**：`tools/make_huice_worksheet.py` → `out/huice_worksheet.md` + `out/huice_scores.csv`
  （固定种子抽汇选主库 100 条，留人工打分列：中/部分中/不中/无法核；机器不判灵验）。
- 测试 172 OK、gates 23/23、verify 9/9；数据包重打 **1.4.1** → `dist/daliuren-mcp-v1.4.1.zip`。
- **仍未做**（留待专门一轮）：神煞表结构化扩充（指南卷五神煞全图逐表核对）、类神余下 ~10 类、
  OCR_FIX/页眉剥离（需重建 54MB 书库索引）、断语 151 条截断跨页拼接。

## 存货开矿 v0.25（2026-12-26，规则库未动）

- **《六壬断案》入索引（第三来源）**：新增 `tools/extract_duan_an.py` → `out/duan_an_index.json`
  （179 条带「日＋将＋时」成案；自动归 21 类：田宅34/求财33/官爵27/疾病24/科名13/其他19…；
  书三传图（前三行「六亲+支+天将」）解析到 81 条）。`build_yin_index.py` 并入 `src=断案`：
  日+时+月将重建盘得课体/三传/类神（v1+v2）；三传核对 agree/diff/absent；
  级别：年月俱全且三比有伴 5 主库、1 孤证；其余 154 旁证、19 未定类（占类命中不了）；
  可比案在（汇选 + 断案）池内算，**不动汇选 341 的 partners/级别**。
- **汇选残案（无盘旁证）**：语料 472 汇选案中未入真年月盘索引的 **196 条**（无年/月将不合）
  以 `src=汇选残案`、`level=旁证` 入索引（保留案号/行号/断语正文/断语质量，无盘不比三传）。
- 索引总行 903 → **1278**（集应钤 562 + 汇选 341 + 汇选残案 196 + 断案 179）；汇选主库 234／孤证 52 等
  口径与门禁不变（新 src 不计入汇选/集应钤统计）。
- **集应钤课名缺失反推提案**：`tools/propose_keming.py` → `out/keti_keming_backfill.md`
  （keming 为空 86 课：可重建 75／缺三传 8／无盘 3；逐课给引擎标签候选，待人工对照原书回填）。
- **个人命例档 + 灵验性回测框架**：`tools/case_log.py`（`add`/`list`/`verdict`，`cases/real/` 留档 +
  `log.jsonl`；verdict＝待验/中/部分中/不中，只记人判）。
- 提示词第八章补一句：索引另收断案 179 条 / 汇选残案 196 条（旁证为主，不与汇选主库同格）；
  工具 `tools_zhanli.SRC_BOOK` 增「断案→六壬断案」「汇选残案→壬占汇选」。测试 +1 → **172**。
- 数据包重打 **1.4.0** → `dist/daliuren-mcp-v1.4.0.zip`。
- **本轮未做**（下批）：神煞表结构化扩充（指南卷五）、类神余下 ~10 类、OCR_FIX/页眉剥离、
  断语 151 条截断拼接、32 条「其他」占类抽检回填。

## Bug 修复 v0.24（2026-12-26，规则库未动）

- **P1-1 只写小时的 `when` 被当「没给时间」**：`src/solar_time.py` 的 `_TIME_RE` 分钟改可选，并加
  `_BARE_HOUR_RE`（「2026-10-25 19」「…T19」）；「19点／19时／19／T19」→ 19:00 戌时（不再跌回 12:00 午时）。
- **P1-2 `when` 与显式起盘参数并用时 warning 说错来源**：`core.build` 记 `from_time['used']`（实际取用的字段）；
  `compose` 的「由公历时间推算」warning 只列取用部分；显式全给 →「when 未参与起盘」且 `input.when=""`；
  `case_text` + `when` → 报「when 被忽略」。`input.when` 只在 when 真起作用时回显。
- **P2-1 文档数字漂移**：`SKILL.md` 已知边界「课体机判」旧行（85.43%/1143/1338/379/34 名）改新并与重复行合并
  （85.80%/1148/1338/382/35 标签/32 名）；`README` 「159/166 条单元测试」→**171**；`build_mcp_pack.py` README 常量
  （→ 包内 README-MCP.md）「85.43%、379/567、34 个课体、36KB」→「1148/1338＝85.80%、382/567、8 名/32 名、39KB」。
  **G22 增「文档数字对账」**：README/SKILL/包 README 须含 85.80% 与单测条数，且不得残留
  85.43% / 1143/1338 / 379/567 / 34 个课体 / 159 条单元测试。
- **P2-2** `parse_when` 用 `datetime.date` 校验公历日期，2 月 30 日之类报中文「日期不存在」。
- **P2-3 三比 `compare`**：`tools_zhanli._trio_state` `trio_verify=absent`（书未载）→ `unusable(absent)`，
  不计 `compare_pass`/`can_cite`（V10.3：书未载则三比只剩两项）；`diff` → `unusable(diff)`；`partial` 仍计（作参考）。
  连带 `none_cite` warning 文案改「三比可计项不足两项」。
- **P3**：`top_cases`/`top_cites`/`zhanli_find.limit` 传 0 不再被 `or` 吃成默认值（仅 None 用默认）；
  提示词与 README 的基线日期落款改 2026-12-26。
- 测试 166→**171**（solar_time 2：只写小时/非法日期；compose 2：when 与显式参数 warning、case+when；
  zhanli 1：absent 不计三比）。`gates` 23/23、`verify_prompt` 9/9、`mcp_probe` 40 项全过。
  数据包重打 **1.3.1** → `dist/daliuren-mcp-v1.3.1.zip`。

## 挖矿三件 v0.23（2026-12-25：课体 +2、第27法条件修正、类神 v2 影子）

- **课体机判 +2 标签（33→35）**：`src/pan.py::detect_keti` 增
  **引从**（卷七 L8836：初传＝地盘日干寄宫/日支前一位之上神，末传＝同一位后一位之上神；拱天干/拱地支）
  与 **无禄绝嗣**（卷八 L10301 四上俱克下＝无禄、L10320 四下俱贼上＝绝嗣；四课逐课不去重，新 `_raw_ke_rels`）。
  **度厄**改按四课逐课计数（三上克下/三下贼上）；四上俱克下不再兼标度厄（仍保留取传去重的 `_ke_relations`）。
  回归：名义命中 1143→**1148/1338＝85.80%**；课级全中 379→**382**；课级差异率 30.84%→**30.29%**；
  720 课 756→**760/831＝91.46%**；structural 未命中 32→**27**（结构口径 935→**940/967＝97.21%**）。
- **第 27 法「传财化鬼」条件修正**：旧条件「三传逐传六亲皆妻财 ＋ 干上神官鬼」在 8640 全组合（60日×12时×12月将）
  **不可满足**（360×3456 交集 0）——注文「三傳皆作日之財」指三传成**三合局**为日干之财（未卯亥中未为父母、亥为子孙）。
  改为 `三合局金&丙丁 / 水&戊己 / 木&庚辛 / 火&壬癸 ＋ 干上神官鬼`（`data/rules_part_B.json` + `bifa_rules.json`）；
  辛亥日干上午三传未卯亥命中；567 课例命中 6（原 0）。
- **类神 v2 影子（不改口径）**：`tools/build_yin_index.py` 增 `LEISHEN_V2`（官爵/谒见/出行/田宅/婚姻，据
  《大六壬说约·卷下·类神说》L1241-1295，逐类带 src）与 `leishen_v2_sig`（签名新增 stage 长生 / dizhi），
  行内写 `leishen_v2`、顶层写 `leishen_v2_defs`；v1 `leishen`/`matches`/`level` 未动。
  `tools/shadow_leishen.py` → `out/shadow_leishen_v2.{json,md}`：有类神 68→**148**（+80），
  影子口径下 2 条田宅（占验402、占验651）孤证→主库、主库 234→236。**是否切换待定**。
- **索引随引擎重跑**：汇选 主库 **234**／孤证 **52**／未定类 55（占验233 得度厄 → 其可比案 占验530 天时 升主库）。
  同步 gates G15、verify_prompt、prompt、README、test_yin_index。
- **诊断工具**：`tools/audit_zero_rules.py`（→ `out/zero_hit_audit.md`）：auto 零命中现为 19/20/39/65/71/72/89——
  65/71/72/89 系推定降级；19/20/39 系集应钤推定盘（月建恒戌、时支恒卯）的结构性约束，规则本身可命中随机盘；
  hint 的 28/94 在 8640 全组合仍 0（疑过窄，待复核）、56 需年命（正常）。
  `tools/review_structural_miss.py`（→ `out/structural_miss_review.md`）：余 8 名/27 例逐例核对——
  取传门口径差 11（重审4/知一4/元首3）、判据差 8（铸印4/三奇3/斫轮1）、书内口径差 7（芜淫7）、计数差 1（度厄1）。
- 提示词：判据表 +引从/+无禄绝嗣两行（L8836/L10301/L10320 入 CITE_ROWS，22 条）；「未入机判」34→**32 名**、
  标签 33→**35**、structural 20→22；全部基准数字改新值；STALE 增旧数字（85.43%/1143/1338/379/567/96.69%/90.97%/756/831/33 个标签/34 名）。
- 测试 159→**166**（`tests/test_v23.py` 7 条：无禄绝嗣/度厄原始计数/引从/第27法可满足性/影子字段 3 条）；
  `mcp_probe` 40 项、`gates` 23 道、`verify_prompt` 9 项全过。`dist/daliuren-mcp` 重打 **1.3.0**，
  zip `dist/daliuren-mcp-v1.3.0.zip`。SKILL 边界补「类神 v2 影子未启用」「课体机判范围」。
- 未做：类神 v2 切换（等影子报告拍板）；hint 28/94 条件复核；structural 余 27 例口径差按核对表维持现状。

## 续修打磨 v0.22（2026-12-25，规则库未动）

- 残留旧账清理：`duanke.py` 头注 schema→compose/2、补 `--when`/`digest` 用法；README「136 条」→159；
  `verify_prompt.py` 文档「19 道 + 本项 = 20 道」改为动态说法。
- 自检加强：`core.status()` 增 `bifa_lines`（应为 100）；`server.py --check` 增两条断言
  （行号映射 100 条、锚点课引证 `source=bifa_lines`）。
- 默认占例数 2→3（`compose`/`duanke --top-cases`/MCP `duanke`），三比凑满两项的概率更高。
- 测试 +2 → **159**：CLI `--when` 模式（同盘同理）、`paipan(when=…)`、`library_status.bifa_lines`。
- 提示词附录 A 增「百法行号映射」一行、附录 C 增「百法行号 100/100」对账行；三副本重同步。
- 数据包重打 **1.2.1** 并打 zip `dist/daliuren-mcp-v1.2.1.zip`（50 entries，22.4MB；`--check` 与
  `mcp_probe` 全过）。

## 一致性修复与增强 v0.21（2026-12-25，规则库未动）

起因：全面探测出 5 个 P0 级契约/正确性缺陷与若干漂移。本轮全部修复并补闸门。

- **P0-1 排盘文本缺年静默按甲子**：`src/pan.py::parse_text` 干支行缺「年」时打 `p.extra['推定']`；
  `core.build` case_text 分支回填 `assumed=['年']`（此前恒 `[]`）。实测同课两路曾不一致：
  甲子日子时盘（缺年）case_text 把第 60 法当命中、参数模式则降提示——现一致（G23 新增对拍）。
- **P0-2 百法引证 13/100 查不到行号**：新增 `tools/build_bifa_lines.py` → `data/bifa_lines.json`
  （按《大全》自身「歌诀+第X」标题行定位，A 歌诀连写 / B 条文行首第X / C 尾字 / D 近似歌诀，
  100/100 覆盖：verse 87、num-head 12、verse-fuzzy 1）。`compose` 引证优先走该表
  （`citations[].source=bifa_lines`），旧 FTS 检索仅作回退。G23 加「100/100」断言。
- **P0-3 zhanli 契约与三比对齐**（`mcp_server/tools_zhanli.py`）：`duan`（实为质量标签）改名
  `duan_quality` + `duan_quality_note`，新增 `duan_text`（断语正文≤200字；`build_yin_index.py`
  按 corpus 回填 324 条）、`src`/`book`（《壬占汇选》/《大六壬集应钤》）、`leishen`、`lq`；
  新增 `rank_keti/rank_trio/rank_day/rank_leishen` 相关性打分与 `score/matched/compare/can_cite`
  （三比自动比对，占两项 `can_cite=true`）；`trio` 过滤改精确（3 字全等比）；排序按 级别→分数。
- **P0-4** `keti_lookup.case_total` 不再等于截断条数（元首：5→51），另给 `cases_returned`。
- **P0-5** `compose` 输出 `keti.quchuan`（men/derived/match）：参数模式重算 match；case_text
  模式新增九宗门反推复核，`match=false` 进 warnings。schema → `daliuren.compose/2`。
- **新增**：`compose.digest`（可直接贴的短摘要）；占类关键词建议 `suggest_category`（高考/艺考→科名…）
  与非法占类 warning；`when` 公历时间起盘（`src/solar_time.py`，太阳黄经→节气/中气，23:00 换日，
  CLI `--when`、MCP `duanke/paipan/bifa_judge` 的 `when`）；`server.py --print-config --client
  dsh|opencode|claude`；分段资源 `daliuren://prompt/v10.3/core` 与 `/tables`；
  `core.implemented_keti()` 改 ast 定位（原正则扫源码脆）；`core.prompt_path` 补 ~/.claude 候选；
  `cite.py` 静默 pkg_resources 弃用告警。
- **数据基线更新**：`build_yin_index.py` 重跑（八专取传修正后 33 案课体/三传更新）：
  汇选主库 228→**233**、孤证 58→**53**、未定类 55；无主库六类改为 婚姻／逃亡／兵战／出行／射覆／寻人
  （盗贼升 2 主库、寻人落孤证）。同步 gates G15、verify_prompt、prompt、README、test_yin_index。
- **文档漂移清理**：build_mcp_pack VERSION 1.0.0→**1.2.0**，README-MCP 六工具→七工具（补 duanke）；
  提示词附录 B「20 道」→「全绿」、补 `--when`/`digest`/`quchuan` 说法与占类名单；README 6 工具/27 项/20 条→7/40/157；
  verify_prompt STALE 加「20 道全绿/主库 228/孤证 58/六个工具/6 个工具/协议 27 项」。
- **技能**（`~/.agents/skills/daliuren-bifa/SKILL.md` 为源，sync 到 claude/workbuddy/repo）：
  MCP 段改宿主无关；补 `--when`/`digest`/`quchuan`/compare 说法、缺盘只能问用户、缺年/类神边界；
  自检数字 136→157、32→40。提示词三副本重同步（sha256 `ebd39401c55f164a…`）。
- **接入**：`~/.config/opencode/opencode.json` 增 `mcp.daliuren`（local，指向 dist 包 server.py；
  备份 `opencode.json.bak-20261225`；BOM 保留）。dsh desktop 原配置不变（仍在 dist 包）。
  `dist/daliuren-mcp` 重打 **1.2.0**（含 `data/bifa_lines.json`、`src/solar_time.py`；
  包内 `--check` 与 `mcp_probe` 全过：40 项）。
- **测试/闸门**：单测 136→**157**（新增 test_solar_time 7、test_bifa_lines 4、compose 6、mcp_tools 4）；
  `mcp_probe` 32→**40**；`gates` 仍 23 道全绿；`verify_prompt` 全过。
- **工程**：`git init`（本地仓，首次基线提交）；`.gitignore` 忽略 `out/_*`、`__pycache__`、gates 生成物。
- **未做**：类神定义仍限「草案第八章明文六类」；zip 分发包未重打（以目录包为准）。

## DSH 桌面 MCP 接入 v0.20（2026-10-26，规则库未动）

- 把 `dist\daliuren-mcp` 以 stdio 方式装进本机 DeepSeek Harness 的 desktop profile：在
  `C:\Users\Administrator\.dsh\profiles\desktop\cordis.patch.yml` 追加一条 `insert` 行
  （`id: mcp-daliuren`、`name: @deepseek-ai/dsh-mcp-client`、`serverName: daliuren`、`command` 指向
  `pythoncore-3.14-64\python.exe`、`args` 指向包内 `mcp_server/server.py`、`env.DLR_MCP_ROOT` 指向包根）。
  备份：`cordis.patch.yml.bak-20261026-0219`；可复用补丁：`_pkg\daliuren-mcp.patch.yml`。
- **免重启**：profile 启用 HMR，patch 写入后自动重挂，本会话当场出现 7 个 `mcp__daliuren__*` 工具与
  资源 `daliuren://prompt/v10.3`。
- 出厂验证：`mcp__daliuren__library_status` → `mode=pack`、books 21、units 25784、rules 100、
  yin_rows 903、prompt sha256 `0d849326f3e3…`；`mcp__daliuren__duanke`（壬申日戌时、月将卯、本命戊子、
  行年甲子、占类科名）→ 命中 59/86/88、提示 3/68、引证 3 条带行号、占例 占验6/占验21、warnings 2 条。
- 注意：`dsh --profile desktop` 由 Electron 独占，CLI 不能 dump 该 profile；验证走「headless + `--patch` 覆盖层」
  与运行中的工具调用。


## 一键入口 v0.19（2026-10-26，规则库未动）
新增 `duanke` 一键入口，把「正确调用顺序」从提示词里的嘱咐变成绕不过的约束（起因：外部 AI 在 pwsh 起不来的会话里跳过工具、凭记忆比对，盘对了却漏三条命中）。

- 新增 `mcp_server/compose.py`（`SCHEMA="daliuren.compose/1"`）：一次返回盘面＋课体（含 `unimplemented`）＋一百法三层（`hits/hints/manual`）＋每条命中的原文「书名＋行号」（`citations`）＋同类占例（`zhanli`，已分级）＋`warnings`＋`next_steps`＋`vintage`。引证走 `tools_cite.cite_book`（`book=六壬大全`、`tier=A`），未查到行号记 `found:false` 并提示人工核。
- 新增根目录 CLI `duanke.py`（`--case/--day/--hour/--yuejiang/--year/--month/--benming/--xingnian/--event/--question/--category/--top-cases/--top-cites/--out/--compact`），与 MCP 工具 `duanke` 共用同一实现。
- `mcp_server/server.py` 注册第 7 个工具 `duanke`，`INSTRUCTIONS` 改为「先读人设→先调 duanke→再用单件工具」；`core.TOOL_NAMES` 同步；`implemented_keti()` 改为同时扫 `detect_keti` 与 `classify_ke`（修「元首」被误报未实现）。
- 纪律以 `warnings` 强制暴露：推定年月降级 9 法、hints/manual 不得当结论、带 caveat 命中须写前提、引文未检得行号、未入机判课体、`trio_verify=diff` 不得凑三比、书载三传不全不得当依据、非主库须声明、无占类不给占例。
- 新增闸门 **G23 一键入口一致性**（锚点课 59/86/88＋3/68、引证 ≥3 且带行号、输出无本机绝对路径、CLI 真子进程与库函数逐字段一致、占例一致）；`tests/test_compose.py` 12 条 → 全套 **136 条**。
- 提示词 V10.3 增「三·五 强制第一步：一键入口」与附录 A `duanke` 行；闸门数由 20 改 23；三副本重同步（sha256 `0d849326f3e3…`，37,666 B）。
- `SKILL.md`：description 写明「断课前必须先跑 duanke 并贴 JSON」；新增「第零步」；MCP 段改七工具；已知边界加「沙箱会话前台 shell `0xC0000142` → 用 danger-full-access 或 run_in_background」；自检数字改 136／23／32。
- 验收：`unittest` 136 条 OK、`gates` 23/23 PASS（G23 见「命中 59/86/88；引证 3 条带行号；CLI 与库函数一致」）、`mcp_probe` 32 项 PASS、`verify_prompt` 9/9 PASS。
- 两个包已按 v0.19 重打：Mac `dist\daliuren-v103-mac.zip`（11.5 MB，1,234 entries，manifest 1,233 条，干净解压 7 步全绿）、MCP `dist\daliuren-mcp-v1.1.0.zip`（22.7 MB，48 entries）；sha256 与逐项结果见 `..\古籍\23-一键入口交付与验收.md`。


## macOS 迁移包 v1.1（2026-10-26，规则库未动）
旧包（10-25 14:58 打的 `daliuren-v103-mac.zip`）是 MCP 之前的快照：没有 `mcp_server/`、没有 `tools/sync_skills.py`，测试仍是 97 条、闸门 20 道。本次重建：

- stage 从当前仓库全量刷新：`repo/` 1168 文件（59 个 .py，含 `mcp_server/`、`tools/sync_skills.py`、六类回归工具），`books/` 54 文件，`skill/daliuren-bifa/` 2 文件；仍不带 `library/index.sqlite`（安装时重建）。
- `setup_mac.sh`：新增 5b 步「同步技能到其它 AI 宿主」（`tools/sync_skills.py`，失败只 WARN）；检查段扩为 `[1/4]` 单元测试、`[2/4]` 回归闸门、`[3/4]` 提示词核查、`[4/4]` MCP 服务（可选，`import mcp` 不可用则跳过并提示安装）；结尾期望串改 `124 tests / 22 gates / 9 checks`。
- `README-MAC.md`：新增 §6.5「MCP 服务与多 AI 共用」（`server.py --check/--print-config`、stdio 与 `--http`、`sync_skills.py`）；§1 表格、§3 成功输出、§5 验收表（加 `--selftest` 5 课、MCP check 行）、§10 清单与提示词 sha256 全部对齐当前值（`d36eb33e…`）。
- 干净解压实测：`verify_manifest.py` → `checked 1229 files: 0 mismatch, 0 missing`；重建索引 `units=25784 书=21`；`Ran 124 tests OK`；`gates 22/22 PASS`；`verify_prompt 9/9 PASS`；`mcp_probe 27 项 PASS`；`bifa_check --selftest` 5 课全 OK；`cite.py` 正常。`setup_mac.sh` 通过 Git Bash `bash -n` 语法检查。
- 交付：`G:\Opencodeworkspace\deepseek\dist\daliuren-v103-mac.zip`（11,472,805 B，1230 entries，sha256 `817f62ff91b1a956e40f0dd2e891bb75a1d2efc9d6ae2d4a0465ee3159965d8e`）与 `dist\安装说明-README-MAC.md`。
- MCP 独立包**未改**：逐文件哈希与仓库一致（`mcp_server/core.py` `bb77947e…`、`server.py` `c43c0e17…`、`src/pan.py` `8ff5dd87…`、`src/qichuan.py` `37c0a556…`、`tools/stress_test.py` `5384cf78…`、`bifa_rules.json` `3dfde804…`），无需重打。


## 多端接入 v0.18（2026-10-26，规则库未动）
让 WorkBuddy、Claude Code 等本地 AI 复用同一份案例库/素材库/工具链，**不复制数据**。

- 新增 `tools/sync_skills.py`：把 `SKILL.md` 与人设从 DSH 技能目录同步到
  `%USERPROFILE%\.workbuddy\skills\daliuren-bifa\`、`%USERPROFILE%\.claude\skills\daliuren-bifa\`、
  仓库 `skill\daliuren-bifa\`；`--check` 只比对（目标不存在则 SKIP，换机不误报）。
- 新增闸门 **G22 技能副本一致**（跑 `sync_skills --check`），`tests\test_skills_sync.py` 2 条
  （同步一致 + SKILL.md frontmatter 含 name/description——WorkBuddy 加载器认这两个键）→ 全套 **124 条 OK**。
- WorkBuddy 侧已落地：`~/.workbuddy/skills/daliuren-bifa/`（SKILL.md + 人设）、
  `~/.workbuddy/mcp.json` 增 `daliuren` stdio 服务（原文件已备份 `.bak-20261026-010658`），
  `DLR_MCP_ROOT` 指向仓库，`cases\`、`library\index.sqlite`、`古籍\` 全部原地读取。
- 验收：`gates.py` **22/22 PASS**；repo 模式 `mcp_probe.py --root .` 27 项 PASS；
  用 WorkBuddy 配置里的解释器按同一 command/args/env 跑 `server.py --check` rc 0。
- 报告：`..\古籍\22-本地AI接入指南.md`（三路线、配置、排错、明确不做）。

## MCP 服务 v0.17（2026-10-25，规则库未动）
按 m04829 的 D1–D4 定案（stdio／附带人设／独立数据包／技能与 MCP 双轨）落地 MCP 形态。

- 新增 `mcp_server/`：`core.py`（路径与数据加载、起盘、判法、截断）、`tools_pan.py`（`paipan`/`bifa_judge`）、
  `tools_cite.py`（`cite_book`/`keti_lookup`/`library_status`）、`tools_zhanli.py`（`zhanli_find`）、
  `server.py`（FastMCP：6 工具 + resource `daliuren://prompt/v10.3` + prompt `duanke_brief`；`--check/--print-config/--http`）。
- 新增 `tools/mcp_probe.py`（真子进程 JSON-RPC 冒烟 27 项）与 `tools/build_mcp_pack.py`
  （生成 `..\dist\daliuren-mcp`，打完当场跑 check＋probe）；`tools/gates.py` 增 **G21 MCP 服务**。
- **抓出并修掉 6 个 bug**：①占例 `partners` 是 int，`len()` 报 TypeError；②缺 `prompt_path()` 致副本哈希为空；
  ③probe 三处断言写错（字节数、资源 URI、未知工具走 `isError`）；④`case_text` 模式用空参数抹掉已解析的年命；
  ⑤**`tools/stress_test.py::build_pan` 时干硬编码「甲」**，时空整体错位（壬申日戌时应庚戌、空寅卯），
  改按五鼠遁计算（`hour_gan()`），改后 21 道闸门基线不变；⑥**`src/pan.py::parse_text` 一行只认一个标签**，
  `本命：戊子　行年：甲子` 的行年被吞，改为按标签位置切片。
- 验收：`unittest` **122 条 OK**、`gates.py` **21/21 PASS**、`mcp_probe.py` 27 项 PASS；
  数据包 56,363,398 B / 58 文件（books 21、units 25,784、rules 100、yin_rows 903、keti_dep 37），
  包内 `--check` 与 `probe` 均 rc 0；分发 zip `dist\daliuren-mcp-v1.0.0.zip`（22.8 MB）。
- 边界：本机 profile 未安装 `@deepseek-ai/dsh-mcp-client`，故「DSH 真正拉起」未实测（配置片段已给，
  待装插件后按 `--print-config` 接入）；包内 zhconv 会告警 `pkg_resources`，`requirements-mcp.txt` 已列 setuptools。

## 锚点课例 v0.16（2026-10-25，规则库未动）
新增 `cases\anchors\case_20261025_renshen_yikao.txt`：丙午年戊戌月壬申日庚戌时，月将卯，占女儿艺术高考（本命戊子／行年甲子）。
该课来自一次外部断课：盘面与引文全对，但断语漏掉三条命中，故立为锚点，专钉「命中层不得漏报」。

- 机判锚点：**命中第59法（华盖覆日，原注正举「如壬申、壬辰二日辰加壬为用」）、第86法（将逢内战，辰土克天后水）、第88法（干支乘墓）**；提示第3法（帘幕，夜占用昼贵巳，本命子上神巳）、第68法（制鬼，末传寅为子孙）。
- 结构课体：三奇／干奇（壬日干奇在酉，日奇入传）／天网（时支戌与初传辰同克日干壬）／元首／斩关／斩关发用。
- `bifa_check.py --selftest` 由 4 课扩为 5 课；`tests\test_bifa.py` 新增 3 条（命中集合、提示层不得升格、年命证据），全套 **100 条 OK**。
- 放在 `anchors\` 而非 `cases\` 根目录：它不是古籍所载课例，不该进书课名回归，567 课例与 85.43% 基线不受影响。

## V10.3 定稿 v0.15（2026-10-25，规则库未动）
按「评估→改→核查→落盘」收口提示词。定稿 367 行，正本 `..\大六壬提示词V10.3.md`，
生效副本 `C:\Users\Administrator\Documents\大六壬提示词V10.3.md`，技能副本
`.agents\skills\daliuren-bifa\prompts\大六壬提示词V10.3.md`（三份 sha256 相同）；旧草稿归档到 `docs\archive\`。

- **改掉的 4 处硬伤**：①「v0.4 覆盖 24 课体」过时且与「未入机判」清单纯重复（三奇/六仪/龙战/天网/天狱/九丑/游子实已实现）
  → 改为 33 标签表＋七级分级表（structural 22/alias 6/shensha 3/needs_month 3/quyong 1/needs_nianming 1/needs_hour 1）；
  ②基线 91.71%/无盘 65 → 90.97%/37（分母含八专新解锁 28 课）；③判据表不再把 alias（励德/淫泆）与 structural 并列；
  ④第八章接上 G18：集应钤 65 条占例可引 46、同课多经须双写；另补「软件三传为准 vs 课体引擎为准」的冲突裁决顺序。
- **引文行号逐条核到字**：斩关 L9186→**L9197**、三交 L9715→**L9717**、稼穑 L11952→**L11955**、
  铸印 L13027→**L8713**（且判据纠正为「中传戌而其地盘为巳（印加炉）」，原写「初传巳临戌/丑」是引擎实现口径、与原文不符）、
  闭口① 关键字改「元武」（底本 OCR 作元武，非玄武）、并精确化 斫轮 L8770／元胎 L11991／间传 L12119／度厄 L10239／励德 L11629。
  `src\pan.py`、`tests\test_keti_pan.py` 的注释行号同步更正（29 处）。
- **新工具 `tools\verify_prompt.py`**：P1 定稿态／P2 数字对账（重算 out\*.json）／P3 引文行号（**精确行匹配，去掉 ±1 容错**）／
  P4 名单一致（未入机判∩实现=∅）／P5 工具清单／P6 占类 21 类／P7 陈旧串／P8 三副本哈希／P9 闸门全绿；`skip_gates` 供闸门反向调用。
- **闸门 G20「提示词一致性」**：`tools\gates.py` 现 **20 道**；`tests\test_prompt.py` 5 条 → 全套 **97 条 OK**。
- SKILL.md 同步：人设优先级改「V10.3 定稿 → 生效副本/技能副本 → V10.2 兜底」；边界表改 85.43%/1143-1338、34 未入机判、书传核对 69/9/190/73；自检改 97 条/20 道。
- 实跑：`verify_prompt.py` 9/9 PASS、`gates.py` 20/20 PASS、`setup.ps1 -SkipInstall` 退出 0。


## P1 收口 v0.14（2026-10-25，规则库未动）

四项 P1 一起收：集应钤占例↔课盘打通、课名可判性分级、F1 取用收口，另加两处口径修正。

- **#8 `tools\link_jiying_zhanli.py`**：65 条集应钤占例按 `(日, 课序)` 钉到课盘，562 索引未收的 13 条
  回落 720 课全集并标「旁证（该书无盘）」。结果 **65/65 全接**，可引 46、旁证 20；
  有盘 52 条引擎三传与书全同。同课多条 5 组（甲子日三/六、丙寅日四、己巳日一、丙子日九）
  是「同一课在不同经、不同占类下的分断」，引证须注经名。闸门 **G18**；报告 `古籍\16`。
- **课名可判性分级 `data\keti_dep.json` + `tools\keti_dep.py`**：37 个集应钤课名分七级
  （structural 22／alias 6／needs_hour 1／needs_month 3／needs_nianming 1／shensha 3／quyong 1）。
  两个口径：全量名相 **85.43%（1143/1338）**、仅结构可判 **96.69%（935/967）**。
  八条证据：淫泆 15/15、九丑按日标（乙酉日第九课 L14024「元首 九丑 润下」）、轩盖 8/8 皆巳戌卯（铸印传）、
  励德扩及伏吟八专、天网需占时、天狱需月令、龙战需行年、赘婿 9/9。闸门 **G19**；报告 `古籍\17`。
- **F1 收口 `古籍\18`**：八专修正后**有盘 602 课三传与书 100% 一致**（初/中/末逐位相同），
  取用无分歧；56 处「课名不同」全是命名层级（返吟 23、重审→涉害 8、元首→涉害 6…），
  三传相同，清单 `out\f1_naming_queue.md`。残余仅 37 无盘课（15 有锚、22 无锚），
  D4「投人力核 24 处」降为 27 课、可一日毕。
- **测试**：新增 `tests\test_jiying_link.py` 4 条、`tests\test_keti_dep.py` 4 条 → 全套 **92 条 OK**；
  闸门 **19/19 PASS**；README 数字同步。

## F2 无盘归因 + 八专修正 v0.13（2026-10-25，规则库未动）

修出一个真 bug：八专日「有克」被误走特例法，2/3 的无盘课由此而来。

- **依据**：卷六 L7781「凡干支同位**無克**，取陽順陰逆三神為用」；L7844《訂訛》「八專…**克克照常，以克、賊、比、涉等項論**」；L7850「八專無克**又無遙克**」方用顺逆数。原 `src\qichuan.py::derive()` 把 `is_bazhuan()` 排在 `zei or ke` 之前，与 L7844 直接冲突。
- **改动**：`src\qichuan.py` 八专分支加 `and not (zei or ke)`，无克时先试遥克再顺逆三神；`src\pan.py::classify_ke()` 八专日有克者按 重审／元首／比用／涉害 命名，无克无遥克才称八专。
- **效果（720 课）**：盘可重建 574→**602**，无盘 65→**37**，课名命中 719/784=91.7%→756/831=**91.0%**（分母多了 28 课）；567 课例 85.4%／379／30.8% 全不动。
- **余 37 课归因**（新 `tools\diagnose_nopan.py`，用原文「初传X加Y」钉盘）：取用异 15（涉害 10——书取临孟仲之浅者，《大全》L7444-7450 恰以丁卯日丑加卯／亥加丑为明例而取亥；引擎从《大全》，记底本互歧）／初传同中末异 5／原文无锚 17；按三传是否合「相因」交叉：不合相因 17（书三传非法盘可出，疑讹字或串行）、特例课名 7、自洽 13。
- **F1 规模量准**：课名与引擎九宗门名冲突，49/602→**28/602**（八专命名归位后），与「无盘」同源，应改按「三传＋九宗门名双吻合」筛盘，不再逐条人工核。
- **产物**：`out\nopan_diag.json`／`out\nopan_diag.md`（37 行全表）、报告 `古籍\15-F2无盘归因与八专修正.md`；`tests\test_keti_pan.py` 加 2 条（甲寅日巳→辰午申、classify_ke 不名八专）→ **84 条**；闸门 G8 基线 0.917→0.909（分母变化），无盘基线 65→37，实跑 **17/17 PASS**。

## P1 书传核对 + 断语完整性 v0.12（2026-10-25，规则库未动）

给每条占例加两项「引证资格」——三传对不对得上、断语够不够格，不必再凭感觉判。

- **P1-7 `tools\mark_trio_verify.py`**：341 例标 `trio_verify`：书载三字全同 `agree` 69／三字有异
  `diff` 9／只载 1～2 字 `partial` 190／未载 `absent` 73。`partial` 另判「多重集包含」是否成立，
  对上 173／对不上 17（前缀法曾误判 136、保序子序列法仍误判 18，先后修正）。
- **P1-9 `tools\check_duan.py`**：537 条标断语状态：`complete` 341（≥30 字且含因果语）／
  `causal_missing` 139／`thin` 31／`no_duan` 26；另有 `cut` 151（原文被页面切断，引时须标「原文至此」）。
- **9 例 `diff` 已归因**：伏吟末传两说 2 例（书回初传、引擎从《大全》丁卯日例取冲）、取用分歧 1 例、
  八专取法 6 例（书作连茹/间传，引擎「中末俱重干上」——有书证：卷六 L7857 独足例三传酉酉酉）。记为 F3。
- **引证影响**：`diff` 不得用「三传相同」凑三比；`absent` 只能靠课体＋类神；`causal_missing` 须补引经法
  才可作主引；`no_duan` 只作事由旁证。
- **产物**：`out\duan_check.json`／`.md`、`out\zhanli_other_review.md`（P0-4 遗留 32 条中/低置信抽检表）、
  索引 md 增「书传核对」「断语」两列（断语须按占验号／课后序对齐，按行号 join 会整列落空）；报告 `古籍\14-书传核对与断语完整性.md`。
- **闸门**：新增 G16（341 全标／69-9-190-73／partial 173-17）、G17（537／341-139-31-26／cut 151）→ **17/17 PASS**；
  单测 82 条 OK（新增 `tests\test_p1_verify.py` 8 条）。

## P1 占类→可引案索引 v0.11（2026-10-25，规则库未动）

第八章取案原来要现翻 `out\huixuan_index.json`，现在有表可查。

- **新工具 `tools\build_yin_index.py`**：给每条占例算四样东西——课体（引擎判据＋书上课名归一）、
  三传（汇选真盘重建，集应钤取书中三传）、类神（按草案明文六类取四课三传中落宫与天将）、
  可比案数（同占类内「课体／三传／类神」占两项以上的条数，宽解）。级别：主库／孤证／旁证／未定类。
- **产物**：`out\yin_index_huixuan.md`（341 例，按占类分组，主库 228／孤证 58／未定类 55）、
  `out\yin_index_jiying.md`（562 课，旁证 44／未定类 518）、`out\yin_index.json`（机读）。
- **六类无主库可引**：盗贼、出行、兵战、婚姻、射覆、逃亡——引证时只能写「本类无可引之案，仅《集应钤》旁证 N 条」。
- **文档**：新增 `古籍\13-占类可引案索引.md`（用法四步、级别口径、统计表、抽核四例、六条边界）；
  `大六壬提示词V10.3-草稿.md` 第八步第 2 条加「先查表再取案」；`古籍\10-占类引证流程检验.md`
  顶部加读数修正（占验500 现 L9068／官爵，占验33 1400、224 4550、42 1530）；README 补索引一行。
- **闸门 G15** 锁死：汇选 341 行、主库 228／孤证 58／未定类 55、集应钤 562 且只许旁证/未定类。
- 验收：74 条单元测试 OK（新增 `tests\test_yin_index.py` 7 条）；`tools\gates.py` **15/15 PASS**。

## P0 收口 v0.10（2026-10-25，规则库第 10 法补课例/反例，机判逻辑未变）

按 `古籍\11-后续工作总览.md` 的 P0 四项逐项落地：

- **P0-1 第 10 法（朽木难雕）**：查明它早已是 auto（71/23/6），缺的是课例与反例。
  `bifa_rules.json` 第 10 法补 `cases`：正例 `cases/case_jiyingqian_xinhai08.txt`（辛亥日第八课，
  初传卯空、课体斫轮），反例 `cases/huixuan/hx_500_庚戌亥辰.txt`（占验500，庚上见卯空但初传戌，
  课体比用／知一／芜淫，邵彦和自云「徒有斫轮虚名」——象非格）。`bifa_check.py --selftest`
  改为三元组，实跑 4 课全 ✓（hx_500 命中 [21,64,69,85]，不含 10）。
- **P0-2 文档对齐**：README 改 66 条测试并补第 10 法课例/反例说明；04、06 报告顶部加历史快照提示。
- **P0-3 技能升级**：`%USERPROFILE%\.agents\skills\daliuren-bifa\SKILL.md` 重写，人设优先级
  V10.3 草稿 > V10.2 > 内置骨架，并写入 `library\cite.py` 用法、第八章四步引证、已知边界表、自检口令。
- **P0-4 占类回填**：新工具 `tools\fill_zhanli_other.py`，82 条「其他」逐条读占题/事由后提案
  （高 50／中 31／低 1），只回填高置信并留 `category_v1` 原判 → 「其他」82→32。
  提案表 `out\zhanli_other_proposals.md`，机读补丁 `out\zhanli_other_patch.jsonl`。

验收：`python -m unittest discover -s tests -t .` 66 条 OK；`tools\gates.py` 14/14 PASS。

## 占类引证流程检验 v0.9（2026-10-25，规则库未动）

**拿 341 例真盘去走 V10.3 第八章，先撞出一个数据缺陷**：索引里 34 组课例共用同一原文行
（如占验021 与占验023 都是 L1172），根因是从「占验NNN」标题猜位、遇目录页沿用上一案。

- 新工具 `tools\fix_index_lines.py`：取课例「原文：…」前若干字，在**去换行的底本连续串**
  中唯一命中再映射回物理行 → **341 例、341 个互不相同的行号**；G14 加断言，行号重复即 FAIL。
- 新工具 `tools\check_yinzheng.py`：按草案第八步四步逐例走，统计占类覆盖、候选池、
  三比的三种解法、孤证比例。
- 结论（341 例）：草案 16 类只覆盖 249 例，补「终身／流年／来意／谒见／占梦」后 286 例；
  候选池中位 52，零池 1（逃亡）；三比占两项 233 例（68.3%），只占一项 54 例，
  三项全无 3 例；若「三者不齐」按三项俱同解，只有 **23 例（6.7%）** 能凑两案。
- 草案已改：分类补五类；「三比」定宽解（占两项即可引，占一项标孤证）；
  类神写成可查定义（求财取财爻与日支财、疾病取官鬼白虎、官讼取官鬼朱雀……）；
  补「孤证不作定断」与「无案可引」固定格式；回归基线更新到 85.43%／91.71%。
- 测试 58 → **64 条**（`tests\test_yinzheng.py` 6 条）；闸门仍 14 道（G14 增行号唯一断言）。
- 文档：`古籍\10-占类引证流程检验.md`。


## 真年月课例（汇选）v0.8（2026-10-25，规则库未动）

**补上 08 号文档指出的缺口：** 集应钤 562 课年、月、占时为推定值，年月神煞类规则无从验证。

- 新工具 `tools\cases_from_huixuan.py`：《壬占汇选》占例题头「建炎己酉年九月甲子日卯将寅时」
  五要素俱全，解析后建 **341 个真盘课例**（`cases\huixuan\`），月干/时干按五虎遁、五鼠遁补正。
- 三道校验：以「日干支」为锚点避开占者生辰干扰；月将须合月建（正月亥、九月卯……中气前后收两位）；
  年取明文干支 / 太岁 / 年号+年数（70 余个年号表）。472 行占例 → 642 段 → 341 入册，
  无年 198、月将不合 103、重复 2。
- 书三传核对（遁干须合旬遁）：一致 69、线序错 9、无法核 263，**可核者一致率 88.5%**。
- 真盘上重新统计 9 条推定依赖规则：**8 条首次正常命中**（#60 太陽射宅 34、#39 太陽照武 19、
  #89 任信丁馬 13、#92 龍加生氣 7、#65 干墓併關 6、#71 病符尅宅 5、#19 胎財生氣 2、#72 喪吊 1），
  仅 #20 仍零触发；341 盘跑 100 法求值异常 0。
- 闸门 13 → **14 道**（G14 汇选真年月课例：≥331 例、0 失败、一致率 ≥0.85，现 14/14 PASS）；
  测试 52 → **58 条**（`tests\test_huixuan.py` 6 条）。
- 文档：`古籍\09-真年月课例-汇选.md`。


## 推定参数审计 v0.7（2026-10-25，规则库未动）

**发现的隐患**：`tools\cases_from_jiyingqian.py` 旧版把年、月写死为「丙午年 戊戌月」，
占时固定取「卯」——这三项《集应钤》原书根本没有，等于给 562 个课例伪造了年月神煞前提。

**修法三层：**

1. 生成器去掉假年月，课例第 8 行起写「【推定】……年、月、占时、月将为推定值（原书未载）」；
   月将与时支统一取卯（`yuejiang="卯", hz="卯"`），保证盘面自洽。
2. `src\rules.py` 新增 `ASSUMED_DEP_RULE_IDS = [19,20,39,60,65,71,72,89,92]`：
   推定盘上这 9 条 auto 规则只进 `hints` 并附 `_caveat`，不进 `hits`；真实盘（易兑排盘）
   照常进 `hits`。`bifa_check.py` 输出「数据：△ …」与「⚠」行。
3. 审计 `out\assumption_audit.json`：9 条依赖规则、4 条零触发（#19 #20 #27 #39）、
   562 个重建课例清单；删掉原先的「伪造年月、未声明依赖」两条错误结论。

**指标不变**（降级不影响回归）：567 课名义 85.4% / 课级全中 379 / 差异率 30.8%；
720 课课名命中 91.7% / 无盘 65 / 多解 3。原因：9 条中仅 #89 在 1 个重建课例上触发过。

**闸门与测试**：`tools\gates.py` 增至 13 道（新增 G12 课例推定标注、G13 推定依赖规则清单）；
`tests\test_assumed_data.py` 新增 5 条，全套 `discover` 由 47 → **52 条全过**。
数据说明文档：`古籍\08-课例数据说明.md`。


## 课体第二期 + F2 收口 v0.6（2026-10-25，规则库未动）

**F2（77 课无盘）查出两个真 bug：**

1. 四课重复（不备之课）时同一处贼克被数两次：`src/pan.py::_ke_relations`、
   `src/qichuan.py::_up_down_relations` 加 `seen` 去重（样例甲子日第三课，
   书「元首斩关」三传戌申午，引擎原误落涉害复等取子）。无盘 77 → 68。
2. 伏吟末传刑回初传未转冲：`src/qichuan.py::_fuyin` 增 `elif mo == chu → 取中传之冲`
   （依据卷六 L8023「若遇自刑，更用沖處也」、L8042「次傳複自刑，則末傳取沖」；
   书例丁卯/己卯日「卯子午」）。无盘 68 → 65。

**第二批课体 7 条 + 闭口通例**（判据全部落《六壬大全》行号，见 `src/pan.py::detect_keti`）：
三奇（卷六 L8312/L8326/L8340）、六仪（卷六 L8404）、龙战（卷八 L11185/L11224）、
天网（卷八 L10965）、九丑（卷九 L11455）、游子（卷八 L9538）、天狱（卷八 L10835）、
闭口补通例（卷十 L13666「旬尾加旬首即有閉口之意」）。

**指标变化（闸门已锁新基线）：**

| 指标 | 前 | 后 |
|---|---|---|
| 课例 567 · 名义命中 | 75.2% | **85.4%** |
| 课例 567 · 课级全中 | 294 | **379** |
| 课例 567 · 差异率 | 46.4% | **30.8%** |
| 720 课 · 课名命中率 | 88.64% | **91.71%** |
| 720 课 · 无盘 | 77 | **65** |

**不硬凑的部分（避免假精度）**：余 195 条名义漏判中，励德 27、龙战 25、天网 19、
淫泆 15、天狱 13、九丑 12 等依赖年命/行年、神煞层与昼夜贵人取法，课例缺年命，
实测放宽判据精度不足两成，故宁漏不造；余 65 课无盘已判明为取传法差异
（涉害深浅口径、昴星/别责取传、书课序非月将轮转、OCR 讹字），只记录不追。

**占类回填**：`tools/extract_zhanli.py` 扩 `ZHAN_MAP` + 占题清洗，新增来意/终身/
流年/谒见/占梦五类；「其他」193 → **82**（35.9% → 15.3%）；语料仍 537 条，
抽样 40/40 全文可回溯。

**测试与闸门**：新增 9 条锁定测试（四课去重、伏吟末冲、三奇/六仪/龙战/天网/
九丑/游子/天狱），总量 38 → **47 条**，`discover` 全绿；11 道闸门基线收紧为
差异率 ≤0.309 / 名义 ≥0.854 / 课级全中 ≥379 / 720 课命中 ≥0.917 / 无盘 ≤65，
实测 11/11 PASS。报告：`古籍\07-课体补全与F2报告.md`。

## 工程化收口 v0.5（2026-10-25，规则库未动）

起因：自查发现「测试全绿」含假象——`test_keti_pan.py`、`test_keti_vocab.py`
写的是普通函数 + 手写 `main()`，不是 `unittest.TestCase`，`unittest discover`
只收集到 `test_bifa.py` 的 17 条；换人或换机一跑，课体测试等于不存在。

- 测试接入标准门禁：两个文件改为「函数保留 + 动态注册进 TestCase」，
  新增 `tests/__init__.py`、`tests/test_gates.py`；现在
  `python -m unittest discover -s tests -t .` = **38 条**（17 + 14 + 6 + 1）。
- 新建 `tools/gates.py`：把报告里手抄的数字固定成 **11 道闸门**
  （课例 567/解析 0/三传 0/规则异常 0/差异率 ≤0.464/名义 ≥0.751/课级全中 ≥294/
  720 课命中率 ≥0.886/无盘 ≤77/多解 ≤3/书库 21 本），任一退步 exit 1。
- `tests/test_gates.py` 直接断言全部闸门，回归数字从此有代码守门。
- 路径去硬编码：`build_library.py`、`verify.py`、`cases_from_jiyingqian.py`、
  `check_zhanli.py`、`extract_zhanli.py` 改为 `DLR_BOOKS` 环境变量 +
  相对路径默认（`<repo>\..\古籍`）。
- 新增 `requirements.txt`（仅 `zhconv`）与 `setup.ps1`（装依赖 → 38 条测试 →
  11 道闸门，退出码即结论）；`setup.ps1` 保持纯 ASCII，避免 PowerShell 5.1
  无 BOM 按 ANSI 读取时中文串被截断。
- 清理 567 文件级的未关闭句柄：`regress_cases.py`、`keti_regress.py`、
  `rules.py` 的 `open().read()` 改为 `with`（不再刷 ResourceWarning）。
- `regress_cases.run()` / `keti_regress.run()` 改为返回指标 dict，供闸门与测试复用。

## 阶段 2（占类语料）完成记录（2026-10-25，规则库未动）

- 新建 `tools\extract_zhanli.py`、`tools\check_zhanli.py`；产出 `out\zhanli_corpus.jsonl`
  537 条（集应钤 65 ＋ 壬占汇选 472），`out\zhanli_stats.json`、`out\zhanli_check.md`。
- 清洗三类噪声：页眉页码、四课三传连串、OCR 讹字（卵→卯、占日→占曰、断日→断曰）。
  抽样全文回溯 40/40。
- 判类三轮试错后定为「只认占题短语」：已标 344 条、未标 193 条；人工核读 38/40 正确。
- 报告：`G:\Opencodeworkspace\deepseek\古籍\06-占类语料核检报告.md`；
  提示词草稿：`G:\Opencodeworkspace\deepseek\大六壬提示词V10.3-草稿.md`。

- 100 法：auto 71 / hint 23 / manual 6
- 底本：识典古籍《六壬大全》卷九、卷十（钦定四库全书本影印 OCR）
- 已验证：2026-10-14 辛酉课（25/32/37）、2026-10-19 丙寅课（21/63/76/79）、
  集应钤辛亥日第八课（10/76）

## v1.3 变更

- 第10法「朽木難雕别作爲」由 `hint` 升为 `auto`：
  - 条件：课体含「斫轮」（`pan.detect_keti`，初传卯而临申/戌）＋初传卯旬空。
  - 课例：`cases/case_jiyingqian_xinhai08.txt`（集应钤辛亥日第八课，月将申，
    三传卯申丑，卯空）。书证《毕法》云「此课卯木临于辛金之上，谓之斫轮，
    卯木空亡，则是朽木不可雕也」；《大全》卷十 L13027 同。
  - 至此「师」字批注所指「程序未机判斫轮课体」的旧限制解除；斧斤不利格
    （申酉空）仍未机判，未入 auto 条件。
- `engine.p_keti` 改为「输入课体 ∪ `detect_keti` 现判」，课体类规则不再依赖
  排盘软件是否给课体；当前 100 法中尚无其他法使用该谓词，故无连带变动。
- `bifa_check.py --selftest` 增第三课（集应钤辛亥日第八课，期望 {10,76}）。

## 课体识别 v0.2（2026-10-24，规则库未动）

- 新增 `src/keti_vocab.py`：课体正名/别名表（22 条，含 反吟→返吟、比用→知一、
  虎视/转蓬→昴星、自任/自信→伏吟、玄胎→元胎、杜塞→间传、无禄→无禄绝嗣 等），
  与 64 个课经正名、三合局正名表。
- `pan.detect_keti()` 增强：连茹/退茹并给「连珠」正名；三合局并给「曲直/炎上/从革/润下」；
  遥克细分「蒿矢」（上神克日）/「弹射」（日克上神）。
- 新增 `tools/keti_regress.py`：以《大六壬集应钤》720 课做回归——暴力枚举月将加时
  的 12 种旋转量，用九宗门反推三传与书中三传比对，重建天地盘后再比对课名。
  实测：可解析三传 639/717，可重建盘 562（78.4%，多解 3），课名命中 496/766（64.8%）。
  报告见 `G:\Opencodeworkspace\deepseek\古籍\03-课体回归报告.md`。
- 新增 `tests/test_keti_vocab.py` 6 条测试；`tests/test_bifa.py` 17 条无回归。

## 课体判据 v0.3（2026-10-24，规则库未动）

在 v0.2 的基础上补 8 个课体判据，全部先从《六壬大全》取证原文再写码，注释带卷/行号：

| 课体 | 判据 | 原文（大全） |
|---|---|---|
| 元胎 | 三传皆为四孟（寅申巳亥） | 卷九 L11991「凡孟神發用，傳皆四孟」 |
| 斩关 | 魁罡（辰/戌）临干上或支上 | 卷七 L9197「魁罡加日辰發用」 |
| 斩关发用 | 正格：初传辰/戌，且临日干寄宫或日支 | 同上，例 L9219 |
| 间传 | 三传两步差皆 +2（顺）或 +10（逆） | 卷九 L12119「凡課間位作三傳」 |
| 三交 | 三传皆为四仲（子午卯酉） | 卷八 L9717《曾门》 |
| 度厄 | 四课三上克下（幼）或三下贼上（长） | 卷八 L10239 / L10262 |
| 稼穑（五坟） | 三传皆辰戌丑未 | 卷九 L11955《心镜》 |
| 斫轮 | 初传卯，地盘为申（庚）或戌（辛） | 卷七 L8770 |
| 朽木难雕 | 斫轮且初传卯空亡 | 卷十 L13027 |
| 铸印 | 中传戌而戌临巳 | 卷七 L8713 |

回归：课名命中 **677/766 = 88.4%**（首轮 64.8%）；剩余 89 例中 24 例属「取用分歧」
（重审 11 / 元首 8 / 知一 5），65 例为长尾小天将／别格课体。
`tests/test_bifa.py` 的 `test_case1_parse` 期望由 `{"涉害"}` 改为 `{"涉害","度厄"}`
——该课四课三下贼上，补全判据后才暴露的真实课体。
另新增 `tests/test_keti_pan.py`：9 条判据锁定测试（元胎/斩关/间传/三交/度厄/稼穑/斫轮/朽木难雕/铸印），
用例盘由 `out/keti_regress.json` 的 (日, 月将) 复原，可复现。

## 课体判据 v0.4（2026-10-24，规则库未动）

第一批补课体（五条判据，仍先取原文再写码）：

| 课体 | 判据 | 原文（大全） |
|---|---|---|
| 闭口 | ①地盘旬首之上神乘玄武；②初传为旬尾而临地盘旬首；③旬首临旬尾（变格） | 卷十 L13640「地盤旬首上神乘元武者」／L13654「旬尾加旬首為發用者例」／L13666「但旬尾加旬首即有閉口之意」 |
| 励德 | 贵人（天乙）临地盘卯或酉 | 卷九 L11629「凡天乙立卯酉，為勵德課」 |
| 芜淫 | 支上神克日干 且 干上神克日支 | 卷八 L10172「蕪淫乃干支上神互克下」／卷十一 L13998 |
| 解离 | 日干克支上神 且 日支克干上神 | 卷八 L10172「解離乃干支互克上神」 |
| 淫泆 | 初传卯/酉 且 乘天后或六合 | 卷八 L9911「凡課初傳卯酉為用，將乘後合」 |

回归（《集应钤》567 课例，`tools/regress_cases.py`）：

- 课体名实例命中 **878/1338（65.6%）→ 1006/1338（75.2%）**
- 课级全中 **237 → 294**；课级差异率 **56.8% → 46.4%**
- 720 课口径（`tools/keti_regress.py`）**665 → 679/766 = 88.6%**
- 三传与文件不符仍为 **0**，规则求值异常 **0**

两处标注歧义（不强行拟合，已在《04-课例回归报告》记录）：
1. 《集应钤》书标「淫泆」15 课，九宗门归类分散（元首 6/重审 4/涉害 3/遥克 2），无一合于卷八判据，疑为神煞/别名混用；
2. 书标「闭口」89 课，卷十判据只能覆盖 50 课，余者疑另有神煞义。

测试：`tests/test_keti_pan.py` 9 → 14 条（新增闭口/励德/芜淫/解离/淫泆）；
`test_bifa.py` 的 `test_case1_parse` 期望改为 `{"涉害","度厄","励德","解离"}`——该课辛酉金克卯木（干上神）
与寅木（支上神），正是解离本象；贵人临卯，正是励德。

## v1.2 变更

- 第73法「前后逼迫难进退」由 `hint` 升为 `auto`：
  正格＝三传连茹而初二传旬空 ＋ 六处见官鬼（注文壬寅日辰巳午例）。
- 新增谓词 `guiben`（归本宫：某支回归地盘本家宫后，该宫上神与其五行关系），登记于 `docs/SCHEMA.md`。
- 注文「初传被下克，归本宫又被上神克」一式，因注文自云「还似」逼迫，属近似而非正格，
  录为第73法 `subcases`（子格），**不进命中**；实测丙寅、庚辰两课均满足该子格。
- 新增两个合成回归课例（非实际占例）：
  `cases/case_20261023_renyin_lianru.txt`（正格命中）、`cases/case_20261023_gengchen_fanyin.txt`（子格不命中）。
- 单元测试 11 → 17 项。

## v1.1 变更

- 增补 `--benming` / `--xingnian` / `--event` 参数。
