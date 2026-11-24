# SPEC — VMMU secondary analyses (translation, image-required, option shuffle, calibration)

**Date:** 2026-10-25
**Status:** approved in principle; execution not started
**Scope:** the four VMMU analyses we have never run. **Nothing else.** The primary
leaderboard, format builds and OCR arms are owned elsewhere and are read-only here.

---

## 0. Recorded state (authoritative, user-confirmed 2026-10-25)

- **The OCR benchmark is COMPLETE at n = 136 for every system, on identical input
  images, across Physics / Chemistry / Biology / BGS.** That is the number the paper
  uses. Treat it as settled; do not re-run it, do not "verify" it, do not reconcile it
  against older per-model counts.
- The run artefacts for that benchmark live in a separate workstream. Files currently in
  `ocr/` (`qwen3vl-8b_ocr.json` n=134, `gemma-4-e4b_ocr.json` n=125, `ovisocr2_run.json`
  n=34, `RapidOCR` n=122, `OCR_TABLE.md`, `ocr_table.png`) are **stale** and must not be
  quoted or regenerated from this spec.
- Consequence for this document: every analysis below binds to the **MCQ harness**
  (`eval/`), not to the OCR table. Where a VMMU number is compared to ours, the OCR
  number is taken as given and not re-derived.

---

## 1. Non-negotiable framing

- These are **secondary analyses**: they qualify the main result, they do not replace it.
  Each one answers a reviewer objection that would otherwise be unanswerable.
- **Paired by construction.** Every contrast runs the same items under two conditions and
  reports the per-item difference, not two independent means.
- **One model instance, one config, one sample.** The 200-item MCQ sample (seed 20261005,
  key-balanced, CIs in `eval/RUN_qwen3.5-4b.md`) and the exact serving config from that run
  card (temp 0, thinking off, `-c 8192`, `-n 256`). Changing `-c` changes the output — it is
  a decoding parameter, not a capacity knob (`docs/HANDOFF.md` §5).
- **Every number carries n, extraction rate, 95% CI and the majority baseline inline**
  (`eval/EVAL_RUBRIC.md` 4.9). No orphan accuracies.
- **Nothing here changes the dataset, the four formats, or the model roster.**

---

## 2. What VMMU did, and what transfers

| VMMU | Result | Our status | Testable in Bangla? |
|---|---|---|---|
| 4.4 English translation of Split-MM text | −2.30 mean | never run | yes |
| A.1 image-required vs text-sufficient split | 92.74 / 7.26; 65.83 vs 85.63 (D) | never labelled | yes |
| A.2 option shuffle on Split-MM | −0.33, ranking unchanged | never run | yes |
| A.4 verbalized confidence + ECE | mean conf 80.69, ECE 32.02 | never run | yes |

Adjacent analyses **not** in this spec: A.3 multi-run variance (partially covered by
`eval/qwen3.5-4b-hauhaucs_seed2.json`), A.5 format compliance (already gate G2/A.5 done),
4.5 remove-visual-evidence (already the A arm), human baseline (separate, needs annotators).

---

## 3. Analysis 1 — English translation is not all you need (VMMU 4.4)

**What VMMU did.** Took the Split-MM text (question + options), translated it to English
with o3, kept the visual evidence crop unchanged, re-ran the same 5 proprietary VLMs, and
measured the change attributable to language alone.

**Our protocol.**
1. Translate the 200 Split-MM items BN→EN. **Text only**; figure crop byte-identical;
   option order unchanged; answer key unchanged (letters are language-independent).
2. Two translators, recorded per item:
   - **primary:** an LLM translator (Gemini if quota allows, else local Qwen3.5-4b) with a
     fixed prompt that preserves option count and forbids explanation;
   - **secondary:** an offline NMT (IndicTrans2 bn→en or NLLB-200) as a translator-robustness
     check. Report the primary; report the secondary only as agreement.
