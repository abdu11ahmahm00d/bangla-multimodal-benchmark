# WORK_QUEUE - remaining project tasks (2027-01-01)

Canonical state: `AGENTS.md` and this file. Task specs live in `tasks/scheduled/`;
analysis spec: `SPEC_SECONDARY_ANALYSES.md`; rubric: `eval/EVAL_RUBRIC.md`.

Repo: `C:\Users\YourName\Documents\3rd_paper`, branch `main`, run location Local.
Python: `python` (3.11; numpy 1.26.4, scipy 1.17.1, matplotlib 3.10.9). Use
`py -X utf8` / `PYTHONIOENCODING=utf-8` when printing Bangla. Read data files as
UTF-8 (default cp1252 mangles Bangla).

Global rules:
- No commits, no pushes.
- Do not modify existing result files, `stale/`, or canonical docs
  (`PROJECT_LOG.md`, `tasks/`, `README.md`, `BASELINE.md`, `SPEC*.md`).
  Create only the files named under each item (plus ticking its checkbox here
  and appending to `BLOCKERS.md` when genuinely blocked).
- Every item: do it, verify the artefact on disk, tick `[x]`, then start the
  next item in the same turn. Never stop to ask; if blocked, append a dated
  entry with the exact error to `BLOCKERS.md`, mark the item `[!]`, continue.
- A long run (item 3) must be checkpointed and resumable; never run it as one
  unbounded command.
- Report back only: items done, items blocked, next item.

## Model server (needed by items 2 and 3)

A llama.cpp `llama-server` is already running on port 8085 with the T-004 model
and flags (health: `http://127.0.0.1:8085/health` returns `{"status":"ok"}`).
If it is down, start it exactly like this (PowerShell):
    Start-Process 'C:\Users\YourName\llama-cuda-new2\llama-server.exe' -ArgumentList @(
      '-m','D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf',
      '--mmproj','D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf',
      '-ngl','99','-fa','on','-ctk','q8_0','-ctv','q8_0','-c','8192','-n','256','-np','1',
      '--jinja','--temp','0','--host','127.0.0.1','--port','8085') -WindowStyle Minimized
and wait for /health. Request shape is the one in `eval/pilot_format.py::ask`:
OpenAI-compatible `/v1/chat/completions`, model `qwen3.5-4b-hauhaucs`, temperature
0.0, max_tokens 256, stream false, `chat_template_kwargs: {enable_thinking: false}`,
timeout 180 s; image as base64 data URL.

## Items

- [x] 1. T-011 ROC/AUC and convergence curve (`tasks/scheduled/T-011.md`)
  Input: `eval/qwen3.5-4b-hauhaucs_t001_confD2.json` (dict keyed by item id, file
  order = run order, n=200; each value: pred, conf 0-100, gt, raw, ... ; 0
  unparseable confidence per `eval/CONFIDENCE_D2.md`).
  Deliverables: `eval/auc_convergence.py`, `eval/auc_convergence.png` (two
  panels), `eval/AUC_CONVERGENCE.md`.
  Protocol:
  - Drop items with unparseable `conf` (report count, expect 0). Label 1 if
    pred == gt else 0. Score = conf/100. Never flip AUC below 0.5.
  - ROC by sweeping thresholds over observed scores, AUC by trapezoid rule.
    95% CI: bootstrap over items, 1,000 resamples, seed 20261005 recorded.
  - Panel 2: AUC and running accuracy on the first k items for k = 10,20,...,200
    in the file's item order (no reshuffle between k). Report the smallest k
    after which AUC moves < 0.02 over the trailing 20 items; state the exact
    rule you used. Both axes labelled, n in notes/caption.
  - Gate: if the AUC CI includes 0.5, write the exact sentence "no evidence the
    model distinguishes its own correct answers" in the md and stop there.
  Verify: script reruns clean; png exists and opens (>10 KB); md states n,
  dropped, AUC, CI, seed, convergence k, and gate outcome.

