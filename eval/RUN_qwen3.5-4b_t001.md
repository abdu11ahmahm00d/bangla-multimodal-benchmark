# qwen3.5-4b — T-001 format re-run

Rubric: `EVAL_RUBRIC.md`. Gates: `eval/sanity_gates.py`. Verdict: **ADMISSIBLE**.

Run artefacts: `eval/qwen3.5-4b-hauhaucs_t001.json`,
`eval/qwen3.5-4b-hauhaucs_t001_scores.json`,
`eval/qwen3.5-4b-hauhaucs_t001_repeat.json` (G5 repeat, 12 items × 4 formats).
The published pre-T-001 files `eval/qwen3.5-4b-hauhaucs.json` and
`eval/qwen3.5-4b-hauhaucs_scores.json` were not modified.

---

## Run card

```
model:               qwen3.5-4b-hauhaucs, Q4_K_M (3,226 MB)
                     D:\llms\chat\qwen3.5-4b-hauhaucs\
served by:           llama.cpp llama-server, port 8085
flags:               -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 256 -np 1
                     --jinja --temp 0
sampling:            n=200  key A62 B51 C48 D39  (31.0 / 25.5 / 24.0 / 19.5 %)
                     subject BGS 6, Biology 72, Chemistry 52, Physics 70
                     visual  diagram 39, formula 39, photo 38, table 38,
                             graph 31, circuit 10, flowchart 5
temp / thinking:     0 / off  (enable_thinking=False)
max_tokens:          256
sampling seed:       20261005 (same fixed 200 ids as the published run)
majority baseline:   31.0%      random: 25.0%
```

## Results

| format | accuracy | extraction | acc\|parsed | mean tokens |
|---|---|---|---|---|
| A text-only | 76.5% | 100.0% | 76.5% | 4.0 |
| B text-in-image | 46.0% | 100.0% | 46.0% | 4.0 |
| **C split-MM** | **73.5%** | 98.0% | 75.0% | 4.0 |
| D integrated-MM | 47.0% | 100.0% | 47.0% | 4.0 |

Paired, identical questions:

| contrast | diff | 95% CI | verdict |
|---|---|---|---|
| A − C | **+3.0** | [−2.4, +8.4] | not resolved |
| B − C | **−27.5** | [−36.4, −18.6] | **RESOLVED** |
| D − C | **−26.5** | [−35.6, −17.4] | **RESOLVED** |

Agreement: A↔C 165/200 (82.5%), B↔C 81/200 (40.5%), D↔C 76/200 (38.0%).

## Gates

| gate | threshold | value | |
|---|---|---|---|
| G0 sample non-empty | ≥1 | 200 | PASS |
| G1 Bangla language floor | ≥10% prose | 91.7% | PASS |
| G2 extraction rate | ≥90% every format | 98.0% worst (split-MM) | PASS |
| G3 degeneracy | <5% runaway | 0.0% | PASS |
| G4 key independence | TVD ≤0.25 | 0.12 | PASS |
| G5 self-consistency | ≥95% repeat | 100.0% (48/48, 12 items × 4 formats) | PASS |
| G6 format sensitivity | must differ | 4 distinct signature sets | PASS |

VERDICT: ADMISSIBLE.

## What changed since the published run

Under T-001 the rendered pixels of **B and D changed**. Format B now renders the
question and options as pixels only, with no figure. Format D now draws the
figure at its exact native source pixel width; 175 items whose figure is wider
than the 936px content column are drawn on a widened page
(`source_width + 64 + 260`) instead of being skipped. Formats A and C are
unchanged: both are built from the question text and the source figure file.
The prompt, sampler, seed, model server, flags and scoring path are the same.

The published pre-T-001 numbers are quoted here for reference only. They come
from a different pixel layout for B and D and are never merged with the new
numbers.

| format | published (pre-T-001) | T-001 re-run | change |
|---|---|---|---|
| A text-only | 75.5% | 76.5% | +1.0 |
| B text-in-image | 45.5% | 46.0% | +0.5 |
| C split-MM | 74.5% | 73.5% | −1.0 |
| D integrated-MM | 48.5% | 47.0% | −1.5 |

| contrast | published (pre-T-001) | T-001 re-run |
|---|---|---|
| A − C | +1.0 [−4.2, +6.2], not resolved | +3.0 [−2.4, +8.4], not resolved |
| B − C | −29.0 [−38.1, −19.9], RESOLVED | −27.5 [−36.4, −18.6], RESOLVED |
| D − C | −26.0 [−34.6, −17.4], RESOLVED | −26.5 [−35.6, −17.4], RESOLVED |
| Agreement A↔C / B↔C / D↔C | 86.0% / 49.0% / 55.0% | 82.5% / 40.5% / 38.0% |

The direction of every resolved contrast is unchanged: B and D stay far below C.
