# 09 — Qwen3-VL-4B-Thinking (local, **negative result**, n=4)

A 4B model in *thinking* mode. Fails on this task in a way that is categorically different
from a low score, and is worth documenting because **VMMU's thinking-versus-non-thinking axis is
otherwise untestable on this hardware.**

## Setup

Weights: `D:\llms\vision\qwen3vl-4b-thinking\qwen3vl-4b-thinking-Q4_K_M.gguf` (2,382 MB)
Projector: `D:\llms\vision\qwen3vl-4b-thinking\mmproj-qwen3vl-4b-thinking-Q8_0.gguf` (433 MB)

Total 2,815 MB — comfortably within the 8 GB card, so this is not a memory failure.

## Result — n=4, only 2 usable

| system | n | recall | F1 | bagCER |
|---|---|---|---|---|
| **qwen3vl-4b-thinking** | 4 | 25.0% | 25.0 | 71.2 |

| | qwen3.5-4b (non-thinking, same family) | qwen3vl-4b-thinking |
|---|---|---|
| figures with usable output | 126 | **2** |
| degenerate on dense figures | 0 | **2 of 2 attempted** |

## The failure mode: the budget is consumed and nothing comes out

On dense figures the model reasons until it exhausts whatever output budget it is given and
returns **empty content**:

| budget tried | figures | outcome |
|---|---|---|
| 4096 | `BGS_de095fb7`, `BIO_0554c672` | empty, 42 s / 126 s |
| 8000 | same | empty |
| 2000 | same | empty, 74.2 s / 126.1 s |

The output is empty **regardless of budget**, so the budget was never the variable. The two
figures it *did* answer were trivial enough that thinking terminated on its own — 291 tokens
in 7.0 s and 1019 tokens in 23.3 s, against 100 s+ returning nothing on everything else.

**Control: the non-thinking sibling transcribes `BIO_0554c672` in 5.1 s with 130 tokens.**
Same figure, same family, same card. Thinking is the entire difference.

## Why this still matters

VMMU found that *thinking* models substantially outperform non-thinking ones on Vietnamese
multimodal reasoning — o3 and Gemini 3 Pro far ahead. That contrast is the backbone of their
argument about reasoning versus perception. This run suggests **the contrast does not transfer
to transcription**: thinking is not a free upgrade, and on a pure OCR task it is actively
harmful, because the reasoning budget is spent on the image and nothing is left to emit.

Two consequences worth taking to the paper:

1. Thinking models should not be included in an OCR comparison without checking for
   `finish_reason: length` and empty content first. Naively they look like the strongest models.
2. The VMMU thinking-axis result and this one are reconcilable: reasoning helps when the task
   *is* reasoning, and hurts when the task is transcription and thinking crowds out the answer.

## The trap this shares with Gemma

An empty response with `finish_reason: length` is **not** diagnostic of a broken model. In
`08-gemma-4-e4b.md`, the identical symptom came from an omitted `enable_thinking: false` and a
perfectly healthy model. **Always check the flag before concluding a model fails.**

## Was it worth finishing?

No. Thinking models have now failed on this task twice, `qwen3vl-4b-thinking` among them, and
the categorical pattern is already established on the two densest figures. Re-running the
remaining 122 would cost roughly 3.7 hours to obtain mostly empty returns. Recorded as a
documented negative rather than a score.

## What worked

- Per-figure checkpointing and resumability meant even a negative result is cheap to reach.

## What went wrong

- Originally diagnosed as a token-budget problem and "fixed" by raising the budget twice. The
  arithmetic was available the whole time: two figures at 7 s and 23 s made a 200 s+/figure
  regime implausible, and that should have been checked before touching the budget.
- Spent time on duplicate-`llama-server` theories that were real but secondary — a clean single
  server answers in 5.6 s.

## Reproduce

Archived result: `ocr/_archived_qwen3vl-4b-thinking_ocr.json`. Deliberately not re-run.