- [x] 2. T-005 option shuffle on Split-MM (`tasks/scheduled/T-005.md`,
  context `eval/POSITION_BIAS.md`, `SPEC_SECONDARY_ANALYSES.md` §5)
  Inputs: `eval/qwen3.5-4b-hauhaucs_t001.json` (the 200 pilot ids, gt, and
  unshuffled C predictions - baseline C accuracy 75.5%), `pipeline/out/master.json`
  (records: id, question, option_a..d, ground_truth, img), `eval/pilot_format.py`
  (copy format C prompt construction exactly: body = question + '\n' +
  '(A) ...\n(B) ...\n(C) ...\n(D) ...\n' + PROMPT; send that text plus the
  source figure `r['img']`; same model, flags, temp 0, thinking off, max_tokens
  256), `eval/extract_answer.py` (extract + score).
  Experiment: Split-MM only, same 200 ids. For each permutation, permute the 4
  option contents uniformly at random across the labels A-D per item (seed
  recorded; keep question and figure identical). Rebuild the prompt text with
  the new letter->content map, remap the key (new letter whose content is the
  original correct option), extract the chosen letter, and score letter->content
  (not letter-to-letter). Run at least 3 permutations (use seeds 20261006,
  20261007, 20261008 or similar; one file per seed).
  Deliverables: `eval/shuffle_run.py` (resumable per item),
  `eval/shuffle_<seed>.json` for >=3 seeds (per item: permutation new->source
  letter, remapped key, raw, pred, method, ct, finish, secs; plus seed and item
  order), `eval/SHUFFLE_RESULTS.md`.
  Report in the md, over all 3 permutations pooled and per permutation:
  1. paired accuracy delta vs unshuffled C (75.5%) with 95% CI (bootstrap over
     items, 10,000 resamples, seed 20261005, percentile, recomputed per metric);
     include overall shuffled accuracy and extraction rate;
  2. same-content consistency: share of items whose chosen option *content*
     equals the unshuffled C chosen content (map letter->content in both);
  3. per-position accuracy (accuracy by the letter/position where the correct
     option sits) and TVD between predicted-letter and key-letter distributions
     (state TVD = 0.5*sum|p-q|). Also the predicted-letter distribution per
     permutation to show whether the A-skew disappeared.
  Expect ~600 calls (~10-25 min total); checkpoint after each item.
  Verify: 3 json files with 200 items each; md numbers recomputed from files;
  no other files changed.

- [x] 3. T-009 full-set ablation, 1,551 questions x 4 formats
  (`tasks/scheduled/T-009.md`, protocol `eval/RUN_qwen3.5-4b.md`,
  `eval/EVAL_RUBRIC.md`)
  Inputs: `pipeline/out/master.json` (1,551 records; all have renders in
  `formats/text_in_image_mm/<id>.png` and `formats/integrated_mm/<id>.png`; source
  figure path in `r['img']`), `eval/pilot_format.py` (exact protocol; format
  specs A/B/C/D identical to T-004), server on 8085.
  PARKED BY ORCHESTRATOR: the orchestrator runs this long GPU loop in its own
  shell. Do NOT read, poll, sleep, wait or check `eval/qwen3.5-4b-hauhaucs_full.json`,
  do NOT run `eval/fullset_run.py` at all, do NOT start any background command
  or sleep for it. This item stays [!] until the orchestrator finishes it.
  Once `eval/qwen3.5-4b-hauhaucs_full.json` holds 1,551 items: run
  `py -X utf8 eval/fullset_run.py report`, verify the md numbers against the
  files, tick this item `[x]`, and update the full-set row in
  `eval/RESULTS_TABLES.md` if that file exists.
  The md must report: per-format n (1,551), accuracy, extraction rate,
  acc|parsed, mean completion tokens; paired contrasts vs C with 95% CI
  (bootstrap over items, 10,000 resamples, seed 20261005, percentile); pilot
  (200 ids, C 75.5%) vs full-set accuracy delta with CI; sanity gates (using the
  T-001 repeat value for G5 since no new repeat is run - say so); extraction
  >= 95%; 6,204 scored outputs; wall clock in Dhaka time.
  Verify: full json has 1,551 ids x 4 formats, no errors/missing; scores file
  recomputed; gates ADMISSIBLE; md numbers match files.
  DONE 2027-01-01 18:42 Dhaka (orchestrator): 1,551/1,551 items, 6,204 outputs,
  every format extraction 100%, all gates PASS (ADMISSIBLE); report written to
  `eval/FULLSET_RESULTS.md`. The :8085 server crashed once near the end (items
  1448-1550), so those 104 items were re-run after restarting the server before
  the report; the committed run file has no errors.

