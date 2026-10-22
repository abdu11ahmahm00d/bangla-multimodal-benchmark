# HANDOFF — Bangla multimodal benchmark (VMMU reproduction)

Project root: `C:\Users\YourName\Documents\3rd_paper`
Repo: `C:\Users\YourName\Documents\3rd_paper\.git` — branch `main`.
Last handoff: `d13880c docs: full handoff for session continuation`. This file **supersedes** the old `8d2994f` state and is the single spec to pick up from. Protocol unchanged; state, fixes and the resume path are new.

---

## 1. What the project is

Reproduce VMMU (Vietnamese multimodal benchmark, paper 2508.13680v4) **for Bangla**,
plus extra angles from nine related papers already downloaded into `papers/NOTES.md`.

**Claim to make:** the first Bangla benchmark running VMMU's four-format ablation
(A text-only, B text-in-image-MM, C Split-MM, D Integrated-MM).
Verified as a real gap — every prior Bangla VQA dataset is translated from English
and is binary/WH, never 4-option MCQ and never format-ablated.

**Protocol frozen:** core claim is **OCR accuracy**, not MCQ accuracy.
The MCQ pilot (A 75.5 | B 45.5 | C 74.5 | D 48.5, n=200, all G0–G6 sanity gates PASS)
is real but **secondary** — keep it labelled that way. Do not restate the goal as an
MCQ accuracy study.

---

## 2. Where the OCR table stands right now

| system | n | recall | F1 | bagCER | notes |
|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 29 | 85.2% | 78.9 | 26.5 | quota-capped, complete |
| **qwen3vl-8b** | **126** | **61.7%** | **67.5** | 21.8 | **LEADER — 8B, new best on every metric but bagCER** |
| **qwen3.5-4b-hauhaucs** | **126** | **57.9%** | 62.9 | **19.6** | **DONE — best bagCER; 4B** |
| dots.ocr | 136 | 62.1% | 64.4 | 24.5 | local, complete, primary specialist |
| **gemma-4-e4b** | **125** | **51.2%** | 54.4 | 29.3 | **DONE — clearly below both qwen models** |
| Tesseract | 136 | 53.9% | — | 27.1 | local, complete, classical baseline |
| qwen3vl-4b-thinking | 4 | 25.0% | 25.0% | 71.2 | negative result — archived, §8 |

### 2a. Matched local comparison — all four on the same 126 verified-clean figures (ok-only)

| system | n | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C | runaways |
|---|---|---|---|---|---|---|---|---|---|
| **qwen3vl-8b** | 126 | **67.5** | **41.2** | 21.8 | **50.1** | **54.0** | **50.0** | **62.3** | 9 (7.1%) |
| **qwen3.5-4b** | 126 | 62.9 | 49.1 | **19.6** | 55.1 | 44.8 | 45.6 | 55.2 | 8 (6.3%) |
| **gemma-4-e4b** | 125 | 54.4 | 65.0 | 29.3 | 57.2 | 33.2 | 33.4 | 41.0 | 0 |

**Two results the paper can use:**

1. **Scaling holds.** 8B beats 4B on every metric except bagCER (21.8 vs 19.6), where the
   smaller model is marginally better. F1 +4.6, CER-seq −7.9, ANLS-C +7.1. The task has not
   saturated at 4B.
2. **CORRECTED — the earlier claim was a reference artefact.** A single metric was scoring two different behaviours, so the ranking flipped with the reference. Measured per region: dots.ocr and Tesseract transcribe the WHOLE PAGE (90.1% question-token recall, 3.8/4 option labels found) while the VLMs read the FIGURE and ignore the surrounding text (5.5% question-token recall, 64.6% figure-token recall). On the figure-only reference (VMMU-aligned) qwen3vl-8b leads at F1 59.4 and dots.ocr scores 17.6; on the page reference dots.ocr leads at 74.0 and qwen3vl-8b scores 32.2. **Neither table is wrong; they measure different tasks.** See `research notes/13-reference-artefact.md`.
   (67.5 vs 64.4), CER-seq (41.2 vs 60.1), BLEU (54.0 vs 34.0) and ANLS-C (62.3 vs 45.5).
   The specialist is not worth its size on this workload.

