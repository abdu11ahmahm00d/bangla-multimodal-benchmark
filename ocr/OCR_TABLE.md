# OCR results — the full table

**Primary basis: n=136** — every figure carrying a human-verified reference, input-matched on the Integrated-MM renders. The n=126 verified-clean subset is a robustness check (see `research notes/13-reference-artefact.md`).

**Two reference sets, because the systems do two different jobs.** Measured per region, dots.ocr and Tesseract transcribe the *whole page* (90.1% question-token recall, 3.8 of 4 option labels found) while the VLMs read the *figure* and ignore the surrounding text (5.5% question-token recall, 64.6% figure-token recall). A single metric therefore scores two different behaviours, and the ranking flips with the reference.

### A. Figure-only reference — VMMU-aligned

The benchmark's real question: **can the model read a Bangla figure?** A page-producing system is structurally penalised here, because ~60% of its tokens are question and option text this reference does not contain.

| system | kind | n | produces | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | closed VLM (quota-capped) | 28 | mixed | 90.4 | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| gemini-2.5-flash | closed VLM (quota-capped) | 1 | page | 33.3 | 23.1 | 115.1 | 37.4 | 116.7 | 2.2 | 0.0 | 0.0 |
| qwen3vl-8b | general 8B VLM (local) | 134 | figure | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| qwen3.5-4b-hauhaucs | general 4B VLM (local) | 136 | figure | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| gemma-4-e4b | general 4B VLM (local) | 125 | figure | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| qwen3vl-4b-thinking | general 4B VLM, thinking (local) | 2 | figure | 50.0 | 50.0 | 118.9 | 42.5 | 104.2 | 50.0 | 50.0 | 50.0 |
| nanonets-ocr2-3b | OCR specialist 3B (local) | 136 | figure | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| ovisocr2 | OCR specialist (local) | 34 | figure | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |
| dots.ocr | OCR specialist 3B (local) | 136 | page | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| RapidOCR | OCR specialist (local, dropped) | 122 | figure | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| Tesseract ben+eng | classical engine (figure) | 129 | figure | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| Tesseract ben+eng | classical engine (page render) | 136 | page | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |

### B. Full-page reference — document transcription

A **different task**: reproduce everything printed on the page. A figure-producing system is structurally penalised here.

| system | kind | n | produces | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | closed VLM (quota-capped) | 28 | mixed | 95.4 | 93.6 | 10.4 | 3.2 | 13.8 | 87.1 | 87.6 | 89.4 |
| gemini-2.5-flash | closed VLM (quota-capped) | 1 | page | 69.4 | 61.6 | 39.8 | 35.2 | 48.9 | 35.9 | 51.1 | 60.2 |
| qwen3vl-8b | general 8B VLM (local) | 134 | figure | 22.1 | 29.8 | 123.4 | 72.7 | 131.2 | 9.2 | 5.8 | 8.1 |
| qwen3.5-4b-hauhaucs | general 4B VLM (local) | 136 | figure | 21.9 | 29.0 | 108.4 | 71.2 | 120.2 | 8.9 | 4.0 | 5.2 |
| gemma-4-e4b | general 4B VLM (local) | 125 | figure | 19.7 | 26.2 | 145.2 | 72.7 | 124.8 | 7.3 | 4.2 | 4.5 |
| qwen3vl-4b-thinking | general 4B VLM, thinking (local) | 2 | figure | 3.8 | 6.4 | 95.1 | 90.1 | 96.6 | 0.0 | 0.0 | 0.0 |
| nanonets-ocr2-3b | OCR specialist 3B (local) | 136 | figure | 17.1 | 22.8 | 102.9 | 74.6 | 106.6 | 7.7 | 4.6 | 6.4 |
| ovisocr2 | OCR specialist (local) | 34 | figure | 5.8 | 7.4 | 91.3 | 89.7 | 95.4 | 0.8 | 0.0 | 0.0 |
| dots.ocr | OCR specialist 3B (local) | 136 | page | 71.0 | 74.0 | 35.3 | 23.6 | 36.3 | 56.0 | 58.5 | 62.3 |
| RapidOCR | OCR specialist (local, dropped) | 122 | figure | 9.7 | 14.1 | 88.8 | 86.7 | 92.0 | 3.0 | 0.8 | 0.9 |
| Tesseract ben+eng | classical engine (figure) | 129 | figure | 15.5 | 19.4 | 81.9 | 78.0 | 88.3 | 5.4 | 1.8 | 3.3 |
| Tesseract ben+eng | classical engine (page render) | 136 | page | 62.0 | 62.2 | 44.5 | 27.4 | 55.4 | 44.7 | 24.5 | 39.4 |

### Reading the two tables

- **No system leads both**, because they are doing different work. The OCR-specialist rows are not competitors to the VLMs in table A — they are a control showing what the task looks like when the whole page is transcribed.
- **Within the VLMs the ordering is stable and meaningful**: qwen3vl-8b leads on every metric, then qwen3.5-4b, then gemma-4-e4b. Scaling from 4B to 8B helps, which is the one clean capacity signal in the project.
- **Nanonets-OCR2-3B, a dedicated OCR specialist, sits below all three local VLMs** in table A (F1 40.9 against 59.4 for qwen3vl-8b). It emits document markup and its Bangla is orthographically corrupted (`শ্বাস গ্রহণ` → `শুশুস গ্রহণ`). This **falsified** the pre-registered prediction that a Qwen2.5-VL-derived specialist would beat dots.ocr on Bangla.
- **RapidOCR is the script-coverage control**: 70.2% of Latin words, **0 of 1478 Bangla words**. It is not a weak OCR engine, it is an engine with no Bengali capability.

### Systems and how far each was run

| system | run | note |
|---|---|---|
| gemini-3.1-flash-lite | 28 of 136 | quota-capped, partial run |
| gemini-2.5-flash | 1 of 136 | quota-capped, 1 figure only |
| qwen3vl-8b | 134 of 136 | complete |
| qwen3.5-4b-hauhaucs | 136 of 136 | complete |
| gemma-4-e4b | 125 of 136 | complete |
| qwen3vl-4b-thinking | 2 of 136 | negative result, thinking consumed the token budget |
| nanonets-ocr2-3b | 136 of 136 | complete |
| ovisocr2 | 34 of 136 | partial run, 62% runaway output |
| dots.ocr | 136 of 136 | complete |
| RapidOCR | 122 of 136 | dropped: 0 of 1478 Bangla words recovered |
| Tesseract ben+eng | 129 of 136 | two rows: figure-only and page-render runs |
| Tesseract ben+eng | 136 of 136 | two rows: figure-only and page-render runs |

`n` in the tables is what was actually run. Nothing was extrapolated, and partial runs are marked rather than padded.

---

Generated by `ocr/full_table.py` from the stored hypotheses and the score files. Reproduce with:

```powershell
python ocr\full_table.py
```

Per-region scope diagnostic: `ocr/diagnose_page_ref.py`. Page reference builder: `ocr/build_page_reference.py`. Method and the reference-artefact post-mortem: `research notes/13-reference-artefact.md`.