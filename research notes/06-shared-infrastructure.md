# 06 — Shared infrastructure

Everything that applies to every model, so it is written once here rather than repeated five
times.

**Current baseline, sample and results: `BASELINE.md`.** This file is the *how to run*, not the results.

---

## End-to-end recipe: run one model over all 126 figures

Four steps. Steps 1–2 once per model; step 3 loops until done; step 4 scores.

```powershell
cd C:\Users\YourName\Documents\3rd_paper

# 1. free the VRAM — the 8081 embedding server holds ~2 GB
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  Where-Object { $_.CommandLine -match '8081' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

# 2. start the server, wait for "model loaded" + "listening on"
$exe = "C:\Users\YourName\llama-cuda-new2\llama-server.exe"
Start-Process -FilePath $exe -ArgumentList `
  '-m','D:\llms\vision\qwen3vl-8b\qwen3vl-8b-Q4_K_M.gguf',
  '--mmproj','D:\llms\vision\qwen3vl-8b\mmproj-qwen3vl-8b-F16.gguf',
  '-ngl','99','--host','127.0.0.1','--port','8085',
  '-c','2048','--jinja','--flash-attn','on' `
  -RedirectStandardOutput 'D:\llms\logs\model.log' `
  -RedirectStandardError  'D:\llms\logs\model.log.err' -WindowStyle Hidden

# 3. run the harness FOREGROUND, in bounded chunks, re-invoke until it stops early
$env:VLM_MODEL='qwen3vl-8b'; $env:VLM_OUT='qwen3vl-8b'; $env:VLM_THINKING='off'
$env:VLM_PORT='8085'; $env:OCR_MAXTOK='2000'; $env:OCR_BUDGET='780'
$env:PYTHONIOENCODING='utf-8'
python ocr\vlm_ocr_local.py          # resumable — re-run until "done 126/126"

# 4. score (VLM_OUT, NOT an argument)
$env:VLM_OUT='qwen3vl-8b'; python ocr\score_vlm_ocr.py

# 5. tear down
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

**Foreground, not background.** See failure mode 3 below — a detached harness dies silently
with an empty stderr and you lose the error message. The harness is resumable, so a loop of
bounded foreground chunks is the safe pattern:

```powershell
while ((python -c "import json;print(len(json.load(open(r'ocr\qwen3vl-8b_ocr.json',encoding='utf-8'))))") -lt 126) { python ocr\vlm_ocr_local.py }
```

---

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
--flash-attn on    flash attention  <-- MUST take an explicit value in this build
-ctk q8_0 -ctv q8_0   quantised KV cache -- the decisive memory lever
--cache-prompt
--jinja            required for correct VLM chat templates
--temp 0           benchmark determinism
-np 1              single slot
```

Add `--mmproj <file>` for any vision model.

> **`--flash-attn on` vs `-fa on`.** In `llama-cuda-new2\llama-server.exe` a bare `--flash-attn`
> exits 2 with `error: --flash-attn requires an argument`. Always pass `on|off|auto`.
> Note `-fa` is the older spelling and is **not** a synonym here.

> **Use `-ctk q8_0 -ctv q8_0`.** qwen3vl-8b was run at `-c 2048` without it because 5,900 MB
> of weights left no VRAM headroom — and llama.cpp then warns that Qwen-VL wants
> **≥1024 image tokens** for grounding, which at 2048 lets the image eat half the context.
> Quantised KV should buy a much larger `-c` for a few hundred MB and remove the caveat
> entirely. **Do this before quoting qwen3vl-8b numbers as final.**

### Verified working launch, qwen3vl-8b on 8,192 MiB

```
C:\Users\YourName\llama-cuda-new2\llama-server.exe `
  -m    D:\llms\vision\qwen3vl-8b\qwen3vl-8b-Q4_K_M.gguf `
  --mmproj D:\llms\vision\qwen3vl-8b\mmproj-qwen3vl-8b-F16.gguf `
  -ngl 99 --host 127.0.0.1 --port 8085 -c 2048 --jinja --flash-attn on
```

