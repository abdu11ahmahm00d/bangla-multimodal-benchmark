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
| [02-dots-ocr](02-dots-ocr.md) | dots.ocr 3B (rednote-hilab) | complete, 136/136 — **primary** |
| [03-ovisocr2](03-ovisocr2.md) | OvisOCR2 | **negative result**, n=34 |
| [04-gemini](04-gemini.md) | gemini-3.1-flash-lite | quota-capped, 30/136 |
| [05-qwen3vl-8b](05-qwen3vl-8b.md) | Qwen3-VL-8B-Instruct | abandoned, 10/136 |
| [06-shared-infrastructure](06-shared-infrastructure.md) | hardware, flags, metrics, verification, sampling | reference |

## Headline results

All input-matched: every system reads the same Integrated-MM renders against the same
reference.

| system | n | recall | CER-seq | CER-bag | WER | ANLS-W |
|---|---|---|---|---|---|---|
| **dots.ocr** | 136 | **62.1** | 60.1 | 24.5 | **54.1** | **36.6** |
| **Tesseract** | 136 | 58.5 | **49.7** | 25.6 | 61.2 | 19.4 |
| gemini-3.1-flash-lite | 29 | **85.2** | **27.2** | — | **36.5** | — |
| OvisOCR2 | 34 | 5.3 | — | 88.6 | 95.0 | 0.0 |
| Qwen3-VL-8B | 10 | 69.4 | 36.0 | — | 50.5 | — |

Rows with different n are **not** comparable to each other. The 136-row pair is the only
fully input-matched comparison. Gemini's n=29 and Qwen's n=10 are subsets.

## Three findings that survived everything

**1. A frontier model halves the error rate; classical OCR cannot.** Gemini 27.2 vs Tesseract
55.5 on identical images. The earlier claim "classical OCR is a wall on Bangla figures" was
measuring the wrong class of system — precisely the error VMMU's design was built to avoid.

**2. ANLS-W is the most discriminative metric available.** 36.6 vs 19.4 — nearly double,
where BLEU is a dead heat (34.0 vs 34.2) and CER-seq reverses. ANLS's 0.5 threshold zeroes
total misses, and total misses are most of what separates these systems.

**3. dots.ocr wins on words, Tesseract on characters.** recall +3.6, token-F1 +5.0, WER −7.1,
ANLS-W +17.2 for dots; CER-seq −10.4 for Tesseract; bag-CER a tie. dots recovers more whole
words and scrambles characters inside them.

## The methodological point worth leading with in the paper

Every Bangla VQA dataset that exists is **translated from English** VQA/CLEVR and is binary
or WH — never 4-option MCQ, never format-ablated. That is documented independently by
ChitroJera (ECML PKDD 2025) and BanglaVerse. So the literature measures *translation quality*,
not Bangla capability.

## Honest gaps

| gap | why it matters |
|---|---|
| Gemini at 30/136 | the only frontier model is quota-capped |
| Qwen at 10/136 | 3.5× slower than dots; abandoned |
| OvisOCR2 at 34/136 | failure is categorical, so a sample characterises it |
| **No Vietnamese figure control** | script difficulty and content difficulty cannot be separated |
| No thinking model reachable | VMMU's thinking-vs-non-thinking contrast is untested |

The last two are the ones a reviewer will press. Both need work that is not a code change.

## Reading order for writing

1. `06` §metrics, §reference verification, §sample design — these are Method
2. `01` + `02` — Results, the matched comparison and the dissociation
3. `03` — a negative result worth one paragraph
4. `04` — the frontier-model anchor, and how it reframes the classical-OCR result
5. `05` — throughput, plus the harness failures as a reproducibility note
6. `papers/NOTES.md` — Related Work