3. Run two conditions per item: `C_EN` (English text + figure), `A_EN` (English text, no figure).
4. Contrasts, all paired:
   - `C_EN − C_BN` — the VMMU number;
   - `A_EN − A_BN` — language cost with no vision (VMMU did not run this; it separates
     "English hurts" from "English breaks text-image binding");
   - `C_EN − A_EN` — visual-evidence gain after translation.

**Integrity gates (blocking).**
- exactly 4 distinct options after translation, per item; duplicates or dropped options are
  a translation defect, retried, then excluded and counted;
- Bangla digits converted to Latin digits consistently (tokenisation changes; do not mix);
- option labels rendered `A/B/C/D` in the English text, matching the extracted-letter space;
- 10 random items read by eye against the Bangla source before any number is quoted.

**Report.** Paired Δ accuracy + 95% CI (bootstrap, 10k resamples), extraction rate per
language, and the translator identity with model/date. A translation that lowers accuracy on
*every* item is suspected over-correction and gets read, not published.

**Cost.** 200 × 4 fields translation (one-off); 400 MCQ calls (2 conditions × 200). ≈1 h.

**Artefacts.** `eval/translate_en.py`, `eval/translation_en.json` (per-item text, translator,
hash), `eval/<model>_en.json`, `eval/TRANSLATION_RESULTS.md`.

---

## 4. Analysis 2 — image-required vs text-sufficient (VMMU A.1)

**What VMMU did.** Labelled all 2,548 questions image-required or text-sufficient using o3
as judge, then human verification → 92.74% / 7.26%. Image-required questions are ~20 points
harder in every format.

**The problem here.** `pipeline/out/master.json` has no such field. We must create it.

**Our protocol.**
1. **Judge pass** over the 200 MCQ items, text-only input (question + options, no figure).
   Three-way output: `image-required` / `text-sufficient` / `ambiguous`, with a required
   one-line reason. Rubric must forbid answering the question — the judge classifies
   *sufficiency*, it does not solve.
2. **Human verification of all 200** (small enough to do properly), blind to the judge's
   label. Record the human label and the reason.
3. **Agreement:** Cohen's κ between judge and human. If κ < 0.60 the judge label is not
   usable and only human labels enter the analysis; state that.
4. **Analysis:** A/B/C/D accuracy split by label; the C−D contrast per subset; separation
   of "figure contributes nothing" (A≈C on text-sufficient) from "figure is the task"
   (A≪C on image-required).

**Hard rule.** The label is **never** derived from model accuracy. A loop "the text-only run
got it right, so it is text-sufficient" makes the split a tautology and must not enter the
code.

**Expected result to check, not assume.** VMMU is 92.7% image-required. Our corpus is
textbook figures with scattered labels, so the rate may be lower — a low rate is a finding
about the dataset, not a failure of the analysis, but it weakens the "primarily multimodal"
claim and must be reported plainly if so.

**Cost.** 200 text-only judge calls (cheap) + ~1 h human review.

**Artefacts.** `eval/image_required_judge.py`, `pipeline/out/image_required.json`
(`{id, judge_label, judge_reason, human_label, human_reason, source}`),
`eval/IMAGE_REQUIRED.md`.

---

## 5. Analysis 3 — option shuffle (VMMU A.2)

**What VMMU did.** Randomly shuffled option order in Split-MM, kept prompt and crop
unchanged, found Δ = −0.33% and unchanged ranking.

**Our protocol.**
1. Deterministic permutation per item (seed 20261005, recorded). Options move **with their
   content**; the key must be remapped and the permutation stored.
2. One shuffled run is primary; **three permutations** if time allows, to separate a real
   position effect from one unlucky draw. Report primary in the table, the 3-permutation
   spread in a footnote.
3. Run `C` only (Split-MM text). B/D renders are not rebuilt — shuffling pixels changes the
   format, which is out of scope.
4. Report three things, not one:
   - Δ accuracy paired, with CI;
   - **same-content consistency**: fraction of items where the model picks the same option
     *content* before and after (a letter-flip that preserves content is not an error);
   - **positional bias**: accuracy of the correct option by physical position A/B/C/D, and
     the TVD between predicted-letter and key-letter distributions (this is gate G4's
     statistic, now measured per model rather than per sample).

