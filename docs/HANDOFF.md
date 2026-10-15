# HANDOFF — Bangla multimodal benchmark (VMMU reproduction)

Project root: `C:\Users\YourName\Documents\3rd_paper`
Repo: `C:\Users\YourName\Documents\3rd_paper\.git` — private remote `bangla-multimodal-benchmark`, branch `main`, pushed to `8d2994f`.

Read this file first. Everything below is verified state, not optimism.

---

## 1. What the project is

Reproduce VMMU (Vietnamese multimodal benchmark, paper 2508.13680v4 — full text at
`paper_text.txt`) **for Bangla**, plus extra angles from nine related papers already
downloaded and summarised in `papers/NOTES.md`.

**Claim to make:** the first Bangla benchmark running VMMU's four-format ablation
(A text-only, B text-in-image-MM, C Split-MM, D Integrated-MM).
Verified as a real gap — every prior Bangla VQA dataset (Bengali VQA v1/v2.0,
Bengali CLEVR, BanglaVerse, ChitroJera's table) is translated from English
VQA/CLEVR and is binary or WH questions, never 4-option MCQ, never format-ablated.

**Do NOT restate the goal as an MCQ accuracy study.** The core protocol is **OCR
accuracy** — do classical OCR and VLMs differ at reading Bangla. An MCQ format
pilot was built and is off-protocol; see §6.

---

## 2. IMMEDIATE NEXT STEP

**Run the 136-figure OCR test with two models, in this order:**

1. **Qwen3-VL-4B-Instruct** (`qwen3vl-4b`, not the Thinking variant) —
   `D:\llms\chat\qwen3.5-4b-hauhaucs\` is already loaded and working; see §5 for
   exactly what to run.
2. **Gemma-4-E4B-it** — weights byte-verified on disk at
   `D:\llms\vision\gemma-4-e4b\` (`gemma-4-E4B-it-Q4_K_M.gguf` 4,977 MB +
   `mmproj-gemma-4-E4B-F16.gguf` 990 MB). **Never run yet.**

Both go into the same OCR table as Tesseract / dots.ocr / Gemini, using the
golden path in §5. Do not write new harness code — it exists and is tested.

---

## 3. The golden path — run these, don't rebuild them

```
# 1. start the model server (one only! see §7)
# 2. transcribe:
python -X utf8 -u ocr\vlm_ocr_local.py
# 3. score into the comparison table:
python -X utf8 -u ocr\score_vlm_ocr.py
```

`ocr/vlm_ocr_local.py` — reads `ocr/ocr_subset.json`, transcribes each figure,
writes `ocr/<model>_ocr.json`. Resumable, checkpoints **every figure** (patched
this session; it used to be every 2 and that alone hid all progress).

Env:
```
OCR_BUDGET=<seconds>     # exit cleanly after this long, e.g. 250
OCR_MAXTOK=<int>         # 2000 works; see §7 warning on thinking models
PYTHONIOENCODING=utf-8
```

`ocr/score_vlm_ocr.py` — produces recall / F1 / CER-seq / CER-bag / WER / BLEU
against the verified references.

Metrics live in `ocr/metrics.py`: ANLS-W, ANLS-C, BLEU, token-F1, sequence CER,
bag CER (grapheme-cluster aware via `\X`), WER. Bangla digits and sub/superscripts
are normalised before scoring — do not skip that, or you measure font encoding
rather than recognition.

---

## 4. The OCR table (target output — fill rows as models complete)

136 verified figures. Same references, same metrics, all systems input-matched.

| system | n | recall | F1 | bagCER | notes |
|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 29 | 85.2% | 78.9 | 26.5 | quota-capped, partial |
| dots.ocr | 136 | 62.1% | 64.4 | 24.5 | local, complete, primary specialist |
| Tesseract | 136 | 53.9% | — | 27.1 | local, complete, classical baseline |
| **qwen3vl-4b** | — | — | — | — | **do next** |
| **gemma-4-e4b** | — | — | — | — | **then this** |
| qwen3vl-4b-thinking | 4 | 25.0% | 25.0% | 71.2 | **negative result, see §8** |

---

## 5. Working local model setup (proven)

Binary: `C:\Users\YourName\llama-cuda-new\llama-server.exe`
Full CUDA build — **do not conclude "no GPU" from missing PyTorch CUDA.** The
system Python has `torch 2.13.0+cpu`; that is irrelevant to llama.cpp. The GTX 1080
Max-Q (8 GB) runs these at 97% VRAM utilisation.

```powershell
$m  = 'D:\llms\chat\qwen3.5-4b-hauhaucs\qwen3.5-4b-hauhaucs-Q4_K_M.gguf'
$mm = 'D:\llms\chat\qwen3.5-4b-hauhaucs\mmproj-qwen3.5-4b-BF16.gguf'
$a  = @('-m',$m,'--mmproj',$mm,'--jinja','-ngl','99','-fa','on',
        '-c','16384','-n','4096','-np','1','--temp','0',
        '--host','127.0.0.1','--port','8085')
Start-Process -FilePath 'C:\Users\YourName\llama-cuda-new\llama-server.exe' `
  -ArgumentList $a -WorkingDirectory 'C:\Users\YourName\llama-cuda-new' `
  -RedirectStandardOutput "$env:TEMP\out.log" `
  -RedirectStandardError  "$env:TEMP\err.log" -WindowStyle Hidden
```

Notes:
- `--jinja` is required for the vision chat template.
- `--temp 0` is required for reproducibility (rubric gate).
- Health: `Invoke-RestMethod http://127.0.0.1:8085/health`.
- 5–25s per figure is normal and fast. **If a figure takes >60s, something is
  wrong — check for duplicate servers (§7) first.**

Chat template for qwen3.5-4b reports `thinking = 1` by default. The MCQ harness
disables it via `chat_template_kwargs: {"enable_thinking": False}` — see
`eval/pilot_format.py`. For plain OCR transcription this matters less.

---

## 6. OFF-PROTOCOL work — do not confuse with the OCR table

An MCQ format pilot was built on qwen3.5-4b, 200/200, seed 20261005, all seven
sanity gates passing:

```
A text-only 75.5 | B text-in-image 45.5 | C split-MM 74.5 | D integrated-MM 48.5
majority baseline 31.0, random 25.0
paired vs C:  A -1.0 (n.s.)   B -29.0 RESOLVED   D -26.0 RESOLVED
```

This is a legitimate secondary result (rendering text as pixels costs ~26–29
points) but it is **not** the VMMU reproduction. Keep it labelled as secondary.
Files: `eval/pilot_format.py`, `eval/analyse_pilot.py`, `eval/EVAL_RUBRIC.md`,
`eval/RUN_qwen3.5-4b.md`.

---

## 7. Recurring failure modes — read before blaming the model

**a) Duplicate `llama-server` processes.** `(Get-Process llama-server).Count`
returning 2 is the single most common cause of "the run is hanging". One holds
the port with trivial CPU while an orphan burns hundreds of seconds on work
nobody can read. Kill all, start exactly one, verify count is 1.

