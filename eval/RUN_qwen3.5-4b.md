# qwen3.5-4b — baseline run

Rubric: `EVAL_RUBRIC.md`. Gates: `eval/sanity_gates.py`. Verdict: **ADMISSIBLE**.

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
majority baseline:   31.0%      random: 25.0%
```

## Results

| format | accuracy | extraction | acc\|parsed | mean tokens |
|---|---|---|---|---|
| A text-only | 75.5% | 100.0% | 75.5% | 4.0 |
| B text-in-image | 45.5% | 100.0% | 45.5% | 4.0 |
| **C split-MM** | **74.5%** | 98.0% | 76.0% | 4.0 |
| D integrated-MM | 48.5% | 100.0% | 48.5% | 4.0 |

Paired, identical questions:

| contrast | diff | 95% CI | verdict |
|---|---|---|---|
| A − C | **+1.0** | [−4.2, +6.2] | not resolved |
| B − C | **−29.0** | [−38.1, −19.9] | **RESOLVED** |
| D − C | **−26.0** | [−34.6, −17.4] | **RESOLVED** |

Agreement: A↔C 172/200 (86.0%), B↔C 98/200 (49.0%), D↔C 110/200 (55.0%).

## Gates

| gate | threshold | value | |
|---|---|---|---|
| G0 sample non-empty | ≥1 | 200 | PASS |
| G1 Bangla language floor | ≥10% prose | 91.7% | PASS |
| G2 extraction rate | ≥90% every format | 98.0% worst | PASS |
| G3 degeneracy | <5% runaway | 0.0% | PASS |
| G4 key independence | TVD ≤0.25 | 0.13 | PASS |
| G5 self-consistency | ≥95% repeat | 100.0% | PASS |
| G6 format sensitivity | must differ | 4 distinct | PASS |

---

## What the numbers say

**1. The figure contributes nothing this model can use.**
Text-only beats Split-MM by 1.0 points with a CI spanning zero, and the two agree
on 86% of questions. Removing the image entirely costs nothing measurable. Whatever
the format manipulation does to this model, it is not "reading the diagram".

This is the same shape as VMMU's own no-image ablation, which retained 51%
against a 25.9% random baseline, and it is the reason their headline claim rests
on the *format* contrast rather than on visual capability.

**2. Rendering the same text as pixels costs 26 to 29 points.**
Same questions, same model, same content — only the delivery differs. B and D
agree with C on barely half the items. That is the layout-interference mechanism
isolated, and it is the claim VMMU actually makes.

**3. B and D are equally bad, and differently wrong.**
B (45.5%) and D (48.5%) sit 3 points apart with both far below C, and they agree
with each other on 55% of items. Separating text from figure and interleaving it
around a figure appear to hurt for the same underlying reason rather than two
different ones.

## Why these numbers are trustworthy

Three harness bugs and one sampling bug each produced a *different* wrong answer
before this run. None of them were visible as errors — all looked like findings.

| what went wrong | what it did to the numbers |
|---|---|
| `sample.sort()` after shuffling | partial runs drained BGS then Biology; n=71 held zero Physics and Chemistry |
| answer key unstratified | integrated-MM scored 32.5% against a 37.5% majority floor |
| thinking mode left on | every answer came back empty at the token cap |
| prompt did not forbid explanation | measured verbosity instead of capability |
| contamination from a prior sample | n=48 mixed two different samples, text-only appeared to beat split-MM |

The effect survived all of them. D−C moved from −32.5 (unbalanced n=40) to −14.1
(subject-confounded n=71) to **−26.0** (clean n=200), staying negative and
resolved throughout once the inputs were correct.

## Known limits

- **One model.** This is qwen3.5-4b only. The reasoning-vs-non-thinking axis and
  any cross-family claim are untested here.
- **Single run.** temp 0 gives 100% repeat agreement on 12 items × 4 formats, but
  that sample is small and vision preprocessing stability is not established at
  scale.
- **Biology and Chemistry dominate** (124 of 200) because that is the collection's
  shape, not because the sample was designed that way. BGS is 3%.
- **Extraction 98% on Split-MM** — four questions unparsed. Small, but not zero.