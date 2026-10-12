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

Two settings, and the difference between them is the entire result:

| Setting | BLEU ↑ | token-F1 ↑ | CER ↓ | WER ↓ | Bangla words |
|---|---|---|---|---|---|
| **Plain Bangla prose**, Tesseract `ben` | **88.81** | **94.47** | **8.91** | **8.78** | **91.7%** |
| **Bangla textbook figures**, dots.ocr | 34.0 | 64.4 | 60.1 | **54.1** | 68.7% |
| **Bangla textbook figures**, Tesseract `ben+eng` | 34.2 | 59.4 | **49.7** | 61.2 | 42.1% |
| *IndicVisionBench-OCR, Bengali, Gemma-3* | *—* | *—* | *24.41* | *42.15* | *—* |
| *IndicVisionBench-OCR, Bengali, LLaMA-4* | *—* | *—* | *13.21* | *31.52* | *—* |
| *VMMU, Vietnamese, 5 proprietary VLMs (mean)* | *89.01* | *94.30* | *6.59* | *9.33* | *—* |

**The primary comparator is IndicVisionBench, not VMMU.** IndicVisionBench-OCR scores
876 document images across 10 Indic languages (~88 per language) on ANLS, WER and CER,
following OCRBench v2. Its Bengali column — Gemma-3 at 42.15 WER / 24.41 CER, LLaMA-4 at
31.52 / 13.21 — is the only same-script, same-metric baseline in existence. Our figures
score worse (dots.ocr 54.1 / 60.1, Tesseract 61.2 / 49.7), and the reason is content, not
script: their images are clean document scans; ours are textbook diagrams with labels
scattered around a drawing. **No cross-study CER comparison can separate content difficulty
from script difficulty without a Vietnamese figure control, and none exists.** The gap is
therefore reported as observed, with the cause explicitly unapportioned.

VMMU's Vietnamese number (6.59) is retained in the table for orientation but marked
not-comparable-in-kind: frontier VLMs on exam-page text columns vs classical and small
open-weight systems on scattered diagram labels. Two different measurements.

**Bengali is not the problem. The figure is.** Tesseract on plain Bengali prose reaches
BLEU 88.81 and token-F1 94.47 — on par with VMMU's five frontier VLMs on Vietnamese
(89.01 / 94.30), with WER 8.78 actually better than their 9.33. Independently,
BanglaVerse documents that Gemma-3 is weak in Bengali relative to its Kannada and Telugu
numbers, corroborating that cross-script degradation on Indic text is documented prior art,
not our artefact.

## Controls: is Tesseract's engine working, and is the Bengali model working?

Two plain-prose controls, same font, same size, same 300 DPI, same engine, the
only variable being the script. `control_english.py` and `control_bangla.py`.

| Control | pages | CER(bag) | CER(seq) | WER | token-F1 | BLEU | words recovered |
|---|---|---|---|---|---|---|---|
| English prose, `eng` | 1 | 1.10 | 1.65 | 0.39 | 99.80 | 99.64 | 254/254 (100.0%) |
| **Bengali prose, `ben`** | 1 | **7.97** | 8.91 | 8.78 | 94.47 | 88.81 | 188/205 (91.7%) |
| Bengali prose, `ben+eng` | 1 | 9.38 | 10.43 | 9.76 | 93.47 | 86.40 | 90.7% |

**Both language models work.** English is essentially perfect. Bengali recovers
91.7% of words on clean prose — 7.3x worse than English in relative terms, but
still excellent in absolute terms.

So the 55.04 bag-CER on textbook figures is **not** a language-model deficiency
and **not** a broken engine. It is figure geometry: labels scattered around a
drawing, small type, subscripts, rotation, no column structure to lock onto.

### Why this was not obvious, and what it cost

This control was run **after** the figure results were reported, twice. The
first version only tested English, which proved the engine was fine but said
nothing about `ben`. An earlier version ran `ben` and `eng` as **two separate
Tesseract passes and concatenated the outputs**, which made the hypothesis longer
than the reference and pushed WER to 105% — an artefact of my own method, which
would have looked like catastrophic Bengali failure. Tesseract combining
languages inside one pass is what the real pipeline does, and that is what both
controls now use.

