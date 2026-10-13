# 05 — Qwen3-VL-8B-Instruct (local, abandoned mid-run)

Correct vision, unusable throughput. Ran 10 of 136 figures over roughly 90 minutes before being
abandoned in favour of dots.ocr.

## Setup

```
llama-server -m qwen3vl-8b-Q4_K_M.gguf --mmproj mmproj-qwen3vl-8b-F16.gguf \
  -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 2048 -np 1 \
  --jinja --temp 0 --port 8082
```

Weights 4,795 MB, projector 1,105 MB. **97% VRAM utilisation — 7,947 of 8,192 MiB, leaving
113 MiB free.** The first model in the project to genuinely fill the card.

## It reads Bangla correctly

Smoke test on a Bangla chemistry figure transcribed character-for-character, conjuncts intact:

```
ΔH = উৎপাদসমূহের মোট অভ্যন্তরীণ শক্তি (H₂) – বিক্রিয়কসমূহের মোট অভ্যন্তরীণ শক্তি (H₁)
```

Capacity was never the problem.

## Preliminary numbers (n=10)

| system | recall | token-F1 | CER-seq | WER | BLEU |
|---|---|---|---|---|---|
| Qwen3-VL-8B | 69.4% | 66.0 | 36.0 | 50.5 | 40.8 |
| Tesseract, same 10 | 54.1% | 56.4 | 60.5 | 71.0 | 29.8 |

Those ten were a random subsample and a *harder-than-average* one — Tesseract's CER there
(60.5) is well above its 55.0 over all 136. **Do not quote this as a Qwen result.**

## Why it was abandoned

| | Qwen3-VL-8B | dots.ocr |
|---|---|---|
| mean s/figure | 36.6 | **10.6** |
| median | 31.5 | **9.0** |
| max | 60.9 | 51.1 |
| figures completed | 10 in ~90 min | **136 in ~24 min** |

Four figures dominated the cost: `BIO_09eaa46d` 61 s (the 40-row food-calorie table),
`BIO_066a2b17` 51 s (nutritional requirement table), `BIO_0554c672` 42 s, `BIO_063c0779` 34 s.
**Tables are the killer** — the densest references generate the longest outputs.

At 36.6 s/figure, 136 figures is ~83 minutes; the 10 completed in the window available had run
against a background process that kept dying. Completing the set was not worth it when a
specialist does the same job 3.5× faster and better.

## The infrastructure failure, which cost more than the model

Three separate problems, all mine:

**1. Output buffering presented as a hang.** `python … | Select-Object -Last 14` buffers the
whole stream and prints only at completion. A 40-minute run showed a blank terminal for 40
minutes, which is indistinguishable from a hang. It caused three aborts, each discarding real
work. Fixed with `python -u` and a separate polling call; each poll returns in seconds.

**2. Checkpointing interval too coarse.** The runner saved every 10 figures, so each death lost
everything since the last save. Changed to **every figure** — 136 small JSON writes cost nothing
and survive a real power cut. Verified: an outage mid-run lost zero work.

**3. Detached children die with the spawning shell.** `Start-Process -RedirectStandardOutput`
children were killed within ~60 s, repeatedly, with empty logs. A hard kill skips Python's
flush, which is why the logs were empty and nothing was written. Replaced with bounded
synchronous batches: a 210 s internal `BUDGET` inside the script, so it exits cleanly under a
300 s harness cap instead of being killed mid-figure.

The model was fine. The harness was the bottleneck, twice over.

## GPU reality on this box

`torch` is a **CPU-only build** (`torch.version.cuda is None`), so a naive check concludes
there is no GPU. There is: a GTX 1080, 8 GB, driver 582.28. llama.cpp's CUDA build loads it
without touching Python at all.

**Concluding "no GPU" from a missing Python CUDA binding is wrong.** Also note
`nvidia-smi --query-gpu=memory.used` accumulating thousands of seconds is *normal* for an idle
model-holding server, not a hung command — it looks alarming and is not.

## What worked

- Vision genuinely good on Bangla, including conjuncts.
- 97% VRAM utilisation — the card was fully used.
- `--cache-prompt`, `-ctk/-ctv q8_0`, `-fa on` flags all sourced from the user's existing
  `D:\llms\scripts\*.ps1` launchers rather than guessed.

## What went wrong

- Throughput: 3.5× slower than a 3B specialist, on tables worst.
- My own harness destroyed three runs through output buffering.
- Coarse checkpointing turned each crash into data loss.
- Detached-process assumption was wrong on Windows, repeatedly.
- Ran two servers simultaneously at one point, fighting over 8 GB.

## If it is ever revisited

The 10 results are sound and worth finishing with the same per-figure checkpointing, run in
bounded batches in the background. Expect ~1.5 h. `Qwen3-VL-8B-Thinking` is the same size and
would additionally restore VMMU's thinking-vs-non-thinking axis, which is otherwise
unreachable on this hardware.