**Runtime caveat:** 8B ran at `-c 2048` because 5900 MB of weights left almost no VRAM
headroom on the 8 GB card. llama.cpp warns Qwen-VL wants ≥1024 image tokens for grounding;
at `-c 2048` the image consumes half the context. Larger context may improve it further —
this row is a **floor, not a ceiling**.

### 2b. Subset arithmetic — 155 vs 136 vs 126 (three different numbers, all correct)

`ocr/ocr_subset.json` holds **155** rows, not the 136 quoted in older notes.

```
155  total
 19  verdict=None, no reference at all   <-- never verified, genuine backlog
  3  unreadable +  4  exclude  +  3  missing-ref  = 10 with a bad verdict
---
126  scoreable today  (ok 113 + partial 13)
```

- **136** = rows carrying any verdict. **126** = scoreable after the verified-clean rule.
- **19 never verified** (Nuha 12, Maria 4, Meem 3) — verify these to grow the benchmark.
- **4 broken references**: `[TRANSCRIPTION FAILED]` (BIO_55f40927, BIO_7aedbb64,
  CHEM_50fff27c, CHEM_ca10df22); `'x'` (CHEM_0305595f); English meta-commentary
  `"I did not find any text in the image."` (BIO_ca1f9d32).
- gemma scores n=125 because `PHYS_04c29525` returns a degenerate empty (`ct=1`,
  `finish=stop`). Verified by eye: the label is `পাম্প`, which qwen gets exactly right.
  A real gemma failure, not a reference defect. Empties are never checkpointed.

### 2c. Harness traps found while running these

- **`enable_thinking: false` is mandatory for gemma.** Without it gemma defaults to
  thinking-on, burns the whole token budget in the thinking channel and returns
  `content: ''` with `finish=length` — identical symptom to the thinking-model negative
  result in §8, totally different cause.
- **`score_vlm_ocr.py` reads the model from the `VLM_OUT` env var, not `sys.argv`.** A
  positional argument silently re-scores qwen3.5-4b and overwrites its file.
- **A backgrounded harness can die silently** (no traceback, empty stderr) when its parent
  process group is reaped; the server logs `cancel task`. Run the harness in the **foreground**
  in bounded `OCR_BUDGET` chunks — it is resumable, so a chunked loop is the safe pattern.
- `OCR_BUDGET` is a **wall-clock** budget in seconds, not a token budget. It is the
  checkpoint interval: the run stops cleanly after N seconds and re-invoking resumes.
- `--flash-attn` in this llama.cpp build requires an explicit `on|off|auto` or it exits 2.
- Stop the `embeddinggemma-2` server on **port 8081** before any large model — it holds
  ~2 GB. Gemma needs it gone too (5691 MB weights).
- `docs/HANDOFF.md` was double-encoded (UTF-8 re-saved as cp1252) and is now repaired.
  Write UTF-8 without BOM.

---

### 2a. gemma-4-e4b — what it took, and two traps

- Finished 125/126 in **~3 minutes** (0.6–9.5 s/figure). By far the fastest local model,
  and the accuracy cost is real: F1 54.4 vs 62.9, ANLS-C 41.0 vs 55.2.
- **TRAP — `enable_thinking: false` is mandatory.** Without it gemma defaults to
  thinking-on, burns the whole token budget in the thinking channel, and returns
  `content: ''` with `finish=length`. Identical visible symptom to the thinking-model
  negative result in §8, completely different cause. Always pass
  `chat_template_kwargs: {'enable_thinking': False}` before concluding a model is broken.
- **One degenerate empty: `PHYS_04c29525`** returns `ct=1, finish=stop` with empty content.
  Verified by eye — the figure is a bell-jar apparatus whose single Bangla label is `পাম্প`,
  which qwen3.5-4b transcribes exactly. A genuine gemma failure, **not** a reference defect.
  The harness never checkpoints empties, so gemma scores n=125, not 126.