A third bug: the combined-language recall was computed with `Counter(h2)` on a
string, counting characters instead of word tokens, and reported 0.0% while
token-F1 sat at 93.47. Fixed.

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
| flowchart | 2 | **18.3** | 69.7 | 64.2 |
| formula | 21 | **20.0** | 62.4 | 55.6 |
| diagram | 77 | 24.0 | 61.3 | 60.1 |
| graph | 6 | 24.3 | 54.6 | 57.9 |
| circuit | 3 | 26.5 | 49.4 | 65.3 |
| photo | 10 | 29.2 | 60.8 | 60.9 |
| table | 17 | 39.5 | 49.5 | 73.1 |

*Measured on the Integrated-MM render (question + options + figure as one page), so these
numbers reflect whole-page reading for items whose figure is of each type — not
figure-text reading alone. Formulas and flowcharts read best; tables read worst, because a
dense figure contributes the most reference words that Tesseract misses. Circuits no
longer score zero here: the readable question text lifts every type. For figure-text-only
numbers, which isolate what the figure contributes, see the format-cost experiment
(`ocr/FORMAT_OCR_COST.md`), where circuits recover 0.0%.*

## Method

**Subset.** 136 questions sampled at the question level (seed 20261005), stratified
by `visual_type` with a floor of 8 so every type is represented. The 136 touch 136
distinct figures — one question per figure, verified, so figure is a well-defined
unit and no clustering correction is required within this sample. Subject allocation
mirrors the collection to integer rounding (Biology 52/38.2%, Chemistry 51/37.5%,
Physics 30/22.1%, BGS 3/2.2% vs 38.2/37.2/22.1/2.5% population). The full collection
holds 1,551 questions over 401 distinct figures (mean 3.87 questions per figure, max 20),
where clustering would matter; that correction is documented for any future expansion.

Stratification is a deliberate deviation: VMMU drew its subset without stratifying. Ours
guarantees coverage of rare types — circuits (1.0% of figures) and flowcharts (0.5%) —
because text density varies sharply between types and a proportional draw would very
likely have omitted both.

**Reference transcription.** Gemini, image only, **never shown the question or
options** — otherwise it could reconstruct labels from context and "read" text
that is genuinely illegible, inflating the reference and penalising the engine
for the wrong reason.

**Verification.** 26 of 136 references checked by eye against the images; ~23% carry defects (omissions concentrate in dense diagrams). All reported error is therefore an upper bound. See "How much of the reference survives checking" below.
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

## What this supports — and the earlier version of this claim was wrong

**First draft of this report said:** "for Bengali textbook figures, classical OCR
is not a bottleneck that can be tuned — it is a wall." That is too strong and the
Bengali prose control refutes its likely reading.

**Corrected claim:**

1. **Bengali prose OCR is not a bottleneck.** Tesseract's `ben` model matches
   VMMU's Vietnamese VLM numbers on clean text. Any claim that Bengali is
   intrinsically harder to OCR than Vietnamese is unsupported by this data —
   the two are 7.3x apart on prose, but both are good.

2. **Figure geometry is a wall.** 55.04 bag-CER and 80.64 WER come from
   scattered callout labels with no column structure. This is a *content-type*
   problem, and it is specific to how we collected: NCTB textbook figures.
   VMMU's figures were exam-page regions where text sits in a column.

3. **So VMMU's conclusion probably transfers, but for a different reason than
   they had.** Their claim was "OCR is not the bottleneck" because their models
   read Vietnamese well. Our claim would be "OCR is not the bottleneck *for
   Bengali prose* either — but our figures are harder than theirs, and that
   difference is untested on VLMs."

**Not supported:** any claim about Bengali *VLM* OCR quality. Still no VLM
reachable. That remains the open and now more interesting question: classical OCR
reads Bengali prose at 94 token-F1 but collapses to 31 on these figures, so the
test is whether a Gemini-class model bridges a gap that Tesseract cannot. The
155-figure reference set is built for it.

