# Code manifest — what is research code, what is not

**Date:** 2026-10-25 · for handing to a supervisor

183 Python files exist in the working tree (the 12 under `VMMU/` are the
reference implementation, not ours). **20 of them reproduce the paper; 39 more
back a specific claim.** The remaining 124 are phase-specific scratch scripts,
probes, download helpers and watchdog loops, and 73 of those sit in the repo root
with no folder telling you which is which. This file draws the line.

Rule used: a file is **research code** if a reported number cannot be reproduced
without it, or if it exists to falsify a claim we make. Everything else is
excluded, including scripts that produced intermediate numbers no longer quoted.

---

## Tier 1 — the publication path (20 files)

These four stages, in order, produce every result in the paper.

### 1. Dataset construction — `pipeline/`
| File | Lines | What it does | Produces |
|---|---|---|---|
| `normalise.py` | 288 | Canonicalisation: image names, IDs, option text, keys. Pure functions. | stable IDs |
| `merge.py` | 695 | Ingest contributor XLSX + images, dedupe, resolve, write master. Idempotent by design. | `pipeline/out/master.json` (1,551 records) |
| `verify.py` | 79 | Proves idempotency, referential integrity, no silent row loss. | PASS/FAIL |

### 2. Format rendering — `formats/`
| File | Lines | What it does | Produces |
|---|---|---|---|
| `build_formats.py` | 189 | Renders A (text-only), B (text-in-image), D (integrated); C is master + source crop. | `formats/manifest.json` + 3 × 1,551 renders |
| `verify_formats.py` | 54 | Asserts no answer leak, fonts resolved, D genuinely interleaves. | gate |

### 3. MCQ evaluation — `eval/`
| File | Lines | What it does | Produces |
|---|---|---|---|
| `pilot_format.py` | 253 | The four-format runner (llama.cpp / Gemini), one item at a time. | `eval/<model>.json` |
| `extract_answer.py` | 144 | Bangla/Latin letter and digit extraction with confidence ranking. | extraction rate + accuracy |
| `sanity_gates.py` | 155 | G0–G6 as executable gates; a run failing one cannot be quoted. | verdict |
| `analyse_pilot.py` | 51 | Paired contrasts, CIs, per-format aggregation. | `*_scores.json` |

### 4. OCR arm — `ocr/`
| File | Lines | What it does | Produces |
|---|---|---|---|
| `build_subset.py` | 79 | The 136-figure evaluation subset. | `ocr_subset.json` |
| `run_ocr.py` | 60 | Tesseract runner, Bangla+English packs. | hypotheses |
| `vlm_ocr.py` | 146 | VLM OCR on rendered pages. | hypotheses |
| `vlm_ocr_local.py` | 91 | VLM OCR on figure crops (the other input condition). | hypotheses |
| `dots_ocr.py` | 130 | dots.ocr specialist, same 136 renders. | hypotheses |
| `qwen3vl_ocr.py` | 140 | Open-source VLM contender, local. | hypotheses |
| `metrics.py` | 207 | Bangla-aware BLEU / F1 / CER / WER; grapheme-cluster aware. | scores |
| `textnorm.py` | 62 | Normalise hypotheses before scoring. | clean text |
| `score_vlm_ocr.py` | 75 | Score VLM output against the reference. | `*_ocr.json` |
| `full_table.py` | 165 | The complete table from per-model score files — nothing hand-typed. | `full_table.json` |
| `publish_table.py` | 100 | Writes the canonical table into `OCR_TABLE.md`. | table |

---

## Tier 2 — evidence behind specific claims (39 files)

Not needed to reproduce the headline, but each one is load-bearing for a
sentence in the paper. Include them; a reviewer may ask.

**OCR reference construction** — the reference is the weakest link, so it is
measured twice, independently, and adjudicated:
`transcribe_reference.py`, `reference_pass2.py`, `verify_reference.py`,
`reference_agreement.py`, `reference_qa.py`, `merge_verdicts.py`, `list_queue.py`,
`build_page_reference.py`.

**Controlled format studies** — B vs D with layout as the only variable, and the
OCR-cost decomposition:
`format_ocr_cost.py`, `controlled_b_vs_d.py`, `control_english.py`,
`control_bangla.py`, `psm_sweep.py`, `adopt_psm11.py`, `check_scale_confound.py`,
`confound_check.py`, `verified_vs_all.py`, `diagnose_ocr.py`,
`diagnose_page_ref.py`.

**VMMU-faithful redesign** — question-unit OCR with a full-page reference; the
10-item proof, not yet the published run:
`ocr_experiment_vmmu.py`.

**Eval and format support** — extractor tests, self-consistency, model
capability pre-check, option integrity, interleave stress test:
`test_extract.py`, `measure_g5.py`, `capability_ladder.py`,
`check_option_integrity.py`, `test_interleave.py`.

