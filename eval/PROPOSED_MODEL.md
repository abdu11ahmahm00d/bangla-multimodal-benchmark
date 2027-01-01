# PROPOSED_MODEL.md — T-012 decision note (2026-12-30)

This is a decision note only. No training, no heavy downloads, no model-server
changes, no edits to existing results or to `master.json`. The 200-item pilot
is untouched and remains the only test set.

## 1. Task and data in one paragraph

Task: answer a 4-option Bangla MCQ (A/B/C/D) given a Bangla question and a
figure. Train on the 1,351 ids not in the pilot. Test on the exact 200 pilot
ids used by T-004, paired with the qwen baseline. Majority floor and the qwen
baseline are the comparison points.

## 2. Data inspection (read-only)

Source: `pipeline/out/master.json` (1,551 records) and
`eval/qwen3.5-4b-hauhaucs_t001.json` (200 pilot ids).

- Split: 1,351 train / 200 test. Disjoint: verified (0 overlap).
- Subjects, train: Biology 520, Chemistry 525, Physics 273, BGS 33.
  Pilot: Biology 72, Physics 70, Chemistry 52, BGS 6 (stratified, so less skewed).
- Visual types, train: diagram 929, formula 196, photo 116, table 73,
  circuit 22, graph 15. Pilot: diagram 39, formula 39, photo 38, table 38,
  graph 31, circuit 10, flowchart 5.
  Note: all 5 flowchart items are in the pilot; train has none. Flowchart is
  an out-of-distribution visual type for any model trained on this split.
- Question length (chars): train min 7, median 65, max 188.
  Pilot min 16, median 71, max 165.
- Option length (chars): train min 1, median 12, max 129.
  Pilot min 1, median 10, max 124.
- Figure size (px): width 56-1770, height 37-1331; must be resized.
- Answer key, train: B 513, A 406, C 304, D 128 (skewed; B is 38%).
  Pilot: A 62, B 51, C 48, D 39 (balanced by construction).
- Majority floor on the pilot: predicting the most common pilot class (A) gives
  62/200 = 31.0%. Predicting the train majority (B) gives 51/200 = 25.5%.

Implications: class imbalance in train (use class weights or balanced sampling);
visual-type skew and the flowchart gap; figures need resizing; text is short
(median question ~65 chars, option ~12 chars).

## 3. Candidate table

| # | Model / family | Architecture | Params | Bangla support | Data need | Fit on 8 GB GTX 1080 | Strengths | Risks |
|---|---|---|---|---|---|---|---|---|
| 1 | MCRAN (IEEE Access 2025) | ViT-B/16 + BanglaBERT-base, 3 cross-modal attention paths, gated fusion, 140-class answer head | ~200M | Native (BanglaBERT) | 17.8k BVQA pairs | Full training needs 16 GB (per README); 8 GB only if encoders frozen | Bangla-native; fusion design is a real "proposed model" | Open-ended 140-class head, not MCQ; no released checkpoint; domain shift from captioned photos to exam figures; needs 16 GB |
| 2 | Fine-tuned small open VLM (Qwen2.5-VL-3B or Qwen3-VL-2B/4B) | Vision encoder + LLM, LoRA/QLoRA, prompt carries question + 4 options + figure, predicts letter | 2-4B | Multilingual (Bangla via pretraining) | Hundreds to thousands of MCQ pairs | QLoRA 4-bit fits 8 GB; full fine-tune does not | Strongest expected accuracy; standard recipe; handles figure + text; BanglaMedVQA shows LoRA reaches ~58% on Bangla medical VQA | Less novel; English-heavy pretraining; may overfit 1,351 items; 7B needs more than 8 GB |
| 3 | Modernised MCRAN-style fusion (SigLIP + BanglaBERT/XLM-R, cross-attention, gated fusion, 4-way head) | Frozen dual encoders, trainable fusion + 4-way head | ~200-300M | Depends on text encoder (BanglaBERT for native) | 1,351 MCQ pairs | Fits 8 GB with frozen encoders | Light, fast, novel, defensible as a proposed model; ChitroJera reports dual encoders strong in Bangla VQA | Weaker on multi-step diagram questions; 1,351 items is small; needs careful option encoding |
| 4 | English-translated pipeline (T-003 translations + English encoder/VLM) | Same as 2 or 3 but on English text | Depends on base | Via translation | Translations already done | Depends on base | Follows the comparative paper's finding that translated pipelines are stronger; T-007 shows English raises accuracy (C_EN 87.5 vs C_BN 75.5) | Translation noise; second moving part; not Bangla-native; limits the "Bangla model" claim |
| 5 | MedGemma 4B / Qwen2.5-VL-7B (BanglaMedVQA finding) | VLM, LoRA | 4-7B | Multilingual | Domain medical | 4B fits 8 GB with QLoRA; 7B borderline | Top fine-tuned models in Bangla medical VQA (~58%) | Medical domain mismatch; 7B may not fit 8 GB |

