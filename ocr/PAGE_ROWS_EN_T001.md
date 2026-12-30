# English page-input rows re-measured on T-001 layout

Date: 2026-12-30. Scope: the 136 items of the canonical OCR subset, scored
against `ocr/ocr_page_reference_en.json` only (English page reference), with the
same `score_one` + `aggregate` path as `ocr/full_table.py`. No reference, run,
scores or table file was overwritten. `ocr/OCR_TABLE.md`, `README.md` and
`AGENTS.md` were not edited. The Bangla side is already recorded in
`ocr/PAGE_ROWS_T001.md`; this file covers only the English arm and cites that
file rather than rewriting it.

Physical change under T-001: format D now draws the figure at its exact native
source pixel width instead of a capped width. 15 of the 136 English items are
drawn on a widened page (`source_width + 64 + 260`).

New artefacts: `ocr/tesseract_en_page_t001_run.json`,
`ocr/tesseract_en_page_t001_scores.json`, `ocr/rapidocr_en_page_t001_run.json`,
`ocr/rapidocr_en_page_t001_scores.json`. The old numbers below are copied from
`ocr/ocr_en_cli_scores.json` (pre-T-001 English renders) and are kept as
pre-T-001 evidence only.

---

## Tesseract `ben+eng`, page input (`--psm 11`, tessdata `~/.opencode/tessdata`)

Runner: `ocr/tesseract_en_page_t001.py` on the current
`formats_en/integrated_mm/*.png`. n = 136. Input: EN page (D), T-001 layout.

| metric | old (pre-T-001) | new (T-001) | change |
|---|---|---|---|
| Recall | 71.2 | 74.3 | +3.0 |
| F1 | 72.6 | 74.9 | +2.4 |
| CER-seq | 31.8 | 32.6 | +0.8 |
| bagCER | 17.1 | 14.7 | -2.4 |
| WER | 45.3 | 45.7 | +0.4 |
| BLEU | 56.7 | 58.3 | +1.6 |
| ANLS-W | 41.2 | 42.3 | +1.1 |
| ANLS-C | 61.7 | 60.6 | -1.1 |

## RapidOCR, page input

Runner: `ocr/rapidocr_en_page_t001.py` on the current
`formats_en/integrated_mm/*.png`. n = 136. Input: EN page (D), T-001 layout.

| metric | old (pre-T-001) | new (T-001) | change |
|---|---|---|---|
| Recall | 54.5 | 58.4 | +3.9 |
| F1 | 61.9 | 65.3 | +3.4 |
| CER-seq | 31.0 | 30.9 | -0.1 |
| bagCER | 21.3 | 21.2 | -0.1 |
| WER | 52.5 | 50.3 | -2.2 |
| BLEU | 52.1 | 53.8 | +1.7 |
| ANLS-W | 28.4 | 31.9 | +3.4 |
| ANLS-C | 64.3 | 64.8 | +0.4 |

## Not re-measured here

- DeepSeek V4.1 Flash: not re-measured here. It needs a free-tier app session,
  scheduled separately.
- dots.ocr: not re-measured here. Its weights are gone from disk (port 8083
  refused, `D:/llms/vision/dots-ocr` missing); no server was started or
  reconfigured. Old numbers remain the only evidence for this row.

For the Bangla-side page rows and the blocked dots.ocr row, see
`ocr/PAGE_ROWS_T001.md`.