**Also not supported:** that our figure geometry is unusually hard in absolute
terms. We have no Vietnamese figure control. A fairer test would OCR the VMMU
corpus with the same Tesseract settings; if it scores better, our figures are
simply denser, and that is a dataset-composition fact worth knowing.

## How much of the reference survives checking

VMMU had a native speaker verify and correct all 210 reference transcriptions.
Ours were produced by one Gemini pass and verified by me on **5 of 131** when
the headline numbers were first written. That is the largest unfinished part of
the experiment, since every metric is scored against these references.

A second independent Gemini pass was attempted to bound reference reliability
remotely. It got **37 of 136 figures** before the free tier returned
`429 RESOURCE_EXHAUSTED`, so it cannot serve as a reliability estimate. Two
models also fail identically on the same blurry label, which is precisely the
error that most needs catching.

So the reference was checked by eye instead, stratified across visual types.

| Verdict | Figures | Share |
|---|---|---|
| ok | 20 | 77% |
| partial | 5 | 19% |
| unreadable | 1 | 4% |
| **checked** | **26** | **19% of 136** |

**Six of 26 checked figures carry a defect**, all in the figures hardest to read:

| Defect | Example |
|---|---|
| Omission | `BIO_55d67a7e` embryo sac: 6 of 24 printed labels missing |
| Substitution | `BIO_09eaa46d`: reference reads `পালংশাক`, figure prints `কলমিশাক` |
| Transcription slip | `CHEM_fc711770`: `Tenessine` for `Tennessine`, one dropped letter |
| Unresolvable | `BGS_da052511`: small blurred jpg, reference and reader disagree |

Correct behaviour worth recording: `CHEM_fc711770` transcribes the textbook's own
misspelling `Cholorine` faithfully rather than "fixing" it. A reference should
record what is printed, not what is correct.

### The effect on the scores is real but not measurable on 26 figures

Omissions *shrink* the reference, so a label that exists in the figure but is
absent from the reference cannot be scored as recovered by anyone. Every OCR
number is therefore an under-estimate by an unknown amount. Substitutions
mis-score a word. Both bias the result.

An attempt to measure that bias produced a confounded comparison which nearly
shipped:

| Set | word recall | token-F1 | CER |
|---|---|---|---|
| all references, as published | 39.5% | 32.4 | 72.1 |
| verdict `ok` only | 27.1% | 21.8 | 66.8 |

That looks like verification *costing* 12 points. It does not. The `ok` set
contains **one table** and four circuits; the `partial` set contains **two
tables**. Tables recall at 82-88% and circuits at 0%, so composition alone
explains the difference. Broken down by type, defective references are *worse*
on diagrams (0.0% vs 10.4%), the opposite of the headline.

**Within-type comparison is the only valid test, and on 26 figures it has no
power.** The honest statement: the published numbers carry an unquantified
downward bias from reference omissions, and the direction of any further
comparison is unknown.

### What is robust on the verified subset

Format dominates, and this survives the confound because it is computed within
type rather than across verdicts:

| visual_type | n | Tesseract word recall |
|---|---|---|
| **table** | 3 | **84.6%** |
| flowchart | 2 | 50.0% |
| graph | 4 | 27.6% |
| formula | 4 | 23.2% |
| diagram | 5 | 19.2% |
| photo | 3 | 11.7% |
| **circuit** | 4 | **0.0%** |

Four of four circuits recover **zero** words. The full-set analysis produced the
same ordering, so this is not an artefact of the verified subsample.

### Consequence

The headline CER of 55.04 should be read as **an upper bound on error and a
lower bound on the shortfall**: some of it is reference incompleteness rather
than Tesseract failure. To publish, either finish verifying all 136 references,
or score only the verified ones and say so. Scripts are in place and the work is
resumable with nothing redone.

## The experiment rebuilt on VMMU's terms