Candidate families 2-5 are supported by the T-012 landscape (ChitroJera, the
native-vs-translated chapter, BanglaMedVQA, BanglaWild). BanglaVerse is an
evaluation suite, not a candidate. Web search was unavailable this pass, so
availability and checkpoint status are taken from the T-012 record (checked
2026-12-30) and not re-verified live.

## 4. Does anything beat MCRAN for our setting?

Yes, on expected fit for this task, a fine-tuned small open VLM (candidate 2)
beats MCRAN, and a modernised fusion (candidate 3) is a credible second.
Reasons:
- MCRAN is an open-ended VQA model with a 140-class head; our task is 4-way
  MCQ. Adapting it means replacing the head and retraining, with no
  checkpoint to start from.
- MCRAN's README calls for a 16 GB GPU; the local card is 8 GB.
- MCRAN trains on captioned photos (BVQA); our figures are exam diagrams,
  formulas, tables and circuits. Domain shift is large.
- BanglaWild shows LoRA rescues weak models but does not raise the ceiling for
  strong ones; BanglaMedVQA shows LoRA on Qwen2.5-VL and MedGemma 4B reaches
  about 58% on Bangla medical VQA. A 3B VLM is the realistic strong baseline
  on 8 GB.
- ChitroJera reports that pretrained dual encoders are strong in Bangla VQA,
  which supports candidate 3 as a lighter, novel alternative.

So MCRAN is not the right base for accuracy on this data. It remains useful as
inspiration for the fusion design (candidate 3) if a novel architecture is
required.

## 5. Recommended architecture (first pass)

Primary recommendation: candidate 2, QLoRA on a 3B-class open VLM
(Qwen2.5-VL-3B-Instruct; use Qwen3-VL-2B/4B if available and licensed).

Why: highest expected accuracy on 8 GB, standard recipe, handles the figure
directly, and matches the qwen baseline family already measured. It is the
lowest-risk path to beating the majority floor and approaching the qwen
baseline. Candidate 3 (frozen fusion) is the fallback if the owner wants a
novel, lighter model or if VLM training is too slow.

### 5.1 Input / output format

- One user turn with: the Bangla question text, the four options labeled
  A/B/C/D in original order, and the figure image.
- Assistant target: the answer letter in braces, e.g. `{A}` (matches the
  extraction format in `eval/extract_answer.py`).
- Image resized to the model's native resolution (e.g. 448x448) before
  encoding.
- Max input length: 1,024 tokens (question + options ~ up to 256 tokens,
  image ~ 256-576 tokens). Max output: 8 tokens.
- No system prompt beyond the answer format instruction.

### 5.2 Split

- Train: 1,351 ids not in the pilot (verified disjoint).
- Validation: carve 10% (about 135 items) from train, stratified by subject,
  visual type and answer key, seed 20261005. Used for model selection and
  early stopping only.
- Test: the exact 200 pilot ids. Never used for training or selection.
- If a validation split is not wanted, train on all 1,351 with a fixed 3
  epochs and no early stopping (risk of overfit).

### 5.3 Training recipe

