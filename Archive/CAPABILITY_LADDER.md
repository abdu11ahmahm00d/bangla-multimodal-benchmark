# Capability ladder — what can the model do before we ask it our benchmark?

## Why this exists

A single accuracy on our figures cannot separate three different problems:

1. the model is weak
2. the model is weak **at Bangla specifically**
3. **our figures** are unusually hard

Those need different fixes and look identical in one number. So the same
measurement — transcribe what you see — is run on three rungs of material with
exact ground truth, and the drop between rungs is the attribution.

Identical prompt, identical extractor, identical metric across all rungs. Material
is the only variable.

## Results — qwen3.5-4b

| rung | material | CER ↓ | token-recall ↑ | n |
|---|---|---|---|---|
| **A** | English academic paper | 42.90% | 65.1% | 3 |
| **B** | Bangla academic paper | 21.99% | **96.3%** | 1 |
| **C** | our isolated figures | 57.98% | 69.3% | 11 |

### The headline is a negative result that matters

**Bangla reading is not the bottleneck. It is close to solved.**

Rung B is the strongest single result in the project: **96.3% token recall on
Bangla academic prose**, CER 21.99%. The model reads Bangla better than it reads
English (rung A, 65.1%). Whatever limits it on our figures, it is not the script.

This directly contradicts how I had been framing the OCR work. `ocr/OCR_RESULTS.md`
concluded that "classical OCR is a total bottleneck for Bangla textbook figures."
True for Tesseract and RapidOCR — but those are *dedicated* OCR engines, and the
VMMU comparison that conclusion rested on was VLMs, not OCR engines. A general VLM
reading Bangla prose at 96.3% is a different measurement entirely, and quoting the
classical-OCR result as if it described VLM capability would have been the error.

### Attribution

| step | Δ CER | reading |
|---|---|---|
| English → Bangla paper | **−20.9** | Bangla is *easier*, not harder |
| Bangla paper → our figures | **+36.0** | the cost is our material |
| English → our figures | +15.1 | net |

The whole gap is at rung C. The model handles Bangla; it struggles with
**figures** — scattered callout labels with no column structure.

### n is small and rung B rests on one page

Rung B is n=1 after quality filtering. `B_p1` and `B_p2` were discarded:

- `B_p1` — the model mistook the page's figures for questions and answered them
  ("What are the vases sitting on?"). Flagged `ANSWERED-A-QUESTION`.
- `B_p2` — truncated at the 1024-token cap, ratio 0.32. The cap is now 3072.

Both were **truncation and prompt-drift, not reading failure**, and both scored
96.79% and 81.24% CER before being flagged. Without the quality gate the ladder
would have concluded Bangla was catastrophically hard — the opposite of the truth,
and from the model's own prompt-compliance failure.

**Rung B needs more pages before 96.3% is quoted as a headline.**

## What rung C actually showed: hallucination and looping

Two figures out of eleven produced CER above 100%, which can only mean the model
wrote **more** text than the figure contains.

| figure | GT | model output | flag |
|---|---|---|---|
| `BIO_b1df99ec` | 11 labels, 160 chars | **3,413 chars** of `অণুজীবকোষ` repeated | DEGENERATE-LOOP, ratio 21.3× |
| `BIO_0dc9ed0b` | `লেন্স, নল, ক্লিপ, মঞ্চ, স্থিরক, দণ্ড, দর্পণ, ভিত্তি` (lens, tube, clip, stage, knob, arm, mirror, base) | `লাইট, স্লাইড, কনভয়ের, মাইক্রোস্কোপের নিয়ন্ত্রক, ফুট` (light, slide, conveyor, microscope knob, foot) | OVER-GENERATED, ratio 1.9× |

The second is the more serious one. Every word it produced is a **plausible
microscope part in fluent Bangla** and **none of it is in the image**. That is not
a reading error, it is confident invention — and it would score as a wrong answer
in the four-format evaluation without ever revealing that the model never saw the
figure.

This is precisely what the format experiment is designed to expose, and it is why
the isolated-figure OCR numbers (CER ~58 on ours) should not be read as "the model
cannot read our figures so much" without the caveat that some of that is invention
rather than misreading.

## Quality gates in the ladder

Added because three separate runs scored my own harness failures as model failures:

| flag | catches |
|---|---|
| `TRUNCATED ratio=<0.5` | hit the token cap mid-page |
| `ends mid-sentence` | same, softer signal |
| `ANSWERED-A-QUESTION` | mistook a figure for a question |
| `NO-BANGLA-OUTPUT` | returned nothing in the page language |
| `DEGENERATE-LOOP` | 5-gram repetition ratio < 0.5 |
| `OVER-GENERATED ratio=>3` | more output than the image can hold = invention |

Flagged items are **excluded from the headline mean** in `report()`. They are kept
in the JSON so the exclusion is auditable rather than silent.

## Ground truth provenance

| rung | source | exact? |
|---|---|---|
| A, B | PDF text layer | exact |
| C | human-verified reference, `ocr/reference_check_state.json` | verified by eye |

**The NCTB textbooks are scanned with no text layer at all** — `get_text()` returns
0 characters across 326 Biology pages. So no automatic ground truth exists for a
full textbook page, which is why rung C uses isolated figures whose references were
human-checked. A full scanned textbook page remains an open gap and is recorded as
one rather than approximated.

## What this changes

- The language-floor gate (G1) should be set from **rung B**, not from Tesseract's
  Bangla number. The current rubric takes `--lang-floor` as a manual flag; it should
  read this file.
- The four-format pilot's Split-MM advantage cannot be attributed to Bangla OCR
  difficulty, because rung B shows Bangla prose is read at 96.3%. Whatever the
  interleaving penalty is, it is not a script problem.
- A model can score badly on our figures through **hallucination** rather than
  misreading, and the two are indistinguishable in accuracy alone.

## Open

- Rung B needs ≥5 pages; n=1 does not carry the 96.3% claim.
- Rung A n=3 with one page at 69.58% CER suggests dense two-column academic
  layout may itself be hard — worth separating "English" from "two-column".
- Rung C should report per-visual-type. Circuits were 0.0% word recall for
  Tesseract; we do not yet know what this model does on them.