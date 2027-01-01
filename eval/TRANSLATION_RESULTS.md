# TRANSLATION_RESULTS - T-007 English conditions

Conditions: `C_EN` = English question/options + same figure; `A_EN` = English question/options, no figure. Same 200 sample items, same key, same option order.
Model: qwen3.5-4b-hauhaucs, Q4_K_M, temperature 0, thinking off, max_tokens 256, llama.cpp on port 8085. Baseline Bangla conditions `A_BN` and `C_BN` come from `eval/qwen3.5-4b-hauhaucs_t001.json`.

## Gates

- Sample ids: 200; identical id sets across t001, en and translation files: PASS.
- Ground truth unchanged: PASS.
- Figure paths present for all 200 items: PASS.
- Translation gates from T-003: 200/200 translated, 0 duplicates, 0 excluded; see `eval/TRANSLATION_AUDIT_EN.md`.
- Ten random translation items were read by eye (seed 20261005) and passed: see `eval/TRANSLATION_AUDIT_EN.md`.
- Translator models per item: gemini-2.5-flash=136, gemini-3.1-flash-lite-preview=64.
- Last translation timestamp: 2026-12-30T09:56:47.356665+00:00.

## Accuracy and extraction

| condition | language | n | accuracy % | extraction % |
|---|---|---|---|---|
| A_BN | Bangla | 200 | 76.5 | 100.0 |
| C_BN | Bangla | 200 | 75.5 | 100.0 |
| A_EN | English | 200 | 83.0 | 100.0 |
| C_EN | English | 200 | 87.5 | 97.5 |

## Paired contrasts

Bootstrap: 10,000 paired resamples over items, seed 20261005, 95% percentile interval. Positive means the first condition is more accurate.

| contrast | delta (points) | 95% CI | wins / losses / ties |
|---|---|---|---|
| C_EN - C_BN | +12.0 | [+5.5, +18.5] | 37 / 13 / 150 |
| A_EN - A_BN | +6.5 | [+1.0, +12.0] | 22 / 9 / 169 |
| C_EN - A_EN | +4.5 | [-0.5, +9.5] | 18 / 9 / 173 |

## Reading

Translation raises both conditions for this model. `C_EN - C_BN` is the VMMU translation contrast; here it moves up, not down. `A_EN - A_BN` shows the no-vision language effect. `C_EN - A_EN` is the visual-evidence gain after translation; compare with the Bangla `C_BN - A_BN` difference of -1.0 points (C_BN is 75.5% after the 2027-01-01 parser fix).

A translation that helps this much is worth a sanity read, not distrust by default: the audit sample is aligned and the extraction rate is similar in both languages. The prompt changed only language and example letter (`{ক}` to `{A}`); all other run flags are identical to T-004.

