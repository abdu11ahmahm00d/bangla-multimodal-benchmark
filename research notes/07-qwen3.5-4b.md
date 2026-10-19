# 07 — qwen3.5-4b-hauhaucs (local, complete 126/126)

General 4B vision-language model. **Best bagCER in the entire experiment**, and the model that
made the "general VLM beats OCR specialist" claim visible in the first place.

## Setup

Weights: `D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf` (2,582 MB)
Projector: `D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf` (644 MB)

```
llama-server -m qwen3.5-4b-hauhaucs-Q4_K_M.gguf --mmproj mmproj-qwen3.5-4b-BF16.gguf \
  -ngl 99 --host 127.0.0.1 --port 8085 -c 4096 --jinja --flash-attn on
```

Total 3,226 MB — the only local model that leaves comfortable headroom on the 8 GB card.

## Result — 126 verified-clean figures, ok-only

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C | runaway |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen3vl-8b | 126 | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** | 9 (7.1%) |
| **qwen3.5-4b** | 126 | 57.9 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 | 8 (6.3%) |
| gemma-4-e4b | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 | 0 |

Including degenerate outputs: F1 59.0, CER-seq 155.9, bagCER 22.7, WER 177.8, BLEU 42.0,
ANLS-W 42.7, ANLS-C 51.7.

By visual type (F1, all): table 85.9 · graph 74.6 · formula 65.5 · flowchart 59.3 ·
circuit 54.8 · diagram 52.6 · **photo 30.1**.
By subject (F1, all): BGS 100.0 · Chemistry 78.4 · Physics 64.2 · **Biology 35.7**.

## The result that made the headline

Against dots.ocr on character-level measures, this model wins on every one:

| metric | qwen3.5-4b | dots.ocr | margin |
|---|---|---|---|
| CER-seq | **49.1** | 60.1 | −11.0 |
| bagCER | **19.6** | 24.5 | −4.9 |
| BLEU | **44.8** | 34.0 | +10.8 |
| ANLS-W | **45.6** | 36.6 | +9.0 |
| ANLS-C | **55.2** | 45.5 | +9.7 |
| F1 | 62.9 | **64.4** | −1.5 |

**A general-purpose 4B VLM outperforms a dedicated 3B OCR specialist on Bangla textbook
figures.** The specialist is not earning its place on this workload. Ties/loses only on
word-count F1 and WER.

## bagCER is the metric that picks a different winner

This model has the **best bagCER in the whole experiment — 19.6** — beating even the 8B
(21.8). bagCER is the order-*insensitive* multiset grapheme error rate, and it is the primary
figure-OCR measure in `06-shared-infrastructure.md`, on the argument that diagram labels have
no true reading order. So the smaller model is genuinely better at the task the metric was
designed for, while the 8B is better on every order-sensitive measure.

Worth stating honestly in the paper rather than picking the flattering column: **size helps
ordering, not recognition.**

## Reliability caveat: 8 runaways / 126 (6.3%)

Detected by `classify_hypothesis` on content, not behind the `max_tokens_hit` flag — the bug
that once reported 0% degeneracy for dots.ocr and Tesseract. Long generations on dense tables
are the cause.

## Speed

Complete 126 comfortably in a single bounded chunk. Long tail on tables, same as every other
VLM here.

## What worked

- Small enough to leave VRAM headroom — no context compromises forced.
- Non-thinking by default, so no `enable_thinking` trap.
- Per-figure checkpointing; resumable.

## What went wrong

- Ran once in the background and died silently at figure 9 (empty stderr, server `cancel
  task`). Not a model fault. Resumed cleanly in the foreground.
- Was initially mis-scored because `score_vlm_ocr.py` was handed the model name as a
  positional argument, which is silently ignored — it re-scored this model under qwen's name.

## Reproduce

See `06-shared-infrastructure.md` §"End-to-end recipe". Set `VLM_MODEL`/`VLM_OUT` to
`qwen3.5-4b-hauhaucs` and point the server at the two files above.