**b) Never pipe a long run through `Select-Object -Last N`.** It buffers the whole
stream and prints nothing until exit, so a 40-minute run is indistinguishable
from a hang. This caused three wasted aborts and destroyed real work. Write to a
log file and `Get-Content` it instead.

**c) Checkpoint frequently.** With ~100s figures, checkpointing every 2 figures
means the first save lands after 400s — longer than any single tool-call window,
so it looks like nothing is happening. Now every figure.

**d) `Start-Process` children get reaped** on Windows when the spawning shell
exits, and a hard kill skips Python's flush so both logs end up empty. Prefer
foreground runs with `OCR_BUDGET` set so the script exits cleanly.

**e) Set env vars before `Start-Process`** — it has no `-Environment` parameter in
PowerShell 5.1.

**f) `$kv.Keys = $v` on a hashtable does not set environment variables.** Use a
`.bat` file when a detached process needs specific env.

**g) Verify content, not counts.** "200/200 complete" was once 170 items of which
672 of 680 responses were error strings. "70 figures done" was 70 connection
failures against a dead server. Always assert zero error records and eyeball one
payload before quoting a number.

**h) Never persist empty output as done.** A figure returning `hyp: ''` gets
written and then skipped forever. Delete empties from the run JSON so they retry.

**i) Do not pipe inline Python through PowerShell with escapes.** Write the script
to disk with a single-quoted here-string first. This is documented at
`C:\Users\YourName\Documents\Tools\stack\BEST_PRACTICES.md` (2026-07-19 and
2026-07-23 entries).

---

## 8. Established findings worth keeping

