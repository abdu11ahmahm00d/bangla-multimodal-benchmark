# 02 — dots.ocr (rednote-hilab)

Dedicated open-weight OCR specialist, 3B, run locally through llama.cpp CUDA. The primary
contender of the OCR experiment.

## Setup

Weights: `D:\llms\vision\dots-ocr\dots-ocr-Q4_K_M.gguf` (1,066 MB)
Vision projector: `D:\llms\vision\dots-ocr\mmproj-dots-ocr-Q8_0.gguf` (1,282 MB)

```
llama-server -m dots-ocr-Q4_K_M.gguf --mmproj mmproj-dots-ocr-Q8_0.gguf \
  -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 32768 -n 4096 -np 1 \
  --jinja --temp 0 --host 127.0.0.1 --port 8083
```

- `-ngl 99` — all layers on GPU
- `-fa on` — flash attention
- `-ctk q8_0 -ctv q8_0` — quantised KV cache, the decisive memory lever on 8 GB
- `--temp 0` — deterministic, required for a benchmark
- `-c 32768` — raised from 8192 during the run, see "context overflow" below

VRAM at load: ~4,975 MiB of 8,192 (61%).

## The prompt-format discovery

This was the single most important operational finding of the project.

**dots.ocr declines free-form instructions.** Given a natural transcription prompt
("Transcribe all text visible in this image, exactly as printed. Include the question text,
the four answer options with their ক/খ/গ/ঘ labels…"), it returned:

```
completion_tokens: 2   → empty content
```

on **21 of 136 figures**, in 0.2–0.9 s, with no error and no exception.

It was not a context-limit problem. Restarting at 32k context changed nothing. Inspecting the
raw response revealed the model emits two tokens and stops — a *decline*, not a failure.

Its documented OCR-mode instruction works:

```
Use OCR mode to extract the text from the image.
```

→ 1,180+ completion tokens on the same images.

Switching the prompt moved CER-bag from **72.8 to 63.5**.

**The entire set was re-run under the single documented prompt.** Patching only the 21
failures would have produced a mixed aggregate, which is meaningless — two prompts, two
distributions, one number.

**Generalised lesson, encountered three times in this project: an empty model response is a
prompt-distribution mismatch by default.** Check `completion_tokens`. ≤2 means decline.

## Context overflow: a false lead worth recording

The first hypothesis for the 21 blanks was image tokens exceeding `n_ctx 8192` alongside
`max_tokens 2048`. Acting on that, the server was restarted at `-c 32768` and the blanks
persisted. The hypothesis was wrong and cost a restart. Measurement (`completion_tokens == 2`)
should have come before the fix, not after.

## Result — all 136, input-matched

Both systems read the same Integrated-MM renders, same reference builder.

| system | n | recall | token-F1 | CER-seq | CER-bag | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| **dots.ocr** | 136 | **62.1** | **64.4** | 60.1 | **24.5** | **54.1** | 34.0 | **36.6** | **45.5** |
| Tesseract | 136 | 58.5 | 59.4 | **49.7** | 25.6 | 61.2 | **34.2** | 19.4 | 34.9 |
| degeneracy | | | | | | | | ok 136 / empty 0 / runaway 0 | |

Verified-clean subset (n=126): recall 56.1, F1 58.5, CER-seq 62.6, ANLS-W 35.1.

## The dissociation

dots.ocr **wins on words, loses on characters**:

| metric | winner | margin |
|---|---|---|
| recall | dots | +3.6 |
| token-F1 | dots | +5.0 |
| WER | dots | −7.1 |
| **ANLS-W** | **dots** | **+17.2 (nearly double)** |
| CER-seq | Tesseract | −10.4 |
| CER-bag | ~tie | −0.9 |

dots.ocr recovers more whole words but scrambles characters inside them, so it loses on
grapheme edit distance while winning on word-level error.

**ANLS-W is the sharpest separator in the whole experiment** (36.6 vs 19.4). ANLS zeroes any
score below 0.5 normalised similarity, so total misses count as zero — and total misses are
most of what separates these two systems on hard figures. Worth arguing for in the paper as
the most discriminative single number.

## Input matching flipped the CER ranking

Before the Section-2 re-run, Tesseract was reading the smaller bare source figure while dots
read the render. That produced:

| | Tesseract | dots.ocr | diff |
|---|---|---|---|
| mismatched inputs | 81.8 | 60.1 | **+21.7 for dots** |
| matched inputs | 49.7 | 60.1 | **−10.4 for dots** |

The confound-removal signature is textbook: figures differing by >20 CER points fell from
**117 (86%) to 39 (29%)**. Matching inputs made the systems look similar, which is what
removing a handicap should do.

## Speed

10.6 s mean, 9.0 s median, 51.1 s max per figure. Full 136 in ~24 minutes.

This is why dots.ocr replaced Qwen3-VL-8B as the primary run: **Qwen managed 10 figures in
~90 minutes; dots cleared all 136 in 24.**

## What worked

- The documented OCR-mode prompt.
- Quantised KV cache, which made 32k context fit in 8 GB alongside a 1.28 GB projector.
- `--temp 0` for reproducibility.
- Checking `completion_tokens` rather than guessing at the cause of empty output.

## What went wrong

- Free-form prompt → 21 empty hypotheses, initially misdiagnosed as context overflow.
- Mixed-prompt aggregate briefly on the table (inferred, corrected, re-run in full).
- Left the server running after the run, holding VRAM. Bad hygiene; now torn down.

## Reproduce

```
powershell D:\llms\scripts\start-dots-ocr-8083.ps1
python ocr/dots_ocr.py 30      # resumable, per-figure checkpoint, 210s internal budget
python ocr/_power4.py          # input-matched paired scoring
```