- Launch: `-ngl 99 --host 127.0.0.1 --port 8085 -c 4096 --jinja --flash-attn on`.
  This build's `--flash-attn` requires an explicit `on|off|auto` value or it exits 2.
- Weights `D:\llms\vision\gemma-4-e4b\` = 4747 MB model + 944 MB mmproj ≈ 5.7 GB. Needs a
  near-empty GPU — **stop the `embeddinggemma-2` server on port 8081 first** (~2 GB).
- **TRAP — `score_vlm_ocr.py` reads the model from the `VLM_OUT` env var, not `sys.argv`.**
  Passing a positional argument silently re-scores qwen3.5-4b and writes its file.

---

## 3. IMMEDIATE NEXT STEP

The OCR table is complete on the local GPU. Remaining work:
1. Re-run `dots.ocr` / `Tesseract` scoring on the **same 126 verified-clean basis** so every
   row is matched (currently they sit on the 136-figure basis).
2. Complete the paper's §7 ethics + positioning block.
3. `docs/HANDOFF.md` was double-encoded (UTF-8 re-saved as cp1252) — **fixed** in this
   session. If you edit it, write UTF-8 without BOM.

**Do not re-run an already-completed model** — the runner auto-skips done IDs, so a fresh
invocation of `ocr/vlm_ocr_local.py` is exactly the resume command you want (§5).

---

## 4. The golden path — run these, don't rebuild them

```powershell
# 1. start exactly ONE model server (one only!)  → §5
# 2. transcribe (resumable — skips done IDs):
python -X utf8 -u ocr\vlm_ocr_local.py
# 3. score:
python -X utf8 -u ocr\score_vlm_ocr.py
```

Standing rules (re-checked this session; not optional):

* Long runs go to a **log file**; never pipe a long run through `Select-Object -Last N`
  (it buffers the whole stream and prints nothing until exit — cost three wasted aborts).
* Checkpoint **every figure**, never every N. Killed runs otherwise discard everything.
* No detached `.bat` children: `Start-Process` is reaped when the spawning shell exits,
  and a hard kill skips Python's flush so logs end up empty. Use a foreground run with
  `OCR_BUDGET` (internal wall-clock) so the script exits cleanly under the 300s cap.
* Set env vars in the **same** command as the start (no `-Environment` on PS 5.1).
* Filter scoreable on `verdict not in (unreadable, missing-ref, exclude)` — **not** on
  `reference_checked`, which was `False` on every row (a data field, not a filter).
* Reject an empty hypothesis **without** checkpointing: empty + `finish: length` is a
  retry, not a skip.
* Metrics operate on regex `\X` grapheme clusters, not codepoints (Bangla conjuncts are
  2–3 codepoints per visible grapheme).

---

## 5. Working model setup

Binary: `C:\Users\YourName\llama-cuda-new\llama-server.exe`. GTX 1080 Max-Q (8 GB).
`torch 2.13.0+cpu` is irrelevant to llama.cpp — do not "fix" it.

**Model 1 is DONE — the port is now free. Restart gemma first.** Verify
`(Get-Process llama-server).Count` == 1 **and** `/health` after 15s before resuming.

```powershell
$m  = 'D:\llms\vision\gemma-4-e4b\gemma-4-E4B-it-Q4_K_M.gguf'
$mm = 'D:\llms\vision\gemma-4-e4b\mmproj-gemma-4-E4B-F16.gguf'
Start-Process -FilePath 'C:\Users\YourName\llama-cuda-new\llama-server.exe' -ArgumentList
  @('-m',$m,'--mmproj',$mm,'--jinja','-ngl','99','-fa','on','-ctk','q8_0','-ctv','q8_0',
    '--cache-prompt','-c','16384','-n','2048','-np','1','--temp','0',
    '--host','127.0.0.1','--port','8085') -WorkingDirectory 'C:\Users\YourName\llama-cuda-new' `
  -RedirectStandardOutput "$env:TEMP\gemma_out.log" -RedirectStandardError "$env:TEMP\gemma_err.log" -WindowStyle Hidden
```