Loads and listens in ~37 s. Measured 7,504 MiB at load. `-ngl 99` produces
`failed to fit params to free device memory … abort` — that is **informational**; it means
auto-fit declined, not that load failed. Check for `model loaded` + `listening on` before
proceeding.

### Free the VRAM first

An `embeddinggemma-2` server on **port 8081** holds ~2,000 MiB and is unrelated to OCR.
Kill it before any 5–6 GB model, or the load fails:

```powershell
Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
  Where-Object { $_.CommandLine -match '8081' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### Measured VRAM at load (supersedes the older estimates)

| model | weights + mmproj | measured at load |
|---|---|---|
| ovisocr2 | 505 + 111 MB | ~1,000 MiB |
| qwen3vl-4b-thinking | 2,382 + 433 MB | ~2,800 MiB |
| dots-ocr | 1,066 + 1,282 MB | 4,975 MiB |
| qwen3.5-4b-hauhaucs | 2,582 + 644 MB | ~3,200 MiB |
| gemma-4-e4b | 4,747 + 944 MB | ~5,700 MiB |
| qwen3vl-8b | 4,795 + 1,105 MB | **7,504 MiB (92%)** |

Windows holds ~1,400 MiB unattributed under WDDM regardless of what is running. Budget
against ~6,700 MiB usable, not 8,192.

### Weights deleted 2026-10-19 — do not try to launch these

`dots-ocr`, `ovisocr2` and `gemma-4-e4b` were **removed from `D:\llms\vision\`** to reclaim
8.5 GB. **All of their results survive in git** (`ocr/*_ocr.json`, `ocr/*_scores.json`), so no
finding is lost. Repo IDs were not recorded — re-download from HuggingFace and verify against
the filenames in those result files.

**Still on disk and runnable:**

| dir | contents | total |
|---|---|---|
| `qwen3vl-8b` | model + mmproj | 5,900 MB |
| `qwen3.5-4b-hauhaucs` | model + mmproj | 3,226 MB |
| `qwen3vl-4b-thinking` | model + mmproj | 2,815 MB — negative result, 4 figures |

**Two loose ends that deletion did not resolve:**

1. **ovisocr2 was never scored on the matched 126 basis.** Its only result is the earlier
   62%-runaway finding on the old protocol. The specialist column is therefore incomplete —
   `dots.ocr` and `Tesseract` both also still sit on the 136/131 basis and need re-scoring on
   126 before any cross-system claim is defensible.
2. **qwen3vl-8b ran without `-ctk q8_0 -ctv q8_0`**, so it is stuck at `-c 2048` with the
   image consuming half the context. Re-run it with quantised KV before quoting its numbers.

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

> **Re-confirmed 2026-10-19.** A backgrounded `Start-Process` harness on qwen3vl-8b ran
> 9 figures, then **died with empty stderr and zero traceback**. The server logged
> `cancel task … release … n_tokens = 1711`, i.e. the client vanished mid-generation; the
> model was still generating happily. Not OOM — 32 GB RAM with 5.8 GB free. The checkpointed
> 9 figures were intact and the resume was clean.
> **Signature to recognise: harness gone, stderr empty, server shows `cancel task`.**
> **Fix: run in the foreground in `OCR_BUDGET`-bounded chunks and re-invoke until done.**
> `OCR_BUDGET` is a **wall-clock** budget in seconds, not tokens — it is the checkpoint
> interval. 780 s per chunk ran the remaining 117 figures of qwen3vl-8b in 3 chunks.

**4. Tidy up.** Servers hold VRAM after a run finishes. Teardown must be part of the procedure,
not an afterthought — this was flagged and is now standing practice.

## The scoring script reads an env var, not argv

```powershell
$env:VLM_OUT='qwen3vl-8b'; python ocr\score_vlm_ocr.py     # correct
python ocr\score_vlm_ocr.py qwen3vl-8b                        # WRONG — silently re-scores qwen3.5-4b
```

Passing a positional argument is **silently ignored**: `NAME = os.environ.get('VLM_OUT',
'qwen3.5-4b-hauhaucs')`. It re-scores qwen and **overwrites `qwen3.5-4b_scores.json`**. Always
set `VLM_OUT` and check the header line of the output before trusting it.

## Prompt formats are not interchangeable

| model | works with | fails with |
|---|---|---|
| dots.ocr | `Use OCR mode to extract the text from the image.` | free-form → `completion_tokens: 2`, empty |
| OvisOCR2 | any wording, but emits structure | — loops on figure labels regardless |
| qwen3vl-8b / qwen3.5-4b | `enable_thinking: False` | thinking on → budget burned, `content: ''` |
| gemma-4-e4b | `enable_thinking: False` | thinking on → **same symptom as a broken model** |

**Rule: an empty response is a prompt-distribution mismatch until proven otherwise.** Check
`completion_tokens` first. Two tokens = a decline. Reached three times in this project.

> **The `enable_thinking` trap (2026-10-19).** gemma-4-e4b defaulted to thinking-on when the
> flag was omitted and burned all 400 probe tokens in the thinking channel, returning
> `content: ''` with `finish=length`. That is **indistinguishable from the qwen3vl-4b-thinking
> negative result** — same empty string, same finish reason — but the opposite conclusion:
> one model is broken on this task, the other just needed the flag. The harness already sets
> it from `VLM_THINKING` (default `off`); ad-hoc probes are where it gets forgotten.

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

**All 136 figures carrying a verdict were checked by eye**, dense diagrams first:

| verdict | n | share |
|---|---|---|
| ok | 113 | 83.1% |
| partial | 13 | 9.6% |
| exclude (no embedded text) | 4 | 2.9% |
| unreadable | 3 | 2.2% |
| missing-ref | 3 | 2.2% |

126 scoreable. Four defect classes: reference **inference** on an illegible plaque (worse than
omission — it invents content), truncation, header mismatch, single-token slips.

> **Three different counts, all correct — do not mix them up (clarified 2026-10-19).**
> `ocr/ocr_subset.json` holds **155** rows.
> ```
> 155  total
>  19  verdict=None, no reference at all   <-- NEVER VERIFIED, genuine backlog
>   3  unreadable +  4  exclude  +  3  missing-ref = 10 with a bad verdict
> ---
> 126  scoreable (ok 113 + partial 13)
> ```
> - **136** = rows carrying any verdict. This is what older notes mean by "136".
> - **126** = scoreable after the verified-clean rule. This is what model runs actually score.
> - **19 never verified** (Nuha 12, Maria 4, Meem 3) — verify these to grow the benchmark.
> - **4 broken references**: `[TRANSCRIPTION FAILED]` (BIO_55f40927, BIO_7aedbb64,
>   CHEM_50fff27c, CHEM_ca10df22); `'x'` (CHEM_0305595f); English meta-commentary
>   `"I did not find any text in the image."` (BIO_ca1f9d32).
> - gemma-4-e4b scores **n=125** because `PHYS_04c29525` returns a degenerate empty
>   (`ct=1, finish=stop`). Checked by eye: the label is `পাম্প`, which qwen transcribes
>   exactly — a real gemma failure, **not** a reference defect. Empties are never
>   checkpointed, so a degenerate figure silently drops out of the denominator.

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
figure-level cluster bootstrap excludes zero. Full reasoning in `Archive/SAMPLE_DEFENSE.md`.

## Prior art located during this work

Nine papers in `papers/`, notes in `papers/NOTES.md`. Two facts changed the plan:

- **ChitroJera** (ECML PKDD 2025) Table 1 and **BanglaVerse** both document that every prior
  Bangla VQA dataset is **translated from English** VQA/CLEVR, is binary or WH, and is never
  4-option MCQ. The four-format ablation is genuinely unclaimed — that is the contribution.
- **IndicVisionBench-OCR** gives a same-script, same-metric Bengali baseline (876 images,
  10 Indic languages): Gemma-3 42.15 WER / 24.41 CER, LLaMA-4 31.52 / 13.21, GPT-4o
  55.51 / 32.68. Our figures are harder (scattered diagram labels vs clean scans), and the
  gap cannot be apportioned without a Vietnamese figure control.