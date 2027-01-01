# Results tables, transfer verdicts and figures (T-010)

Sources are read-only. Every row below cites its artefact, n, a 95% CI and an
extraction rate. CIs are 95% percentile bootstrap intervals over items, 10,000
resamples, seed 20261005, recomputed per metric. System: qwen3.5-4b-hauhaucs
Q4_K_M on llama.cpp port 8085, temp 0, thinking off, max_tokens 256.

## 1. Main MCQ table (4-option Bangla MCQ, 200-item pilot unless noted)

| System / condition | Input | n | Accuracy | 95% CI | Extraction | Artefact |
|---|---|---|---|---|---|---|
| Majority class (always A) | - | 200 | 31.0% | - | - | `eval/PROPOSED_MODEL.md` §2, §6 |
| Random baseline | - | 200 | 25.0% | - | - | `eval/RUN_qwen3.5-4b_t001.md` |
| T-004 A_BN text-only | figure not used | 200 | 76.5% | [70.5, 82.5] | 100.0% | `eval/qwen3.5-4b-hauhaucs_t001.json`, `eval/qwen3.5-4b-hauhaucs_t001_scores.json`, `eval/RUN_qwen3.5-4b_t001.md` |
| T-004 B_BN text-in-image | page render | 200 | 46.0% | [39.0, 53.0] | 100.0% | same as above |
| **T-004 C_BN split-MM (baseline, parser-corrected)** | figure crop | 200 | **75.5%** | [69.5, 81.5] | 100.0% | same as above; baseline in `eval/POSITION_BIAS.md` |
| T-004 D_BN integrated-MM | page render | 200 | 47.0% | [40.0, 54.0] | 100.0% | same as above |
| T-007 A_EN text-only, English | figure not used | 200 | 83.0% | [77.5, 88.0] | 100.0% | `eval/qwen3.5-4b-hauhaucs_en.json`, `eval/TRANSLATION_RESULTS.md` |
| T-007 C_EN split-MM, English | figure crop | 200 | 87.5% | [82.5, 92.0] | 97.5% | `eval/qwen3.5-4b-hauhaucs_en.json`, `eval/TRANSLATION_RESULTS.md` |
| T-012 QLoRA Qwen2.5-VL-3B (fine-tuned) | figure crop | 200 | 73.5% | [67.0, 79.5] | 100.0% | `eval/PROPOSED_MODEL.md` §9, `eval/qwen25vl3b_mcran_lora.json`, `eval/qwen25vl3b_mcran_lora_scores.json` |
| T-009 A_BN full set, text-only | figure not used | 1,551 | 79.9% | [77.9, 81.9] | 100.0% | `eval/FULLSET_RESULTS.md` |
| T-009 B_BN full set, text-in-image | page render | 1,551 | 50.4% | [48.0, 52.9] | 100.0% | `eval/FULLSET_RESULTS.md` |
| **T-009 C_BN full set, split-MM (baseline full set)** | figure crop | 1,551 | **81.0%** | [79.0, 82.9] | 100.0% | `eval/FULLSET_RESULTS.md` |
| T-009 D_BN full set, integrated-MM | page render | 1,551 | 55.0% | [52.5, 57.4] | 100.0% | `eval/FULLSET_RESULTS.md`, `eval/qwen3.5-4b-hauhaucs_full_scores.json` |

Notes:
- C_BN is the T-004 baseline at 75.5% after the 2027-01-01 parser fix
  (`ড`→D, `ব`→B): C 73.5%→75.5%, extraction 98.0%→100.0%, rescored from the
  stored raw replies. Per-format CIs for the T-004 rows were recomputed for this
  table from `eval/qwen3.5-4b-hauhaucs_t001.json` with the standard bootstrap;
  they agree with the point numbers in `eval/RUN_qwen3.5-4b_t001.md`.
- The T-007 English rows' CIs were recomputed for this table from
  `eval/qwen3.5-4b-hauhaucs_en.json`; point accuracy and extraction match
  `eval/TRANSLATION_RESULTS.md`.
- 200-item pilot comparisons are paired on identical ids. The T-009 full-set rows
  (n = 1,551) come from `eval/FULLSET_RESULTS.md` (run `eval/qwen3.5-4b-hauhaucs_full.json`,
  scores `eval/qwen3.5-4b-hauhaucs_full_scores.json`): 6,204 scored outputs, extraction
  100.0% every format, all sanity gates PASS (ADMISSIBLE). They are not directly
  comparable to the pilot rows: on the 200 pilot ids the full-set re-run reproduces
  pilot C exactly (75.5%, paired delta +0.0 pp, 95% CI [-2.5, +2.5]), so the overall
  full-set C 81.0% vs pilot 75.5% (+5.5 pp) is a sample-composition difference - the
  pilot is a balanced stratified subset - not a re-run discrepancy.

## 2. VMMU-vs-ours transfer table

