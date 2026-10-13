# 06 — Shared infrastructure

Everything that applies to every model, so it is written once here rather than repeated five
times.

## Hardware

| | |
|---|---|
| GPU | GTX 1080, **8,192 MiB**, driver 582.28 |
| CPU | i7-7700HQ, 4C/8T |
| RAM | 32 GB |
| Python `torch` | **2.13.0+cpu** — `torch.version.cuda is None` |

**`torch` being CPU-only makes it look like there is no GPU. There is.** llama.cpp's CUDA
build uses it without Python. Two consequences:

- never conclude "no GPU" from a Python CUDA binding;
- one large model at a time on 8 GB. The user's launcher scripts enforce this:
  *"One big model at a time on 8GB VRAM: stop vision servers first if loading a 7-8B model."*

## Standard llama-server flags on this machine

Sourced from `D:\llms\scripts\start-*.ps1`, which already encoded the working combination:

```
-ngl 99            all layers on GPU
-fa on             flash attention
-ctk q8_0 -ctv q8_0   quantised KV cache -- the decisive memory lever
--cache-prompt
--jinja            required for correct VLM chat templates
--temp 0           benchmark determinism
-np 1              single slot
```

Add `--mmproj <file>` for any vision model.

Per-model VRAM at load: dots.ocr 4,975 MiB · OvisOCR2 ~1,000 MiB · Qwen3-VL-8B 7,947 MiB (97%).

## Running a long job without losing it

The failure mode that cost the most time, in order of severity:

**1. Output buffering looks like a hang.** `python … | Select-Object -Last N` buffers the whole
stream and emits only at the end. A 40-minute run is a blank terminal for 40 minutes, which
reads as frozen — and gets aborted. Use `python -u` and poll with short separate calls. Never
pipe a long-running command through a stream filter.

**2. Checkpoint every item.** Saving every 10 lost everything on each crash. Per-figure
checkpointing cost nothing and survived a real power cut with zero loss.

**3. Detached children die with the spawning shell.** `Start-Process` with redirected output was
killed within ~60 s, repeatedly, with empty logs, because a hard kill skips Python's flush.
Prefer bounded synchronous batches: an internal `BUDGET` (210 s) inside the script so it exits
cleanly under a 300 s harness cap instead of dying mid-item.

**4. Tidy up.** Servers hold VRAM after a run finishes. Teardown must be part of the procedure,
not an afterthought — this was flagged and is now standing practice.

## Prompt formats are not interchangeable

| model | works with | fails with |
|---|---|---|
| dots.ocr | `Use OCR mode to extract the text from the image.` | free-form → `completion_tokens: 2`, empty |
| OvisOCR2 | any wording, but emits structure | — loops on figure labels regardless |

**Rule: an empty response is a prompt-distribution mismatch until proven otherwise.** Check
`completion_tokens` first. Two tokens = a decline. Reached three times in this project.

Never mix prompts within one experiment. Patch-and-continue produces an aggregate over two
distributions, which is meaningless — dots.ocr's full set was re-run under a single prompt.

## Metric suite (`ocr/metrics.py`)

All operate on normalised text, and **all character-level work uses `regex \X` grapheme
clusters, not codepoints.** Bengali conjuncts are 2–3 codepoints for one visible grapheme, so
codepoint counting charges a system for writing the same conjunct differently.

Normalisation: NFC · nukta forms → composed · zero-width chars removed · Bangla digits → ASCII
· sub/superscripts → ASCII · dashes unified · whitespace collapsed.

| metric | note |
|---|---|
| BLEU | sacrebleu, corpus mode |
| token-F1 | bag-of-words, multiset match |
| **CER-bag** | order-**insensitive** grapheme error rate — the primary figure measure |
| CER-seq | order-sensitive Levenshtein over graphemes |
| WER | word-level Levenshtein |
| **ANLS-W / ANLS-C** | OCRBench-v2 protocol, threshold 0.5; sharpest separator here |
| `classify_hypothesis` | ok / empty / runaway |

