# NOTICE — sources, provenance and third-party rights

## 1. Project code
- `daliuren-bifa/**` Python / PowerShell sources, `tests/`, `tools/`, `mcp_server/`, `src/` — **MIT** (see `LICENSE`).
- Documentation, prompts, rule base, indexes, extracted corpora — **CC BY 4.0** (see `LICENSE-DATA`).

## 2. Classical texts (`古籍/` — 11 originals)
Public-domain works of Chinese classical literature (Ming/Qing and earlier editions):
《六壬大全》《大六壬指南》《大六壬心镜》《六壬断案》《六壬粹言》《大六壬说约》
《壬学琐记》《一字诀玉连环》《大六壬苗公射覆鬼撮脚》《大六壬集应钤》《壬占汇选》.

The full texts in this repository are **OCR transcriptions** produced from public
digital editions (e.g. the 《六壬大全》 base text is noted in `daliuren-bifa/README.md`
as 识典古籍 `SK1599`). OCR errors are kept **as-is** — the project never silently
rewrites a source character; citations always carry the physical line number so
the original can be checked. Corrections, if any, are tracked in
`daliuren-bifa/docs/校勘说明.md`.

## 3. Modern commentaries (`古籍/今人/` — 10 titles)
《大六壬指南诠解》《大六壬指南占验今诠》《毕法赋全解》《大六壬64课经解注》
《大六壬理法易简》《大六壬断法述要》《六壬金针》《六壬神将释》
《大六壬九大类象系统》《大六壬特训班讲义》 — by **北海闲人** (author).

**These works remain the property of their author.** They are included here for
**non-commercial research and study** only, are tagged as a separate evidence
tier (`[C]` — modern, never usable as a primary citation) throughout the engine,
and are never transcribed into the generated indexes as if they were ancient
originals. **If you are the rights holder and want any of this content removed,
please open an issue and it will be taken down promptly.**

## 4. Extracted cases and indexes (`out/`, `cases/`)
- `cases/huixuan/` (341 real-dated cases) and `out/zhanli_corpus.jsonl` (537 case
  records) are extracted from 《壬占汇选》 and 《大六壬集应钤》 with case numbers and
  physical line numbers retained.
- `cases/jiyingqian/` (562 lessons) are chart reconstructions from 《大六壬集应钤》
  whose year/month/hour/month-general values are **inferred** — marked "推定"
  everywhere and treated as such by the rule engine.
- `out/duan_an_index.json` (179 cases) is extracted from 《六壬断案》 (attributed to
  Shao Yanhe, Song dynasty).
- `data/bifa_rules.json` (100 rules) is an original computer-readable encoding of
  the *Bi Fa Fu* (《毕法赋》, Song dynasty, public domain), with original text,
  annotation excerpts and source line references.

## 5. Fonts / images / trademarks
None bundled.

## 6. Disclaimer
This is research / cultural-heritage software for the classical *Da Liu Ren*
divination system. Its outputs are traditional interpretations and must not be
used as medical, legal, financial, psychological or life advice.
