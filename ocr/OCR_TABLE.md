# OCR results — the canonical table

**Canonical state, 2026-12-01.** Every system ran the full **n = 136**. This file and
`README.md` are the canonical record; `AGENTS.md` states the same for new sessions.
Nothing in `stale/` may be quoted — see `stale/DO_NOT_USE.md`.

Sample: 136 questions on 136 distinct figures (seed 20261005), one question per figure.
References: figure-only (table A) and full-page (table B). The two are different tasks and
are not compared across.

---

## A. Figure-only reference — VMMU-aligned

Can the system read the Bangla figure? Sorted by F1.

| System | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash** | 136 | figure crop | 76.6 | **74.0** | **37.8** | **20.6** | **54.1** | **57.2** | **55.6** | **60.2** |
| Qwen3-VL-8B | 136 | figure crop | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| Qwen3.5-4B | 136 | figure crop | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| Gemma-4-E4B | 136 | figure crop | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| Gemini 3.1 Flash Lite | 136 | page (D) | **90.4** | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| Nanonets-OCR2-3B | 136 | figure crop | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| Tesseract `ben+eng` (figure) | 136 | figure crop | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| RapidOCR | 136 | figure crop | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| LFM3-VL-2B | 136 | figure crop | 28.6 | 26.3 | 114.1 | 50.3 | 134.9 | 12.9 | 9.8 | 15.3 |
| dots.ocr | 136 | page (D) | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| Tesseract `ben+eng` (page) | 136 | page (D) | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |
| OvisOCR2 | 136 | figure crop | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |

---

## B. Full-page reference — document transcription

Reproduce everything printed on the page. Sorted by F1.

| System | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 3.1 Flash Lite | 136 | page (D) | 95.4 | **93.6** | **10.4** | **3.2** | **13.8** | **87.1** | **87.6** | **89.4** |
| dots.ocr | 136 | page (D) | 71.0 | 74.0 | 35.3 | 23.6 | 36.3 | 56.0 | 58.5 | 62.3 |
| Tesseract `ben+eng` (page) | 136 | page (D) | 62.0 | 62.2 | 44.5 | 27.4 | 55.4 | 44.7 | 24.5 | 39.4 |
| Qwen3-VL-8B | 136 | figure crop | 22.1 | 29.8 | 123.4 | 72.7 | 131.2 | 9.2 | 5.8 | 8.1 |
| Qwen3.5-4B | 136 | figure crop | 21.9 | 29.0 | 108.4 | 71.2 | 120.2 | 8.9 | 4.0 | 5.2 |
| Gemma-4-E4B | 136 | figure crop | 19.7 | 26.2 | 145.2 | 72.7 | 124.8 | 7.3 | 4.2 | 4.5 |
| Nanonets-OCR2-3B | 136 | figure crop | 17.1 | 22.8 | 102.9 | 74.6 | 106.6 | 7.7 | 4.6 | 6.4 |
| Tesseract `ben+eng` (figure) | 136 | figure crop | 15.5 | 19.4 | 81.9 | 78.0 | 88.3 | 5.4 | 1.8 | 3.3 |
| RapidOCR | 136 | figure crop | 9.7 | 14.1 | 88.8 | 86.7 | 92.0 | 3.0 | 0.8 | 0.9 |
| OvisOCR2 | 136 | figure crop | 5.8 | 7.4 | 91.3 | 89.7 | 95.4 | 0.8 | 0.0 | 0.0 |

LFM3-VL-2B was evaluated on figure crops only; it has no row in table B.

---

## Notes

- `n` is 136 for every row in both tables. No row is partial, extrapolated or padded.
- `bagCER` is the order-insensitive multiset CER and is the primary figure-OCR measure.
  `CER-seq` is order-sensitive Levenshtein over grapheme clusters.
- ANLS-W/C follow OCRBench v2 (threshold 0.5, mean over items).
- Figure-crop and page-input runs are not interchangeable; the input column is part of each
  result. Do not compare across the two input conditions.