**Order-insensitive CER is correct for diagrams.** Labels scattered around a drawing have no
true reading order, so charging a system for emitting the same glyphs in a different sequence
measures layout, not recognition. Both are reported.

### Degeneracy accounting

A degenerate output is a *different outcome* from a poor reading and must be counted, not
averaged in. Motivated by IndicVisionBench reporting LLaMA-4's repetition-to-max-length as its
own statistic, and by dots.ocr's 21 empty responses.

`empty` = completion_tokens ≤ 2 or whitespace only.
`runaway` = a 5-gram repeats ≥ 6 times past 50 words, **or** `finish_reason == length`.

**Bug worth remembering:** the runaway branch is gated on `max_tokens_hit` and the first scoring
path never passed it, so the detector silently reported **0% degeneracy** for dots.ocr and
Tesseract. It never fired until OvisOCR2, where the true rate was 62%. A metric gated behind a
flag defaults to reporting zero, and zero looks like success. Both earlier systems were
re-checked unconditionally: 136/136 clean each.

## Reference construction and verification

Reference = question text + four options + Gemini transcription of the figure. Built with an
image-only prompt so the reference cannot be reconstructed from context.

**All 136 verified by eye**, dense diagrams first:

| verdict | n | share |
|---|---|---|
| ok | 113 | 83.1% |
| partial | 13 | 9.6% |
| exclude (no embedded text) | 4 | 2.9% |
| unreadable | 3 | 2.2% |
| missing-ref | 3 | 2.2% |

126 scoreable. Four defect classes: reference **inference** on an illegible plaque (worse than
omission — it invents content), truncation, header mismatch, single-token slips.

A reference records what is **printed**, not what is correct: the textbook's own misspelling
`Cholorine` was transcribed faithfully and marked ok, while a spurious `র` in `অলিন্দ্র` was
penalised.

Restricting to verified-clean figures moved recall by 0.8–1.0 points and the paired CER
difference by 1.5, same direction. **The ranking and magnitudes held**, so the upper-bound
caveat was conservative and never load-bearing.

## Sample design

136 questions = 8.8% of 1,551, stratified by `visual_type` with a floor of 8, touching **136
distinct figures — one question per figure, verified**. Subjects mirror the collection
(52/51/30/3 → Bio 38.2 / Chem 37.5 / Phys 22.1 / BGS 2.2%).

Stratification is a declared deviation: VMMU did not stratify. It guarantees circuits (1.0% of
figures) and flowcharts (0.5%) are present, which is where the sharpest failures sit.

Justification is intrinsic, not comparative — no number depends on "because VMMU did X":

| n | separates the systems |
|---|---|
| 20 | 58% of resamples |
| 40 | 84% |
| 60 | 92% |
| **90** | **100%** |
| 136 | 100% |

Paired comparison: systems differ by >20 CER points on 87% of figures; paired difference with a
figure-level cluster bootstrap excludes zero. Full reasoning in `ocr/SAMPLE_DEFENSE.md`.

## Prior art located during this work

Nine papers in `papers/`, notes in `papers/NOTES.md`. Two facts changed the plan:

- **ChitroJera** (ECML PKDD 2025) Table 1 and **BanglaVerse** both document that every prior
  Bangla VQA dataset is **translated from English** VQA/CLEVR, is binary or WH, and is never
  4-option MCQ. The four-format ablation is genuinely unclaimed — that is the contribution.
- **IndicVisionBench-OCR** gives a same-script, same-metric Bengali baseline (876 images,
  10 Indic languages): Gemma-3 42.15 WER / 24.41 CER, LLaMA-4 31.52 / 13.21, GPT-4o
  55.51 / 32.68. Our figures are harder (scattered diagram labels vs clean scans), and the
  gap cannot be apportioned without a Vietnamese figure control.