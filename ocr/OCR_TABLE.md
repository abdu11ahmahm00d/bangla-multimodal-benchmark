# OCR results — all systems, one table

Single source of truth for OCR numbers. **Primary basis is n=136** — every figure carrying a
reference, input-matched on the Integrated-MM renders. That is the sample that respects VMMU's
methodology, and it is what the paper reports.

The **n=126 verified-clean subset is a robustness check, not a second experiment.** It is the
same 136 figures minus 10 that are not OCR items at all (no embedded text) or have no usable
reference. `OCR_RESULTS.md` already recorded its conclusion: *"the ranking and the magnitudes
hold… the upper-bound caveat was conservative but never load-bearing."*

Values as recorded in the existing result files. Nothing recomputed.

## Primary basis — n=136, input-matched, VMMU-respecting

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C | runaway |
|---|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 134 | — | 64.1 | 51.0 | 24.9 | 72.6 | **51.3** | **47.2** | **59.3** | 10 |
| **dots.ocr** | 136 | **62.1** | **64.4** | 60.1 | 24.5 | **54.1** | 34.0 | 36.6 | 45.5 | 0 |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | **49.7** | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 | 0 |
| **qwen3.5-4b** | 136 | — | 58.5 | 61.5 | 24.4 | 85.8 | 41.7 | 42.5 | 51.5 | 8 |
| gemini-3.1-flash-lite | 29 | 85.2 | 78.9 | — | 26.5 | 36.5 | 57.5 | — | — | — |
| OvisOCR2 | 34 | 5.3 | — | — | 88.6 | 95.0 | 1.1 | 0.0 | — | 62% |
| qwen3vl-4b-thinking | 4 | 25.0 | 25.0 | — | 71.2 | — | — | — | — | — |
| **RapidOCR** | 136 | **0.0** | — | — | — | — | — | — | — | — |

n below 136 = quota cap (gemini), categorical failure sampled (OvisOCR2), or negative result
(thinking). Those rows are standalone and are not compared across groups.

## The headline finding, stated correctly

**The earlier reading of this table was wrong, and the cause is worth stating precisely.**
A single metric was scoring two different behaviours, so the ranking depended on which
reference was used. The corrected account:

| system | question-token recall | figure-token recall | option labels found |
|---|---|---|---|
| dots.ocr | **90.1%** | 30.9% | **3.8 / 4** |
| qwen3vl-8b | **5.5%** | **64.6%** | 1.1 / 4 |

**dots.ocr and Tesseract are document-image engines** -- they reproduce a whole page,
which is the task they were trained on, so their output contains the question and the
options. **The VLMs are figure readers** -- they read the diagram and ignore the
surrounding text.

So there are two legitimate experiments and they are not the same measurement.

### A. Figure-only reference -- VMMU-aligned, and the benchmark's actual question

Every system is scored on the **figure labels only**. This is the comparison VMMU
makes, and the one that answers "can the model read a Bangla figure".

| system | kind | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | general 8B VLM | **64.1** | **51.0** | **24.9** | 72.6 | **51.3** | **47.2** | **59.3** |
| qwen3.5-4b | general 4B VLM | 58.6 | 61.4 | 24.4 | 85.7 | 41.8 | 42.6 | 51.5 |
| gemma-4-e4b | general 4B VLM (E4B) | 54.4 | 65.0 | 29.3 | **57.2** | 33.2 | 33.4 | 41.0 |
| nanonets-ocr2-3b | OCR specialist 3B | 45.9 | 73.2 | 36.3 | 75.7 | 33.4 | 32.7 | 40.3 |

### B. Page reference -- document transcription, a different task

Scored on question + options + figure. The engines lead because that is what they do.

| system | kind | F1 | CER-seq | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|
| **dots.ocr** | OCR specialist 3B | **74.0** | **35.3** | **56.0** | **58.5** | **62.3** |
| Tesseract | classical engine | 62.2 | 44.5 | 44.7 | 24.5 | 39.4 |
| qwen3vl-8b | general 8B VLM | 32.2 | 76.3 | 10.0 | 6.3 | 8.8 |
| qwen3.5-4b | general 4B VLM | 30.7 | 76.2 | 9.5 | 4.3 | 5.5 |
| nanonets-ocr2-3b | OCR specialist 3B | 30.7 | 76.2 | 9.5 | 4.3 | 5.5 |
| gemma-4-e4b | general 4B VLM (E4B) | 27.8 | 79.1 | 7.7 | 4.5 | 4.8 |

