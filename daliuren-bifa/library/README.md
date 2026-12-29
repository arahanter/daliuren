# 大六壬典籍引文库 · 阶段1产物

本目录是「古籍入库」六阶段方案中 **阶段0（数据治理）+ 阶段1（切片器 + 引文库）** 的落地产物。
目的是让断课时每一条引用都能回指到原书的具体卷、课、行号，做到 **引必可查、不编原文**。

## 一、目录结构

```
library\
├── build_library.py     切片器：原书 → units（段落级）+ meta（卷结构）+ index.sqlite
├── cite.py              检索器：命令行引证，返回 tier/书名/卷/课次/行号/OCR告警
├── verify.py            验收器：每书回读抽样 + 覆盖率 + 结构断言
├── index.sqlite         FTS5 索引（units 表 + fts 虚拟表，bigram 预切分）
├── meta\                00-manifest.json + 每书一份卷级结构清单（.md）
└── units\               每书一份 .jsonl，一行一个 unit
```

## 二、语料白名单（21 种）

| tier | 含义 | 书目 |
|---|---|---|
| A | 原典（断课的第一顺位依据） | 六壬大全、大六壬指南、大六壬指南诠解、大六壬集应钤、壬占汇选、六壬粹言、六壬心镜、大六壬说约、六壬断案、六壬神将释、六壬金针、大六壬理法易简、壬学琐记、一字诀玉连环、苗公达课、大六壬灵觉经 等 |
| C | 今人（北海闲人）著作 | `G:\Opencodeworkspace\deepseek\古籍\今人\` 下 10 种，**仅作理解与提示，不得充当古籍依据** |

`大六壬指南 (2).txt` 与 `大六壬指南.txt` 逐字节相同，重复件只排除扫描、不删除原文件。

## 三、依赖

```powershell
python -m pip install zhconv     # 繁简归一，必需；缺失时脚本降级为恒等转换
```

已装：`C:\Users\Administrator\AppData\Local\Python\pythoncore-3.14-64\python.exe`（3.14.4）。

## 四、常用命令

```powershell
$py = "C:\Users\Administrator\AppData\Local\Python\pythoncore-3.14-64\python.exe"
$env:PYTHONIOENCODING = "utf-8"

# 1) 重建索引（原书更新后跑；约 1~2 分钟）
& $py "G:\Opencodeworkspace\deepseek\daliuren-bifa\library\build_library.py"

# 2) 验收（每书回读 5 条 + 覆盖率 + 结构断言）
& $py "G:\Opencodeworkspace\deepseek\daliuren-bifa\library\verify.py"

# 3) 检索引证
& $py "G:\Opencodeworkspace\deepseek\daliuren-bifa\library\cite.py" 涉害 --top 3
& $py "G:\Opencodeworkspace\deepseek\daliuren-bifa\library\cite.py" 毕法 --book 六壬大全 --top 2
& $py "G:\Opencodeworkspace\deepseek\daliuren-bifa\library\cite.py" 斫轮 --tier A --json
```

## 五、当前验收结论

- **21 书 / 25,784 units**，索引与 units 数量一致（25,784 = 25,784）。
- 每书回读抽样 5/5 OK（共 105 条），汉字覆盖率 **100.0%**。
- 结构断言：集应钤 lesson=**720**（60 日 × 12 课全覆盖）、汇选 case=**473**；LIKE 校验 伏吟 598、涉害 382、斫轮 163、拱贵 5。
- `verify.py` 总结：**PASS**。

## 六、繁简处理（关键）

语料繁简混杂：大全、指南为繁体（`畢法`），毕法赋全解等为简体（`毕法`）。
索引与查询两端统一经 `zhconv.convert(x, "zh-cn")` 后再做 **bigram 预切分**，
因此「简查繁」「繁查简」均能命中；单纯 `trigram` 方案对 2 字词（如「玄胎」）零命中，已弃用。

## 七、已知残留（不阻塞）

1. 粹言出现「卷十三/卷十四」——目录页数字误识，实际 12 卷。
2. 大全缺「卷一」卷标题（OCR 丢页头），首段以「卷」前内容归入卷首。
3. 指南部分卷 heading 沿用上一卷卷名（`終` 行后未即时刷新时）。
4. 断案、说约、今人多数书无卷级 metadata，只保留行号定位。
5. 单条 unit 为**完整段落**，不按字数截断；引用时如需短句，由调用方按句读截取，原文不删。
