# Position bias on the T-001 run (unshuffled options)

Source: `eval/qwen3.5-4b-hauhaucs_t001.json` (qwen3.5-4b-hauhaucs, temp 0,
thinking off, n = 200). No new model calls. Options are in fixed source order
A/B/C/D in all four formats, so a preference for a letter is a preference for a
position. Ground-truth key: A 62, B 51, C 48, D 39 (A is 31.0% of the sample).
Rescored 2027-01-01 after the parser fix (ড→D, ব→B): the four changes are all
in C, which now has 0 unparsed replies.

## 1. Distribution of predicted letters per format

| format | A | B | C | D | unparsed | n | χ² (df=3) | p | most frequent letter | share | binomial p vs 25% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A text-only | 80 (40.0%) | 57 (28.5%) | 39 (19.5%) | 24 (12.0%) | 0 | 200 | 34.92 | 1.27e-07 | A | 40.0% | 3.75e-06 |
| B text-in-image | 74 (37.0%) | 56 (28.0%) | 11 (5.5%) | 59 (29.5%) | 0 | 200 | 44.28 | 1.32e-09 | A | 37.0% | 1.61e-04 |
| C split-MM | 90 (45.0%) | 56 (28.0%) | 29 (14.5%) | 25 (12.5%) | 0 | 200 | 54.04 | 1.10e-11 | A | 45.0% | 7.92e-10 |
| D integrated-MM | 39 (19.5%) | 78 (39.0%) | 27 (13.5%) | 56 (28.0%) | 0 | 200 | 29.40 | 1.85e-06 | B | 39.0% | 1.28e-05 |

χ² and binomial tests use all 200 parsed answers (equal expected count 50 per
letter). Shares are out of all 200 items.
Every format rejects uniform 25% at p < 0.001.

## 2. Accuracy by ground-truth letter per format

| gt letter | n | A | B | C | D |
|---|---|---|---|---|---|
| A | 62 | 83.9% (52) | 50.0% (31) | 91.9% (57) | 33.9% (21) |
| B | 51 | 84.3% (43) | 56.9% (29) | 86.3% (44) | 60.8% (31) |
| C | 48 | 72.9% (35) | 18.8% (9) | 52.1% (25) | 39.6% (19) |
| D | 39 | 59.0% (23) | 59.0% (23) | 64.1% (25) | 59.0% (23) |
| all | 200 | 76.5% | 46.0% | 75.5% | 47.0% |

## 3. Majority-label share (the shortcut the skew can inflate)

The majority-label share is how often a format picks its single most frequent
predicted letter: the accuracy a rule "always answer the favoured letter" would
get on this sample under that format's own skew.

| format | most frequent letter | majority-label share | overall accuracy | majority baseline |
|---|---|---|---|---|
| A text-only | A | 40.0% (80/200) | 76.5% | 31.0% |
| B text-in-image | A | 37.0% (74/200) | 46.0% | 31.0% |
| C split-MM | A | 45.0% (90/200) | 75.5% | 31.0% |
| D integrated-MM | B | 39.0% (78/200) | 47.0% | 31.0% |

The true majority baseline of the sample (always A) is 31.0%. The formats'
own most-picked letters reach 37.0–45.0%, so a letter-skew shortcut beats the
true majority baseline in every format without reading the question. D's skew
picks B (39.0%), not the true majority letter A.

## 4. What this means and what the shuffled-option experiment must hold constant

Options arrive in fixed source order in all four formats, so this run cannot
separate "knows the answer is A" from "prefers position A". Every format is
significantly non-uniform (χ² p ≤ 1.9e-06), and the favoured letter differs by
format: A, B and C favour A (37–45%), while D favours B (39%). Accuracy by
ground-truth letter tracks the skew: in D, gt A gets only 33.9% while gt B gets
60.8%; in C, gt A gets 91.9% and gt C drops to 52.1%. This is the position-bias
baseline we could not remove by design; no shuffle numbers are reported here
because no shuffled run exists on disk. A shuffled-option experiment would have
to hold constant the same 200 ids and answer key, the same four format renders
and prompts, the same model, flags and sampling, and the same scoring and
extraction path, changing only the option order per item, with the permutation
recorded per item so each prediction can be mapped back to the source letter.
