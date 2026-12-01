# Raw CV material — Bangla Multimodal Benchmark

Use this as a source file for CV bullets, not as prose to paste verbatim. Every number
below is measured and recorded in the repository. Work that is designed but not yet
executed is marked as such.

---

## 1. What the project is

A Bangla reproduction and extension of VMMU (arXiv 2508.13680), a Vietnamese multimodal
benchmark whose central experiment asks whether a vision-language model reads a textbook
figure better when the question arrives as plain text, as pixels, or as text interleaved
with the figure. The project builds that experiment for Bangla from first principles:

- a **new native Bangla corpus** of 1,551 four-option questions written from 401 distinct
  NCTB Class 9–10 textbook figures by four student annotators, not translated from an
  English benchmark;
- **all four question representations** rendered from one stored record (A text-only,
  B text-in-image, C split image input, D integrated image), 1,551 of each;
- a completed **OCR diagnostic** over 136 figures with eleven systems in twelve configurations,
  scored against two independently constructed reference sets;
- a **200-item multiple-choice pilot** with the full format contrast and a seven-gate
  admission protocol;
- a fully specified, ticketed **results programme** for the remaining VMMU secondary
  analyses.

The paper's claim is that the layout in which a question is delivered changes model
performance independently of the figure's content, and that embedded-text reading — not
the Bengali script itself — is the limiting factor for current models on these textbooks.
The current evidence supports the second claim directly and the first at pilot scale.

---

## 2. Main contributions, with the work behind each

### Contribution 1 — Built a native Bangla multimodal corpus from the ground up

Started from scanned NCTB textbooks in Biology, Chemistry, Physics and Bangladesh and
Global Studies. Designed an annotation template (stem, four options, key, subject, visual
type), recruited and coordinated four undergraduate annotators, and ran an ingest pipeline
with deduplication, quarantine and per-item audits. The result is 1,551 questions on 401
distinct figures, stored as 436 image files, with subject counts 592 / 577 / 343 / 39 and
a deliberately reported answer-key skew (B 36.4%, D 10.8%). Every figure carries a visual
type; one question averages 3.87 questions per figure (maximum 20), which determined the
unit of analysis later.

**Skills:** dataset design, annotation guideline design, data cleaning and quarantine,
schema and manifest design, quality auditing, working with Indic-language source material.

### Contribution 2 — Solved Bangla rendering as an engineering problem, not a font problem

Discovered by inspection that PIL and matplotlib emit Bangla codepoints without shaping,
breaking conjuncts and vowel signs. Rebuilt all render paths on Chromium, which carries
HarfBuzz, using paired Noto Sans and Noto Sans Bengali fonts. Fixed the canvas at 1,000 px
with a defined type scale and padding; made format D float the figure at 42% width so text
wraps around it. Added two build-time verifiers: one that fails if the answer key leaks
into any render, and one that fails if D degenerates into stacked rather than interleaved
content. Produced 1,551 text files and 3,102 rendered images with no key leak.

**Skills:** text shaping and Unicode-aware rendering, browser-based image generation,
deterministic asset pipelines, automated correctness checks for generated data.

### Contribution 3 — Designed and executed the OCR diagnostic that VMMU used to motivate its ablation

Took 136 questions on 136 distinct figures (8.8% of the corpus), with one question per
figure verified, subject allocation 52 / 51 / 30 / 3 mirroring the collection, and an
eight-item floor per visual type so rare types (circuits 4/4, flowcharts 2/2) are actually
measured. Built human-verified references for all 136 and constructed a second full-page
reference from the stem, options and figure. Ran eleven systems in twelve configurations —
four local VLM families, three OCR specialists, a proprietary VLM, Tesseract in two
segmentation modes, and RapidOCR as a script-coverage control — on identical images.

