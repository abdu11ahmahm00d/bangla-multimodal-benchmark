# WORK_QUEUE - T-012 proposed model (2026-12-30)

Canonical state: `AGENTS.md` plus this file. Task spec: `tasks/scheduled/T-012.md`.

Scope: only the item below. Do not edit `ocr/`, `README.md`, `AGENTS.md`,
`english_arm/`, existing eval runs, or `master.json`. No commits, no pushes,
no model-server changes, no new heavy dependencies, no training run yet.

- [x] 1. **T-002 judge pass.** Done; human review pending.
- [x] 2. **T-003 translation.** Done; board closed.
- [x] 3. **T-007 English conditions.** Done: C_EN 87.5, A_EN 83.0 against
  C_BN 73.5, A_BN 76.5; results in `eval/TRANSLATION_RESULTS.md`. Board closed.
- [x] 4. **T-012 proposed model - decision note first.** Done: `eval/PROPOSED_MODEL.md` (candidate comparison, recommended QLoRA on 3B VLM, recipe, compute, owner decisions). No training run. Supervisor asked for
  a proposed model on our own data, starting from BVQA/MCRAN
  (`eftekhar-hossain/Bengali-VQA`). Read `tasks/scheduled/T-012.md`.
  The particulars are not fixed. Check anything better than MCRAN for this
  data and write `eval/PROPOSED_MODEL.md`: candidate comparison, recommended
  architecture for 1,351 train items and the 200 held-out pilot, input/output
  format, training recipe, compute estimate on an 8 GB GTX 1080, and the
  decisions the owner must make before any training. Do not start training in
  this pass; do not tune on the 200 pilot.

Report back only: items done, items blocked, next item.
