# WORK_QUEUE - T-007 English conditions (2026-12-30)

Canonical state: `AGENTS.md` plus this file. Task spec: `tasks/scheduled/T-007.md`,
`SPEC_SECONDARY_ANALYSES.md` section 3.

Scope: only the item below. Do not edit `ocr/OCR_TABLE.md`, `README.md`,
`AGENTS.md`, `english_arm/`, formats, or existing eval runs. No commits, no pushes,
no model-server changes, no new heavy dependencies, no changes to `master.json`.

Remote dependency: local llama.cpp server on 127.0.0.1:8085 is already running with
qwen3.5-4b-hauhaucs Q4_K_M and the T-004 flags. Do not start, stop or reconfigure it.
If the port stops answering, checkpoint and stop, then report.

- [x] 1. **T-002 judge pass.** Done: `eval/image_required_judge.py`,
  `pipeline/out/image_required.json` (200 items: 118 image-required, 77
  text-sufficient, 5 ambiguous), `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv` (blind).
  Human review is pending; T-008 waits on it.
- [x] 2. **T-003 translation.** Done: `eval/translate_en.py`,
  `eval/translation_en.json` (200/200, Gemini), `eval/TRANSLATION_AUDIT_EN.md`;
  0 duplicates, 0 excluded, 0 leftover Bangla. Ten random items read by eye. T-003
  is ticked on the board.
- [ ] 3. **T-007 English conditions.** Write `eval/pilot_en.py` (adapt
  `eval/pilot_format.py`) and run C_EN and A_EN over the same 200 sample items
  using `eval/translation_en.json` (question_en, options_en) and `master.json`
  `img` for C_EN. Checkpoint per item to `eval/qwen3.5-4b-hauhaucs_en.json`;
  write `eval/qwen3.5-4b-hauhaucs_en_scores.json` and
  `eval/TRANSLATION_RESULTS.md` with paired contrasts C_EN-C_BN, A_EN-A_BN,
  C_EN-A_EN, 95% CI (10k paired bootstrap, seed 20261005), extraction per
  language, and translator identity per item. Baseline C_BN/A_BN is
  `eval/qwen3.5-4b-hauhaucs_t001.json`. Verify all 200 ids, same key, same figure
  bytes, same option order. Gates: extraction reported per language, translator
  recorded per item, no translation defects.

Report back only: items done, items blocked, next item.