The finding is structural: **the ranking flips with the reference**. On the figure-only
reference, local VLMs lead (Qwen3-VL-8B F1 59.4) while page-oriented engines fall; on the
full-page reference, dots.ocr leads at F1 74.0 and page-Tesseract reaches 62.2. A region
diagnostic explains it: page engines recover about 90% of question tokens and 3.8 of 4
option labels, while the local VLMs recover about 65% of figure tokens and 5.5% of question
tokens. Two further findings: classical OCR is limited by scattered diagram geometry, not
by the script (Tesseract on plain Bangla prose: BLEU 88.81, F1 94.47, WER 8.78, against
VMMU's frontier-VLM Vietnamese prose 89.01 / 94.30 / 9.33), and RapidOCR recovers 70.2% of
Latin words but **0 of 1,478 Bangla words**, so it is a control and not a contender.

**Skills:** benchmark design, stratified sampling, multi-system evaluation harness design,
OCR and document-AI evaluation, script-level error analysis, result interpretation under
conflicting metrics.

### Contribution 4 — Caught and corrected a reference-scope artefact in my own experiment

An earlier version scored page-producing systems against a figure-only reference and
appeared to show that a general VLM beat a dedicated OCR specialist. Per-region inspection
showed the page engines were being penalised for correctly transcribed question and option
text. I rebuilt both reference sets, regenerated both tables, withdrew the earlier claim,
archived the post-mortem, and froze a single authoritative baseline document that now wins
over all historical reports. This is the methodological pivot of the project: the two
tables are two different tasks, and neither is correct in isolation.

**Skills:** experimental self-audit, failure analysis, error attribution, scientific
integrity, versioning and baseline governance.

### Contribution 5 — Built a rigorous scoring and inference stack

Implemented and validated an eight-metric suite — token recall, multiset F1, CER-seq,
bagCER, WER, BLEU with effective order, ANLS-word and ANLS-grapheme. Every string is
NFC-normalised and compared at the **grapheme-cluster** level (`\X`), because a Bengali
conjunct spans several codepoints and codepoint counting would charge systems for encoding
the same glyph differently. Added output classification (empty / runaway) so degenerate
outputs are counted rather than silently averaged, and a bag-of-words token-recall
definition that prevents over-transcription from inflating recall. Inference ran through
llama.cpp GGUF models on a GTX 1080 Max-Q with 8 GB of VRAM — quantised weights, an
mmproj projection, flash attention, an 8-bit KV cache, an 8,192-token context and greedy
decoding — with separate adapters for vendor APIs and classical engines. Paired contrasts
use a 4,000-resample figure-level bootstrap at a fixed seed; a sample-size check showed the
system contrast saturating at n=90, so 136 carries 46 figures of headroom.

**Skills:** evaluation metric implementation, Unicode/grapheme-aware NLP, statistical
inference (paired bootstrap, Wilson intervals, total-variation key-independence tests),
GPU-constrained model serving, quantisation and KV-cache tuning, API integration.

### Contribution 6 — Ran a gated four-format pilot and designed the full ablation programme

On a 200-question stratified sample with a recorded run card, the pilot produced A 75.5%,
B 45.5%, C 74.5% and D 48.5%. Rendering the same text as pixels costs 29.0 points against
Split-MM (95% CI [−38.1, −19.9]); interleaving it around the figure costs 26.0 points
([−34.6, −17.4]); removing the image entirely costs 1.0 point with an interval spanning
zero. A and C agree on 86% of items. All seven admission gates passed (extraction 98.0%,
key independence TVD 0.13, self-consistency 100%, four distinct output patterns). The
remaining work — format conformance at full scale, the 1,551-item four-way ablation,
English-translation, option-shuffle, image-required labelling and verbalised-confidence/ECE
analyses — is broken into ten dependency-ordered tickets mirrored as GitHub issues on a
project board, with acceptance artefacts and phase gates defined for each.

**Skills:** A/B-style format experimentation, paired significance testing, gate design and
negative testing, experiment run cards, WBS and dependency planning, technical ownership.

### Contribution 7 — Communicated the work as an evidence-first methodology

Wrote a five-page, two-column methodology section in the style of the target venue: a
pipeline figure, a two-panel corpus figure, a four-format schematic, six tables and five
numbered equations, with every claim tied to a stored artefact. Designed the figures at
300 DPI with a consistent visual grammar and captions that state the claim rather than
describe the drawing. Removed all serving-framework detail in favour of a single hardware
statement and kept all result scores out of the methodology. Produced a standalone
persuasive brief for the 136-figure sample and a complete build specification for a local
OCR review interface, then delegated that implementation to a separate workstream.

**Skills:** scientific writing, information design, technical figure design, editorial
judgement about what belongs in a method versus a results section, specification writing
and delegation.

---

## 3. How I got there — chronology

1. **Orientation.** Read VMMU end to end and nine related papers; compiled a sourced model
   landscape from VMMU Tables 8–9, CodeSOTA, CC-OCR and OCR Arena; wrote `SPEC.md`,
   `SPEC_SECONDARY_ANALYSES.md` and a model-findings brief before touching data.
2. **Corpus.** Collected and annotated the NCTB questions, built the ingest/quarantine
   pipeline, audited Bangla text and figure types, and froze `master.json` as the single
   source of truth.
3. **Formats.** Iterated on renderers until Bengali shaped correctly, then built the four
   representations with answer-leak and interleave verifiers.
4. **Infrastructure.** Brought up local VLM serving under an 8 GB VRAM ceiling, selected
   feasible model sizes, integrated vendor and classical engines, and wrote reusable
   harnesses with per-item artefacts and resume.
5. **OCR experiment.** Designed the 136-figure sample and both reference sets, ran the
   systems, implemented the metrics, and produced the two tables plus region diagnostics.
6. **Correction.** Found the reference-scope artefact, rebuilt the tables, withdrew the
   false claim, archived the post-mortem and established an authoritative baseline.
7. **Pilot and gates.** Ran the 200-item four-format pilot, implemented and negative-tested
   the seven gates, and wrote the run card with paired contrasts and CIs.
8. **Reporting.** Wrote the methodology section, generated publication figures, and set up
   the WBS, tickets and board for the remaining analyses.
9. **Now.** Full-set ablation and secondary analyses are specified and scheduled; the
   primary four-format claim awaits the full run.

---

## 4. Numbers safe to quote on a CV

| Item | Value |
|---|---|
| Corpus | 1,551 questions, 401 figures, 436 image files, 4 subjects |
| Renders | 4 formats × 1,551 records; 1,551 text files + 3,102 images |
| OCR sample | 136 questions on 136 distinct figures; 8.8% of corpus; floor of 8 per type |
| Systems | 9 systems, 10 configurations, 2 reference sets, 8 metrics |
| OCR finding | Figure reference: Qwen3-VL-8B F1 59.4; page reference: dots.ocr F1 74.0 |
| Script control | RapidOCR: 0 of 1,478 Bangla words recovered |
| Classical control | Plain-prose Bangla Tesseract BLEU 88.81 / F1 94.47 / WER 8.78 |
| MCQ pilot | n=200; A 75.5 / B 45.5 / C 74.5 / D 48.5; 7/7 gates pass |
| Paired contrasts | B−C −29.0 [−38.1, −19.9]; D−C −26.0 [−34.6, −17.4]; A−C +1.0 [−4.2, 6.2] |
| Statistics | 4,000-resample paired bootstrap; 95% Wilson intervals; saturation at n=90 |
| Reproducibility | seed 20261005, bootstrap seed 11, 38 extraction unit tests, per-item artefacts |

---

## 5. Toolchain and stack

Python 3.11; Chromium/Playwright for shaped Bangla rendering; PIL and matplotlib for figure
generation; llama.cpp (`llama-server`) with GGUF weights and mmproj; Tesseract with Bengali
and English language data; RapidOCR, dots.ocr, OvisOCR2, Nanonets-OCR2-3B, LFM3-VL-2B, Qwen3-VL-8B,
Gemma 4 E4B, Gemini 3.1 Flash Lite; `regex`, `sacrebleu`, Flask; HTML-to-PDF via headless
Edge; Git, GitHub Issues and GitHub Projects for tracking.

---

## 6. Ready-to-adapt CV bullets

- Built the first native Bangla multimodal benchmark from 1,551 textbook questions over
  401 figures, designing the annotation schema, ingestion pipeline and quality audits.
- Rendered a four-way question-format ablation at 1,551 items per format using HarfBuzz-based
  Bangla shaping, with automated answer-leak and layout-conformance verifiers.
- Designed and ran a 136-figure OCR diagnostic across eleven systems and two reference sets,
  showing that system rankings invert with reference scope and that layout geometry, not
  the Bengali script, drives failure on textbook figures.
- Implemented a grapheme-aware eight-metric OCR evaluation suite with empty/runaway
  classification, paired bootstrap confidence intervals and per-region diagnostics.
- Ran a gated 200-item MCQ pilot showing 26–29 point penalties for embedding question text
  in images, with seven of seven quality gates passing.
- Diagnosed and corrected a reference-scope artefact in an earlier result, rebuilt both
  result tables and froze an authoritative baseline for the project.
- Served 4B–8B vision models under an 8 GB VRAM budget using quantised GGUF weights, mmproj,
  flash attention and 8-bit KV caching, alongside vendor-API and classical-OCR adapters.
- Authored a five-page methodology section with six tables, five equations and three
  publication figures, and decomposed the remaining programme into ten tracked work items.
