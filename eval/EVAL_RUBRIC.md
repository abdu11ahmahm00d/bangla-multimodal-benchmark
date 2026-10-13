# Evaluation rubric

Every VLM run is scored against this checklist. An item is either PASS, FAIL, or
NOT DONE — never "looks fine". Each PASS carries the artefact that proves it, so a
number can be traced to the evidence that made it trustworthy.

Rubric version: 1. Status as of 2026-10-13.

---

## Section 0 — Sanity gates (MUST pass before any number is quoted)

Executable, not prose: `eval/sanity_gates.py <run.json> --model <name>`.
Exits with `VERDICT: ADMISSIBLE` or `VERDICT: QUARANTINED`. A quarantined run
may not appear in any comparative table, chart, or sentence.

A checklist that is only prose does not catch anything. Every threshold below is a
constant in the script, and every gate has been negative-tested: each one has been
observed to FAIL on data with that fault injected.

| # | Gate | Threshold | Catches |
|---|---|---|---|
| 0.0 | Sample non-empty | ≥1 question | empty or mis-pointed run file |
| 0.1 | **Bangla language floor** | ≥10% on Bangla prose | a model that cannot read the language at all. Its format differences are noise, and without this gate a weak model fills a run card indistinguishable from a strong one |
| 0.2 | **Extraction rate** | ≥90% in **every** format | a model scoring 4% because it would not answer in a readable form, not because it cannot reason |
| 0.3 | **Degeneracy rate** | <5% runaway outputs | a loop (`##1` repeated to the token cap) reads as a weak model rather than a broken path. OvisOCR2 is exactly this case — 62% runaway |
| 0.4 | **Key independence** | TVD ≤0.25 between prediction and ground-truth distributions | a model that always answers A is measuring the key skew, not the format |
| 0.5 | **Self-consistency** | ≥95% agreement on a repeat of the same items | temp 0 does **not** guarantee stable image preprocessing |
| 0.6 | **Format sensitivity** | predictions must differ between formats | a model ignoring the image entirely. Identical across all four is a *finding*, but it must be caught as one, not read as four confirmations |

### 0.5 is measured, not assumed
Temperature 0 makes decoding deterministic given identical input. It does not
guarantee the vision preprocessing is stable across separate requests. Until a
repeat run supplies the number, G5 FAILS and the run is quarantined. Current state
for qwen3.5-4b: **not yet measured**.

## Section 1 — Infrastructure

