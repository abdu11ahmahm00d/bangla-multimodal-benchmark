# ROC/AUC and convergence of verbalized confidence (T-011)

Source: `eval/qwen3.5-4b-hauhaucs_t001_confD2.json` (format D, two-stage confidence). Label = stage-1 answer correct; score = stated confidence / 100.

| item | value |
|---|---|
| total items in file | 200 |
| dropped (unparseable conf) | 0 |
| n scored | 200 |
| stage-1 accuracy | 47.0% |
| AUC (trapezoid over swept thresholds) | 0.6444 |
| AUC 95% CI (bootstrap over items, 1000 resamples, seed 20261005) | 0.5732 - 0.7150 |
| bootstrap resamples usable | 1000 |

## Convergence

AUC and running accuracy recomputed on the first k items, k = 10, 20, ..., 200, in the run file order (no reshuffle between k).

Rule: delta(k) = |AUC(k) - AUC(k-20)| on the 10-item grid; the settling k is the smallest k >= 30 such that delta(k') < 0.02 for every grid point k' >= k and all later points.

- Convergence k: **190** (after this point AUC moves < 0.02 over any trailing 20 items).

| k | AUC(k) | accuracy(k) | delta over trailing 20 |
|---|---|---|---|
| 10 | 0.7619 | 30.0% |  |
| 20 | 0.6133 | 25.0% |  |
| 30 | 0.6071 | 46.7% | 0.1548 |
| 40 | 0.6175 | 50.0% | 0.0042 |
| 50 | 0.6514 | 52.0% | 0.0443 |
| 60 | 0.6177 | 46.7% | 0.0002 |
| 70 | 0.6058 | 42.9% | 0.0456 |
| 80 | 0.5863 | 40.0% | 0.0315 |
| 90 | 0.6178 | 40.0% | 0.0120 |
| 100 | 0.6268 | 44.0% | 0.0406 |
| 110 | 0.6497 | 46.4% | 0.0319 |
| 120 | 0.6432 | 45.8% | 0.0164 |
| 130 | 0.6478 | 46.9% | 0.0019 |
| 140 | 0.6493 | 47.1% | 0.0060 |
| 150 | 0.6562 | 46.7% | 0.0084 |
| 160 | 0.6547 | 47.5% | 0.0054 |
| 170 | 0.6308 | 46.5% | 0.0254 |
| 180 | 0.6245 | 47.2% | 0.0302 |
| 190 | 0.6344 | 47.4% | 0.0036 |
| 200 | 0.6444 | 47.0% | 0.0200 |

## Gate

The AUC 95% CI (0.5732-0.7150) excludes 0.5 (does not include 0.5), so the gate is not triggered.

![ROC and convergence](auc_convergence.png)