The first attempt measured the wrong thing in three ways, all now corrected. The
paper says: *"We construct OCR ground truth via human-AI collaboration on a
210-question subset. We first ask o3 to transcribe all embedded text, **including
the prompt and answer options**, then a human annotator verifies and edits."*

| | First attempt | VMMU | Now |
|---|---|---|---|
| Unit | 131 figures | 210 questions | **136 questions** |
| Sample share | unstated | 8.2% of 2548 | **8.8% of 1551** |
| Reference scope | figure labels only | prompt + options + figure | **prompt + options + figure** |
| Human verification | 5 of 131 | 210 of 210 | **26 of 136** |
| Contenders | Tesseract | 15 VLMs | **Tesseract** |

The reference scope was the substantive error. Excluding the prompt and options
made VMMU's central claim untestable, because the prompt and options are exactly
the text that Split-MM supplies for free.

### Results, Tesseract `ben+eng` PSM 11 reading the Integrated-MM render

| | n | recall ↑ | F1 ↑ | CER ↓ | WER ↓ | BLEU ↑ |
|---|---|---|---|---|---|---|
| all questions | 136 | **54.2%** | 55.3 | 55.0 | 64.9 | 33.6 |
| reference verdict `ok` | 20 | 53.7% | 54.4 | 57.4 | 66.7 | 35.1 |
| reference verdict `partial` | 5 | 38.9% | 44.7 | 63.2 | 74.9 | 29.2 |
| reference unverified | 110 | 54.8% | 55.9 | 54.0 | 64.0 | 33.6 |

CER 55.0 is the number to compare against VMMU's 6.59, with the caveat below
about what kind of system produced it.

### The finding that actually matters

Mean text a reader is expected to get off one Integrated-MM page, in words:

| Component | Words | Share |
|---|---|---|
| question (prompt) | 11.4 | 27.0% |
| options A-D | 11.5 | 27.1% |
| figure labels | 19.4 | 45.9% |
| **total** | **42.2** | |

**Separating text from figure removes 54% of the OCR burden.** B and D make the
model read 42.2 words per question; Split-MM hands it 22.9 as text and asks it to
read only 19.4. Figure labels are under half the task.

This is the mechanism behind VMMU's +6-point Split-MM advantage, now quantified
for Bengali without needing a VLM: the advantage comes mostly from *not having to
read the question*, not from reading the figure better.

Note the direction of the verdict split, which runs opposite to the confounded
comparison above: `partial` references score *worse* (38.9% vs 53.7%), as
expected if omissions understate recall. Composition by visual type is now close
between the groups, so the earlier confound does not apply here.

### Still not comparable to VMMU, and why

VMMU's CER 6.59 comes from **frontier VLMs** reading Vietnamese exam-page text
columns. Our numbers come from classical and small open-weight systems reading
Bengali textbook diagrams. Two different things are being measured and the gap
between them is not a statement about Bengali.

The settling experiment — a frontier VLM on these same 136 renders — has a partial
answer below (Gemini, n=29, CER 27.2), still 4x VMMU's Vietnamese number on harder
content. The full run awaits quota, and a Vietnamese figure control awaits a corpus
we do not have. Until both exist, the residual is reported, not apportioned.

## The VLM contender, and the result it produces

Every number above came from a classical engine. VMMU's CER of 6.59 comes from
frontier VLMs reading Vietnamese. This runs the same 136 Integrated-MM renders
through Gemini and scores them against the same reference, same image, same
metrics. `ocr/vlm_ocr.py`.

| System | n | recall ↑ | F1 ↑ | CER ↓ | WER ↓ | BLEU ↑ |
|---|---|---|---|---|---|---|
| **gemini-3.1-flash-lite-preview** | 29 | **85.2%** | 78.9 | **27.2** | 36.5 | 57.5 |
| Tesseract `ben+eng`, same figures | 29 | 52.4% | 54.0 | 55.5 | 66.1 | 33.6 |
| *IndicVisionBench-OCR Bengali, Gemma-3* | *~88* | *—* | *—* | *24.41* | *42.15* | *—* |
| *VMMU, Vietnamese, 5 proprietary VLMs* | *210* | *—* | *94.30* | *6.59* | *9.33* | *89.01* |