**No system leads both tables, because they are doing different work.** The OCR-specialist
row is not a competitor to the VLMs in table A -- it is a control that shows what the
task looks like when the whole page is transcribed.

This also reframes VMMU's mechanism. They found VLMs fail on Bangla in ways OCR
explains, because the model must OCR its own question. This project shows the same
asymmetry from the other side: a document OCR engine scores superbly on a
page-transcription metric while being useless for the actual task, and a VLM scores
superbly on the task while being useless at page transcription.

Full analysis: `research notes/13-reference-artefact.md`. Reproduce with
`OCR_REF=figure` (table A) and `OCR_REF=page` (table B).

## Robustness check — n=126 verified-clean

| system | n | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|
| qwen3vl-8b | 126 | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** |
| dots.ocr | 126 | 58.5 | 62.6 | — | — | — | 35.1 | — |
| qwen3.5-4b | 126 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 |
| Tesseract `ben+eng` | 136 | 59.4 | 49.7 | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 |
| gemma-4-e4b | 125 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 |

Reference defects move recall by 0.8–1.0 points and the paired CER difference by 1.5, same
direction — measured in `OCR_RESULTS.md` on the dots/Tesseract pair and reproduced here on the
VLMs.

**Still outstanding:** gemma-4-e4b has no 136-basis row. Its weights were deleted on
2026-10-19 before the basis question was settled, so closing it requires a 5.7 GB re-download.
qwen3vl-8b is missing 2 of 136 as degenerate empties, so it scores n=134.

## Controls (different task — plain prose, not figures)

Not comparable to the tables above. These prove the pipeline works.

| system | BLEU | F1 | CER | WER | Bangla words |
|---|---|---|---|---|---|
| Tesseract `ben`, plain Bangla prose | 88.81 | 94.47 | 8.91 | 8.78 | 91.7% |
| RapidOCR | — | — | — | — | **0 of 1,478 — 0.0%** |

**Script split**, the decisive RapidOCR diagnostic:

| system | Bengali words | Latin / digits |
|---|---|---|
| Tesseract (PSM 11) | 622 / 1,478 (42.1%) | 507 / 1,020 (49.7%) |
| **RapidOCR** | **0 / 1,478 (0.0%)** | **716 / 1,020 (70.2%)** |

RapidOCR read English better than any other system while producing not one correct Bengali
word. That dissociation isolates script coverage as a first-order variable and rules out "the
figures are just hard" as an explanation. See `research notes/10-rapidocr.md`.

## External comparators (literature, not our runs)

| benchmark | lang | n | F1 | CER | WER | BLEU |
|---|---|---|---|---|---|---|
| IndicVisionBench-OCR, Gemma-3 | bn | ~88 | — | 24.41 | 42.15 | — |
| IndicVisionBench-OCR, LLaMA-4 | bn | — | — | 13.21 | 31.52 | — |
| VMMU, 5 proprietary VLMs (mean) | vi | 210 | 94.30 | 6.59 | 9.33 | 89.01 |

## Known caveats on individual rows

- **qwen3vl-8b ran without `-ctk q8_0 -ctv q8_0`**, so it is stuck at `-c 2048` with the image
  consuming half the context. llama.cpp warns Qwen-VL wants ≥1024 image tokens. **This row is a
  floor, not a ceiling** — re-run before quoting.
- **qwen3vl-8b WER degrades sharply from 126 to 136** (50.1 → 72.6) while BLEU holds. The 10
  extra figures are dominated by no-text or broken-reference items where the model emits
  something anyway. Worth reporting, not hiding.
- **gemini-3.1-flash-lite** appears as CER 27.2 in `OCR_RESULTS.md` and 26.5 in the handoff.
  Different metrics, inconsistently labelled. **Unresolved.**
- Weights for dots.ocr, OvisOCR2 and gemma-4-e4b were **deleted 2026-10-19** (8.5 GB). All
  results survive in git.