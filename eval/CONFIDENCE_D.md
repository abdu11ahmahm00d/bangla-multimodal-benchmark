# Verbalized confidence on format D (T-006)

Model: qwen3.5-4b-hauhaucs Q4_K_M on llama.cpp, port 8085, temp 0, max_tokens 64, thinking off. Prompt asks for the answer letter and a confidence percentage in one line, e.g. `{ক} 72`.
Run: `eval/qwen3.5-4b-hauhaucs_t001_confD.json`. Scoring: `eval/confidence_ece.py`.

| item count | n |
|---|---|
| total items | 200 |
| scored (letter + confidence parsed) | 200 |
| no parseable confidence | 0 |
| no parseable letter | 0 |

## Reliability table (10 bins, scored items)

| bin | n | mean confidence | accuracy | gap (conf − acc) |
|---|---|---|---|---|
| 0-10% | 0 | 0.0% | 0.0% | +0.0 |
| 10-20% | 1 | 12.0% | 0.0% | +12.0 |
| 20-30% | 0 | 0.0% | 0.0% | +0.0 |
| 30-40% | 3 | 34.7% | 33.3% | +1.3 |
| 40-50% | 1 | 45.0% | 0.0% | +45.0 |
| 50-60% | 6 | 50.0% | 16.7% | +33.3 |
| 60-70% | 1 | 60.0% | 0.0% | +60.0 |
| 70-80% | 136 | 72.0% | 25.0% | +47.0 |
| 80-90% | 3 | 81.7% | 100.0% | -18.3 |
| 90-100% | 49 | 98.8% | 49.0% | +49.8 |

## Summary

- Mean stated confidence: **77.0%**
- Accuracy (same scored items): **31.5%**
- Overconfidence (mean confidence − accuracy): **+45.5 points**
- ECE (10 bins): **46.0 points**
- Brier score for the letter being right: **0.4169**

## Does 47% accuracy come with calibrated confidence?

**No.** Confidence is inflated. The model states 77.0% on average while it is right on 31.5% of the same items, an overconfidence of +45.5 points. Compared with the plain D run (no confidence request), whose accuracy is 47.0%: mean stated confidence 77.0% is +30.0 points above that 47%-level accuracy, but the confidence prompt itself changed the answers (accuracy on these items is 31.5%, and only 75 of 200 letters match the plain D run). The model says ~77% while it is right ~32% of the time under this prompt.
 This run uses format D with temp 0 and the unshuffled option order; see `eval/POSITION_BIAS.md`.

![Reliability diagram](CONFIDENCE_D.png)