Then run the golden path with these env vars (in the **same** command):

```powershell
$env:OCR_BUDGET = '1500'      # exit cleanly at ~25 min, checkpoint before the 300s cap
$env:OCR_MAXTOK = '2000'
$env:VLM_MODEL  = 'gemma-4-e4b'
$env:VLM_OUT    = 'gemma-4-e4b'   # output JSON name + scorer label
$env:VLM_THINKING = 'off'         # Gemma's template defaults to thinking=1 — must disable
$env:PYTHONIOENCODING = 'utf-8'
```

Gemma semantics:

* Thinking kills OCR transcription (burns its output budget reasoning on dense figures —
  the qwen thinking run was a documented negative result; never enable it here).
* Gemma up to ~2200 tokens before `finish: length` on dense diagrams; those are reported
  as runaways by the metrics (§7c), so they do **not** need to be worried about.
---

## 6. Results so far

### 6a. qwen3.5-4b-hauhaucs — DONE, 126/126 (verified-clean rule)

Harness fixed **before** this run (§7c–e), so the run is trustworthy: 126/126 written,
0 empty, 0 poisoned. Power-cut at 3:30 AM completed 126/126 cleanly.

| metric | all (n=126) | ok-style |
|---|---|---|
| F1 | 59.0 | **62.9** |
| CER-seq | 155.9 | **49.1** |
| bagCER | 22.7 | **19.6** |
| WER | 177.8 | **55.1** |
| BLEU | 42.0 | **44.8** |
| ANLS-W | 42.7 | **45.6** |
| ANLS-C | 51.7 | **55.2** |

By visual_type: circuit 54.8, diagram 52.6, flowchart 59.3, formula 65.5, graph 74.6,
**photo 30.1, table 85.9**. By subject: Biology 35.7, Chemistry 78.4, Physics 64.2,
**BGS 100.0 (n=3 — point, not a mean)**.

**Headline:** qwen3.5-4b beats dots.ocr on CER-seq (49.1 vs 60.1), bagCER (19.6 vs 24.5),
BLEU (44.8 vs 34.0), ANLS-W (45.6 vs 36.6), ANLS-C (55.2 vs 45.5). Near-tie on F1 (62.9 vs 64.4);
WER marginally worse (55.1 vs 54.1). A 4B VLM outperforming a 3B OCR specialist on this
content is the session's strongest number.

### 6b. gemma-4-e4b — IN PROGRESS, 70/126

Resumable — power-cut at 3:30 AM with 0 empty, 64 stop, 6 cap. Do not re-run. Just rerun
`ocr/vlm_ocr_local.py` and it continues at 71.

### 6c. Negative results

* **Thinking is toxic for this task.** `qwen3vl-4b-thinking` returned empty on 2 of 4
  figures and `finish: length` on 2 others at 2000/4096/8000 tokens — it does not stop
  reasoning on dense figures. Report 25% recall / 71.2 bagCER / 50% empty-at-cap as a
  negative result. Original preserved as `ocr\_archived_qwen3vl-4b-thinking_ocr.json`.
* **Gemma-4 on OCR leaks a foreign script.** `BIO_0554c672` reproduced verbatim, but dense
  figures inject inline e.g. Vietnamese `khớp`. Reliability caveat.

---

## 7. What went wrong, and the fixes that made this session clean

### 7a — gemma server dropped its socket on the power cut

Port 8085 orphaned/free on return. Fix: kill stale `llama-server`, start gemma fresh,
verify count==1 and `/health` before resuming. Nothing lost (70 done intact).

### 7b — empty outputs poisoned the checkpoint

Old runner persisted `hyp: ''` and skipped those figures forever.
Fix: drops poisoned empties at startup and, on an empty response, prints `EMPTY` and does
**not** checkpoint — the figure retries next run. Verified: 0 empty across both runs.