VMMU numbers are from `SPEC_SECONDARY_ANALYSES.md` §2. Our number is paired on
identical items; verdict is one of transfers / does not transfer / untestable.

| Analysis (VMMU id) | VMMU number | Our number | n | 95% CI | Verdict | Artefact |
|---|---|---|---|---|---|---|
| A.2 option shuffle on Split-MM | accuracy Δ = −0.33, ranking unchanged | pooled shuffle accuracy 74.5% vs unshuffled C 75.5%: Δ = −1.00 pp; same-content consistency 66.7%; TVD(pred, key) 0.177 vs 0.165 unshuffled; per-position accuracy A 96.5 / B 77.2 / C 62.8 / D 64.5% | 600 (200 ids × 3 permutations: seeds 20261006, 20261007, 20261008) | Δ [−7.17, +5.17] | **transfers** (no significant accuracy change from shuffling; but predicted-letter A share stays high at 41.3%, so the position skew persists) | `eval/SHUFFLE_RESULTS.md`, `eval/shuffle_20261006.json`, `eval/shuffle_20261007.json`, `eval/shuffle_20261008.json` |
| A.1 image-required vs text-sufficient split | 92.74 / 7.26 split; 65.83 vs 85.63 (D) | no number | 200 items queued for labelling, 0 labelled | not available | **untestable** - T-008 waits on T-002 human labels: 0/200 rows in `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv` have a `human_label` | `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv`, `BLOCKERS.md` entry 2027-01-01 |
| A.4 verbalized confidence + ECE (format D) | mean conf 80.69, ECE 32.02 | two-stage clean: mean conf 88.6%, accuracy 47.0%, overconfidence +41.6 pts, ECE (10 bins) 42.1 pts | 200 | ECE [35.3, 48.9] | **transfers** (the model is overconfident on its own answer; our ECE is larger than VMMU's) | `eval/CONFIDENCE_D2.md`, `eval/qwen3.5-4b-hauhaucs_t001_confD2.json`, `eval/auc_convergence.py` (AUC 0.6444 [0.5732, 0.7150]) |
| 4.4 English translation of Split-MM text | mean Δ = −2.30 | C_EN − C_BN = +12.0 pp (translation raises accuracy for this model) | 200 paired | [+5.5, +18.5] | **does not transfer** (opposite sign, CI excludes 0) | `eval/TRANSLATION_RESULTS.md`, `eval/qwen3.5-4b-hauhaucs_en.json` |

Notes:
- The ECE point value 42.1 pts and its 10-bin rule (`min(int(conf*10), 9)`) are
  from `eval/CONFIDENCE_D2.md`; the CI [35.3, 48.9] was recomputed for this
  table from `eval/qwen3.5-4b-hauhaucs_t001_confD2.json` with the same rule and
  the standard bootstrap (10,000 resamples, seed 20261005).
- The single-call confidence run (`eval/CONFIDENCE_D.md`, ECE 46.0 pts, accuracy
  31.5%) is contaminated evidence: asking for confidence in the same call changed
  the answer. Only the two-stage run is used above.
- T-008 is untestable until the `human_label` column of
  `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv` is filled. No number is invented for it.

## 3. Figures

![Accuracy by ground-truth letter](fig_position_accuracy.png)

**Figure 1 (`eval/fig_position_accuracy.png`).** Accuracy by ground-truth option
letter for formats A/B/C/D, qwen3.5-4b, n = 200 (gt A 62, B 51, C 48, D 39).
Bars are recomputed from `eval/qwen3.5-4b-hauhaucs_t001.json` and match the table
in `eval/POSITION_BIAS.md` §2: gt A 83.9/50.0/91.9/33.9%, gt B
84.3/56.9/86.3/60.8%, gt C 72.9/18.8/52.1/39.6%, gt D 59.0/59.0/64.1/59.0%
(A/B/C/D order). Text alternative: grouped bar chart, four formats per ground-truth
letter, C highest on gt A, B and D, A highest on gt C.

![Translation contrasts](fig_translation_contrasts.png)

**Figure 2 (`eval/fig_translation_contrasts.png`).** Paired translation contrasts
with 95% CI error bars, n = 200 items per condition, 10,000 paired bootstrap
resamples, seed 20261005, percentile. C_EN − C_BN = +12.0 [+5.5, +18.5];
A_EN − A_BN = +6.5 [+1.0, +12.0]; C_EN − A_EN = +4.5 [−0.5, +9.5]. Values match
`eval/TRANSLATION_RESULTS.md`. Text alternative: three horizontal error-bar
points; two CIs lie wholly above zero, C_EN − A_EN crosses zero.

**Reliability diagram.** The confidence reliability diagram is
`eval/CONFIDENCE_D2.png` (n = 200, ECE 42.1 pts), produced by
`eval/confidence_ece.py`. It is pointed to here and not redrawn.

Both figures are generated by `eval/make_figures.py`.
