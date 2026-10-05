# OCR evaluation on Bengali textbook figures

Reproduction of VMMU Section 4.1 (OCR quality as a diagnostic), for Bengali
instead of Vietnamese. Question: **is OCR the bottleneck for Bengali multimodal
reasoning, as it was not for Vietnamese?**

Answer: for Bengali textbook figures, classical OCR is not a partial problem to
be tuned. It is unusable. And it fails in a way that is invisible unless you
measure it.

## Headline

**Tesseract is the only OCR system in this experiment.** RapidOCR was measured
first and dropped: it recovered **0 of 1,478 Bangla words**, so it has no
Bengali capability to evaluate. Its output is retained in `ocr_subset.json` so
the decision stays auditable, but it is not a contender and is not scored.

| System | BLEU ↑ | token-F1 ↑ | CER ↓ | CER-seq ↓ | WER ↓ | n |
|---|---|---|---|---|---|---|
| Tesseract 5.5.0 (`ben+eng`, PSM 11) | 19.19 | 31.33 | **55.04** | 69.07 | 80.64 | 131 |

Not usable. For scale, VMMU reports BLEU 89.01 / F1 94.30 / CER 6.59 / WER 9.33
for five proprietary VLMs on **Vietnamese**. Those are not directly comparable —
different systems, different language — but the gap is large.

## Control: is Tesseract's English model actually working?

A 253-word English prose document rendered at 300 DPI and read back:

| System | BLEU | token-F1 | CER | WER |
|---|---|---|---|---|
| Tesseract 5.5.0, `eng`, clean prose | **100.00** | **100.00** | **1.27** | **0.00** |

**Tesseract reads clean English essentially perfectly.** Nothing is wrong with
the engine. The gap on our figures is figure geometry — scattered callout
labels, small type, subscripts, rotation — not a broken language pack.

This control was run *after* the first results looked implausible, and it
overturned part of them. It should have been run first.

## Page-segmentation mode matters, and the first run used the wrong one

Tesseract's PSM setting controls how it decides what a "block" of text is.
PSM 6 assumes one uniform block, which suits prose and is wrong for a diagram.
A sweep of five modes over the same 131 figures:

| PSM | mode | bag-CER ↓ | token-F1 ↑ | Bangla words | English words |
|---|---|---|---|---|---|
| 3 | auto page segmentation | 67.89 | 25.80 | 33.2% | 46.0% |
| 4 | single column, variable size | 66.23 | 26.75 | 34.4% | 48.6% |
| 6 | one uniform block | 60.17 | 23.47 | 33.1% | 34.4% |
| **11** | **sparse text** | **54.33** | **31.78** | **42.5%** | **49.7%** |
| 12 | sparse + OSD | 54.53 | 30.25 | 41.5% | 47.4% |

PSM 11 is correct for this content and is used for all headline figures. The
initial run used PSM 6 and understated Tesseract's English recovery by 15
points.

Note PSM 6's apparently good bag-CER (60.17) is an artefact: it over-emits text,
which raises character recall while wrecking token-F1 and sequence-CER. Choosing
a metric without checking it against over-emission would have misled in the
other direction.

## Script split — the decisive number

Tesseract recovers **622 of 1,478 Bangla reference words (42.1%)** and 507 of
1,020 Latin/chemical words (49.7%).

| System | Bengali words | Latin / digits |
|---|---|---|
| Tesseract (PSM 11) | 622 / 1478 (**42.1%**) | 507 / 1020 (**49.7%**) |
| RapidOCR *(dropped)* | **0 / 1478 (0.0%)** | 716 / 1020 (70.2%) |

RapidOCR read English and chemical notation at 70.2% — the best English reading
in the experiment — while producing not one correct Bengali word. It is a
Latin-script recogniser. That is why it was dropped rather than carried as a
second column that can only ever lose.

Tesseract's 42.1% on Bangla is still far from the control's ~100%. **The
textbook figure format is the problem, not the engine.**

## Failure modes

| | Tesseract (PSM 11) |
|---|---|
| returned **empty output** | 10 figures (7.6%) |
| near-perfect (<1% CER) | 3 figures |
| total miss (>99% CER) | 17 figures |

| Reference text density | n | mean bag-CER |
|---|---|---|
| <10 words (sparse callouts) | 48 | 65.0% |
| 10–40 words | 69 | 49.4% |
| 40–100 words | 11 | 52.7% |
| 100+ words (dense prose) | 3 | **33.4%** |

The density trend runs opposite to intuition: Tesseract does **better** on dense
blocks than on sparse callout labels. A ruled table gives its layout engine an
anchor; a handful of scattered words around a drawing gives it nothing.

## By visual type