- [x] 4. T-010 results tables, transfer verdicts, figures
  (`tasks/scheduled/T-010.md`, `SPEC_SECONDARY_ANALYSES.md`,
  `eval/EVAL_RUBRIC.md`)
  Inputs (read only): `eval/RUN_qwen3.5-4b_t001.md`, `eval/POSITION_BIAS.md`,
  `eval/SHUFFLE_RESULTS.md` (item 2), `eval/CONFIDENCE_D.md`,
  `eval/CONFIDENCE_D2.md`, `eval/TRANSLATION_RESULTS.md`,
  `eval/PROPOSED_MODEL.md`, `eval/FULLSET_RESULTS.md` (item 3),
  `SPEC_SECONDARY_ANALYSES.md` (VMMU numbers table §2), `eval/EVAL_RUBRIC.md`.
  Deliverables: `eval/RESULTS_TABLES.md`, `eval/fig_position_accuracy.png`,
  `eval/fig_translation_contrasts.png`, `eval/make_figures.py`.
  Content:
  - Main MCQ table: A/B/C/D (n=200, accuracy, 95% CI, extraction) from
    RUN_qwen3.5-4b_t001.md; T-012 QLoRA row (n=200, 73.5%, CI, extraction 100%)
    from eval/PROPOSED_MODEL.md; C_EN/A_EN rows from TRANSLATION_RESULTS.md;
    full-set row from FULLSET_RESULTS.md; C_BN baseline 75.5% (parser-corrected).
    Every row cites artefact path, n, CI and extraction rate.
  - VMMU-vs-ours transfer table, one row per analysis (option shuffle,
    image-required, verbalized confidence/ECE, English translation): VMMU
    number, our number, verdict transfers / does not transfer / untestable,
    artefact path, n and CI. Use the VMMU numbers in SPEC_SECONDARY_ANALYSES.md
    §2. T-008 (image-required) is untestable until human labels exist: say
    exactly that and name the missing condition; do not invent a number.
  - Figures: `fig_position_accuracy.png` = accuracy by ground-truth letter for
    A/B/C/D (POSITION_BIAS.md §2 table); `fig_translation_contrasts.png` = the
    paired translation contrasts with 95% CI error bars
    (TRANSLATION_RESULTS.md). Caption/alt text with n. Point to existing
    `eval/CONFIDENCE_D2.png` for the reliability diagram rather than redrawing
    it.
  Verify: every table row has artefact + n + (CI or extraction); both pngs open
  (>10 KB) and match the md numbers; no existing file modified.

- [!] 5. Blocked check: T-008 human labels and parked OCR rows
  Read `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv`: count rows with a non-empty
  `human_label`. If 0 filled (current state), it is blocked: append one dated
  entry to `BLOCKERS.md` ("2027-01-01 - T-008 waits on T-002 human labels, 0/200
  filled") only if no equivalent entry exists, mark this item `[!]`, and stop.
  If labels are filled, follow `tasks/scheduled/T-008.md` to write
  `eval/IMAGE_REQUIRED.md` (A/B/C/D accuracy per label with n, CI, majority
  baseline; C-D contrast per subset; A-arm floor statement).
  Do NOT attempt the parked OCR rows (dots.ocr weights deleted; DeepSeek EN page
  needs a free-tier app session).

- [x] 6. OCR extra prep: dots.ocr T-001 page row (no GPU work)
  Parked row `dots.ocr, page input` in `ocr/PAGE_ROWS_T001.md` (weights were
  deleted from disk).
  Step A - weights: from the repo root run `py -X utf8 ocr/fetch_models.py`.
  It downloads `dots.ocr.Q4_K_M.gguf` and `dots.ocr.mmproj-Q8_0.gguf` into
  `D:\llms\Offlines` (uses the HF token from `secrets_loader.py`; the Ovis
  downloads in the same script may be skipped or take extra time - fine).
  Verify both dots files exist there and print their sizes (expect the Q4_K_M
  gguf > 1.5 GB, the mmproj > 300 MB). Give the download a generous timeout
  (10-20 min) and do not kill it mid-way; if it fails, append the exact error
  to `BLOCKERS.md`, mark this item `[!]`, and finish.
  Step B - runner: write `ocr/dots_ocr_t001.py`, a copy of `ocr/dots_ocr.py`
  with only these changes: the run file is
  `ocr/dots_ocr_page_t001_run.json` (new; never write
  `ocr/dots_ocr_run.json`), and the scoring tail at the end of the script is
  dropped (scoring is step C). Keep: reading renders from
  `formats/integrated_mm/<qid>.png` (same path, current T-001 renders), the
  same PROMPT, URL port 8083, checkpoint after every item, budget argument,
  entry fields (hyp/model/secs/error). Do NOT run it.
  Step C - scorer: write `ocr/score_dots_page_t001.py` = same code as
  `ocr/score_t001_page.py` but calling only
  `evaluate('dots_ocr_page_t001_run.json', 'dots_ocr_page_t001_scores.json')`.
  Do NOT run it (the run file does not exist yet).
  Do NOT start any llama-server (port 8083 or any other) - the GPU is busy with
  T-009. Do NOT edit `ocr/PAGE_ROWS_T001.md`, `OCR_TABLE.md` or any existing
  file.
  Verify: `py -X utf8 -m py_compile ocr/dots_ocr_t001.py ocr/score_dots_page_t001.py`
  exits 0; both weight files exist with plausible sizes; tick this item `[x]`.
  (The 136-call run itself is done later by the orchestrator when the GPU is
  free.)
  DONE 2027-01-01 19:0x Dhaka (orchestrator): dots.ocr served on :8083
  (Q4_K_M + Q8_0 mmproj), 136/136 page calls, 0 errors, 0 empty transcripts.
  Scored against `ocr/ocr_page_reference.json`: Recall 73.9, F1 77.0,
  CER-seq 35.7, bagCER 22.0, WER 35.5, BLEU 58.6, ANLS-W 59.4, ANLS-C 62.2;
  new row filled in `ocr/PAGE_ROWS_T001.md`, `OCR_TABLE.md` left untouched.

Report back only: items done, items blocked, next item.