- Base: Qwen2.5-VL-3B-Instruct in 4-bit (NF4) QLoRA.
- LoRA: r=16, alpha=32, dropout 0.05, on q/k/v/o projections of the LLM;
  optionally on the vision encoder's last blocks if memory allows.
- Optimiser: AdamW, lr 1e-4, cosine schedule, warmup 0.1.
- Batch: 1-2 per device, gradient accumulation to effective batch 8-16.
- Epochs: 3, with early stopping on validation accuracy (patience 1).
- Class imbalance: class-weighted loss or balanced sampling (train is B-heavy).
- Augmentation: light (resize, horizontal flip only if semantically safe;
  avoid flips on text/diagrams). Default: none beyond resize.
- Seed: 20261005 for reproducibility.

### 5.4 Expected compute (8 GB GTX 1080)

- 1,351 train items x 3 epochs ~ 4,053 steps.
- Estimate: 2-4 hours wall clock on a single 8 GB card; if slower, cut to 1
  epoch or reduce image resolution.
- Peak VRAM: under 8 GB with QLoRA 4-bit; OOM risk if batch > 2 or
  resolution > 512. Check before launching.
- Full fine-tune and 7B are out of scope on this card.

## 6. Comparison against baselines on the 200 pilot

Metrics: accuracy (over all 200), extraction rate, accuracy over extracted,
bootstrap 95% CI (10,000 resamples, seed 20261005), plus parameter count,
training time and GPU used.

Baselines to report in the same table:
- Majority floor: 31.0% (predict A) / 25.5% (predict train majority B).
- T-004 qwen baseline: C_BN 75.5% (parser-corrected 2027-01-01; 73.5% as
  registered), A 76.5% (from `eval/qwen3.5-4b-hauhaucs_t001_scores.json`).
- T-007 English: C_EN 87.5%, A_EN 83.0% (from
  `eval/qwen3.5-4b-hauhaucs_en_scores.json`).

For the trained model, also report:
- Paired delta vs qwen C_BN with 95% CI and win/loss/tie counts.
- Extraction rate (target >= 95%, per T-007 acceptance).
- Per visual type and per subject accuracy, to expose the flowchart gap.

Stop rule (from T-012): if no candidate clears the majority floor on
validation, report a negative result and do not touch the pilot.

## 7. Decisions the owner must make before training

1. Candidate: VLM QLoRA (recommended) vs modernised fusion (novel) vs
   translated pipeline.
2. Base VLM and version: Qwen2.5-VL-3B vs Qwen3-VL-2B/4B; confirm license
   and local availability.
3. Whether to keep a validation split (recommended) or train on all 1,351.
4. Compute budget: accept 2-4 h on the 8 GB card, or seek a 16 GB card for
   7B / full fusion.
5. Whether to use the T-003 English translations as an extra input or as a
   separate condition (adds a moving part).
6. Whether to pretrain the fusion model on BVQA's 17.8k pairs first (domain
   shift risk; optional extension).
7. Success threshold: e.g. must beat the majority floor on validation and
   reach within 5 points of the qwen C_BN baseline on the pilot.
8. Whether a negative result (no gain) is acceptable to report.

## 8. What this pass did not do

- No training, no fine-tuning, no heavy downloads.
- No edits to existing result files, tables, or `master.json`.
- No live web verification (search unavailable); candidate facts are from the
  T-012 record checked 2026-12-30.

## 9. Trained result (2026-12-31)

The chosen architecture was trained and evaluated: QLoRA on
`Qwen/Qwen2.5-VL-3B-Instruct`, LoRA r=16 / alpha=32 / dropout 0.05 on
q,k,v,o + MLP projections, vision tower frozen, 4-bit NF4 weights, fp16 compute,
AdamW lr 1e-4, 3 epochs requested with early-stop patience 1, seed 20261005.
Bundle: `kaggle/` (builder, training script, metadata).

