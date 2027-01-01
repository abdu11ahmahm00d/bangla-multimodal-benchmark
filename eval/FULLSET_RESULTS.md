# Full-set ablation: qwen3.5-4b, 1,551 questions x 4 formats (T-009)

Run file: `eval/qwen3.5-4b-hauhaucs_full.json`; scores: `eval/qwen3.5-4b-hauhaucs_full_scores.json`; driver: `eval/fullset_run.py`. Protocol identical to T-004 (`eval/pilot_format.py`): same prompt, model qwen3.5-4b-hauhaucs, temp 0, thinking off, max_tokens 256, same extraction and scoring.

Wall clock (Dhaka, UTC+6): finished 2027-01-01 18:41:59; total model time 255.4 minutes (sum of per-call seconds in the run file).

## Per-format results

| format | n | accuracy | extraction | acc\|parsed | mean completion tokens |
|---|---|---|---|---|---|
| A text-only | 1551 | 79.9% | 100.0% | 79.9% | 4.0 |
| B text-in-image | 1551 | 50.4% | 100.0% | 50.4% | 4.0 |
| C split-MM | 1551 | 81.0% | 100.0% | 81.0% | 4.0 |
| D integrated-MM | 1551 | 55.0% | 100.0% | 55.0% | 4.0 |

Scored outputs: 6204 (4 formats x 1551 items).

## Paired contrasts vs C (split-MM)

Bootstrap over items, 10000 resamples, seed 20261005, percentile.

| contrast | diff (pp) | 95% CI |
|---|---|---|
| A - C | -1.1 | [-2.8, +0.5] |
| B - C | -30.6 | [-33.4, -27.7] |
| D - C | -26.0 | [-28.9, -23.1] |

## Pilot (200 ids) vs full set (1,551 ids)

- Paired, on the same 200 pilot ids: full-set C minus pilot C = +0.0 pp (95% CI [-2.5, +2.5]). Pilot C baseline 75.5%.
- Pilot C accuracy in this re-run on the 200 ids: 75.5%.
- Overall full-set C accuracy 81.0% (n=1551) vs pilot C 75.5% (n=200): difference +5.5 pp. The pilot ids are a balanced stratified subset, so the full set is not expected to match exactly; the paired line above is the like-for-like comparison.

## Sanity gates

Command: `python eval/sanity_gates.py eval/qwen3.5-4b-hauhaucs_full.json --model qwen3.5-4b-hauhaucs --self-consistency 100.0`. G5 uses the T-001 repeat value (100.0%) because no new repeat run was made for the full set.

| gate | name | value | need | status |
|---|---|---|---|---|
| G0 | sample non-empty | 1551 questions | >= 1 | PASS |
| G1 | Bangla language floor | 10.0% on prose | >= 10.0% | PASS |
| G2 | extraction rate | 100.0% worst (-) | >= 90% every format | PASS |
| G3 | degeneracy rate | 0.0% runaway | < 5% | PASS |
| G4 | key independence (split-MM) | TVD 0.08 | <= 0.25 from ground-truth mix | PASS |
| G5 | self-consistency | 100.0% agreement | >= 95% | PASS |
| G6 | format sensitivity | 4 distinct signature sets | predictions must differ between formats | PASS |

Verdict: **ADMISSIBLE**

Extraction >= 95%: PASS (worst format 100.0%); 6,204 scored outputs: PASS.