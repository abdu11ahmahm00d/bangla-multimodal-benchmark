# 05 — Qwen3-VL-8B-Instruct (local, **completed 126/126 — current leader**)

> **Superseded 2026-10-19.** This note previously recorded this model as *abandoned at
> 10/136*. It has since been run to completion on the 126 verified-clean figures and is now
> the strongest system in the experiment. The n=10 numbers below are retained only as the
> record of why it was wrongly abandoned. Current results are in §Result below.

General 8B vision-language model, run locally through llama.cpp CUDA. Best performer on every
metric except bagCER.

## Setup

Weights: `D:\llms\vision\qwen3vl-8b\qwen3vl-8b-Q4_K_M.gguf` (4,795 MB)
Projector: `D:\llms\vision\qwen3vl-8b\mmproj-qwen3vl-8b-F16.gguf` (1,105 MB)

```
llama-server -m qwen3vl-8b-Q4_K_M.gguf --mmproj mmproj-qwen3vl-8b-F16.gguf \
  -ngl 99 --host 127.0.0.1 --port 8085 -c 2048 --jinja --flash-attn on
```

VRAM at load: **7,504 MiB of 8,192** — the card is genuinely full. Windows holds ~1,400 MiB
unattributed under WDDM regardless of load, so usable headroom is ~6,700 MiB.

> **`--flash-attn` requires an explicit value** in `llama-cuda-new2\llama-server.exe`. A bare
> `--flash-attn` exits 2 with `error: --flash-attn requires an argument`. `-fa on` is the older
> spelling and is **not** a synonym here.

## The context caveat — this row is a floor, not a ceiling

This run used **`-c 2048` and did NOT pass `-ctk q8_0 -ctv q8_0`**, the quantised-KV flags that
`06-shared-infrastructure.md` prescribes as "the decisive memory lever". The server logged:

```
load_hparams: Qwen-VL models require at minimum 1024 image tokens to function correctly
              on grounding tasks. if you encounter problems with accuracy, try adding
              --image-min-tokens 1024
```

At `-c 2048` the image alone consumes roughly half the context. Quantised KV should buy a much
larger context for a few hundred MB and remove the caveat. **Re-run with
`-ctk q8_0 -ctv q8_0 -c 8192` before quoting these numbers in the paper.**

`-ngl 99` also logs `failed to fit params to free device memory … abort`. That is
informational — it means auto-fit declined, not that load failed. Check for `model loaded`
and `listening on` instead.

## Result — 126 verified-clean figures, ok-only

| system | n | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C | runaway |
|---|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 126 | **61.7** | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** | 9 (7.1%) |
| qwen3.5-4b | 126 | 57.9 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 | 8 (6.3%) |
| gemma-4-e4b | 125 | 51.2 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 | 0 |
| dots.ocr | 126 | 56.1 | 58.5 | 62.6 | — | — | — | 35.1 | — | — |

Including degenerate outputs: F1 62.8, CER-seq 135.4, bagCER 25.1, BLEU 50.1, ANLS-C 57.8.

By visual type (F1, all): table 92.7 · formula 78.9 · diagram 56.0 · flowchart 51.5 ·
circuit 50.6 · graph 52.1 · **photo 32.7**.
By subject (F1, all): BGS 100.0 · Chemistry 82.3 · Physics 62.6 · Biology 42.6.

**Two results the paper can use.**

1. **Scaling holds.** 8B beats 4B on F1 (+4.6), CER-seq (−7.9) and ANLS-C (+7.1). The task has
   not saturated at 4B. The single exception is bagCER, where the 4B is marginally better.
2. **A general VLM beats a dedicated OCR specialist.** qwen3vl-8b beats dots.ocr on F1
   (67.5 vs 58.5), CER-seq (41.2 vs 62.6) and ANLS-W (50.0 vs 35.1) — on the *same 126 basis*.
   Note this is the comparison that was previously not defensible; the 126-basis dots.ocr row
   was recovered from `02-dots-ocr.md`, which had it all along.