**Why this matters more than VMMU's version.** A flat mean Δ can hide two large offsetting
effects. Same-content consistency and per-position accuracy are the tests that actually
rule out position bias; VMMU infers it from the mean alone.

**Cost.** 200 calls per permutation; ≈30 min each.

**Artefacts.** `eval/option_shuffle.py`, `eval/shuffle_<seed>.json` (permutation + run),
`eval/SHUFFLE_RESULTS.md`.

---

## 6. Analysis 4 — verbalized confidence and calibration (VMMU A.4)

**What VMMU did.** After the model picked an option, asked in a second turn for a verbalized
confidence p ∈ [0,1] for that option. Reported mean confidence and ECE with M bins:

> ECE = Σₘ (|Bₘ| / N) · |acc(Bₘ) − conf(Bₘ)|

**Our protocol.**
1. Two-turn on the **D (Integrated-MM)** run, same 200 items, same config. Second turn is
   conditioned on the first answer and **explicitly forbidden from changing it**; the
   prompt asks for a single number 0–100 in Bangla.
2. Parse the number; non-numeric replies are counted as parse failures and excluded, never
   imputed.
3. Report: mean confidence, accuracy, **overconfidence gap** (mean conf − accuracy), ECE at
   M=10 (primary) and M=5 (sensitivity), Brier score, and a reliability diagram with
   per-bin counts printed so empty bins cannot hide.
4. **Answer-change rate** in turn 2 is a first-class number: if the model re-decides when
   asked for confidence, the calibration measure is contaminated and must say so.

**Optional, appendix only.** Token logprob of the chosen letter (llama.cpp exposes
`logprobs`) as a second confidence signal. Not VMMU's method, so it never enters the main
table — it is a cross-check that verbalized confidence is not noise.

**Cost.** 200 calls; ≈20 min.

**Artefacts.** `eval/confidence.py`, `eval/<model>_confidence.json`, `eval/CALIBRATION.md`,
reliability diagram via the plotting pipeline.

---

## 7. Order of work (cheapest first, each de-risks the next)

1. **Option shuffle** — validates that the harness can perturb an input without breaking
   extraction; no new dependencies.
2. **Image-required labelling** — unblocks the interpretation of every other table; purely
   additive, human-checkable.
3. **Confidence** — one extra turn on an existing run; low cost, high reviewer value.
4. **Translation** — most expensive and translator-dependent; do it when the others are
   signed off.

---

## 8. Deliverables

- one results markdown per analysis (listed above), each carrying its gates inline;
- one JSON per analysis, per item, so any number can be recomputed;
- one summary table in the paper's method section:

  | VMMU | their number | ours | verdict |
  |---|---|---|---|
  | 4.4 translation | −2.30 | TBD | transfers / not / untestable |
  | A.1 image-required | 92.74% of set | TBD | |
  | A.2 option shuffle | −0.33 | TBD | |
  | A.4 confidence | conf 80.69 / ECE 32.02 | TBD | |

  "Untestable" is a legitimate verdict and must be spelled out with the reason.

---

## 9. Out of scope

- Re-running or reconciling the OCR leaderboard (owned by the other workstream; n=136
  settled per §0).
- Rebuilding formats A/B/D, fixing B's definition, or changing the figure rendering width.
- New models. Add a model only after it has a first run card and passes G0–G6.
- Human accuracy baseline, human answer-required labels beyond the 200-item split, and
  thinking-vs-non-thinking (needs a thinking model that survives a token budget).
- Dialect variants, translation into other languages.

---

## 10. Definition of done

All four analyses are complete when:

1. every contrast is paired on identical items and reports a CI, extraction rate and the
   majority baseline;
2. every label used as a grouping variable has a human verification count and, where a
   judge was used, a κ;
3. no number in any results file was produced by a run whose config differs from the
   `RUN_qwen3.5-4b.md` card;
4. each of the four has an explicit transfer verdict against VMMU, including "untestable"
   with a reason;
5. the summary table in §8 is populated and each row cites its artefact.
