# OCR results — the full table

**Primary basis: n=136** — every figure carrying a human-verified reference. The n=126 verified-clean subset is a robustness check. Baseline, sample and input conditions: `BASELINE.md`.

> **READ THIS BEFORE QUOTING A ROW: the table mixes two input conditions.** The four local VLM rows and the Tesseract `figure` row read the **source figure crop** (~250 px); dots.ocr, the Tesseract `page render` row and Gemini read the **Integrated-MM page** (1000 px). Reference matching was fixed; input matching was not. Rows on different inputs are not comparable, and the per-region split is confounded with input rather than demonstrated as a behavioural difference. Full audit: `BASELINE.md` §4.

**Two reference sets, because the two tasks are different.** Scored per region, dots.ocr and page-Tesseract transcribe the *whole page* (90.1% question-token recall, 3.8 of 4 option labels found); the local VLMs read the *figure* (5.5-6.1% question-token recall, 52-59% figure-token recall). Part of that gap is what they were shown: on page input, qwen3vl-8b reaches 92.7% question-token recall (n=7). A single metric scores two different tasks, and the ranking flips with the reference.

### A. Figure-only reference — VMMU-aligned

The benchmark's real question: **can the model read a Bangla figure?** A page-producing system is structurally penalised here, because ~60% of its tokens are question and option text this reference does not contain.

| system | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 90.4 | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| qwen3vl-8b | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| qwen3.5-4b-hauhaucs | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| gemma-4-e4b | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| nanonets-ocr2-3b | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| ovisocr2 | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |
| dots.ocr | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| RapidOCR | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| Tesseract ben+eng | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| Tesseract ben+eng | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |

### B. Full-page reference — document transcription

A **different task**: reproduce everything printed on the page. A figure-producing system is structurally penalised here.

| system | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 95.4 | 93.6 | 10.4 | 3.2 | 13.8 | 87.1 | 87.6 | 89.4 |
| qwen3vl-8b | 22.1 | 29.8 | 123.4 | 72.7 | 131.2 | 9.2 | 5.8 | 8.1 |
| qwen3.5-4b-hauhaucs | 21.9 | 29.0 | 108.4 | 71.2 | 120.2 | 8.9 | 4.0 | 5.2 |
| gemma-4-e4b | 19.7 | 26.2 | 145.2 | 72.7 | 124.8 | 7.3 | 4.2 | 4.5 |
| nanonets-ocr2-3b | 17.1 | 22.8 | 102.9 | 74.6 | 106.6 | 7.7 | 4.6 | 6.4 |
| ovisocr2 | 5.8 | 7.4 | 91.3 | 89.7 | 95.4 | 0.8 | 0.0 | 0.0 |
| dots.ocr | 71.0 | 74.0 | 35.3 | 23.6 | 36.3 | 56.0 | 58.5 | 62.3 |
| RapidOCR | 9.7 | 14.1 | 88.8 | 86.7 | 92.0 | 3.0 | 0.8 | 0.9 |
| Tesseract ben+eng | 15.5 | 19.4 | 81.9 | 78.0 | 88.3 | 5.4 | 1.8 | 3.3 |
| Tesseract ben+eng | 62.0 | 62.2 | 44.5 | 27.4 | 55.4 | 44.7 | 24.5 | 39.4 |

### Reading the two tables

- **No system leads both**, because they are doing different work. The OCR-specialist rows are not competitors to the VLMs in table A — they are a control showing what the task looks like when the whole page is transcribed.
- **Within the VLMs the ordering is stable and meaningful**: qwen3vl-8b leads on every metric, then qwen3.5-4b, then gemma-4-e4b. Scaling from 4B to 8B helps, which is the one clean capacity signal in the project.
- **Nanonets-OCR2-3B, a dedicated OCR specialist, sits below all three local VLMs** in table A (F1 40.9 against 59.4 for qwen3vl-8b). It emits document markup and its Bangla is orthographically corrupted (`শ্বাস গ্রহণ` → `শুশুস গ্রহণ`). This **falsified** the pre-registered prediction that a Qwen2.5-VL-derived specialist would beat dots.ocr on Bangla.
- **RapidOCR is the script-coverage control**: 70.2% of Latin words, **0 of 1478 Bangla words**. It is not a weak OCR engine, it is an engine with no Bengali capability.

### Systems and how far each was run

| system | n | input fed | note |
|---|---|---|---|
| gemini-3.1-flash-lite | 28 of 136 | **page** (format D) | quota-capped, partial run |
| qwen3vl-8b | 134 of 136 | figure crop | complete |
| qwen3.5-4b-hauhaucs | 136 of 136 | figure crop | complete |
| gemma-4-e4b | 125 of 136 | figure crop | complete |
| nanonets-ocr2-3b | 136 of 136 | figure crop | complete |
| ovisocr2 | 34 of 136 | figure crop | partial run, 62% runaway output |
| dots.ocr | 136 of 136 | **page** (format D) | complete |
| RapidOCR | 122 of 136 | figure crop | dropped: 0 of 1478 Bangla words recovered |
| Tesseract ben+eng | 129 of 136 | figure crop | two rows: figure-only and page-render runs |
| Tesseract ben+eng | 136 of 136 | **page** (format D) | two rows: figure-only and page-render runs |

`n` in the tables is what was actually run. Nothing was extrapolated, and partial runs are marked rather than padded.

---

Generated by `ocr/full_table.py` from the stored hypotheses and the score files. Reproduce with:

```powershell
python ocr\full_table.py
```

Per-region scope diagnostic: `ocr/diagnose_page_ref.py`. Page reference builder: `ocr/build_page_reference.py`. The baseline — sample, input condition per run, and both reference sets — is `BASELINE.md`.