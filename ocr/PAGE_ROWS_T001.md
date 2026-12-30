# Page-input rows re-measured on T-001 layout

Date: 2026-12-30. Scope: the 136 items of the canonical OCR subset, scored
against `ocr/ocr_page_reference.json` only (full-page reference), with the same
`score_one` + `aggregate` path as `ocr/full_table.py` (`ocr/score_t001_page.py`).
No reference, run, scores or table file was overwritten. `ocr/OCR_TABLE.md`,
`README.md` and `AGENTS.md` were not edited.

Physical change under T-001: format D now draws the figure at its exact native
source pixel width instead of a capped width. 175 of 1,551 items are drawn on a
widened page (`source_width + 64 + 260`); 15 of those 175 are in this 136-item
OCR subset, with page widths 1266 to 1544 px.

New artefacts: `ocr/*_t001_run.json` and `ocr/*_t001_scores.json`. The old
numbers below are copied from the current `ocr/OCR_TABLE.md` (table B) and are
kept as pre-T-001 evidence only.

---

## Tesseract `ben+eng`, page input (`--psm 11`, tessdata `~/.opencode/tessdata`)

Runner: `ocr/_tess_integrated.py` protocol, re-run as `ocr/tesseract_page_t001.py`
on the current `formats/integrated_mm/*.png`. New files:
`ocr/tesseract_page_t001_run.json`, `ocr/tesseract_page_t001_scores.json`.
n = 136. Input: page (D), T-001 layout.

| metric | old (pre-T-001) | new (T-001) | change |
|---|---|---|---|
| Recall | 62.0 | 64.5 | +2.5 |
| F1 | 62.2 | 64.4 | +2.2 |
| CER-seq | 44.5 | 44.8 | +0.3 |
| bagCER | 27.4 | 24.9 | −2.5 |
| WER | 55.4 | 55.4 | +0.1 |
| BLEU | 44.7 | 46.3 | +1.6 |
| ANLS-W | 24.5 | 25.5 | +1.0 |
| ANLS-C | 39.4 | 41.5 | +2.1 |

Moved by more than 1 point: **yes** — Recall (+2.5), F1 (+2.2), bagCER (−2.5),
BLEU (+1.6), ANLS-C (+2.1), and ANLS-W (+1.03, just over 1). CER-seq and WER
moved by 1 point or less.

## Gemini 3.1 Flash Lite, page input

Runner: `ocr/vlm_ocr.py` protocol (same model
`gemini-3.1-flash-lite-preview`, same transcription prompt, same call shape),
re-run as `ocr/gemini_page_t001.py` on the current renders for all 136 items.
New files: `ocr/gemini-3.1-flash-lite_page_t001_run.json`,
`ocr/gemini-3.1-flash-lite_page_t001_scores.json`.
n = 136. Input: page (D), T-001 layout.

| metric | old (pre-T-001) | new (T-001) | change |
|---|---|---|---|
| Recall | 95.4 | 94.9 | −0.5 |
| F1 | 93.6 | 93.1 | −0.5 |
| CER-seq | 10.4 | 16.2 | +5.8 |
| bagCER | 3.2 | 3.7 | +0.5 |
| WER | 13.8 | 18.9 | +5.1 |
| BLEU | 87.1 | 84.0 | −3.1 |
| ANLS-W | 87.6 | 82.7 | −4.9 |
| ANLS-C | 89.4 | 84.0 | −5.4 |

Moved by more than 1 point: **yes** — CER-seq (+5.8), WER (+5.1), BLEU (−3.1),
ANLS-W (−4.9), ANLS-C (−5.4). Recall, F1 and bagCER moved by 1 point or less.

Note: the stored pre-T-001 run (`ocr/vlm_ocr_run.json`) holds only 28 usable
items for this model, while the current table prints n = 136. The old numbers in
the table above are the published ones, quoted for reference; the new run has a
full n = 136.

## dots.ocr, page input

Runner: `ocr/dots_ocr.py` (llama.cpp on port 8083, `dots.ocr` Q4_K_M, prompt
"Use OCR mode to extract the text from the image."). **BLOCKED** — not
re-measured. Port 8083 does not answer and the weights are gone from this disk:

```
URLError: <urlopen error [WinError 10061] No connection could be made because
the target machine actively refused it>
ls: cannot access 'D:/llms/vision/dots-ocr': No such file or directory
```

No server was started or reconfigured. Old numbers (current `ocr/OCR_TABLE.md`,
table B, n = 136, page (D)) remain the only evidence for this row:

| metric | old (pre-T-001) | new (T-001) |
|---|---|---|
| Recall | 71.0 | blocked |
| F1 | 74.0 | blocked |
| CER-seq | 35.3 | blocked |
| bagCER | 23.6 | blocked |
| WER | 36.3 | blocked |
| BLEU | 56.0 | blocked |
| ANLS-W | 58.5 | blocked |
| ANLS-C | 62.3 | blocked |
