# 10 — RapidOCR (dropped — script-capability finding)

**A negative result that is worth one paragraph in the paper.** RapidOCR read English and
chemical notation better than any other system in the experiment, and produced **not one
correct Bengali word**.

## Setup

> **Not recorded.** The exact RapidOCR version, checkpoint and invocation parameters were not
> captured in this project's notes. The outputs themselves are preserved in
> `ocr/ocr_subset.json` under the `rapidocr` field, so the result is auditable, but the
> configuration is not reproducible from what was written down. Flagged in the paper's
> limitations rather than guessed at here.

Run first, before Tesseract, as the assumed-cheap baseline.

## Result — script split, the decisive number

| System | Bengali words | Latin / digits |
|---|---|---|
| Tesseract (PSM 11) | 622 / 1,478 (**42.1%**) | 507 / 1,020 (**49.7%**) |
| **RapidOCR** *(dropped)* | **0 / 1,478 (0.0%)** | **716 / 1,020 (70.2%)** |

**RapidOCR read English and chemical notation at 70.2% — the best English reading in the
entire experiment — while producing not one correct Bengali word out of 1,478.**

It is a Latin-script recogniser. Zero is not "poor performance"; it is the absence of the
capability the experiment measures.

## Why it was dropped rather than carried

A system with zero Bangla recall cannot be a contender on Bangla figure OCR. Carrying it as a
column would produce a row that can only ever lose, and would invite the question of whether
the benchmark is measuring something other than Bangla reading. It was removed from the scored
table — **but its outputs are retained** in `ocr/ocr_subset.json` so the decision stays
auditable.

This is the reason it still appears in `ocr/OCR_TABLE.md`: the failure is a finding, not a
non-result.

## The control it enables

RapidOCR is what proves the benchmark is not merely hard. The same pipeline, the same figures,
the same references, the same word-alignment counting:

| | Bangla | Latin |
|---|---|---|
| RapidOCR | **0%** | 70.2% |
| Tesseract `ben+eng` | 42.1% | 49.7% |

Two systems with comparable overall quality on Latin, and a 42-point gap on Bangla. That
dissociation isolates **script coverage** as a first-order variable and rules out "the images
are just hard" as an explanation for the weak Bangla numbers across this project.

It is the same logic as the plain-prose control in `01-tesseract.md`, where Tesseract `ben`
scores BLEU 88.81 / F1 94.47 / CER 8.91 on Bangla **prose**. The engine works; the difficulty
is specific to textbook **figures**.

**Tesseract's 42.1% on Bangla is therefore a figure-reading problem, not a Bangla-support
problem** — which is precisely the claim VMMU makes about VLMs, arriving here from the
opposite direction.

## What worked

- Measuring the script split as a first-class diagnostic rather than a single blended score.
- Retaining outputs after dropping the system, so the decision stays reviewable.

## What went wrong

- The configuration was never written down, so this run is not reproducible. Everything else
  in `research notes/` records weights, flags and prompt; this one does not.

## Reproduce

Not currently reproducible from the notes — see Setup above. Raw outputs are in
`ocr/ocr_subset.json`, field `rapidocr`, for any figure in the subset.