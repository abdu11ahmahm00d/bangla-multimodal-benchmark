# 08 — Gemma-4-E4B-IT (local, complete 125/126)

Instruction-tuned 4B vision-language model. **Fastest system in the experiment by a wide
margin, and the weakest of the three local VLMs.** A clean speed-versus-accuracy result.

## Setup

Weights: `D:\llms\vision\gemma-4-e4b\gemma-4-E4B-it-Q4_K_M.gguf` (4,747 MB)
Projector: `D:\llms\vision\gemma-4-e4b\mmproj-gemma-4-E4B-F16.gguf` (944 MB)

```
llama-server -m gemma-4-E4B-it-Q4_K_M.gguf --mmproj mmproj-gemma-4-E4B-F16.gguf \
  -ngl 99 --host 127.0.0.1 --port 8085 -c 4096 --jinja --flash-attn on
```

Total 5,691 MB. **Requires a near-empty GPU** — stop the `embeddinggemma-2` server on port
8081 first, it holds ~2 GB.

> **Weights deleted 2026-10-19** along with dots.ocr and OvisOCR2, reclaiming 8.5 GB. All
> results survive in git (`ocr/gemma-4-e4b_ocr.json`, `ocr/gemma-4-e4b_scores.json`).

## THE TRAP — `enable_thinking: false` is mandatory

Given a probe that omitted `chat_template_kwargs`, gemma defaulted to **thinking-on**, burned
the entire 400-token budget inside the thinking channel, and returned:

```
finish_reason: length
content: ''
```

**This is indistinguishable from the qwen3vl-4b-thinking negative result in §09** — same empty
string, same finish reason — but the conclusion is the *opposite*. One model is genuinely
broken on this task; the other just needed the flag. Do not report a model as broken until the
flag is confirmed.

The harness sets it correctly from `VLM_THINKING` (default `off`). Ad-hoc probes are where it
gets forgotten.

## Result — 125 verified-clean figures, ok-only

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C | runaway |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen3vl-8b | 126 | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** | 9 |
| qwen3.5-4b | 126 | 57.9 | **62.9** | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 | 8 |
| **gemma-4-e4b** | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 | **0** |

Including degenerate outputs: F1 51.2, CER-seq 315.7, bagCER 31.1, WER 197.1, BLEU 31.2,
ANLS-W 31.3, ANLS-C 38.4.

By visual type (F1, all): table 75.5 · formula 67.1 · graph 57.8 · flowchart 50.5 ·
diagram 44.9 · **circuit 21.4** · **photo 18.6**.
By subject (F1, all): BGS 100.0 · Biology 37.5 · Chemistry 63.2 · Physics 52.6.

## The one degenerate failure, verified by eye

`PHYS_04c29525` returns `ct=1, finish=stop` with empty content. The initial suspicion was a
reference defect — the thumbnail reads as `গ্যাস` while the reference says `পাম্প`.

**It was not.** At 5× zoom the label is unambiguously `পাম্প`, which qwen3.5-4b transcribes
exactly. So the reference is correct and this is a genuine gemma failure on a figure carrying a
single word label.

The harness never checkpoints empties, so gemma scores **n=125, not 126**. A degenerate figure
silently drops out of the denominator rather than counting as zero — worth knowing when
comparing denominators.

## Speed — the fastest by a wide margin

**56 remaining figures in ~3 minutes**, 0.6–9.5 s per figure. For comparison qwen3vl-8b
averaged roughly an order of magnitude slower per figure on the same figures. A full 126 would
be under seven minutes.

That speed buys nothing in accuracy: F1 54.4 against 67.5 for the 8B, ANLS-C 41.0 against 62.3.
**Gemma is the only local model with zero runaways**, which is its one genuine reliability
advantage.

## What worked

- Fast. Drastically so.
- No degeneracy across 125 figures.
- Resumed cleanly from a power-cut checkpoint at 70/126 with zero loss — per-figure
  checkpointing again earning its keep.

## What went wrong

- The `enable_thinking` probe. Nearly produced a false "this model is broken" conclusion.
- An initial misread of a low-resolution thumbnail suggested the *reference* was defective when
  the *model* was. Zoom before believing a thumbnail.
- Ran out of VRAM headroom at 5,691 MB until the port-8081 embedding server was stopped.

## Reproduce

```powershell
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  Where-Object { $_.CommandLine -match '8081' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
# then per 06-shared-infrastructure.md, with VLM_THINKING='off' set explicitly
```