| # | Item | Status | Evidence |
|---|---|---|---|
| 1.1 | Model served locally or by API, version pinned | PASS | `D:\llms\vision\`, `qwen3.5-4b-hauhaucs` Q4_K_M; model id recorded in `eval/pilot_format.py` |
| 1.2 | Serving runtime and flags recorded with the run | PASS | llama.cpp, `llama-server`, log in `C:\Windows\TEMP\opencode\q35_stderr.log` |
| 1.3 | Temperature 0, greedy, no sampling | PASS | `--temp 0`, `temperature: 0.0` in request body |
| 1.4 | Thinking/reasoning mode explicitly disabled | PASS | `chat_template_kwargs: {enable_thinking: False}` |
| 1.5 | max_tokens set and justified | PASS | 256; measured 4 mean tokens after the terse prompt |
| 1.6 | Seed fixed and reused for sampling | PASS | `SEED = 20261005` |

### 1.4 is not optional — this failed first
With thinking on, every response had `content: ''` and `completion_tokens: 1024`:
the model consumed the whole budget on `reasoning_content` and never emitted a
letter. All four formats looked equally broken, which is exactly the shape of a
format finding and exactly what it was not.

---

## Section 2 — Prompt and extraction

| # | Item | Status | Evidence |
|---|---|---|---|
| 2.1 | Single prompt string, identical across all four formats | PASS | `PROMPT` constant, one definition |
| 2.2 | Prompt forbids explanation and requests one letter | PASS | added after the model wrote essays and we measured verbosity |
| 2.3 | Bangla letter system (ক/খ/গ/ঘ) accepted | PASS | `eval/test_extract.py`, 38 cases |
| 2.4 | Latin letter system (A/B/C/D) accepted | PASS | same |
| 2.5 | Bengali numerals (১–৪) and Arabic (1–4) index forms accepted | PASS | same |
| 2.6 | LaTeX wrappers (`\boxed{C}`), markdown, brackets, trailing prose accepted | PASS | same |
| 2.7 | Digit-bonding guard: a letter inside a larger number is not an answer | PASS | `"answer is 42"` returns None, caught by test |
| 2.8 | Answer declared mid-explanation is still an answer | PASS | `উত্তর হলো **(C)**` |
| 2.9 | Unit tests pass before any model run | PASS | 38/38 |
| 2.10 | **Extraction rate reported separately from accuracy** | PASS | `score()` returns three numbers |

### 2.7 caught a defect I had built in
The first extractor read "The answer is 42 because…" and returned **D**. An
over-generous extractor scores prose as a confident guess, which is the single
worst failure mode this harness can have. Every reported accuracy is meaningless
if extraction is biased, so this guard is load-bearing, not defensive.

### 2.10 is the number papers usually omit
A model that cannot be parsed and a model that answered wrongly both score zero.
Collapsing them hides whether a model failed to reason or failed to answer in a
readable form. `accuracy_all`, `extraction_rate`, `accuracy_of_extracted` are
always printed together.

---

## Section 3 — Sampling

| # | Item | Status | Evidence |
|---|---|---|---|
| 3.1 | Answer key balanced across A/B/C/D | PASS | round-robin over (key × visual type) cells |
| 3.2 | Visual type balanced, rare types retained | PASS | all 7 types represented at n=200 |
| 3.3 | **Subject balanced** | **PASS after a failure** | see below |
| 3.4 | Sample size sufficient for the contrasts claimed | FAIL | n=40 does not resolve A vs C |
| 3.5 | Majority-class baseline computed from the sample | PASS | computed per run, printed |
| 3.6 | Random baseline stated | PASS | 25% |
| 3.7 | Actual key distribution of the sample printed at run time | PASS | run log line 2 |

### 3.3 FAILED and this is the most instructive item in the file
The first balanced sampler round-robined over `(answer_key, visual_type)` cells and
**sorted ids within each cell**. Ids sort alphabetically, so the round-robin drained
`BGS_*` before `BIO_*` before `CHEM_*` before `PHYS_*`. At n=71 the sample held
**39 BGS, 32 Biology, and zero Physics and zero Chemistry.**

The answer key looked perfectly balanced (A=19 B=19 C=19 D=14) while subject was
completely confounded. Interim numbers were measuring subject difficulty.

**The lesson generalises past this project:** I balanced the dimension I was
explicitly worried about and left a confounder in the dimension I was not. A
checklist item that says "balanced" is not satisfied until *every* stratification
dimension is verified in the output, not just the one named in the design.

Fix: shuffle within cells under the fixed seed. Verified — the first 71 of a fresh
draw now span Physics 23, Biology 28, Chemistry 18, BGS 2. Every subject present
from the first question.

### 3.4 is currently FAIL and stays FAIL until n≥200
At n=40, A vs C had a 95% CI spanning zero. Paired intervals are much tighter than
independent ones, but 40 is not enough to separate "the figure adds nothing" from
"the figure adds a little".

---

## Section 4 — Scoring

| # | Item | Status | Evidence |
|---|---|---|---|
| 4.1 | Accuracy over all questions | PASS | |
| 4.2 | Extraction rate | PASS | 100% on all four formats, every run |
| 4.3 | Accuracy over parsed answers only | PASS | |
| 4.4 | **Paired** differences vs split-MM, with CI | PASS | same questions per contrast |
| 4.5 | CI excludes zero before a difference is called real | PASS | reported as RESOLVED / not resolved |
| 4.6 | Prediction distribution printed per format | PASS | catches degenerate always-A behaviour |
| 4.7 | Agreement rate between formats | PASS | C vs D 46%, C vs B 46% |
| 4.8 | Results never quoted without the baselines | PASS | rubric rule |

### 4.6 exists because of the key skew
The collection's key distribution is **A 30.2 / B 36.4 / C 22.7 / D 10.8**. A model
that simply never answers D scores 89%. On the unbalanced pilot, integrated-MM
scored **32.5% against a 37.5% majority-class baseline** — below the floor for
answering correctly at all. Reporting 32.5% without that number would have been
actively misleading.

---

## Section 5 — Reproducibility

| # | Item | Status | Evidence |
|---|---|---|---|
| 5.1 | Per-item checkpoint | PASS | survives kills and power loss with zero loss |
| 5.2 | Resumable run | PASS | re-running skips completed ids |
| 5.3 | Supervisor restarts killed children | PASS | `eval/supervise.py` |
| 5.4 | No mixing of prompts within one experiment | PASS | full re-run after each prompt change |
| 5.5 | No mixing of sample definitions within one result | FAIL | n=40 unbalanced and n=71 balanced both exist; must not be compared |
| 5.6 | Run artefacts stored under distinct names | PASS | `pilot_run_40_natural.json` renamed |

### 5.5 is why the two pilot numbers cannot be averaged
Unbalanced n=40 gave D−C = **−32.5, resolved**. Balanced n=71 gave **−14.1, not
resolved**. Same model, same four formats. The first number was roughly double the
second, and both were produced by the harness. They are kept separate on purpose.

---

## Section 6 — Known gaps, tracked not hidden

| # | Gap | Impact |
|---|---|---|
| 6.1 | One model family, one size | Cannot generalise to VLMs as a class. Qwen3.5-4B **is** a VLM; the limit is sample size, not category |
| 6.2 | No second model | Format effects are known to vary hugely by tier |
| 6.3 | No repeat runs | temp 0 makes decoding near-deterministic but vision preprocessing is not guaranteed stable |
| 6.4 | No key-rebalanced full-collection run | Format effect and key frequency only separable at sample level so far |
| 6.5 | Subject mix follows the collection, which is not uniform | Biology and Chemistry are ~75% of questions; BGS is 2.5% |
| 6.6 | No Bangla-native human baseline | VMMU compares against exam statistics; we have none |

---

### 4.9 Every reported accuracy carries its CI and the majority baseline inline
Never in a footnote, never "elsewhere in the paper". On the unbalanced n=40 pilot
integrated-MM scored 32.5% against a 37.5% majority baseline — quoting 32.5%
without that number would have been actively misleading.

### 5.7 No number from a quarantined run may appear in a comparative table
If any Section 0 gate fails, the run is excluded from comparisons and the reason is
recorded. A quarantined run may still be discussed qualitatively, as OvisOCR2 is in
Section 6, provided it is never placed in a table alongside admissible runs.

## Per-model run card

Every model gets one of these. A run is not comparable until every row is filled.

```
model:                <name, quant, source path>
served by:            llama.cpp <version> / API <provider>
flags:                <the actual launch line>
sampling:             n=<N>  key=<A/B/C/D counts>  subject=<counts>  visual=<counts>
temp / thinking:      0 / off
extraction rate:       A <%>  B <%>  C <%>  D <%>
accuracy:             A <%>  B <%>  C <%>  D <%>
majority baseline:    <%>   random: 25%
paired vs C:          A <diff> [<lo>,<hi>]   B <...>   D <...>
resolved contrasts:   <which, if any>
verdict:              <one sentence>
known caveats:        <from Section 6>
```

---

## Order of work

1. Clean balanced n=200 baseline with the fixed sampler — resolves 3.4
2. Second model, different family and size — addresses 6.1 and 6.2
3. Repeat runs at n=200 to separate vision-preprocessing noise from format effect
4. Only then decide whether the balanced-key result generalises to the full 1,551