**Run.** Kaggle T4, kernel `amaggle/bangla-mcq-t012-qlora` version 2, COMPLETE
2026-12-31 01:43 Dhaka. Wall clock 4,680 s (78 min), peak VRAM 5.18 GB,
trainable parameters 29,933,568 of 2,063,958,016 (1.45%). Artifacts in
`kaggle/output/`: `metrics.json`, `qwen25vl3b_mcran_lora.json`,
`qwen25vl3b_mcran_lora_scores.json`. Tracked copies of the
three result files live in `eval/` (`qwen25vl3b_mcran_lora.json`,
`qwen25vl3b_mcran_lora_scores.json`, `qwen25vl3b_mcran_lora_metrics.json`). The
adapter and checkpoint folders were deleted from disk once the adapter was
published: it is public on Hugging Face (below) and the run can be re-pulled
with `kaggle kernels output`, so 250 MB of local duplicates earned nothing.
Only aggregate files were kept local, plus the per-item predictions, which must
stay private.

**Published.** The adapter is a public model repo on Hugging Face:
[`abdu11ahmahm00d/bangla-mcq-qlora-qwen2.5-vl-3b`](https://huggingface.co/abdu11ahmahm00d/bangla-mcq-qlora-qwen2.5-vl-3b)
(verified anonymously: `private=false`, weights downloadable). It carries the
adapter, the tokenizer and processor configs, a model card with the numbers in
this section, aggregate metrics in `results/`, and `training/train_proposed.py`.
Per-item predictions are deliberately not published: they would release the
gold answer key for the pilot, which is the benchmark's held-out test set.

**Split.** Train 1,216 / val 135 / test 200, carved from the 1,351 non-pilot
items. The test set is the frozen T-004 pilot: the id set in the predictions was
asserted identical to `eval/qwen3.5-4b-hauhaucs_t001.json` (200/200), and no
overlap with train or val. No test item entered training or model selection.

**Training.** Two epochs ran before early stopping. Val accuracy 80.74% after
epoch 0, 78.52% after epoch 1; train loss 0.114 then 0.046 with individual steps
near 0.000. The adapter fits the 1,216 training items almost exactly and the
validation curve turns down after the first epoch, so the best adapter is the
epoch-0 one and the test evaluation used it.

**Size.** 2,063,958,016 parameters in the base model (2.06 B), of which
29,933,568 (29.93 M, 1.45%) are trainable LoRA parameters; the other 2.03 B,
including the whole vision tower, stay frozen. The saved adapter is 114.3 MB
(`adapter_model.safetensors`); with the 10.9 MB tokenizer the adapter directory
is 125.2 MB. The base model is 4.13 GB of bf16 weights on disk, loaded 4-bit NF4
(~1.03 GB resident); the training plus evaluation job peaked at 5.18 GB of the
T4's 16 GB.

**Accuracy and classification metrics.** n = 200, four-way Bangla MCQ.
Intervals are 10,000-resample percentile bootstraps, seed 20261005, recomputed
per metric.

| System | n | Input | Accuracy | 95% CI | Macro P | Macro R | Macro F1 | Extraction |
|---|---|---|---|---|---|---|---|---|
| Majority class (A) | 200 | figure crop | 31.0% | — | — | 31.0% | — | — |
| T-004 qwen C_BN | 200 | figure crop | 75.5% | [69.5, 81.5] | 82.0% | 73.6% | 75.1% | 100% |
| **T-012 QLoRA Qwen2.5-VL-3B** | 200 | figure crop | **73.5%** | [67.0, 79.5] | 75.9% | **74.3%** | **73.9%** | **100%** |
| T-004 qwen A_BN | 200 | page | 76.5% | [70.5, 82.0] | 81.5% | 75.0% | 76.6% | 100% |

Macro F1 73.9% (95% CI [67.4, 79.7]); macro recall 74.3% ([68.0, 80.1]);
weighted F1 73.6%. Micro F1 equals accuracy (73.5%) for single-label four-way
scoring, so it adds nothing here. Parameter counts and compute are in
`metrics.json`: 2.06 B total, 29.9 M trainable, 78 min, 5.18 GB peak VRAM.

Per class, ours against C_BN:

| Class | n | Ours P | Ours R | Ours F1 | C_BN F1 |
|---|---|---|---|---|---|
| A | 62 | 88.4% | 61.3% | 72.4% | 75.0% |
| B | 51 | 60.6% | 84.3% | 70.5% | 82.2% |
| C | 48 | 74.0% | 77.1% | 75.5% | 64.9% |
| D | 39 | 80.6% | 74.4% | 77.3% | 78.1% |

Confusion matrix, rows = gold, columns = predicted A/B/C/D: A 38/14/7/3,
B 2/43/5/1, C 2/6/37/3, D 1/8/1/29. The model over-predicts B (71 predictions
against 51 gold items), which is where its precision drops, and under-predicts A
(43 against 62), which is where its recall drops; macro recall is nevertheless
0.7 points above C_BN's.

Our model sits 2.0 points below C_BN on accuracy, from different per-item
answers: both right 116, ours only 31, baseline only 35, both wrong 18. Paired
difference **-2.0 points, 95% CI [-10.0, +6.0]** (10,000 resamples, seed
20261005), which does not exclude zero. Per-item agreement is 61.5%. All 200
outputs were a single braced letter (only 4 distinct strings), so extraction is
100% and second-guesses none of the 53 errors.

**Parser fix on the baseline (2027-01-01).** The T-004 C_BN record had 4
unparsed replies, all of them correct answers, written as Bangla-script Latin
letters: `BIO_6b1f95c0` and `BIO_99f29bf7` answered `{ড}` (gold D), and
`CHEM_b6f36e3f` and `PHYS_c7802a80` answered `{ব}` (gold B).
`eval/extract_answer.py` mapped only ক/খ/গ/ঘ, so `_canon` returned None for ড
and ব. On the owner's decision the parser now maps those two letters (test
cases in `eval/test_extract.py`), and `eval/qwen3.5-4b-hauhaucs_t001.json` plus
its scores file were rescored from the stored raw replies. C_BN moves from
73.5% (98% extraction) to 75.5% (100% extraction; macro F1 75.1%, macro recall
73.6%), the canonical T-004 row above, `eval/RUN_qwen3.5-4b_t001.md`,
`eval/POSITION_BIAS.md` and `eval/TRANSLATION_RESULTS.md` were updated, and the
paired difference to T-012 became **-2.0 points, 95% CI [-10.0, +6.0]**. The
published pre-T-001 files (`eval/qwen3.5-4b-hauhaucs.json` and its scores) were
left untouched; they record a different render and are reference-only.

