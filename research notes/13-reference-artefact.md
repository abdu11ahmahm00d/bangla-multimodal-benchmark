# 13 — The reference was doing the scoring, and it was rigged

The most important thing I got wrong in this project, and the one that would have
shipped.

---

## What happened

I built one OCR table and reported, with some confidence, that **a general 8B VLM beats a
dedicated 3B OCR specialist on Bangla figure OCR** (qwen3vl-8b F1 64.1 vs dots.ocr 17.6).
Adding Nanonets-OCR2-3B and the two engines on a *page* reference reversed the ranking
completely: dots.ocr 74.0, Tesseract 62.2, VLMs ~30.

Both tables were computed by the same scorer on the same hypotheses. They could not both
be right. The reference had to be the difference — and it was.

## The actual cause

`ocr_subset.json`'s `reference` field holds the **figure text only**. The Integrated-MM
render contains the question, the four options and the figure. Every system reads that
page, but **not the same part of it**:

| system | question-token recall | figure-token recall | option labels found |
|---|---|---|---|
| dots.ocr | **90.1%** | 30.9% | **3.8 / 4** |
| Tesseract | (same shape) | low | (same shape) |
| qwen3vl-8b | **5.5%** | **64.6%** | 1.1 / 4 |
| nanonets-ocr2-3b | 4.2% | 39.4% | 1.1 / 4 |

- **dots.ocr and Tesseract are document-image engines.** They reproduce a page, because
  that is the task they were trained on. Their output therefore contains the question and
  the options.
- **The VLMs are figure readers.** They look at the diagram and ignore the surrounding
  text. qwen3vl-8b recovers 64.6% of the figure tokens and 5.5% of the question tokens.

So a single metric was scoring two different behaviours, and the direction of the result
depended entirely on which reference I picked:

- **figure-only reference** → the engines look terrible, because ~60% of their tokens are
  page text the reference does not contain
- **page reference** → the VLMs look terrible, because ~60% of the reference is page
  text they never transcribe

## A second reference bug, found while checking the first

The first page reference I built listed the options bare:

```
Mg
H
S
O
```

while every system writes them as printed, with labels:

```
ক. Mg
খ. H
গ. S
ঘ. O
```

Token-level F1 collapsed for reasons unrelated to reading. The labels are printed in the
render, so they belong in the reference. Fixed in `ocr/build_page_reference.py`; the
`BAN` map now writes `ক/খ/গ/ঘ` before each option.

## The finding, stated properly

**These systems are not comparable on a single metric, and that is the result.**

| | question + options | figure labels |
|---|---|---|
| dots.ocr, Tesseract — document engines | reproduce the page | barely touch the figure |
| qwen3vl-8b — figure reader | skip it | read the figure |

This reframes VMMU's central claim. VMMU found that VLMs fail on Bangla in ways that
OCR explains, and its mechanism was that the model must OCR its own question. **This
project shows the same asymmetry from the other side:** a document OCR engine scores
superbly on a page-transcription metric while being useless for the actual task, and a VLM
scores superbly on the task while being useless at page transcription.

For the benchmark's purpose — can a VLM read a Bangla figure — the **figure-only
reference is the right one**, and there the VLMs lead. dots.ocr and Tesseract earn their
place as a separate row, measured on page transcription.

## The two tables, both correct

### A. Figure-only reference (VMMU-aligned; the benchmark's real question)

| system | kind | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | general 8B VLM | **64.1** | **51.0** | **24.9** | 72.6 | **51.3** | **47.2** | **59.3** |
| qwen3.5-4b | general 4B VLM | 58.6 | 61.4 | 24.4 | 85.7 | 41.8 | 42.6 | 51.5 |
| gemma-4-e4b | general 4B VLM (E4B) | 54.4 | 65.0 | 29.3 | **57.2** | 33.2 | 33.4 | 41.0 |
| nanonets-ocr2-3b | OCR specialist 3B | 45.9 | 73.2 | 36.3 | 75.7 | 33.4 | 32.7 | 40.3 |

### B. Page reference (document transcription; a different task)

| system | kind | F1 | CER-seq | BLEU | ANLS-W |
|---|---|---|---|---|---|
| **dots.ocr** | OCR specialist 3B | **74.0** | **35.3** | **56.0** | **58.5** |
| Tesseract | classical engine | 62.2 | 44.5 | 44.7 | 24.5 |
| qwen3vl-8b | general 8B VLM | 32.2 | 76.3 | 10.0 | 6.3 |
| qwen3.5-4b | general 4B VLM | 30.7 | 76.2 | 9.5 | 4.3 |
| gemma-4-e4b | general 4B VLM (E4B) | 27.8 | 79.1 | 7.7 | 4.5 |
| nanonets-ocr2-3b | OCR specialist 3B | 30.7 | 76.2 | 9.5 | 4.3 |

**No system appears in both tables' top ranks, because they are doing different work.**

## What I got wrong, precisely

- I reported "a general VLM beats a dedicated OCR specialist" from a table whose reference
  excluded the question and options the engine had correctly transcribed. The comparison
  was rigged by my own reference construction.
- I did not check that the reference contained the same material the systems produced
  before interpreting a ranking from it.
- I let a **qualitative** difference in behaviour (page-reproducer vs figure-reader)
  masquerade as a **quantitative** model-capability difference.

## The rule this yields

**Before comparing systems on a metric, verify the metric is asking both of them the same
question.** A reference that omits material one system legitimately produces will make
that system look broken, and the ranking will flip with the reference. Check by measuring
per-region recall — question, options, figure — not just the aggregate.

New tooling:

- `ocr/build_page_reference.py` — builds the page reference (question + labelled options
  + figure), and documents why the labels belong there
- `ocr/diagnose_page_ref.py` — per-region recall breakdown, the diagnostic that would
  have caught this in one call
- `OCR_REF=page|figure` on the scorer selects the reference set; `OCR_BASIS=all|ok`
  selects the basis

## What this predicts for the benchmark

The format ablation (Split-MM vs Integrated-MM) should be **larger** than VMMU's 6 points for
a VLM, because a VLM that skips the question text is being asked to read a denser page
when the question is baked into the image. And the OCR-specialist row is not a competitor
to the VLMs at all — it is a control that shows what the task looks like when the whole
page is transcribed.