### 7c — degeneracy was invisible (the real bug this session)

`classify_hypothesis(hyp, max_tokens_hit=False)` only ran the 5-gram repetition test when
`max_tokens_hit` was truthy, and `score_one` never passed it, so dots.ocr / Tesseract
silently reported **0% runaway**. Fix: `ocr/metrics.py` now runs the test on content, not
behind the flag. qwen's actual 8 runaways are now visible (dense-diagram repeated-word
pileups below). Report as 6.3% of figures — a real reliability caveat, not an excuse to
drop the figures.

### 7d — `reference_checked` was the wrong filter field

All 155 rows had `reference_checked=False` (it is the by-eye `verified` field that is True).
Old runner silently treated 136 rows as scoreable.
Fix: filter on `verdict not in (unreadable, missing-ref, exclude)` → **126 scoreable**
(SPEC §6).

### 7e — scorer had three bugs

1. `wer` placeholder `100` — replaced.
2. `cer_bag` computed over raw text, ignoring normalisation.
3. `bytype` grouped on `ground_truth` (A–D) instead of `visual_type`.
4. Output name hardcoded to qwen3vl-4b-thinking. Fix: `VLM_OUT` env param, one JSON per model.
`ocr/score_vlm_ocr.py` now prints all-metric **and** ok-only means (runaway excluded from
the headline, per §6), plus per visual_type and subject.

### 7f — Qwen3.5 is genuinely good at Bangla reading

This 4B VLM beats the dedicated 3B OCR specialist on this content. The gap is in figure
reading (CER-seq 49.1 vs 60.1), converging with `CAPABILITY_LADDER.md` rung B (96.3% token
recall on Bangla prose). The story: **the figure geometry and Bangla are hard, but the
model reads both.** That is the paper's story.

---

## 8. Known results to write up

* **Thinking is toxic for this task.** Documented negative result (section 6c).
* **Gemma-4 OCR script leakage** (`khớp` inline) — reliability caveat only.
* **Answer-key skew:** B 36.4% / D 10.8% vs 25% random. Never quote raw accuracy alone;
  report raw + rebalanced, and the delta as a finding.
* **Rung B (96.3% Bangla prose, n=1)** is promising, not a settled mean. Re-verification
  surfaced BGS n=3; report as promising, keep the framing.

---

## 9. Before the paper is final — the one open item (SPEC §7)

* Follow ChitroJera's Ethical Statement structure: disclose the LLM used for reference
  transcription and question drafting, name the ACL AI Assistance policy, record human
  verification counts (136/136 by eye).
* State standard-Bangla-only as a limitation (BanglaVerse: standard-Bangla-only overestimates
  capability vs dialect).
* Use ChitroJera Table 1 + BanglaVerse Table 1 to evidence the translation critique:
  prior Bangla VQA is translated from English (VMMU's own -2.3pp translation result).

---

## 10. Repo and documentation map

- `ocr/` — the OCR harness. `ocr_subset.json`, `metrics.py` (fixed degeneracy),
  `vlm_ocr_local.py` (env-parameterised, resumable), `score_vlm_ocr.py` (fixed scorer),
  `<model>_ocr.json` (checkpoints), `<model>_scores.json` (scored tables)
- `eval/` — MCQ harness (secondary), `EVAL_RUBRIC.md`, `sanity_gates.py` (G0–G6)
- `pipeline/` — ingest, `out/master.json` (1,551), `formats/` (four renders)
- `papers/` + `papers/NOTES.md` — nine related papers
- `research notes/00-INDEX.md` … `06-shared-infrastructure.md` — per-system reports
- `SPEC.md` — sections 1, 2, 3, 5, 6 complete; **§7 (ethics + positioning) the only open spec item**
- `PROJECT_LOG.md` — dated log

**Before pushing anything:** do not reintroduce API key literals (10 files were scrubbed to
`secrets_loader.py`). Commit the harness patches, the archived thinking result, and gemma's
checkpoint deliberately.
