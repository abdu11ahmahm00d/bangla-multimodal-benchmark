# OCR results — all systems, one table

Single source of truth for OCR numbers. Values are **as recorded in the existing
result files** — nothing recomputed. Sources: `ocr/OCR_RESULTS.md`,
`ocr/*_scores.json`, `research notes/03-ovisocr2.md`.

**Read the `n` column before comparing anything.** These rows were produced at
different times against different denominators. They are not all mutually
comparable, and pretending otherwise is how a wrong headline happens.

## Main table

| system | n | recall | F1 | CER-seq | CER-bag | WER | BLEU | ANLS-W | ANLS-C | runaway |
|---|---|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite-preview | 29 | 85.2 | 78.9 | — | 26.5 | 36.5 | 57.5 | — | — | — |
| **qwen3vl-8b** | **126** | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** | 9 (7.1%) |
| dots.ocr | 136 | **62.1** | 64.4 | 60.1 | 24.5 | 54.1 | 34.0 | 36.6 | 45.5 | 0 |
| **qwen3.5-4b** | **126** | 57.9 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 | 8 (6.3%) |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | 49.7 | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 | 0 |
| gemma-4-e4b | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 | 0 |
| OvisOCR2 | 34 | 5.3 | — | — | 88.6 | 95.0 | 1.1 | 0.0 | — | 62% |
| qwen3vl-4b-thinking | 4 | 25.0 | 25.0 | — | 71.2 | — | — | — | — | — |
| **RapidOCR** | 136 | **0.0** | — | — | — | — | — | — | — | — |

Bold = best within its own comparable group, not across the whole table.

**RapidOCR is retained deliberately.** It produced **0 of 1,478 Bangla words** — not a low
score, the absence of the capability being measured — while reading **716/1,020 (70.2%)** of
the Latin/digit words, the best English reading in the experiment. That dissociation isolates
script coverage as a first-order variable and rules out "the figures are just hard" as an
explanation for the weak Bangla numbers across this project. See
`research notes/10-rapidocr.md`.

## The same comparison, restricted to the 126 verified-clean basis

This is the only fully matched four-way comparison available.

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 126 | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** |
| **qwen3.5-4b** | 126 | 57.9 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 |
| **gemma-4-e4b** | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 |
| dots.ocr | 126 | 56.1 | 58.5 | 62.6 | — | — | — | 35.1 | — |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | 49.7 | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 |

On this basis **a general VLM beats the dedicated OCR specialist**: qwen3vl-8b over dots.ocr
on F1 (67.5 vs 58.5), CER-seq (41.2 vs 62.6) and ANLS-W (50.0 vs 35.1). The 126-basis dots.ocr
row was recovered from `research notes/02-dots-ocr.md`, which had recorded it all along.

**The 4B wins bagCER** (19.6 vs the 8B's 21.8) — the order-insensitive measure that
`06-shared-infrastructure.md` argues is primary for figures. Size helps ordering, not
recognition. State it that way rather than picking the flattering column.

Tesseract's 126-basis row is still missing — that is the one gap left in this table.

## Comparability groups

| group | members | status |
|---|---|---|
| **126 verified-clean** | qwen3vl-8b, qwen3.5-4b, gemma-4-e4b | **mutually comparable** |
| **136 renders** | dots.ocr, Tesseract `ben+eng` | comparable to each other |
| 29 quota-capped | gemini-3.1-flash-lite | standalone; paired Tesseract row exists at n=29 |
| 34 stratified | OvisOCR2 | standalone; paired dots/Tesseract rows exist at n=34 |
| 4 figures | qwen3vl-4b-thinking | negative result, documented |

**The gap that matters:** the 126 group and the 136 group do not overlap on a
common basis. Any cross-group claim — including "a general VLM beats the OCR
specialist" — is **not yet defensible** until dots.ocr and Tesseract are
re-scored on the 126 basis.

## Controls (different task — plain prose, not figures)

These prove the pipeline works. They are not comparable to the table above.

| system | BLEU | F1 | CER | WER | Bangla words |
|---|---|---|---|---|---|
| Tesseract `ben`, plain Bangla prose | 88.81 | 94.47 | 8.91 | 8.78 | 91.7% |
| RapidOCR | — | — | — | — | **0 of 1,478 — dropped**, no Bengali capability |

## External comparators (literature, not our runs)

| benchmark | lang | n | F1 | CER | WER | BLEU |
|---|---|---|---|---|---|---|
| IndicVisionBench-OCR, Gemma-3 | bn | ~88 | — | 24.41 | 42.15 | — |
| IndicVisionBench-OCR, LLaMA-4 | bn | — | — | 13.21 | 31.52 | — |
| VMMU, 5 proprietary VLMs (mean) | vi | 210 | 94.30 | 6.59 | 9.33 | 89.01 |

## Notes on individual cells

- **gemini-3.1-flash-lite** appears as CER 27.2 in `OCR_RESULTS.md` §"The VLM contender"
  and as bagCER 26.5 in the handoff. The two are different metrics and the source does not
  label which is which in every place. Shown here as bagCER 26.5; **unresolved.**
- **OvisOCR2** is a document-layout model, not a text reader. Recall 5.3%, 62% runaway
  (23 of 34 hit `finish_reason: length`). A full 136 run was estimated at ~90 min and
  deliberately skipped — n=34 already characterises a categorical capability gap.
- **qwen3vl-8b** ran at `-c 2048` **without** `-ctk q8_0 -ctv q8_0`. llama.cpp warns Qwen-VL
  wants ≥1024 image tokens, so the image consumed half the context. **This row is a floor,
  not a ceiling** — re-run before quoting.
- **gemma-4-e4b** scores n=125 because `PHYS_04c29525` returns a degenerate empty
  (`ct=1, finish=stop`). Verified by eye: the label is `পাম্প`, which qwen reads exactly.
  A real model failure, not a reference defect. Empties are never checkpointed.
- Weights for dots.ocr, OvisOCR2 and gemma-4-e4b were **deleted 2026-10-19** to reclaim
  8.5 GB. All results survive in git.