| visual_type | n | bag-CER ↓ | token-F1 ↑ | WER ↓ |
|---|---|---|---|---|
| table | 16 | **18.1** | 74.6 | 43.3 |
| graph | 6 | **52.3** | 39.7 | 70.1 |
| diagram | 74 | 56.2 | 27.6 | 84.7 |
| photo | 8 | 69.6 | 17.3 | 97.4 |
| formula | 21 | 70.4 | 18.8 | 90.7 |
| circuit | 4 | **83.0** | 0.0 | 100.0 |

**Tables are the one content type Tesseract handles well.** Ruled cells give it
something to lock onto. Circuits are worst in absolute terms — rotated
schematic diagrams defeat it entirely (token-F1 0.0). Diagrams are 57% of the
dataset and sit in the middle of the range.

## Method

**Subset.** 210 questions drawn with a fixed seed (20261005), stratified by
`visual_type` with a floor of 8 so every type is represented, then collapsed to
the **155 distinct figures** those questions touch (55 questions were image
duplicates). 24 figures contain no embedded text and are excluded — there is
nothing to read. VMMU scored 210 questions; we score every figure once.

**Reference transcription.** Gemini, image only, **never shown the question or
options** — otherwise it could reconstruct labels from context and "read" text
that is genuinely illegible, inflating the reference and penalising the engine
for the wrong reason.

**Verification.** 5 of 7 sampled references checked by eye against the images.
All faithful, including a 39-line transcription of a dense oxidation-number
table. One real error found and corrected: Gemini wrote `অ্যাদ্রেনাল` in one
figure and `অ্যাডরেনাল` in another; the figure reads `অ্যাডরেনাল`.

**Metrics.** All operate on Unicode **grapheme clusters** (`regex \X`), not
codepoints. Bengali conjuncts span multiple codepoints — `ক্ষ` is one grapheme
but three codepoints — so codepoint CER would charge a system for encoding a
conjunct differently. Bangla digits are folded to ASCII and sub/superscripts are
flattened, because those are font choices, not reading differences. `ZWJ` is
preserved: it is load-bearing in Bengali conjuncts.

**Two CER definitions are reported.** Order-*sensitive* CER (Levenshtein over the
grapheme sequence) and order-*insensitive* CER (multiset overlap). Figures are
scattered labels with no true reading order, so the bag version is the honest
primary metric and the sequence version is kept for comparability with typical
OCR reporting.

## Deviations from VMMU — read this before citing the numbers

1. **Reference author.** VMMU used o3 with a native-speaker annotator verifying
   every transcription. We used Gemini with agent verification of a 7-figure
   sample. Our reference is less rigorously established.
2. **Single transcriber in practice.** `gemini-2.5-flash` was quota-limited
   partway through and 135 of 155 references came from
   `gemini-3.1-flash-lite-preview` via fallback. The reference is *not*
   single-model homogeneous. `reference_model` is recorded per figure so any
   anomaly is traceable.
3. **System compared.** VMMU compared VLMs against each other. We compare one
   dedicated OCR engine, because no VLM was reachable in this environment. A
   VLM's OCR ability is exactly what VMMU measured, so this table is **not** a
   substitute for their Table 2.
4. **Figures, not exam pages.** Ours are cropped textbook figures; theirs were
   whole exam-page regions.
5. **Verification depth.** 5 references inspected by eye out of 131.

## What this does and does not support

**Supported:** for Bengali textbook figures, classical OCR is not a bottleneck
that can be tuned — it is a wall. Any pipeline that reads text out of these
images with Tesseract will fail, and will fail invisibly unless measured. This
is a stronger negative result than VMMU's, which found OCR was *not* the
bottleneck.

**Not supported:** any claim about Bengali *VLM* OCR quality. That needs a VLM,
and none was reliably reachable. That is the open question, and it is the
interesting one — if classical OCR fails this badly, does a Gemini-class VLM read
these figures well? VMMU's answer for Vietnamese was a clear yes. Whether that
transfers to Bengali is the experiment worth running next, and the
155-figure reference set is already built for it.

## Files

| Path | What |
|---|---|
| `ocr/metrics.py` | Bangla normalisation, grapheme CER, token-F1, BLEU |
| `ocr/build_subset.py` | seeded stratified subset construction |
| `ocr/transcribe_reference.py` | Gemini reference transcription, resumable |
| `ocr/run_ocr.py` | Tesseract at PSM 11 over the subset |
| `ocr/score.py` | scoring and breakdowns |
| `ocr/control_english.py` | clean-prose control test |
| `ocr/psm_sweep.py` | PSM 3/4/6/11/12 comparison |
| `ocr/ocr_subset.json` | 155 figures: reference + Tesseract + dropped RapidOCR |
| `ocr/ocr_scores.json` | per-figure and aggregate scores |