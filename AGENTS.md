# Agent brief — canonical state

**Read this first. It is the only canonical state.** Date: 2026-12-01.

The OCR benchmark ran the full **n = 136** for every system. Any count below 136, any
"partial run", "quota-capped", "dropped at 34" or "125/126" statement is historical and
void. Those files were moved to `stale/`; see `stale/DO_NOT_USE.md`. Never quote them.

Canonical files:

- `README.md` — canonical results table and project overview
- `ocr/OCR_TABLE.md` — canonical table for both reference sets
- `BASELINE.md` — sample, input conditions, references, run protocol
- `PROJECT_LOG.md` — dated log; the 2026-12-01 entry is the canonical record

## Canonical results — figure-only reference, sorted by F1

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

The full-page reference table is in `ocr/OCR_TABLE.md`.

## Rules for a new session

1. Every system is **n = 136**. Do not reintroduce partial denominators.
2. Figure-crop and page-input runs are not comparable. Keep the input column.
3. Do not quote, merge or "fix" anything under `stale/`.
4. The Qwen entry is written as **Qwen3.5-4B** in results tables.
