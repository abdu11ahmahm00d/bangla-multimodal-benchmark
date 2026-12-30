# WORK_QUEUE - T-012 proposed model training (2026-12-30)

Canonical state: `AGENTS.md` plus this file. Task spec: `tasks/scheduled/T-012.md`,
decision note: `eval/PROPOSED_MODEL.md`.

Scope: T-012 training run only. Owner chose QLoRA on Qwen2.5-VL-3B-Instruct.
No commits, no pushes, no changes to existing result files or `master.json`.

- [x] 1. T-002 judge pass. Done; human review pending.
- [x] 2. T-003 translation. Done; board closed.
- [x] 3. T-007 English conditions. Done; board closed.
- [x] 4. T-012 decision note. Done: `eval/PROPOSED_MODEL.md`.
- [ ] 5. **T-012 training (Kaggle T4).** The local card is an 8 GB Pascal
  GTX 1080 and the power was cut once; use Kaggle T4 16 GB instead. Freebuff is
  preparing `kaggle/` (dataset builder, `train_proposed.py`, kernel metadata,
  README). Next after credentials: push the private dataset and script kernel,
  smoke-test 2 items, train on the 1,351 non-pilot items, evaluate the held-out
  200 pilot. Save adapter/predictions/results and report accuracy, extraction,
  CI, wall clock and GPU peak. Do not commit or push from Freebuff.

Report back only: items done, items blocked, next item.
