# 01 — Tesseract 5.5 (`ben` + `eng`)

Classical OCR engine, run locally. Baseline of the whole OCR experiment.

## Setup

Executable: `C:\Program Files\Tesseract-OCR\tesseract.exe`
Language packs: `TESSDATA_PREFIX=~\.opencode\tessdata` → `ben` (Bengali), `vie`, `eng`.

Page segmentation: **PSM 11 (sparse text)**. Diagrams have labels scattered around a drawing,
so a single-block assumption is wrong. See "PSM sweep" below.

## Setup bug that would have invalidated the experiment

`TESSDATA_PREFIX` pointed at a custom directory containing only `ben` and `vie`. `eng` was
therefore invisible to Tesseract, while the figures are full of Latin and chemical notation
(`R₁`, `Ω`, `H₂SO₄`, `CH₃-C≡CH`). Tesseract was being asked for a language pack it could not
load and silently under-performed.

Fixed by copying `eng.traineddata` into the prefix directory and re-running everything.
`ocr/run_ocr.py` now prints an explicit warning if `eng` is absent from the prefix.

**Lesson: a missing traineddata file degrades silently. Assert on language availability before
trusting any score.**

## PSM sweep (136 figures, same reference)

| PSM | mode | CER-bag ↓ | token-F1 ↑ | Bangla words | Latin words |
|---|---|---|---|---|---|
| **11** | sparse text | **53.4** | **32.5** | **42.8%** | **32.8%** |
| 12 | sparse + OSD | 53.8 | 30.8 | 40.3% | 31.6% |
| 3 | auto | 67.2 | 26.3 | 32.8% | 27.1% |
| 4 | single column | 65.9 | 27.3 | 34.5% | 27.5% |
| 6 | uniform block | 59.0 | 24.4 | 33.8% | 24.1% |

**PSM 6 was the first choice and it was the worst-but-one.** It costs ~15 points of Latin
recovery versus PSM 11.

A trap worth recording: PSM 6 has a *lower* bag-CER (59.0) than PSM 11 (53.4) if you read the
table wrong — it over-emits text, which lifts character recall while destroying token-F1
(24.4 vs 32.5). Choosing PSM on bag-CER alone would have picked the worse mode. Token-F1 and
Latin recovery agree; bag-CER does not.

## Control: is the engine working at all?

Before any figure experiment, a plain-English control was run through the same pipeline
(`ocr/control_english.py`): 2 pages of continuous prose at 300 DPI, exact ground truth.

| BLEU ↑ | token-F1 ↑ | CER ↓ | WER ↓ | word recall |
|---|---|---|---|---|
| 99.64 | 99.80 | 1.10 | 0.39 | 100% |

**Tesseract reads clean English essentially perfectly.** Any failure on our figures is
therefore a property of the content, not of the engine or the English model.

## Result on Bangla textbook figures

Two runs, because the first was not input-matched:

| input read | recall | CER-seq | CER-bag | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|
| bare source figure | 54.2% | — | — | 64.9 | 33.6 | — | — |
| **Integrated-MM render** | **58.5%** | **49.7** | 25.6 | 61.2 | 34.2 | 19.4 | 34.9 |

Both numbers are correct for what they measure. Only the second is comparable to dots.ocr.

## Behaviour by script

| system | Bangla words | Latin / digits |
|---|---|---|
| Tesseract `ben+eng` | 42.3% (n=102) | 30.2–34.4% (n=103) |

Tesseract's Bangla and Latin scores are **close to each other**, which means it is not
selectively failing at Bengali — it is emitting noise on both. Its `ben` model exists and
produces nothing usable on these figures.

## Per-type ordering (Integrated-MM render)

| visual_type | n | bag-CER ↓ | token-F1 ↑ | WER ↓ |
|---|---|---|---|---|
| flowchart | 2 | **18.3** | 69.7 | 64.2 |
| formula | 21 | **20.0** | 62.4 | 55.6 |
| diagram | 77 | 24.0 | 61.3 | 60.1 |
| graph | 6 | 24.3 | 54.6 | 57.9 |
| circuit | 3 | 26.5 | 49.4 | 65.3 |
| photo | 10 | 29.2 | 60.8 | 60.9 |
| table | 17 | 39.5 | 49.5 | 73.1 |

Tables read worst here because the reference now includes question + options + figure, and a
dense table contributes the most missed words. On figure text alone, tables read *best*
(ruled cells give the layout engine something to lock onto) — see `Archive/FORMAT_OCR_COST.md`.

Circuit and flowchart counts are tiny by construction; they exist so the failure is observed,
not so a mean over 2–3 items is quoted.

## Speed

0.5–0.8 s per figure single-threaded. The full 136 re-run took ~2 minutes. This is why Tesseract
is the baseline: it is the only contender where re-running the whole set is cheap.

## What worked

- PSM 11 for figure-like content.
- A clean-English control that proved the engine was not the problem.
- A full PSM sweep before committing to a mode.

## What went wrong

- Missing `eng` traineddata, silently degrading every Latin and chemical-notation figure.
- Choosing PSM 6 first, which is the classic mistake for scattered-label layouts.
- Reporting Tesseract beside dots.ocr without matching inputs, which inverted the CER ranking.
- Over-attributing failure to the engine when the real variable was content geometry.

## Reproduce

```
python ocr/run_ocr.py             # bare source figures
python ocr/_tess_integrated.py   # Integrated-MM renders
python ocr/_power4.py            # input-matched paired scoring
```