*Gemini's CER 27.2 sits between IndicVisionBench's Bengali numbers (Gemma-3 24.41,
LLaMA-4 13.21) and our classical systems — consistent with a frontier model partially
bridging the content gap, on harder figures than either comparator used.*

**A VLM halves the error rate on these figures.** CER 55.5 for Tesseract against
26.5 for Gemini on identical images. Recall 86.5% against 52.4%.

### What this says about VMMU's claim

VMMU concluded "OCR is not the bottleneck" because their models read Vietnamese
well. The same conclusion holds here, but only for a model of this class, and
with a large residual:

- **The mechanism transfers.** If a classical engine is reading your figures at
  CER 55, that is a wall. A frontier model reads them at 26.5. So VMMU's finding
  was never really about Bengali being easy — it was about *not measuring OCR
  with Tesseract*. My first draft of this report made exactly that mistake.
- **But the residual is real.** 26.5 is still **4x worse than VMMU's 6.59** on
  Vietnamese. Some of that is figure geometry and some may be the script; this
  experiment cannot separate them, because there is no Vietnamese figure control.
  Running these same Tesseract settings over the VMMU corpus would separate them,
  and that is the experiment to run before claiming anything about Bengali
  specifically.

### The coherent story for the benchmark

Combining the two results:

1. Tesseract cannot read BTB figures (CER 55.5, recall 52.4%).
2. A frontier VLM can (CER 26.5, recall 86.5%) — so VMMU's conclusion transfers
   with qualification.
3. Split-MM removes **54% of the reading task**, because the prompt and options
   are 52% of the words on the page and arrive as text.
4. A model that already reads 86.5% of everything gains much less from Split-MM
   than a model reading 52% would. That is the shape of VMMU's +6-point
   Split-MM advantage, and it explains why the number is small rather than huge.

### Caveats, and they are not small

- **28 of 136 figures.** Quota allowed one 20-figure batch before the free tier
  began returning 429. The remaining 108 are built and waiting; `vlm_ocr.py` is
  resumable and will finish them on a later run.
- **The 29 figures are a random subsample, not stratified**, so the estimate does
  not carry the visual-type balance of the full 136. `table` and `circuit` are
  under-represented and they are the extremes of Tesseract's range.
- **One figure failed with 503**, not 429, and is recorded as empty rather than
  silently dropped.
- The figure references were not re-verified for this run; the reference still
  carries the ~23% defect rate measured above, and those defects understate the
  VLM's recall as well as Tesseract's.
- Neither model was temperature-set to 0 for this pass, unlike the evaluation
  protocol it should follow.

## A dedicated local OCR specialist, on all 136 figures

VMMU's contenders were all VLMs. A closed-model run was capped at 29 figures by
quota, so an **open-weight OCR specialist** was run locally over the complete set
instead: **dots.ocr** (rednote-hilab), Q4_K_M, via `llama-server` CUDA with the
F16-quantised mmproj, `-ngl 99 -fa on`, context 8192, temperature 0, on the same
136 Integrated-MM renders and the same reference.

| system | n | recall | token-F1 | CER-seq | CER-bag | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| dots.ocr (local) | 136 | **62.1** | **64.4** | 60.1 | **24.5** | **54.1** | 34.0 | **36.6** | **45.5** |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | **49.7** | 25.6 | 61.2 | **34.2** | 19.4 | 34.9 |
| degeneracy | | | | | | | | ok 136 / empty 0 / runaway 0, both systems | |

*Both systems read the same Integrated-MM renders (PSM 11 for Tesseract). Input-matched
as of the Section-2 re-run; the earlier table, in which Tesseract read the bare source
figure, is superseded. CER-seq is order-sensitive Levenshtein over graphemes; CER-bag is
the order-insensitive multiset version and is the primary figure-OCR measure, since diagram
labels have no true reading order. ANLS-W/C follow OCRBench v2 (threshold 0.5, mean over
items); ok-only columns equal the headline here because neither system produced a
degenerate hypothesis in this run.*

