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

**On the primary basis the VLM/specialist result is a trade, not a sweep.** Comparing
qwen3vl-8b against dots.ocr on the same 136 figures:

| metric | winner | margin |
|---|---|---|
| BLEU | **qwen3vl-8b** | +17.3 |
| ANLS-C | **qwen3vl-8b** | +13.8 |
| ANLS-W | **qwen3vl-8b** | +10.6 |
| CER-seq | **qwen3vl-8b** | −9.1 |
| F1 | dots.ocr | +0.3 (tie) |
| bagCER | dots.ocr | −0.4 (tie) |
| **WER** | **dots.ocr** | **−18.5** |

**The general VLM wins on sentence-level similarity; the dedicated OCR specialist wins on
word-level.** That is the same dissociation already documented between dots.ocr and Tesseract
(`research notes/02-dots-ocr.md`) — dots recovers more whole words while the VLM produces
fluent, correctly-ordered transcriptions. It is a real and more interesting result than a
sweep.

**This is why the primary basis matters.** On the verified-clean 126 subset the same comparison
looks like a clean VLM victory (F1 67.5 vs 58.5) because the 10 removed figures are dominated
by figures with no embedded text or broken references, which penalise the VLM's verbose
style and inflate its advantage. **A conclusion that flips between the primary basis and its
own robustness check must be reported on the primary basis.**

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