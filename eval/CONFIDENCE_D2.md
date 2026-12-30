# Verbalized confidence on format D — two-stage, clean (T-006)

Model: qwen3.5-4b-hauhaucs Q4_K_M on llama.cpp, port 8085, temp 0, max_tokens 32, thinking off. Stage 1 is NOT re-asked: the answer letter is the plain format-D prediction from `eval/qwen3.5-4b-hauhaucs_t001.json`. Stage 2 sends the same D page plus one line naming the model's own stage-1 letter and asks only for a confidence percentage 0-100, with no new letter. Parsing and scoring: `eval/confidence_ece.py d2`.
Run: `eval/qwen3.5-4b-hauhaucs_t001_confD2.json`.

| item count | n |
|---|---|
| total items | 200 |
| scored (stage-1 letter + confidence parsed) | 200 |
| no parseable confidence (stays unscored, never imputed) | 0 |
| no stage-1 letter | 0 |
| stage-2 replies that printed a letter | 0 |
| stage-2 letters that disagreed with stage 1 | 0 |

## Reliability table (10 bins, scored items)

| bin | n | mean confidence | accuracy | gap (conf − acc) |
|---|---|---|---|---|
| 0-10% | 4 | 0.0% | 0.0% | +0.0 |
| 10-20% | 0 | 0.0% | 0.0% | +0.0 |
| 20-30% | 0 | 0.0% | 0.0% | +0.0 |
| 30-40% | 0 | 0.0% | 0.0% | +0.0 |
| 40-50% | 0 | 0.0% | 0.0% | +0.0 |
| 50-60% | 1 | 50.0% | 0.0% | +50.0 |
| 60-70% | 0 | 0.0% | 0.0% | +0.0 |
| 70-80% | 2 | 75.0% | 100.0% | -25.0 |
| 80-90% | 34 | 80.1% | 29.4% | +50.7 |
| 90-100% | 159 | 93.1% | 51.6% | +41.5 |

## Summary

- Stage-1 format-D accuracy on the scored items: **47.0%** (plain D run accuracy: 47.0%)
- Mean stated confidence: **88.6%**
- Calibration gap (mean confidence − accuracy): **+41.6 points**
- ECE (10 bins): **42.1 points**
- Brier score for the stage-1 letter being right: **0.4112**
- Stage-2 letters that disagreed with stage 1: **0** (of 200 items)
- Stated confidence exactly 0: **4**; exactly 100: **21** (pile-up at the ends is reported as-is, not smoothed)

## Is the model calibrated when the answer is not re-elicited?

**Overconfident.** With the answer fixed from the plain D run, the model states 88.6% average confidence while it is right on 47.0% of those items: inflated by **+41.6 points**. Mean confidence is also +41.6 points above the 47.0% plain accuracy the paper quotes for format D, because stated confidence is 89% and the accuracy is only 47%.
 This run uses format D with temp 0 and the unshuffled option order; see `eval/POSITION_BIAS.md`.

## Contaminated single-call vs clean two-stage

| elicitation | items | accuracy | mean confidence | ECE |
|---|---|---|---|---|
| single call: letter + confidence together | 200 | 31.5% | 77.0% | 46.0 pts |
| two-stage: plain D letter, then confidence only | 200 | 47.0% | 88.6% | 42.1 pts |

The single-call row is the contaminated evidence in `eval/CONFIDENCE_D.md`: asking for confidence in the same call changed the answering process (D accuracy fell from 47.0% to 31.5%, only 75 of 200 letters matched the plain run). It is kept untouched for reference and is not used for the calibration claim.

![Reliability diagram](CONFIDENCE_D2.png)