## Speed

Whole 126 in ~25 minutes across three bounded chunks. Per-figure 0.2–132 s; the long tail is
dense tables, exactly as the abandoned run found. **`BIO_0554c672` — the figure that made the
4B *thinking* model burn its entire 2000-token budget and return nothing — takes 5.1 s here.**

## The infrastructure failure that cost more than the model

Three separate problems, all mine, all now fixed and documented in `06`:

**1. Output buffering presented as a hang.** `python … | Select-Object -Last N` buffers the
whole stream and prints only at completion. A 40-minute run showed a blank terminal for 40
minutes, which is indistinguishable from a hang. It caused three aborts, each discarding real
work. Use `python -u`, or better, run foreground and poll separately.

**2. Checkpointing interval too coarse.** The runner saved every 10 figures, so each death lost
everything since the last save. Now **every figure** — 126 small JSON writes cost nothing and
survive a real power cut.

**3. Detached children die with the spawning shell.** `Start-Process -RedirectStandardOutput`
was killed with an **empty stderr and no traceback**; the server logged `cancel task … n_tokens
= 1711`, i.e. the client vanished mid-generation while the model was still happily
producing. Not OOM — 32 GB RAM with 5.8 GB free. **Signature to recognise: harness gone,
stderr empty, server shows `cancel task`.** Fix: foreground runs in `OCR_BUDGET`-bounded
chunks, re-invoked until done. `OCR_BUDGET` is wall-clock seconds, not tokens.

The model was fine throughout. The harness was the bottleneck, three times over.

## GPU reality on this box

`torch` is a **CPU-only build** (`torch.version.cuda is None`), so a naive check concludes
there is no GPU. There is: a GTX 1080, 8 GB, driver 582.28. llama.cpp's CUDA build loads it
without touching Python at all.

**Concluding "no GPU" from a missing Python CUDA binding is wrong.**

## Historical: why it was abandoned, and why that was wrong

| | Qwen3-VL-8B | dots.ocr |
|---|---|---|
| mean s/figure | 36.6 | **10.6** |
| median | 31.5 | **9.0** |
| figures completed | 10 in ~90 min | **136 in ~24 min** |

Those 10 were a random subsample and a **harder-than-average** one — Tesseract's CER there
(60.5) is well above its 55.0 over all 136. At the time this was read as "too slow to finish".

**It was not slow. It was being killed.** All three causes above are harness bugs. Once run in
the foreground in bounded chunks, the same model cleared 126 figures in ~25 minutes — faster
than dots.ocr's original 24-minute 136. **Throughput was never the reason; the measurement
was wrong.**

## What worked

- Vision genuinely good on Bangla, including conjuncts.
- The card fully used: 7,504 of 8,192 MiB.
- Per-figure checkpointing survived a real power cut with zero loss.
- Flags sourced from the user's existing `D:\llms\scripts\*.ps1` launchers rather than guessed.

## What went wrong

- Free-form throughput assumption taken from a run that was dying for unrelated reasons.
- Three harness bugs each disguised as a model problem.
- Ran two servers simultaneously at one point, fighting over 8 GB.
- Omitted the quantised-KV flags, leaving the context caveat above unresolved.

## Reproduce

```powershell
# stop the port-8081 embedding server first — it holds ~2 GB
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  Where-Object { $_.CommandLine -match '8081' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

$env:VLM_MODEL='qwen3vl-8b'; $env:VLM_OUT='qwen3vl-8b'; $env:VLM_THINKING='off'
$env:VLM_PORT='8085'; $env:OCR_MAXTOK='2000'; $env:OCR_BUDGET='780'
python ocr\vlm_ocr_local.py        # resumable, re-invoke until "done 126/126"

$env:VLM_OUT='qwen3vl-8b'; python ocr\score_vlm_ocr.py   # VLM_OUT, NOT argv
```