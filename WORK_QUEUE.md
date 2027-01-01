# WORK_QUEUE - T-012 proposed model training (2026-12-30)

Canonical state: `AGENTS.md` plus this file. Task spec: `tasks/scheduled/T-012.md`,
decision note: `eval/PROPOSED_MODEL.md`.

Scope: T-012 training run only. Owner chose QLoRA on Qwen2.5-VL-3B-Instruct.
No commits, no pushes, no changes to existing result files or `master.json`.

- [x] 1. T-002 judge pass. Done; human review pending.
- [x] 2. T-003 translation. Done; board closed.
- [x] 3. T-007 English conditions. Done; board closed.
- [x] 4. T-012 decision note. Done: `eval/PROPOSED_MODEL.md`.
- [x] 5. **T-012 training (Kaggle T4).** Done 2026-12-31 01:43 Dhaka. Dataset
  `amaggle/bangla-mcq-t012` (v2, private, 402 files), kernel
  `amaggle/bangla-mcq-t012-qlora` v2 COMPLETE. Train 1,216 / val 135 / test 200
  (frozen T-004 pilot, verified disjoint). Test accuracy 73.5% (147/200,
  95% CI [67.0, 79.5]), extraction 100%; paired vs qwen C_BN -2.0 points,
  CI [-10.0, +6.0] (C_BN 75.5% after the 2027-01-01 parser fix, 100%
  extraction) — meets the within-5-points bar, not a win. 78 min wall clock, 5.18 GB peak VRAM,
  29.9M trainable parameters, early stop after 2 epochs. Write-up in
  `eval/PROPOSED_MODEL.md` §9 and `tasks/scheduled/T-012.md`; adapter published
  public at `abdu11ahmahm00d/bangla-mcq-qlora-qwen2.5-vl-3b` on Hugging Face,
  with predictions/scores/metrics kept in `kaggle/output/` and `eval/`. Local
  adapter and checkpoint copies were deleted after publishing (317 MB freed
  together with the two built dataset payloads); both are recoverable by
  `snapshot_download` or `kaggle kernels output`.

Next: owner sign-off on the negative result, then it feeds the writing task.
Board closure needs the T-012 issue (#11) moved to Done.

Report back only: items done, items blocked, next item.
