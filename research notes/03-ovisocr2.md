# 03 — OvisOCR2

**Negative result.** Kept as a documented failure, not a scored contender.

## What it is

`ovisocr2-Q4_K_M.gguf` (505 MB) + `mmproj-ovisocr2-Q8_0.gguf` (111 MB) from `mradermacher`,
installed under `D:\llms\vision\ovisocr2\`. Ovis-family, from Alibaba's AIDC. Chosen because
**Ovis2.5-9B has no GGUF build anywhere on HuggingFace** — the only Ovis2.5 GGUF is a 2B bf16
test build, i.e. a different model. OvisOCR2 was the nearest available substitute, and that
substitution is a caveat on every number here.

616 MB total, so it coexists comfortably with the embedding server.

## Setup

```
llama-server -m ovisocr2-Q4_K_M.gguf --mmproj mmproj-ovisocr2-Q8_0.gguf \
  -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 16384 -n 4096 -np 1 \
  --jinja --temp 0 --port 8084
```

Up in 6 s, `vision: true`.

## Diagnosis: it is a document-layout model, not a text reader

Three prompt variants were probed on a Bangla figure before committing to a run:

| prompt | output |
|---|---|
| `Use OCR mode to extract the text from the image.` | `## 1\n\n## 1\n\n## 1…` repeated to the cap |
| `Transcribe all text… No markup, no headings.` | `## སྐབས་ཀྱི\n\nཀུ་མཱ་ར་ཀ\n\nཀུ་མཱ་ར་ཀ…` (Tibetan) |
| `List every piece of printed text…` | `1\n\n1\n\n1\n\n1…` |

On the *formula* figure it behaved: `$\text{Mg} + \text{H}_2\text{SO}_4 \rightarrow \text{MgSO}_4
+ \text{H}_2\uparrow$` — correct, in LaTeX.

On the *food table* it emitted HTML with roughly-right Bangla inside:

```html
<table border=1><tr><td>বাদ্রবরের নাম(100 গুম)</td><td>শক্তি(কিলাকালবির)</td></tr>
<tr><td>চল</td><td>346</td></tr></table>
```

On *labelled diagrams* it emitted `<img src="images/bbox_476_11_571_106.jpg" />` markup, and on
one figure hallucinated Arabic (`مستشفى` — "hospital") repeated to the token cap.

**Interpretation:** it parses document *structure* — tables, layout regions, bounding boxes,
LaTeX for maths — and cannot transcribe figure *labels*. Bangla diagram labels are outside
its competence entirely, and it fills the void with wrong-script loops.

## Post-processing

Three container types had to be stripped so the comparison scores *text* rather than markup
(`ocr/ovis_post.py`):

- LaTeX: `$`, `\text{...}`, `\mathrm`, subscripts/superscripts, `\rightarrow`, `\log`, …
- HTML: cell/row closers → newlines, then strip all tags, decode `&nbsp;`/`&amp;`
- Markdown: leading `#{1,6} `
- Degeneracy: drop consecutive duplicate lines, lines repeated ≥3 times, and lines that are a
  prefix of an earlier line (truncated repeats)

Validated: cleaned LaTeX normalises to exactly the reference
(`Mg + H2SO₄ → MgSO₄ + H₂↑` → `Mg + H2SO4 -> MgSO4 + H2^`).

Two bugs in the post-processor itself, both caught by testing rather than reasoning:
prefix suppression initially removed *all* copies (it had to keep the **first** of each
prefix group, not drop every member); and the stripper was LaTeX-only at first, which scored
markup rather than text.

## Result (n=34, stratified sample)

| | recall | CER-bag | WER | BLEU | ANLS-W |
|---|---|---|---|---|---|
| **OvisOCR2** | **5.3%** | **88.6** | 95.0 | 1.1 | 0.0 |
| dots.ocr | 62.1% | 24.6 | 54.1 | 34.0 | 36.5 |
| Tesseract | 53.9% | 27.1 | 64.9 | 34.0 | 18.0 |

By type:

| visual_type | n | recall | CER-bag |
|---|---|---|---|
| diagram | 17 | 1.6 | 95.1 |
| photo | 5 | 1.8 | 93.5 |
| table | 5 | 12.0 | 74.3 |
| formula | 5 | 12.9 | 78.6 |
| flowchart | 2 | 8.9 | 81.9 |

**62% of outputs were runaway** (23 of 34 hit `finish_reason: length`).

Speed 19.8 s mean. A full 136-figure run was estimated at ~90 minutes and was **not** run; n=34
stratified already characterises the failure completely, since the signal is a categorical
capability gap, not a marginal score difference.

## A bug this exposed in my own harness

The first OvisOCR2 scoring reported **0% degenerate** — which was wrong; it is 62%.

`classify_hypothesis(hyp, max_tokens_hit=...)` gates the repetition test behind
`max_tokens_hit`, and the scoring path never passed it. So the runaway branch **had never
executed in any scored run up to that point**, including the dots.ocr and Tesseract runs.

Consequence: the earlier claim "0 degenerate on both systems" was computed with the detector
disabled — it was measuring nothing. Re-checked unconditionally over the stored outputs:
Tesseract 136/136 clean, dots.ocr 136/136 clean. The conclusion survives, but it had not
actually been tested until OvisOCR2 forced the issue.

**Lesson: a metric gated behind a flag defaults to reporting zero, and zero looks like
success. Assert that the detector fires on at least one known-bad case.**

## Why this is still worth writing up

It is a clean, mechanistically explained negative: an OCR model that is strong on document
layout and tables can be *completely* non-functional on diagram labels, and the failure mode
is runaway wrong-script generation rather than low-confidence noise. That distinction matters
for anyone choosing an OCR engine for diagram-heavy content, and it is exactly the kind of
result that a paper reporting only the two working systems would miss.