Where the two systems differ, the fine-tune shifts errors between topics rather
than removing them:

| Subject | n | Ours | C_BN | Δ |
|---|---|---|---|---|
| Biology | 72 | 90.3% | 79.2% | +11.1 |
| Chemistry | 52 | 55.8% | 73.1% | -17.3 |
| Physics | 70 | 71.4% | 75.7% | -4.3 |
| BGS | 6 | 50.0% | 50.0% | 0.0 |

| Visual type | n | Ours | C_BN | Δ |
|---|---|---|---|---|
| circuit | 10 | 90.0% | 100.0% | -10.0 |
| diagram | 39 | 74.4% | 79.5% | -5.1 |
| flowchart | 5 | 100.0% | 80.0% | +20.0 |
| formula | 39 | 61.5% | 79.5% | -17.9 |
| graph | 31 | 64.5% | 58.1% | +6.5 |
| photo | 38 | 84.2% | 78.9% | +5.3 |
| table | 38 | 73.7% | 71.1% | +2.6 |

**Reading.** The fine-tune clears the majority floor and sits 2.0 points below
the qwen C_BN baseline, so it meets the pre-registered success threshold in §7
(within 5 points of C_BN) without improving on it; it relocates errors (Biology
and photo up, Chemistry and formula down). With 1,216 items against a 29.9M-parameter adapter
the model memorises the training set by epoch 1, so more capacity is not the
lever — more data, or a cheaper adapter at lower effective capacity, would be.
The comparison is reported as measured rather than tuned against the pilot.
