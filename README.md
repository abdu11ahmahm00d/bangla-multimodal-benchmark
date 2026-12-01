# Bangla Multimodal Benchmark

A Bangla reproduction of VMMU's four-format ablation, built on 1,551 four-option questions drawn from NCTB Class 9-10 textbook figures.

![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![Language](https://img.shields.io/badge/Language-Bangla-1f6feb)
![Status](https://img.shields.io/badge/Status-work%20in%20progress-orange)
![License](https://img.shields.io/badge/License-none-lightgrey)

**Status:** work in progress, unpublished. The OCR comparison is complete; the canonical table is `ocr/OCR_TABLE.md`, with n=136 for every system. The four-format ablation, which is the project's main claim, has not been run. The MCQ pilot (n=200) exists but is secondary. No manuscript is included.

![The four question formats](assets/fig2_formats.png)

*The four question representations inherited from VMMU. (A) text only, (B) question text with the figure baked into the image, (C) question text and the figure as separate inputs, (D) question text and figure composited into one image.*

## What this is

VMMU is a Vietnamese multimodal reasoning benchmark that asks whether a vision language model reads a diagram better when the question arrives as text or inside the image. This repository rebuilds that experiment for Bangla.

The corpus is 1,551 four-option multiple-choice questions over 401 figures from the NCTB Class 9-10 textbooks. The questions were written in Bangla by student annotators from the figures, not translated from an English benchmark. Subject split: Biology 592, Chemistry 577, Physics 343, Bangladesh and Global Studies 39. Answer key: A 468, B 564, C 352, D 167. Figures carry 3.87 questions on average, with a maximum of 20.

The project's stated contribution, recorded in `SPEC.md`, is to be the first Bangla benchmark to run VMMU's four-format ablation. That ablation is not yet run, so the contribution is currently a plan rather than a result. What is finished is the diagnostic VMMU used to motivate the ablation: the OCR experiment. Its finding is that Bengali is not the obstacle. The figure is.

## Key results

OCR on 136 textbook figures, scored against the figure-only reference, which is the benchmark's real question. Every system ran all 136; nothing is extrapolated.

| System | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash** | 136 | figure crop | 76.6 | **74.0** | **37.8** | **20.6** | **54.1** | **57.2** | **55.6** | **60.2** |
| Qwen3-VL-8B | 136 | figure crop | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| Qwen3.5-4B | 136 | figure crop | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| Gemma-4-E4B | 136 | figure crop | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| Gemini 3.1 Flash Lite | 136 | page (D) | **90.4** | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| Nanonets-OCR2-3B | 136 | figure crop | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| Tesseract `ben+eng` (figure) | 136 | figure crop | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| RapidOCR | 136 | figure crop | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| LFM3-VL-2B | 136 | figure crop | 28.6 | 26.3 | 114.1 | 50.3 | 134.9 | 12.9 | 9.8 | 15.3 |
| dots.ocr | 136 | page (D) | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| Tesseract `ben+eng` (page) | 136 | page (D) | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |
| OvisOCR2 | 136 | figure crop | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |

Canonical eight-metric table: `ocr/OCR_TABLE.md`. New sessions read `AGENTS.md` first.
Numbers under `stale/` are void.

**The ranking flips with the reference, and that flip is the result.** Measured per region, dots.ocr and Tesseract reproduce the whole page (90.1% question-token recall, 30.9% figure-token recall, 3.8 of 4 option labels found), while the original four local VLM rows read the figure (5.5% question-token recall, 64.6% figure-token recall, 1.1 of 4 option labels) — and those rows were fed the **bare figure crop**, not the page, so the absent question text is an input condition, not a model choice. On page input the same model recovers 92.7% of the question. Scored against the full page instead, dots.ocr leads at F1 74.0 and the page-render Tesseract reaches 62.2, while the figure-only systems fall to F1 7.4 to 29.8 because roughly 60% of the reference is page text they never transcribe. Neither table is the correct one in isolation: they are two different tasks. The earlier claim that a general VLM beats a dedicated OCR specialist was an artefact of scoring page output against a figure-only reference and is withdrawn; the post-mortem is archived at `Archive/13-reference-artefact.md`, and the evaluation baseline is `BASELINE.md`.

Three further results:

- **Classical OCR fails on geometry, not on script.** Tesseract on plain Bangla prose at 300 DPI reaches BLEU 88.81, token-F1 94.47 and WER 8.78. VMMU's five frontier VLMs on Vietnamese prose reach 89.01, 94.30 and 9.33. The Bengali model is fine; scattered diagram labels are not.
- **RapidOCR has no Bengali capability.** It recovers 70.2% of Latin words and 0 of 1,478 Bangla words. It is retained as the script-coverage control, not as a contender.
- **A pre-registered prediction was falsified.** Nanonets-OCR2-3B, a Qwen2.5-VL-derived specialist, was predicted to beat dots.ocr on Bangla. It emits document markup in 41 of 136 outputs and corrupts Bangla orthography (`শ্বাস গ্রহণ` becomes `শুশুস গ্রহণ`). It is reported as a negative result.

**Protocol:** 136 questions on 136 distinct figures, seed 20261005, stratified by visual type with a floor of 8 and subject allocation 52/51/30/3. References were transcribed from the figure alone, then verified by eye: 113 ok, 13 partial, 4 exclude, 3 unreadable, 3 missing, leaving 126 scoreable. The 136-reference basis is primary; the 126 verified-clean subset moves recall by 0.8 to 1.0 points and is a robustness check. Metrics are computed on Unicode grapheme clusters, not codepoints, because a Bangla conjunct is two or three codepoints. No seed-variance study of the metric is reported, and no row is padded.

## Repository layout

```
pipeline/            ingest, dedupe, quarantine; out/master.json holds the 1,551 rows
formats/             the four renders; text_only is tracked, the two image formats regenerate
ocr/                 OCR harness, metrics, references, stored hypotheses, canonical table
eval/                MCQ pilot harness (secondary), rubric, sanity gates
bangla_audit/        audit verdicts and problem-row reports
research notes/      per-system reports and post-mortems
docs/                handoff and methodology notes
papers/              nine related papers; PDFs excluded, NOTES.md kept
SPEC.md              work specification, all sections closed except deferred RIBES items
PROJECT_LOG.md       dated log of decisions and corrections
```

The repository root also holds one-off scripts from earlier phases (`download_*.py`, `vlm_*.py`, `generate_formats*.py`). The maintained entry points are the ones above; `formats/build_formats.py` supersedes the `generate_formats*` family.

The 136 figures used by the OCR benchmark are bundled in `data/ocr136/` with SHA-256 hashes, so a clone can run and score that benchmark on a new model; see `REPRODUCE.md`. The wider textbook-figure collection, the VMMU corpus, the model weights and the rendered image formats are not shipped. The figures and the corpus belong to the NCTB and the VMMU authors; the weights are re-downloadable; the renders regenerate from `formats/build_formats.py`.

## Install

Python 3.11, Tesseract OCR with `ben.traineddata` and `eng.traineddata`, and a Chromium build for Bangla text shaping.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux or macOS
source .venv/bin/activate

pip install openpyxl playwright pytesseract regex sacrebleu
python -m playwright install chromium
```

The scripts call `C:\Program Files\Tesseract-OCR\tesseract.exe` by default; edit that path if Tesseract is installed elsewhere. Rendering goes through Chromium because PIL and PyMuPDF do not shape Bangla conjuncts. The closed-model path reads a Gemini API key from a file outside the repository through `secrets_loader.py`; no credential is stored here.

Local VLMs run through a `llama-server` binary with GGUF weights that are not part of this repository. The launch line, the context-size rule, the harness variables and the run protocol are in `BASELINE.md` §7.

## Reproduce

**To run the 136-figure OCR benchmark with a new model, start at `REPRODUCE.md`.** The
bundled figures, hashes and portable paths are described there.

**Stage 1, the canonical table.** `ocr/OCR_TABLE.md` is the canonical record: n=136 for every system. It is the table to read and quote; do not rebuild it from older stored hypotheses.

**Stage 2, regenerate the four-format renders.** Needs the textbook figures under `collected bangla data/`, which are not shipped.

```bash
python formats\build_formats.py
```

**Stage 3, run and score one local model.** Needs the GGUF weights and a running `llama-server` on port 8085.

```bash
$env:VLM_MODEL='qwen3vl-8b'; $env:VLM_OUT='qwen3vl-8b'; $env:OCR_REF='figure'
python -X utf8 -u ocr\vlm_ocr_local.py
python -X utf8 ocr\score_vlm_ocr.py
```

The runner is resumable and skips completed IDs. `score_vlm_ocr.py` reads the model from `VLM_OUT`, not from a positional argument.

Stages 2 and 3 were not run here: the figures and the model weights are not in this repository, and no `llama-server` is running here.

## Citation

```bibtex
@misc{mahmood2026bangla,
  title  = {Bangla Multimodal Benchmark},
  author = {Mahmood, Abdullah},
  year   = {2026},
  note   = {Work in progress, Daffodil International University}
}
```

## License

No LICENSE file is included. The code is published here for review and reproduction of the OCR comparison. The NCTB Class 9-10 figures, the VMMU corpus and the related papers remain under their original rights and are not redistributed.

## Acknowledgements

The question set was written by five student annotators from NCTB Class 9-10 sources. The study reproduces VMMU and anchors its OCR numbers to IndicVisionBench.
