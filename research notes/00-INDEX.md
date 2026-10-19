# Research notes — raw material for the paper

Working notes from actually running each OCR/VLM system on the Bangla benchmark. Written for
recall and for the eventual write-up, not for a reader. Numbers here are the ones the pipeline
produced; where a number is provisional or sampled, it says so.

**Nothing in here has been through a second pair of eyes except the reference verification
(§6), which was done by looking at all 136 figures individually.**

**The canonical results table is `ocr/OCR_TABLE.md`.** Read that rather than this file.

## Files

| file | system | status |
|---|---|---|
| [01-tesseract](01-tesseract.md) | Tesseract 5.5 `ben+eng` | complete, 136/136 |
| [02-dots-ocr](02-dots-ocr.md) | dots.ocr 3B (rednote-hilab) | complete, 136/136 — dedicated specialist |
| [03-ovisocr2](03-ovisocr2.md) | OvisOCR2 | **negative result**, n=34 |
| [04-gemini](04-gemini.md) | gemini-3.1-flash-lite | quota-capped, 29/136 |
| [05-qwen3vl-8b](05-qwen3vl-8b.md) | Qwen3-VL-8B-Instruct | complete, 134/136 |
| [06-shared-infrastructure](06-shared-infrastructure.md) | hardware, flags, metrics, verification, sampling | reference |
| [07-qwen3.5-4b](07-qwen3.5-4b.md) | qwen3.5-4b-hauhaucs | complete, 136/136 |
| [08-gemma-4-e4b](08-gemma-4-e4b.md) | Gemma-4-E4B-IT | 126-basis only — weights deleted |
| [09-qwen3vl-4b-thinking](09-qwen3vl-4b-thinking.md) | Qwen3-VL-4B-Thinking | **negative result**, n=4 |
| [10-rapidocr](10-rapidocr.md) | RapidOCR | **dropped — 0/1,478 Bangla words** |

> **Updated 2026-10-19.** §05 was previously recorded as *abandoned at 10/136*; it has since
> been run to completion. §07–§10 are new. §05 and §07 have been re-run on the primary 136 basis.

## Headline results

**PRIMARY BASIS is n=136** — every figure carrying a reference, input-matched on the
Integrated-MM renders. That is the sample that respects VMMU's methodology, and it is what the
paper reports. The **n=126 verified-clean subset is a robustness check, not a second
experiment**: the same 136 figures minus 10 that are not OCR items or have no usable reference.

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 134 | — | 64.1 | 51.0 | 24.9 | 72.6 | **51.3** | **47.2** | **59.3** |
| **dots.ocr** | 136 | **62.1** | **64.4** | 60.1 | 24.5 | **54.1** | 34.0 | 36.6 | 45.5 |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | **49.7** | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 |
| **qwen3.5-4b** | 136 | — | 58.5 | 61.5 | 24.4 | 85.8 | 41.7 | 42.5 | 51.5 |

Robustness check (n=126): qwen3vl-8b F1 67.5 / ANLS-C 62.3 · qwen3.5-4b 62.9 / 55.2 ·
dots.ocr 58.5 · Tesseract 59.4 / 34.9.

Smaller standalone runs: gemini-3.1-flash-lite n=29 F1 78.9 · OvisOCR2 n=34 recall 5.3% ·
qwen3vl-4b-thinking n=4 F1 25.0 · **RapidOCR 0 of 1,478 Bangla words** (70.2% on Latin).

## Four findings that survived everything

**1. VLM and OCR specialist split by metric, and the primary basis is what reveals it.**
On the same 136 figures qwen3vl-8b beats dots.ocr on BLEU (+17.3), ANLS-C (+13.8), ANLS-W
(+10.6) and CER-seq (−9.1), while dots.ocr wins F1 (+0.3), bagCER (−0.4) and **WER (−18.5)**.
The VLM wins on sentence-level similarity; the specialist wins on word-level. This is the same
dissociation already documented between dots.ocr and Tesseract in §02.

**On the 126 subset the same comparison looks like a clean VLM victory (F1 67.5 vs 58.5). The
conclusion flips between the primary basis and its own robustness check — which is exactly why
the paper reports on 136.** The 10 removed figures are dominated by no-text and broken-reference
items that penalise the VLM's verbose style.

**2. Scaling holds, with one honest exception.** On 136, 8B beats 4B on F1 (+5.6), CER-seq
(−10.5) and ANLS-C (+7.8) — but the **4B wins bagCER**, 24.4 against 24.9, the
order-insensitive measure §06 argues is primary for figures. Size helps ordering, not
recognition.

**3. ANLS-W is the most discriminative metric available.** qwen3vl-8b 47.2 against Tesseract
19.4, where BLEU is nearly a tie between dots.ocr and Tesseract (34.0 vs 34.2). ANLS's 0.5
threshold zeroes total misses, and total misses are most of what separates these systems.

**4. Thinking models are not a free upgrade.** `qwen3vl-4b-thinking` returned empty content on
dense figures at 4096, 8000 and 2000 token budgets alike, while its non-thinking sibling read
the same figure in 5.1 s. VMMU's thinking-versus-non-thinking contrast does not transfer to
transcription.

## The methodological point worth leading with in the paper

Every Bangla VQA dataset that exists is **translated from English** VQA/CLEVR and is binary
or WH — never 4-option MCQ, never format-ablated. That is documented independently by
ChitroJera (ECML PKDD 2025) and BanglaVerse. So the literature measures *translation quality*,
not Bangla capability.

## Honest gaps

| gap | why it matters |
|---|---|
| **No Vietnamese figure control** | script difficulty and content difficulty cannot be separated |
| **gemma-4-e4b has no 136-basis row** | weights deleted 2026-10-19; needs a 5.7 GB re-download |
| **qwen3vl-8b ran without quantised KV** | its row is a floor, not a ceiling — re-run before citing |
| **qwen3vl-8b is n=134, not 136** | 2 degenerate empties, `BIO_55f40927` and `CHEM_ca10df22` |
| Gemini at 29/136 | the only frontier model is quota-capped |
| RapidOCR config not recorded | not reproducible from the notes |
| No thinking model reachable via API | the VMMU thinking axis is only testable locally |

The first two are the ones a reviewer will press. Neither is a code change.

## Reading order for writing

1. `06` §metrics, §reference verification, §sample design — these are Method
2. `05` + `07` — the matched comparison, scaling, and the word-vs-sentence dissociation
3. `02` + `01` — the 136 pair and the word/character dissociation (same shape)
4. `03`, `09`, `10` — three negative results, one paragraph each
5. `04` — the frontier-model anchor, and how it reframes the classical-OCR result
6. `08` — speed versus accuracy
7. `papers/NOTES.md` — Related Work