# Option shuffle on Split-MM (T-005)

Protocol: `eval/shuffle_run.py`, same 200 T-001 pilot ids, format C (question text + source figure only), same model qwen3.5-4b-hauhaucs, temp 0, thinking off, max_tokens 256. Option contents are permuted across labels A-D per item (deterministic from seed + item id); the key is remapped; the chosen letter is scored by its content, not letter-to-letter.

Unshuffled C baseline recomputed from `eval/qwen3.5-4b-hauhaucs_t001.json`: **75.5%** (n=200).

Bootstrap: over items, 10000 resamples, seed 20261005, percentile. Pooled row resamples the 200 items and keeps all 3 permutations per item.

## 1. Accuracies, extraction, paired delta vs unshuffled C

| run | n | accuracy | extraction | delta vs C (pp) | 95% CI |
|---|---|---|---|---|---|
| unshuffled C (baseline) | 200 | 75.5% | - | - | - |
| seed 20261006 | 200 | 76.5% (153) | 100.0% | +1.00 | [-6.50, +8.50] |
| seed 20261007 | 200 | 74.0% (148) | 100.0% | -1.50 | [-8.50, +5.50] |
| seed 20261008 | 200 | 73.0% (146) | 100.0% | -2.50 | [-10.00, +5.00] |
| pooled (3 permutations) | 600 | 74.5% (447) | 100.0% | -1.00 | [-7.17, +5.17] |

## 2. Same-content consistency

Share of items where the chosen option *content* equals the content chosen in unshuffled C (letter->content mapped in both).

| run | same content | n with both parsed | share |
|---|---|---|---|
| seed 20261006 | 134 | 200 | 67.0% |
| seed 20261007 | 139 | 200 | 69.5% |
| seed 20261008 | 127 | 200 | 63.5% |
| pooled (3 permutations) | 400 | 600 | 66.7% |

## 3. Per-position accuracy (accuracy by the letter where the correct option sits)

| run | A | B | C | D |
|---|---|---|---|---|
| seed 20261006 | 97.6% (40/41) | 86.0% (37/43) | 72.4% (42/58) | 58.6% (34/58) |
| seed 20261007 | 97.8% (45/46) | 73.6% (39/53) | 57.7% (30/52) | 69.4% (34/49) |
| seed 20261008 | 94.5% (52/55) | 72.5% (29/40) | 56.5% (26/46) | 66.1% (39/59) |
| pooled (3 permutations) | 96.5% (137/142) | 77.2% (105/136) | 62.8% (98/156) | 64.5% (107/166) |

## 4. Predicted-letter vs key-letter distributions; TVD

TVD = 0.5 * sum_L |p_pred(L) - p_key(L)|.

| run | predicted A/B/C/D | key A/B/C/D | TVD |
|---|---|---|---|
| seed 20261006 | 73/45/47/35 | 41/43/58/58 | 0.170 |
| seed 20261007 | 84/45/35/36 | 46/53/52/49 | 0.190 |
| seed 20261008 | 91/37/33/39 | 55/40/46/59 | 0.180 |
| pooled (3 permutations) | 248/127/115/110 | 142/136/156/166 | 0.177 |
| unshuffled C (reference) | 90/56/29/25 | 62/51/48/39 | 0.165 |

Files: `eval/shuffle_20261006.json`, `eval/shuffle_20261007.json`, `eval/shuffle_20261008.json`. Each holds seed, the 200-item order, and per item: permutation new->source letter, remapped key, raw, pred (new letter), method, ct, finish, secs.
