# WORK_QUEUE - T-012 proposed model training (2026-12-30)

Canonical state: `AGENTS.md` plus this file. Task spec: `tasks/scheduled/T-012.md`,
decision note: `eval/PROPOSED_MODEL.md`.

Scope: T-012 training run only. Owner chose QLoRA on Qwen2.5-VL-3B-Instruct.
No commits, no pushes, no changes to existing result files or `master.json`.

- [x] 1. T-002 judge pass. Done; human review pending.
- [x] 2. T-003 translation. Done; board closed.
- [x] 3. T-007 English conditions. Done; board closed.
- [x] 4. T-012 decision note. Done: `eval/PROPOSED_MODEL.md`.
- [ ] 5. **T-012 training.** Set up CUDA PyTorch (current env is CPU only),
  peft/bitsandbytes/qwen_vl_utils, download Qwen2.5-VL-3B-Instruct to
  `D:\llms\hf-cache`, write `eval/train_proposed.py`, run a 2-item smoke step,
  then train on the 1,351 non-pilot items (10% stratified validation) and
  evaluate the held-out 200 pilot. Save adapter/predictions/results and report
  accuracy, extraction, CI, wall clock and GPU peak.
  Blocker rule: if 4-bit QLoRA does not work on the 8 GB GTX 1080 (Pascal),
  try one documented fallback; if none fits, stop and report the exact error.
  Do not switch to CPU training.

Report back only: items done, items blocked, next item.