*Reading the dissociation: dots.ocr wins on words (recall, F1, WER, both ANLS) and Tesseract
wins on sequence CER, while bag-CER is nearly tied (24.5 vs 25.6). ANLS is the sharpest
separator — dots.ocr nearly doubles Tesseract on ANLS-W (36.6 vs 19.4) — because the 0.5
threshold zeroes total misses, which is most of what separates the two on hard figures.*
| gemini-3.1-flash-lite (quota-capped) | 29 | 85.2% | 78.9 | 27.2 | 36.5 | 57.5 |

dots.ocr wins on recall, token-F1, WER and BLEU; **Tesseract keeps the lower CER**.
That split is informative rather than contradictory — dots.ocr gets more whole
words right but scrambles characters inside them, so it loses on grapheme-level
edit distance while winning on word-level error. It also runs ~7s per figure
against Qwen3-VL's 32–113s, which is what made a 136-figure run possible at all
on this hardware.

### The input-matching correction, and why it flipped CER

The table above supersedes the earlier one. In the first version Tesseract read the bare
source figure while dots.ocr read the Integrated-MM render, so Tesseract was handicapped by
resolution. Re-running Tesseract over the same 136 renders flips CER: **Tesseract 49.7
against dots.ocr 60.1** (paired difference -10.4, 95% CI [-20.4, -1.8], excludes zero).
Recall, token-F1 and WER still favour dots.ocr; BLEU is tied.

This is not a contradiction, it is a clean dissociation: dots.ocr gets more whole words right
(recall 62.1 vs 58.5, WER 54.1 vs 61.2) but scrambles characters inside them, losing on
grapheme edit distance. Figures where the two differ by >20 CER points fell from 117 (86%)
under mismatched inputs to **39 (29%)** under matched ones — matching inputs makes the
systems look similar, which is exactly what a confound removal should do.

### A prompt-format finding worth keeping

dots.ocr **declines** free-form instructions. Asked "Transcribe all text visible
in this image, exactly as printed. …" it returned `completion_tokens: 2` and
stopped on **21 of 136** figures — an empty hypothesis, not an error. Its
documented OCR-mode instruction, `Use OCR mode to extract the text from the
image.`, returns 1,180+ tokens on the same images. The whole set was re-run under
that single prompt rather than mixing two, since mixing would make the aggregate
meaningless. Switching the prompt alone moved CER from 72.8 to 63.5.

The same class of bug appeared three times in this project and is the main
operational lesson: an empty model response is usually a **prompt-distribution
mismatch**, not a model failure or a context limit.

### One comparability caveat, stated rather than buried

The Tesseract row above is reproduced from the earlier experiment, where
Tesseract read the **bare source figure**. This reference is
question + options + figure, so a Tesseract hypothesis that contains only figure
labels cannot score well against it. Recomputing both systems over identical
inputs gives **dots.ocr 58.1% against Tesseract 14.7%** on this reference.

Both numbers are correct for what they measure; the side-by-side table is only
fair if the systems read the same input. **Before this goes in the paper, Tesseract
must be re-run over the 136 Integrated-MM renders** so all three systems answer the
same question. `ocr/run_ocr.py` already supports it; it is a re-run, not new work.

| Path | What |
|---|---|
| `ocr/metrics.py` | Bangla normalisation, grapheme CER, token-F1, BLEU |
| `ocr/build_subset.py` | seeded stratified subset construction |
| `ocr/transcribe_reference.py` | Gemini reference transcription, resumable |
| `ocr/run_ocr.py` | Tesseract at PSM 11 over the subset |
| `ocr/score.py` | scoring and breakdowns |
| `ocr/control_english.py` | clean-prose English control |
| `ocr/control_bangla.py` | clean-prose Bengali control, same font/size/DPI |
| `ocr/psm_sweep.py` | PSM 3/4/6/11/12 comparison |
| `ocr/ocr_subset.json` | 155 figures: reference + Tesseract + dropped RapidOCR |
| `ocr/ocr_scores.json` | per-figure and aggregate scores |