**Dataset audit trail** — legibility triage, overrides, blind sample draw and
verdicts (this is what backs "validated by looking at the images"):
`classify_legibility.py`, `add_figure_overrides.py`, `confirm_fixes.py`,
`scan_images.py`, `draw_audit_sample.py`, `record_audit.py`.

**OCR infrastructure** — sharded runs, model download, table screenshots:
`merge_shards.py`, `rebalance_shards.py`, `fetch_models.py`,
`finish_downloads.py`, `make_html.py`, `shoot_table.py`, `build_table.py`
(earlier table builder, superseded by `full_table.py`), `score.py` (Tesseract
scorer used by the deterministic study).

---

## Excluded, with reasons

| Group | Count | Why |
|---|---|---|
| Root-level scripts | 73 | Earlier phases: `build_master.py` (superseded by `pipeline/merge.py`), `generate_formats*.py` v1–v4 (superseded by `formats/build_formats.py`), download/probe/check helpers, one-off analyses. Two are worth knowing about: `validate_bangla.py` (independent validator of the collected XLSX) and `scrub_keys.py` (removed hardcoded keys). |
| `ocr/_*.py` | 18 | Throwaway patches: `_power*.py`, `_probe_ovis*.py`, `_repick*`, `_sec*`, `_swap*`, `_tess_integrated`. |
| `ocr/ovis_*` | 3 | ovisocr2 arm stopped at 34 items — incomplete, not quotable. |
| `ocr` one-offs | 6 | `fix_reference_and_check`, `inspect_subset`, `rerun_tesseract`, `sample_references`, `show_ref`, `smoke_qwen3vl`: single-purpose fixes and prints, superseded by the Tier-2 equivalents. |
| `eval/supervise.py` | 1 | Watchdog for a run in progress. Ops, not method. |
| `pipeline/*` checks | 16 | `check_129`, `check_dupes`, `check_kind_change`, `find_blank_images`, `find_maria_figures`, `show_maria_cells`, `show_nuha_missing`, `show_repairs`, `size_label_audit`, `audit_descriptor`, `classify_fixes`, `diagnose`, `current_numbers`, `make_problem_report`, `verify_129`, `__init__.py`: one-off triage of specific broken rows, all resolved. |
| `formats` helpers | 2 | `pick_samples.py`, `sizes.py`: convenience prints. |
| `issue-showcase/` | 3 | Unrelated: builds a video from GitHub issue screenshots. |
| `research_prelearning/` | 2 | Unrelated track: colloquial tutorial synthesis, different phase and different task. |
| `dataset/`, `nctb_bangla/` | — | Inputs, not code. 1.3 GB of source PDFs and extracted images. |

---

## What a supervisor cannot do with this yet (say this before she asks)

1. **There is no README.** No install, no entry point, no data dictionary. This
   file is the closest thing.
2. **No `requirements.txt`.** Dependencies are real but implicit: `pymupdf`,
   `openpyxl`, `playwright`, `pytesseract`, `pillow`, `google-genai`, `numpy`,
   plus a local llama.cpp server and Tesseract 5 with the `ben` pack.
3. **Every path is absolute and machine-specific** (`C:\Users\YourName\...`,
   `D:\llms\...`). Nothing runs on another machine without a path pass.
4. **Keys come from `secrets_loader.py`**, which expects the author's key file.
   Gemini is quota-limited; the OCR and MCQ arms were re-run locally for that reason.
5. **The data is large.** Hand over code + `pipeline/out/master.json` +
   `formats/manifest.json` + `eval/` and `ocr/` JSONs; the 222 MB of rendered
   images regenerate from `build_formats.py` in minutes.

## Suggested hand-over bundle

```
pipeline/ normalise.py merge.py verify.py classify_legibility.py
          add_figure_overrides.py confirm_fixes.py scan_images.py
          draw_audit_sample.py record_audit.py out/master.json
formats/  build_formats.py verify_formats.py check_option_integrity.py
          test_interleave.py manifest.json README.md
eval/     pilot_format.py extract_answer.py sanity_gates.py analyse_pilot.py
          measure_g5.py test_extract.py capability_ladder.py
          EVAL_RUBRIC.md RUN_qwen3.5-4b.md *.json
ocr/      the 39 OCR scripts (Tier 1 + Tier 2) + *.json + *.md (no PNG renders)
root      BASELINE.md SPEC.md SPEC_SECONDARY_ANALYSES.md paper_text.txt
```

Reproducibility is *demonstrated* for the dataset and format stages (`verify.py`
asserts byte-identical re-runs, `verify_formats.py` asserts no leak). It is
*described* for the model stages: temp 0, fixed seeds, pinned llama.cpp flags,
and every run card states n and extraction rate. That distinction should be
stated plainly rather than implied.