- **OCR method replicates VMMU's structure, not their systems.** VMMU used Tesseract
  only for *layout*; o3 transcribed the ground truth, human-corrected, on a
  210-question subset. Ours: Gemini produced references, **I verified all 136 by eye**.
- **Reference verification caught a hallucination.** `BGS_350b6fd1` (memorial photo):
  Gemini's reference asserted Bangla plaque wording; an independent VLM read
  `"IN LOVING MEMORY OF THE MEN AND WOMEN OF…"`. The image never supported it.
- **Thinking models are poor at OCR transcription.** `qwen3vl-4b-thinking` burned
  its entire output budget on internal reasoning and returned empty on dense figures
  at max_tokens of 4096, 8000 *and* 2000 (`BGS_de095fb7` 74s, `BIO_0554c672` 126s).
  The two figures it answered used 291 and 1019 tokens (7.0s and 23.3s). Budget was
  never the variable — it simply does not stop reasoning. Report as a negative
  result; VMMU's thinking-vs-non-thinking axis does not transfer to transcription.
- **Classical OCR is far worse on Bangla figures than the control suggests.**
  Tesseract reads plain Bengali prose at token-F1 94.47 / CER 8.91 but collapses to
  ~54% recall on our figures. So the failure is **figure geometry, not the language
  and not the engine**.
- **Sample size 136 is defensible on its own terms.** Proportional to the 1,551-question
  collection (8.8%), all seven visual types covered including circuits (4 figures) and
  flowcharts (2) where OCR fails hardest, and the paired comparison is saturated
  (n≈90 already separates systems 100% of the time). Full reasoning in
  `ocr/SAMPLE_DEFENSE.md`.
- **Answer-key skew in the dataset:** B 36.4%, D 10.8% against a 25% random baseline.
  A model that avoids D scores ~89% for free. Report raw and rebalanced.

---

## 9. Repo and documentation map

- `ocr/` — the protocol. `ocr_subset.json` (136 verified figures), `metrics.py`,
  `ocr_scores.json`, `SAMPLE_DEFENSE.md`, `OCR_RESULTS.md`, `FORMAT_OCR_COST.md`
- `eval/` — MCQ harness (secondary), `EVAL_RUBRIC.md` with executable sanity gates
  in `eval/sanity_gates.py` (G0–G6, all negative-tested)
- `pipeline/` — dataset ingest, content-hash IDs, quarantine, `out/master.json`
  (1,551 clean questions), `pipeline/README.md`
- `formats/` — all four representations rendered for all 1,551 questions;
  `formats/manifest.json` is the join key; regenerable in ~5 min, gitignored
- `papers/NOTES.md` — nine related papers, read, with build-on notes
- `research notes/` — per-system run reports (Tesseract, dots.ocr, OvisOCR2,
  Gemini, Qwen3-VL-8B, shared infrastructure)
- `SPEC.md` — sections 1, 2, 3, 5, 6 complete; **section 7 (ethics + positioning)
  is the only remaining spec item**
- `PROJECT_LOG.md` — dated chronological log

**Before pushing anything:** 10 files previously contained hardcoded API keys and
were converted to `secrets_loader.py`. Do not reintroduce literals.

---

## 10. Blockers and limits

- **No thinking model reachable via API.** Gemini Pro is QUOTA-blocked on both
  available keys; o3, Sonnet-4, GPT-4.1 are OpenRouter token-cap-blocked
  (~191–1434 prompt tokens vs ~1,559 needed for an image). OpenRouter is not
  permitted. Local thinking models exist but perform poorly on OCR (§8).
- **Gemini free-tier quota exhausted** — `429 RESOURCE_EXHAUSTED` on
  `generate_content_free_tier_requests`. Resets daily. One key works again shortly
  after reset. An earlier "gemini 170/200" report was wrong: that file held local
  backend errors, archived as `eval/_MISLABELLED_local_run.json`.
- **No Vietnamese figure control**, so any Bangla-vs-Vietnamese CER comparison is
  confounded by content difficulty. External anchor is IndicVisionBench-OCR's
  Bengali column (LLaMA-4 31.52 WER / 13.21 CER; Gemma-3 42.15 / 24.41) — cite
  that, not VMMU's 6.59.
- **OvisOCR2 rejected:** document-layout model, emits HTML/bbox markup, 62% runaway
  output. Kept as a documented negative only.
- **Dataset domains** overlap VMMU's on only ~40% of its data. No Math, Geography,
  Driving or IQ — state this as a scoping limitation.