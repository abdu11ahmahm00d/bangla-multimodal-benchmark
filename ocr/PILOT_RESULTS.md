# Four-format pilot — qwen3.5-4b

First run of the actual experiment: does the *format* a question arrives in
change what the model can do with it? Everything before this was dataset
validation. This is the thing the dataset exists to measure.

## Design

- **Model**: `qwen3.5-4b-hauhaucs` Q4_K_M, llama.cpp CUDA on :8085, temp 0, thinking off
- **n**: 40 questions, stratified by visual type, seed 20261005
- **Subject mix**: BGS 17, Physics 12, Biology 11
- **Four formats** per VMMU:
  - **A** text-only — question as text, no image
  - **B** text-in-image — question and figure in one image, figure below
  - **C** split-MM — question as text, figure as a separate image
  - **D** integrated-MM — question and figure in one image, text flowing round it
- **Prompt** forbids explanation and asks for a single braced letter
- **Scoring** reports accuracy, extraction rate, and accuracy-over-parsed separately

## Result

| format | accuracy | 95% CI | extraction | mean tokens |
|---|---|---|---|---|
| A text-only | 62.5% | [47.0, 75.8] | 100% | 4 |
| B text-in-image | 40.0% | [26.3, 55.4] | 100% | 4 |
| **C split-MM** | **65.0%** | [49.5, 77.9] | 100% | 4 |
| **D integrated-MM** | **32.5%** | [20.1, 48.0] | 100% | 4 |

Paired differences against C, which is the same 40 questions so the interval is
much tighter:

| contrast | difference | 95% CI | resolvable at n=40 |
|---|---|---|---|
| A − C | −2.5 | [−7.4, +2.4] | **no** — interval spans zero |
| B − C | −25.0 | [−40.3, −9.7] | **yes** |
| D − C | **−32.5** | [−48.8, −16.2] | **yes** |

C and D agree on only **18 of 40** questions (45%). The formats are not
interchangeable and the model is not answering the same question twice.

## Why this matters

Two results, opposite in character.

**The interleaving penalty is large and real.** Split-MM beats integrated-MM by
32.5 points. VMMU reports roughly 6 for the same contrast on Vietnamese. Ours
is bigger, and the most likely reason is the 54% of the reading burden that
prompt-and-options text puts on a page it has to read from pixels. That
fraction is specific to our corpus of textbook figures with dense, scattered
labels; it is not a universal constant.

**Text-only is indistinguishable from split-MM.** A −2.5 with a CI crossing zero
means the figure adds nothing measurable at this n, over and above the priors in
the question text. That is the VMMU A.6/A.7 finding reproduced — they saw 51%
without the image against a 25.9% baseline.

## The bias check that nearly mattered

The sample's ground truths are A 37.5 / B 15 / C 30 / D 17.5, so the
majority-class baseline is **37.5%**, not 25%.

Format D scores **32.5% — below the majority baseline**. Its prediction
distribution is the least A-heavy (20%), so it is not degenerate A-spamming; it
is simply getting close to nothing. Formats A and C both put 45% of their
predictions on A, which is only modestly above their own 37.5% share of the key.

**So D is near the floor and A/C are above it, but the margin over majority is
the number that must not be overstated.** On n=40 that margin is 27.5 points for
C and only 12.5 for D, and neither is comfortably separated from chance once the
skew is accounted for.

This is why accuracy is never reported alone here. The answer-key skew is
**B 36.4% / D 10.8%** across the full collection, so a model that simply avoided
D would score well. Reported accuracy must always sit beside the majority-class
and random baselines, or the number is not interpretable.

## What this pilot cannot show

- **One model, one size.** A 4B may be the least able to read an interleaved page.
  VMMU's own result varies hugely by model tier.
- **n=40.** The A-vs-C contrast is genuinely underpowered. Only B−C and D−C are
  resolved.
- **No repeat runs.** temp 0 makes decoding near-deterministic, but vision
  preprocessing is not guaranteed stable.
- **No rebalancing.** The skew above is present in both the sample and the model
  behaviour. A balanced-key variant would separate format effects from
  key-frequency effects, and that is the next thing to build.

## Next

1. Extend to n≥200 to resolve A vs C, which is the comparison that actually
   tests whether the figure contributes anything.
2. Add a key-balanced resample so format effect and key frequency separate.
3. Only then consider a second model. One 4B model cannot support any claim
   about VLMs in general.