# Research notes — raw material for the paper

Working notes from actually running each OCR/VLM system on the Bangla benchmark. Written for
recall and for the eventual write-up, not for a reader. Numbers here are the ones the pipeline
produced; where a number is provisional or sampled, it says so.

**Nothing in here has been through a second pair of eyes except the reference verification
(§6), which was done by looking at all 136 figures individually.**

## Files

| file | system | status |
|---|---|---|
| [01-tesseract](01-tesseract.md) | Tesseract 5.5 `ben+eng` | complete, 136/136 |
| [02-dots-ocr](02-dots-ocr.md) | dots.ocr 3B (rednote-hilab) | complete, 136/136 — dedicated specialist |
| [03-ovisocr2](03-ovisocr2.md) | OvisOCR2 | **negative result**, n=34 |
| [04-gemini](04-gemini.md) | gemini-3.1-flash-lite | quota-capped, 29/136 |
| [05-qwen3vl-8b](05-qwen3vl-8b.md) | Qwen3-VL-8B-Instruct | **complete, 126/126 — current leader** |
| [06-shared-infrastructure](06-shared-infrastructure.md) | hardware, flags, metrics, verification, sampling | reference |
| [07-qwen3.5-4b](07-qwen3.5-4b.md) | qwen3.5-4b-hauhaucs | complete, 126/126 — best bagCER |
| [08-gemma-4-e4b](08-gemma-4-e4b.md) | Gemma-4-E4B-IT | complete, 125/126 — fastest |
| [09-qwen3vl-4b-thinking](09-qwen3vl-4b-thinking.md) | Qwen3-VL-4B-Thinking | **negative result**, n=4 |
| [10-rapidocr](10-rapidocr.md) | RapidOCR | **dropped — 0/1,478 Bangla words** |

> **Updated 2026-10-19.** §05 was previously recorded as *abandoned at 10/136*. It has since
> been run to completion and leads the experiment; the abandonment was caused by three harness
> bugs, not by the model. §07–§10 are new.

## Headline results

**The single canonical table is `ocr/OCR_TABLE.md` — read that rather than this one.**
The rows below carry different denominators and are not mutually comparable.

Input-matched on the 136 renders:

| system | n | recall | CER-seq | CER-bag | WER | ANLS-W |
|---|---|---|---|---|---|---|
| **dots.ocr** | 136 | **62.1** | 60.1 | 24.5 | **54.1** | **36.6** |
| **Tesseract** | 136 | 58.5 | **49.7** | 25.6 | 61.2 | 19.4 |

Matched on the 126 verified-clean figures:

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 126 | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** |
| **qwen3.5-4b** | 126 | 57.9 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 |
| **gemma-4-e4b** | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 |
| dots.ocr | 126 | 56.1 | 58.5 | 62.6 | — | — | — | 35.1 | — |

Smaller, non-matched runs:

| system | n | recall | CER-seq | CER-bag | WER | BLEU | ANLS-W |
|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 29 | **85.2** | 27.2 | 26.5 | 36.5 | 57.5 | — |
| OvisOCR2 | 34 | 5.3 | — | 88.6 | 95.0 | 1.1 | 0.0 |
| qwen3vl-4b-thinking | 4 | 25.0 | — | 71.2 | — | — | — |

## Four findings that survived everything

**1. A general VLM beats a dedicated OCR specialist.** qwen3vl-8b beats dots.ocr on F1
(67.5 vs 58.5), CER-seq (41.2 vs 62.6) and ANLS-W (50.0 vs 35.1) *on the same 126 basis*. The
specialist is not earning its place on this workload.

**2. Scaling holds, with one honest exception.** 8B beats 4B on F1 (+4.6), CER-seq (−7.9) and
ANLS-C (+7.1) — but the **4B wins bagCER**, 19.6 against 21.8. bagCER is the order-insensitive
measure and the one `06` argues is primary for figures. So: size helps ordering, not
recognition. State it that way rather than picking the flattering column.

**3. ANLS-W is the most discriminative metric available.** On the 136 pair, dots.ocr 36.6
against Tesseract 19.4 — nearly double, where BLEU is a dead heat (34.0 vs 34.2) and CER-seq
reverses. ANLS's 0.5 threshold zeroes total misses, and total misses are most of what separates
these systems.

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
| Gemini at 29/136 | the only frontier model is quota-capped |
| OvisOCR2 at 34/136 | failure is categorical, so a sample characterises it |
| **qwen3vl-8b ran without quantised KV** | its row is a floor, not a ceiling — re-run before citing |
| RapidOCR config not recorded | not reproducible from the notes |
| No thinking model reachable via API | the VMMU thinking axis is only testable locally |

The first two are the ones a reviewer will press. Neither is a code change.

## Reading order for writing

1. `06` §metrics, §reference verification, §sample design — these are Method
2. `05` + `07` — the matched comparison, scaling, and the specialist-beaten result
3. `02` + `01` — the 136 pair and the word/character dissociation
4. `03`, `09`, `10` — three negative results, one paragraph each
5. `04` — the frontier-model anchor, and how it reframes the classical-OCR result
6. `08` — speed versus accuracy
7. `papers/NOTES.md` — Related Work