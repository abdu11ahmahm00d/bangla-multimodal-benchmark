# Project log

Chronological record of what was done, what was decided, and what the numbers
were at the time. Newest entry at the bottom. Dates are file-change dates.

**Project:** a Bengali multimodal reasoning benchmark, reproducing VMMU
(Vietnamese, 2508.13680v4) for Bangla. Sources are NCTB Class 9–10 textbook
figures; questions are written by student annotators, per instructor
instruction.

---

## 2026-07-13 — Study VMMU

Cloned the VMMU repository, extracted all 47 pages of the paper, and pulled the
2,548-question Vietnamese dataset.

Built a dual-modality analysis corpus. Tesseract OCR for text, Gemini 2.5 Flash
for visual structure. 1,381 images processed. OCR proved near-useless on IQ
figures (gibberish) while VLM read 4×4 number grids and geometric matrices
cleanly — which set the pattern for everything after: OCR alone loses the
diagram, VLM alone loses fine text.

**Paper findings recorded** (these are the targets we reproduce):
OCR not the bottleneck · SOTA 66% · thinking models 73–86% · Split-MM +6pp ·
English translation −2.3pp · visual ablation −21pp · open-source 35.5%

## 2026-07-22 — Vision pipeline protocol written down

Discovered other sessions could not reproduce the OCR+VLM approach. Wrote
`Archive/vision_pipeline_universal.md` as a generic, agent-agnostic protocol and
registered it as a loadable skill.

## 2026-07-24 — Novice collection pipeline

Instructor decision: student annotators are novices and will not write JSON, so
collection is an Excel template. Built `merge_submissions.py` to convert
contributor spreadsheets plus an `images/` folder into a single JSON.

**Schema agreed with instructor:** image + question + 4 MCQ options + correct
answer + description of why. Bangla only. English deferred.

## 2026-07-25 — Four formats, and the Bangla font problem

Generated VMMU's four question representations from Split-MM. First attempt used
PIL/matplotlib and produced **unreadable Bangla** — both render character by
character with no OpenType shaping, so conjuncts broke.

**Fix:** switched to Chromium via Playwright, which has HarfBuzz built in.
Bangla conjuncts then rendered correctly. This is why `generate_formats_final.py`
exists and the earlier `generate_formats*.py` files do not.

## 2026-08-07 — Dataset collection plan

`bangla_dataset_plan.md`. 1,000–1,800 questions target, Physics/Chemistry/
Biology first, NCTB Class 9–10 as source.

## 2026-10-01 — Student submissions arrive and are audited

Five contributors: Jinar (Chemistry), Nuha (Biology), Maria (Physics),
Meem (BGS), abdullah (3 demo rows).

First audit found **1,087 duplicate rows** and a chaotic spreadsheet structure
(one workbook with 1,000 rows of which only ~100 filled; two workbooks from
Jinar; a stale "Copy of" workbook). Answer keys were skewed to B at 36%.

## 2026-10-02 → 10-04 — Ingest pipeline built

`pipeline/` — idempotent, re-runnable, growth-tolerant.

| Decision | Reason |
|---|---|
| IDs are content hashes, not counters | a counter renumbers everything on every ingest |
| Quarantine, never silently fix | a broken row leaves master with a reason attached |
| Dedupe on (contributor, question, options) | including the image name kept both copies of Nuha's renamed figures alive |
| Contributor workbooks never modified | overrides applied on top, reversible by deletion |

**Image-name recovery:** 107 references resolved only after canonicalisation —
separator folding (`physics-page-131` → `physics_page_131.png`), typo folding
(`flowcart` → `flowchart`), panel handling, and Bengali-digit normalisation.

**Figure-level override channel:** discovered that `visual_type` had been written
to match the filename each annotator typed, not the actual figure. Five figures
corrected (four mitosis diagrams `photo`→`diagram`, one karyotype grid
`flowchart`→`table`). Rows corrected this way report `visual_type_conf =
confirmed` rather than `guess`, so they read differently in reports.

**State at end of this phase: 1,551 clean rows, 58 held back, 0.4% of rows lost
to deduplication, verified idempotent across two runs.**

`bangla_audit/PROBLEMATIC_ROWS.md` — 55 rows needing a human, grouped by
contributor with sheet and row number. Meem excluded at the user's request.

## 2026-10-05 — Answer-key audit

Stratified random sample, seed 20261005, proportional by contributor. I read
each figure and judged the key myself.

**65 sampled. 1 wrong key. 0 wrong in the 62 rows outside Meem.**

Meem's row 3 is genuinely wrong: the question asks which discrimination the table
reveals, the key says "defence or military", and the table has no such row —
only services, education and illiteracy.

Earlier I had claimed four Meem planet-label errors. **I withdrew all four** —
at 3–5× zoom the label `A` sits next to an orbit ring with no leader line to any
body, and I had inferred the answer from orbital position rather than reading a
label that attaches to it.

**A defect only reading can find:** 2 of 22 images inspected did not support
their question (`physics_page_172.png` is a thermometer with no A or C points;
`physics_page_84.png` is an empty recording table, but the question asks for a
graph). No automated check catches this — the blank-image detector found nothing
because both images carry a full table's or diagram's worth of ink.

## 2026-10-05 — Model access: everything changed

| Finding | Detail |
|---|---|
| Original Gemini key dead | 400 `API_KEY_INVALID` — the `AIza` key in `vlm_analyze.py` expired |
| `~/.config/opencode/keys.md` found | my earlier "no working API" conclusion was wrong; I had only searched the project directory |
| OpenRouter works, with a hard cap | 465 models, 134 vision, but per-model prompt-token ceilings of 191–1434 block **every image prompt** on Sonnet-4, GPT-4.1, GPT-5, o3, o4-mini, Qwen2.5-VL-72B |
| Google `AQ.` keys work directly | different key format from the dead `AIza` one; 61 models, no OpenRouter cap |
| **No thinking model is reachable** | `gemini-3.1-pro-preview` and `gemini-pro-latest` return QUOTA on both AQ keys; `gemini-2.5-pro` is NOT FOUND |

Confirmed usable with images: Gemini-2.5-Flash, Gemini-3-Flash,
Gemini-2.5-Flash-Lite, Gemini-3.1-Flash-Lite-Preview, `gemini-flash-latest`,
Gemma-3-27B, Mistral-Small-3.2, Llama-4-Maverick.

**Hardware is a dead end for this:** GTX 1080 Max-Q has 8 GB VRAM and a current
driver, but torch is `2.13.0+cpu` so it cannot see the GPU at all, and only ~7 GB
disk is free. Not an evaluation machine.

Decision taken: OpenRouter ruled out, direct Gemini only, OCR experiment first.

## 2026-10-05 → 10-06 — OCR experiment (VMMU §4.1 reproduction)

**Subset:** 210 questions seeded and stratified by visual type, collapsed to 155
distinct figures; 131 contain embedded text.

**Reference:** Gemini, image only. Deliberately never shown the question or
options — otherwise it reconstructs labels from context and "reads" text that is
genuinely illegible, which would penalise the OCR engines for the wrong reason.
Verified 5 of 7 sampled references by eye; all faithful, one spelling error found
and corrected (`অ্যাদ্রেনাল` → `অ্যাডরেনাল`).

**Result:** Tesseract BLEU 19.19 · token-F1 31.33 · bag-CER 55.04 · WER 80.64.
RapidOCR 0/1478 Bangla words — dropped.

**Conclusion:** for Bangla textbook figures classical OCR is unusable. VMMU found
OCR was *not* the bottleneck for Vietnamese. This is the opposite and stronger.

## 2026-10-06 — Three measurement bugs found in my own work

Recorded because each would have produced a wrong published number.

1. **`TESSDATA_PREFIX` hid `eng.traineddata`.** It pointed at a custom dir with
   only `ben` and `vie`, so Tesseract silently missed every Latin and chemical
   symbol. Copied `eng` in and re-ran.
2. **Wrong page-segmentation mode.** Used `--psm 6`, which assumes one uniform
   text block — wrong for scattered diagram labels. A sweep of psm 3/4/6/11/12
   showed psm 6 worst, understating English recovery by 15 points. Now PSM 11.
   Also learned PSM 6 scores a deceptively good bag-CER by over-emitting, so a
   metric must be cross-checked against over-emission.
3. **Sequence-CER was the wrong primary metric.** It is order-sensitive, and
   figure labels have no reading order, so it charges for reordering. Added
   multiset bag-CER as primary.

**The control test that should have come first:** Tesseract on clean English prose
at 300 DPI scores BLEU 100.00, CER 1.27, WER 0.00. The engine is fine; figure
geometry is the problem.

## 2026-10-06 — RapidOCR dropped, project logged, private repo opened

**RapidOCR removed** from the OCR pipeline. It recovered 0 of 1,478 Bangla words,
so there was nothing further to measure. Its output stays in `ocr_subset.json` so
the decision remains auditable.

**`PROJECT_LOG.md` created.** No narrative log existed before; `pipeline/README.md`
documents code and `Archive/OCR_RESULTS.md` documents the OCR work, but neither
carries history. Every subsequent milestone gets a dated entry there.

**Credentials scrubbed.** Ten files carried hardcoded API keys — five Google
`AQ.` keys in `vlm_*.py`, one dead Google `AIza` key in `vlm_analyze.py`, one
OpenRouter key in `vlm_analyze_v2.py`, and — my own mistake — a live key quoted
into `Archive/pipeline_reference.md`. All now read from `~/.config/opencode/keys.md`
through `secrets_loader.py`, which lives outside every repository.

**Private repo opened:** https://github.com/abdu11ahmahm00d/bangla-multimodal-benchmark
First commit `b04d816`, 148 files, 6.09 MB, branch `main`.

Deliberately not committed:

| Excluded | Size | Reason |
|---|---|---|
| `dataset/` | 1,029 MB | VMMU corpus, belongs to the upstream authors |
| `nctb_bangla/` | 319 MB | duplicate renders and templates |
| `collected bangla data/` | 139 MB | **NCTB textbook figures, not ours to redistribute** |
| `VMMU/`, `*.pdf`, `paper_text.txt` | 53 MB | upstream clone and someone else's paper |
| figure copies under `bangla_audit/`, `issue-showcase/` | 88 images | duplicates of the textbook figures, same copyright status |

The figure paths are all recoverable from `pipeline/out/master.json`, so the
repository is self-describing without redistributing the images.

One lesson from the setup: `git rm --cached` fails silently when a file is
staged with content differing from both the index and HEAD, and `.gitignore`
has no effect on already-tracked files. `git reset` then `git add -A` is the
reliable sequence.

---

## 2026-10-06 - Format OCR cost measured without a VLM

VMMU attributes its ~6-point Split-MM vs Integrated-MM gap to layout interference:
text and figure in one image force the model to OCR its own question. That claim
normally needs a VLM. It does not — we know exactly what we rendered, so a
deterministic OCR engine can measure how much survives the round trip through
pixels. 136 figures, Tesseract `ben+eng` PSM 11.

### Split-MM gives the question away free

| Format | question text | recovered |
|---|---|---|
| C Split-MM | passed as text | **100% by construction** |
| B Text-in-image-MM | rendered as pixels | **79.4%** |
| D Integrated-MM | rendered as pixels | **78.5%** |

About a fifth of the question is lost before reasoning starts — worse in Bangla,
the harder script. Figure text fares far worse either way (~34%).

### Layout interference, strictly controlled

The first pass was confounded and nearly reported. B and D embedded the figure at
**different widths** (760px vs 920px), so **107 of 136 figures were upscaled**,
median 1.68x in B and 2.03x in D. The raw B-vs-D gap of +3.77 mixed layout with
resolution, and "B beats C on figure recall" was purely a resolution artefact.

`controlled_b_vs_d.py` re-renders both arms with the figure pinned to 760px, so
only the layout differs:

| metric | B | D | B − D |
|---|---|---|---|
| question + option words | 61.35% | 59.03% | **+2.32** |
| figure words only | 34.96% | 33.60% | **+1.36** |
| question + options, **Bangla only** | 73.12% | 69.55% | **+3.57** |

B better on 76 items, D better on 31, identical on 29.

**Interleaving costs 2.3 points, and most of that cost falls on Bangla** — the
mechanism VMMU proposes, observed directly, worst exactly where reading was
already hardest. D had *more* pixels and still read worse; pinning to equal size
*reduced* the gap from +3.77 to +2.32, so the resolution advantage D held was
masking part of the effect rather than creating it.

Full write-up: `Archive/FORMAT_OCR_COST.md`.

### What this does not establish

How much of the 2.3 points a VLM actually suffers. VLMs differ enormously in OCR
ability and VMMU's central finding is that good ones lose almost nothing here.
This predicts the *direction* of the format gap, not its magnitude. The VLM run
is still required.

---

## 2026-10-06 - The Bengali prose control overturned the headline finding

Ran the same control as English, but in Bengali: plain prose, same font, same
size, 300 DPI, same engine, only the script changing.

| Setting | BLEU | token-F1 | CER(seq) | WER | Bangla words |
|---|---|---|---|---|---|
| **Plain Bangla prose**, Tesseract `ben` | **88.81** | **94.47** | **8.91** | **8.78** | **91.7%** |
| VMMU Vietnamese, 5 proprietary VLMs (mean) | 89.01 | 94.30 | 6.59 | 9.33 | — |
| Bangla textbook figures, Tesseract | 19.19 | 31.33 | 55.04 | 80.64 | 42.1% |

**Tesseract on plain Bengali prose matches the five frontier VLMs that VMMU
scored on Vietnamese.** BLEU 88.81 against 89.01. token-F1 94.47 against 94.30.
WER 8.78, better than their 9.33.

### The earlier claim was wrong

Archive/OCR_RESULTS.md said "classical OCR is not a bottleneck that can be tuned, it is a
wall." Too strong, and this control refutes the natural reading. Corrected: **the
Bengali language is not the bottleneck, figure geometry is.** The `ben` model is
fine. What fails is text scattered around a drawing with no column structure —
and that is a fact about *NCTB textbook figures*, not about Bengali, and not
about Tesseract.

This also means VMMU's figures may simply be easier than ours, since their
figures were exam-page regions with text in a column. We have no Vietnamese
figure control and should not claim otherwise. Running our Tesseract settings
over the VMMU corpus would settle it.

### Three bugs this control caught, two of them mine

1. **Two-pass contamination.** An earlier version read the Bengali page with `ben`
   and `eng` as two separate Tesseract passes and concatenated them. The
   hypothesis became longer than the reference and WER came out at **105%** — my
   own method masquerading as catastrophic Bengali failure. Tesseract combining
   languages inside one pass is what the pipeline does; both controls now do
   that.
2. **`Counter(string)` counts characters.** The combined-language word recall ran
   `Counter(h2)` on a raw string rather than a token list, so it reported **0.0%**
   while token-F1 sat at 93.47 on the same text. Self-contradictory and I shipped
   it into the results file before noticing.
3. **PyMuPDF cannot shape Bengali.** Writing the control PDF with
   `page.insert_text()` would have laid out conjuncts as disconnected codepoints,
   measuring our renderer instead of Tesseract. Routed through Chromium instead,
   which shapes via HarfBuzz — the same reason `formats/build_formats.py` uses a
   browser.

The English-only control ran first and proved the engine worked, but said nothing
about `ben`. The Bengali control is the one that mattered, and it should have been
the first one.

---

## 2026-10-06 — VMMU's 15 models, verified against the paper text

Read out of `paper_text.txt` rather than recalled, because getting this list
wrong would corrupt every comparison we plan to publish.

**5 proprietary (§4.1)** — mean 68.70% on Integrated-MM

| Model | Thinking | Acc |
|---|---|---|
| Gemini-2.5-Flash | no | 50.71 |
| Sonnet-4.0 | no | 54.10 |
| GPT-4.1 | no | 60.19 |
| o3 | yes | 79.62 ± 4.03 |
| Gemini-3.0-Pro | yes | 73.20 |

**10 open-source (§A.6)** — mean 35.53%, five families paired small/large

| Family | Small | Large |
|---|---|---|
| Aya-Vision | 8B — 9.66 | 32B — 20.07 |
| Gemma-3 | 4B — 25.45 | 27B — 39.09 |
| Mistral | Small-3.2-24B — 31.88 | Medium-3 — 37.78 |
| Llama-4 | Scout — **stronger** | Maverick — **weaker** |
| Qwen-2.5-VL | 32B — **52.13** (best open) | 72B — 18.49 |

Three things worth copying into our own design:

1. **Aya-Vision-8B scored 9.66%, below the 25.9% random baseline.** Its OCR F1 was
   0.23 with CER 229% — it reads embedded text as nothing at all. A model can
   score below chance, and that is a data point about the model, not the
   benchmark.
2. **Scaling helps in only 3 of 5 families.** Gemma 4B→27B gained 13.6 points,
   but Qwen 32B→72B *lost* 33.6 and Llama-4 got worse going up. "Bigger is
   better" is unsafe as a default for a model list.
3. **The proprietary/open divide is not clean.** Qwen-2.5-VL-32B (52.13) beats
   Gemini-2.5-Flash (50.71) and nearly matches Sonnet-4.0 (54.10). The real
   separator is **thinking vs non-thinking**: 79.62 / 73.20 against
   60.19 / 54.10 / 50.71.

### Which of those 15 we can currently run

| VMMU model | Status |
|---|---|
| Gemini-2.5-Flash | ✅ direct Google + OpenRouter |
| Gemma-3-27B | ✅ OpenRouter (2/2) |
| Mistral-Small-3.2-24B | ✅ OpenRouter (2/2) |
| Llama-4-Maverick | ✅ OpenRouter (1/2) |
| Llama-4-Scout | ✅ reachable, 0/2 |
| Gemini-3.1-Flash-Lite | ✅ direct Google (not a VMMU model; extra) |
| o3 | ⛔ OpenRouter prompt cap 458 < ~1,559 needed |
| Sonnet-4.0 | ⛔ cap **191** — tightest in the list |
| GPT-4.1 | ⛔ cap 286 |
| Gemini-3.0-Pro | ❌ QUOTA on both AQ keys; `gemini-2.5-pro` NOT FOUND |
| Aya-Vision 8B / 32B | untested — expect the same collapse we measured |
| Gemma-3-4B, Mistral-Medium-3, Qwen-2.5-VL-32B | untested |
| Qwen-2.5-VL-72B | ⛔ cap 717 |

**6 of 15 reachable, and the exact non-thinking proprietary baseline is among
them. The entire thinking tier is missing** — o3 and Gemini-3.0-Pro are the two
models that produce VMMU's headline contrast. Until one is reachable we can
reproduce the Split-MM vs Integrated-MM finding but not the thinking gap.

---

## Open items

| Item | State |
|---|---|
| All four formats generated | done — 1,551 records each, `formats/` |
| **VLM evaluation not yet run** | next. Needs a reachable model; no thinking model available |
| No thinking model reachable | blocks the thinking-vs-non-thinking contrast |
| Answer key skewed: A 30.2 / B 36.4 / C 22.7 / D 10.8 | run raw first, then rebalance, compare |
| 55 rows held back | waiting on the next batch of images |
| 69 figures need a `visual_type` decision | `photo` cannot be bulk-remapped; 62 figures, 154 rows |
| 2 rows per contributor with image/question mismatch | needs a grounding pass |
| VMMU OCR reference not single-model | 135 of 155 references from `gemini-3.1-flash-lite-preview` after quota fallback |

---

## 2026-12-01 — Canonical state: every system at 136

All OCR systems cover the full **n = 136**. The earlier 134 / 125 / 129 / 122 / 34 / 28
counts are void. DeepSeek V4.1 Flash is added to the canonical table; Qwen3.5-4B is written
without the finetune suffix.

**Canonical figure-only reference (VMMU-aligned), sorted by F1:**

| System | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | 136 | figure crop | 76.6 | 74.0 | 37.8 | 20.6 | 54.1 | 57.2 | 55.6 | 60.2 |
| Qwen3-VL-8B | 136 | figure crop | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| Qwen3.5-4B | 136 | figure crop | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| Gemma-4-E4B | 136 | figure crop | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| Gemini 3.1 Flash Lite | 136 | page (D) | 90.4 | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| Nanonets-OCR2-3B | 136 | figure crop | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| Tesseract `ben+eng` (figure) | 136 | figure crop | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| RapidOCR | 136 | figure crop | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| dots.ocr | 136 | page (D) | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| Tesseract `ben+eng` (page) | 136 | page (D) | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |
| OvisOCR2 | 136 | figure crop | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |

The full-page reference table is in `ocr/OCR_TABLE.md`. Documents that carried a sub-136
count were quarantined under `stale/`, with `stale/DO_NOT_USE.md` stating that their numbers
are void. `AGENTS.md` is the entry point for every new session: canonical state, nothing
else.

## 2026-12-01 — LFM3-VL-2B added to the figure-only table

LFM3-VL-2B (official Q4_K_M GGUF + Q8 mmproj) ran headless on the same 136 figure crops
through llama.cpp b12855 (CUDA 12.4 build) on the GTX 1650. Thinking was disabled via
`chat_template_kwargs`, temperature was 0, and the prompt was the canonical transcription
prompt. n=136, 0 empty, 1 runaway, 2 exact matches. It places between RapidOCR and
dots.ocr.

| System | n | Input | Recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | 136 | figure crop | 76.6 | 74.0 | 37.8 | 20.6 | 54.1 | 57.2 | 55.6 | 60.2 |
| Qwen3-VL-8B | 136 | figure crop | 59.0 | 59.4 | 184.7 | 28.3 | 205.6 | 47.5 | 43.7 | 54.9 |
| Qwen3.5-4B | 136 | figure crop | 56.6 | 55.3 | 159.6 | 27.0 | 197.5 | 39.4 | 40.1 | 48.5 |
| Gemma-4-E4B | 136 | figure crop | 52.2 | 51.2 | 315.7 | 31.1 | 197.1 | 31.2 | 31.3 | 38.4 |
| Gemini 3.1 Flash Lite | 136 | page (D) | 90.4 | 43.6 | 348.4 | 4.2 | 301.3 | 23.6 | 4.6 | 6.9 |
| Nanonets-OCR2-3B | 136 | figure crop | 40.8 | 40.9 | 136.4 | 41.3 | 139.5 | 29.7 | 29.1 | 35.9 |
| Tesseract `ben+eng` (figure) | 136 | figure crop | 34.1 | 32.5 | 71.5 | 52.4 | 100.9 | 20.2 | 15.5 | 26.2 |
| RapidOCR | 136 | figure crop | 23.9 | 27.9 | 73.8 | 66.5 | 86.5 | 15.1 | 9.0 | 13.7 |
| LFM3-VL-2B | 136 | figure crop | 28.6 | 26.3 | 114.1 | 50.3 | 134.9 | 12.9 | 9.8 | 15.3 |
| dots.ocr | 136 | page (D) | 31.7 | 17.6 | 516.1 | 37.0 | 391.0 | 7.2 | 2.7 | 3.2 |
| Tesseract `ben+eng` (page) | 136 | page (D) | 30.5 | 16.4 | 485.4 | 38.0 | 392.7 | 5.4 | 0.8 | 1.5 |
| OvisOCR2 | 136 | figure crop | 15.4 | 14.9 | 84.1 | 74.7 | 89.3 | 5.5 | 3.3 | 11.6 |

Artefacts: `ocr/lfm3-vl-2b_ocr.json`, `ocr/lfm3-vl-2b_scores.json`,
`ocr/lfm3-vl-2b_runmeta.json`. Figure-crop run only; no page-input row.

## 2026-12-01 — Session close: English audit, local GPU stack, LFM3 row

- Audited `English_Translation_136.zip`: 136/136 ids match; questions, options and answers
  match `formats_en/manifest_en.json`; all 136 `figures/` are byte-identical to the Bangla
  crops. The blocked Bangla-vs-English comparison is recorded in `BLOCKERS.md` (no Bangla
  page renders, no Bengali font). Three figures are JPEG bytes named `.png`.
- Downloaded and SHA-256 verified outside the repo: `models/nanonets-ocr2-3b`,
  `models/dots-ocr`, `models/ovisocr2`, `models/lfm3-vl-2b` (Q4_K_M plus mmproj).
  `models/SHA256SUMS` lists all eight files. Gemma-4-E4B was not downloaded: its Q4_K_M is
  4.98 GB and cannot fit the 4 GB card.
- Built `bmmu/.venv` (Python 3.11, torch 2.14.1+cu130, transformers 5.24.1) and
  `bmmu/tools/llama.cpp-cu124` (llama.cpp b12855 CUDA 12.4; the CUDA 13.5 build fails PTX
  JIT on the installed driver). Neither is inside the repo.
- Ran LFM3-VL-2B headless on the 136 figure crops: Q4_K_M + Q8 mmproj, `-ngl 99`, thinking
  disabled, temperature 0. Results and the full 12-row table are in the entry above.
- Updated `README.md`, `ocr/OCR_TABLE.md`, `AGENTS.md`, `docs/CV_RAW_INFO.md` and
  `docs/methodology/methodology.html` for the new row and the 11-system/12-configuration
  count.

## 2026-12-27 - English arm package, submission bundles, English-136 runbook

Built `english_arm/` as a runnable replication of VMMU §4.4's Split-MM English ablation
on the 136-item sample: paired Bangla vs English MCQ accuracy, same figure crops, no page
renders, no Bengali font. Committed and pushed to `origin/main` at `72adb35` (only
`english_arm/` was pushed; other untracked files left alone). The commit subject carries
a UTF-8 BOM, cosmetic, not rewritten.

- `english_arm/`: `PROTOCOL.md`, `README.md`, `build_data.py`, `run_split.py`, `score.py`,
  `extract_answer.py`, `prompts/bn_split.txt`, `prompts/en_split.txt`,
  `data/manifest.jsonl` (136 rows), `data/bn|en/<id>.txt` (272), `images/` (136 crops,
  sha256-verified), `data/checks.json`.
- Build checks pass: GT agreement 136/136, no empty question/option, all image hashes
  match `data/ocr136/manifest.json`. Runner and scorer smoke-tested against a dead
  endpoint (errors recorded per item, no overwrite of answered items).
- Translator caveat carried in the package: EN text is `ocr/english_136.json`,
  machine-translated by `gemini-2.5-flash` (120) and `gemini-3.1-flash-lite-preview` (16),
  not human-verified. VMMU used o3 plus human checks; this is the one deliberate
  deviation. Report the two-model split wherever EN numbers appear.
- Regenerated `assets/ocr_metrics_submission.zip` (4,987 bytes, 12 files) with
  numbers-only `metrics.json` (n + 8 metrics per reference; no descriptive fields,
  README or manifest). Extracted to `assets/ocr_metrics_submission/` and verified zero
  non-numeric values.
- Built `assets/integrated_mm.zip`: 1,551 PNGs, 87.5 MB, extracts to
  `integrated_mm/<id>.png` (Format D pages). Sent to Meem (`8801764277119`) with no text.
- Fixed the WhatsApp bridge (`405 Client outdated`): updated `go.mau.fi/whatsmeow` to
  `v0.0.0-20261208180039-2e604102efac` (client `2.3000.1054751086`), rebuilt and
  restarted; existing `store/whatsapp.db` session reused, no QR. Backups
  `whatsapp-bridge.exe.bak`, `go.mod.bak`, `go.sum.bak`.
- Drafted four tentative paper titles (catchy main, technical subtitle) and an
  unslopped abstract; `SPEC.md:62` and `SPEC.md:85` still point at nonexistent
  `stale/ocr/OCR_TABLE.md` (canonical is `ocr/OCR_TABLE.md`).

### How to run the English 136

Local llama.cpp (one server on `VLM_PORT`, thinking off, temperature 0, `max_tokens` 256):

```powershell
py -X utf8 english_arm\build_data.py                       # (re)build + verify data
$env:VLM_MODEL='qwen3.5-4b-hauhaucs'; $env:VLM_PORT='8085'
py -X utf8 english_arm\run_split.py --arm both             # BN + EN, checkpointed/resumable
py -X utf8 english_arm\score.py --run qwen3.5-4b-hauhaucs  # paired BN vs EN
```

Hosted (any OpenAI-compatible endpoint):

```powershell
$env:VLM_MODEL='<model-id>'; $env:VLM_BASE_URL='https://openrouter.ai/api/v1'
$env:VLM_API_KEY='<key>'
py -X utf8 english_arm\run_split.py --arm both
py -X utf8 english_arm\score.py --run <VLM_RUN_NAME>
```

Options: `--arm bn|en|both`, `--limit N` (smoke), `--max-tokens`; `VLM_RUN_NAME`
overrides the result stem, `VLM_THINKING=on` for a separate thinking arm. Outputs:
`results/<run>_bn.json`, `results/<run>_en.json`. Scorer reports per-arm accuracy over
all items (primary), extraction rate, truncation, Wilson 95% CI, paired delta EN − BN,
and four flip counts. BN vs EN is paired; never compare EN Split-MM to any other format
or OCR row. No model runs have been executed yet — only the package and smoke test.

## 2026-12-29 - English arm closed, DeepSeek EN page OCR, metrics consolidated

The English arm now covers every system that has a Bangla row: seven in the paired
Split-MM contrast (Gemini 3.1 Flash Lite, Qwen3-VL-8B, Qwen3.5-4B, Nanonets-OCR2-3B,
Gemma-4-E4B, LFM3-VL-2B, OvisOCR2) and four as EN page-input transcription (DeepSeek
V4.1 Flash, dots.ocr, Tesseract `ben+eng`, RapidOCR). Bangla canonical files were not
touched: `README.md`, `AGENTS.md` and `ocr/OCR_TABLE.md` stay Bangla-only, and the EN
rows live only in `english_arm/RUN_REPORT_EN.md`.

- DeepSeek V4.1 Flash, EN page (D) input, 136/136, no errors, no empty transcripts.
  Full EN page reference: recall 91.8, F1 91.7, CER-seq 9.3, bagCER 4.3, WER 13.9,
  BLEU 86.5, ANLS-W 86.9, ANLS-C 91.1. Figure-only reference on the same transcripts:
  recall 72.4, F1 33.4, CER-seq 867.3, bagCER 13.8, WER 503.3, BLEU 16.8, ANLS-W 4.3,
  ANLS-C 4.2. Question recall 99.4%; the figure-region recall is 72.4% and 102 of the
  136 figures contain Bangla, so the lower second row is the untranslated figure script,
  not misreading.
- EN OCR list is now four systems against both references, eight rows
  (`english_arm/RUN_REPORT_EN.md`). Page input is carried in the column and is not a
  Split-MM row; figure crops are byte-identical across arms.
- Consolidated `english_arm/metrics_en.json` and `english_arm/EN_METRICS.md`: seven
  Split-MM rows and eight OCR rows, cross-checked against the run results with zero
  mismatches. `english_arm/EN_METRICS.png` carries the same numbers as one poster.
- Translator caveat stays on every EN surface: question and options are machine
  translations (`gemini-2.5-flash` 120 items, `gemini-3.1-flash-lite-preview` 16), not
  human-verified. Text inside figures stays Bangla in both arms. Majority baseline is
  39.0%.
- Built and sent `English_Arm_Full_Metrics_2026-12-29.zip` (1,045,569 bytes, 50 files:
  report, metrics, poster, results JSON, code) to Meem at 15:19 BST, no caption. Run
  logs, probes, prompt drafts and internal bookkeeping were excluded.
- Delivery board #5 was not updated; all ten `T-00x` cards still read Todo since
  2026-10-25.

## 2026-12-30 - T-001 format fix and the forced A/B/C/D re-run

T-001 changed the rendered pixels for formats B and D, so every stored A/B/C/D
score on this repo became stale. Formats now in force:

- **A text-only**: question and options as text, no image.
- **B text-in-image-MM**: question and options rendered as pixels only, no figure.
- **C split-MM**: question and options as text plus the source figure as a separate
  image.
- **D integrated-MM**: question and options as text wrapped around the figure at
  its exact native source pixel width. Figures wider than the 936px content column
  are drawn on a widened page (`source_width + 64 + 260`); 175 of 1,551 items use a
  widened page. Every record has a D image and a non-null `integrated_mm` path.

`formats/verify_formats.py` passes all four gates on all 1,551 records, including
gate (b) D native width with no exemption list (min rendered/source = 1.0000).

Re-run: qwen3.5-4b-hauhaucs Q4_K_M, llama.cpp llama-server on port 8085, flags
`-ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 8192 -n 256 -np 1 --jinja --temp 0`,
temp 0, thinking off, max_tokens 256, same fixed 200-item sample as the published
run (key A62 B51 C48 D39; BGS 6, Biology 72, Chemistry 52, Physics 70).
Artefacts: `eval/qwen3.5-4b-hauhaucs_t001.json`,
`eval/qwen3.5-4b-hauhaucs_t001_scores.json`,
`eval/qwen3.5-4b-hauhaucs_t001_repeat.json`, run card
`eval/RUN_qwen3.5-4b_t001.md`. Published pre-T-001 files were not modified.

| format | accuracy | extraction | acc\|parsed | mean tokens |
|---|---|---|---|---|
| A text-only | 76.5% | 100.0% | 76.5% | 4.0 |
| B text-in-image | 46.0% | 100.0% | 46.0% | 4.0 |
| C split-MM | 75.5% | 100.0% | 75.5% | 4.0 |
| D integrated-MM | 47.0% | 100.0% | 47.0% | 4.0 |

Paired vs C: A − C +1.0 [−4.5, +6.5] not resolved; B − C −29.5 [−38.0, −21.0]
RESOLVED; D − C −28.5 [−37.5, −19.5] RESOLVED. Agreement A↔C 83.5%, B↔C 41.5%,
D↔C 39.0%. (C row, contrasts and agreement rescored 2027-01-01 after the
parser fix.)

Sanity gates: G0 PASS (200), G1 PASS (91.7%), G2 PASS (100.0% worst), G3 PASS
(0.0%), G4 PASS (TVD 0.12), G5 PASS (100.0% on 12 items × 4 formats), G6 PASS
(4 distinct). Verdict: ADMISSIBLE.

Published pre-T-001 reference only (different B and D pixels, never merged):
A 75.5%, B 45.5%, C 74.5%, D 48.5%.

## 2026-12-30 - Position bias and confidence on the format-D run

T-005 position bias, from `eval/qwen3.5-4b-hauhaucs_t001.json` (n=200,
options in fixed source order; `eval/POSITION_BIAS.md`): every format rejects
the uniform 25% letter share (A χ²=34.92 p=1.27e-07; B χ²=44.28 p=1.32e-09;
C χ²=54.04 p=1.10e-11; D χ²=29.40 p=1.85e-06; C rescored 2027-01-01 after the
parser fix). Formats A, B and C favour
letter A at 40.0%, 37.0% and 45.0% of items; format D favours B at 39.0%.
Majority-label shares: A 40.0%, B 37.0%, C 45.0%, D 39.0%, all above the 31.0%
true majority baseline. Accuracy by ground-truth letter D is 23/39 (59.0%) in
each of the four formats independently (only 8 of those 39 are the same ids
correct in all four, so the counts coincide, not the items). No shuffle run
exists, so these are the unshuffled position-bias baselines only.

T-006 confidence on format D, single call (contaminated; kept untouched in
`eval/CONFIDENCE_D.md`): asking for the letter and a confidence percentage in
the same call changed the answering process. Accuracy fell from 47.0% to 31.5%
and only 75 of 200 letters matched the plain D run. Mean stated confidence
77.0%, ECE 46.0 points, Brier 0.4169. This ECE is measured on a different
answering process and is unusable as a calibration claim.

T-006 two-stage confidence (`eval/confidence_d2.py`,
`eval/qwen3.5-4b-hauhaucs_t001_confD2.json`, `eval/CONFIDENCE_D2.md`,
`eval/confidence_ece.py d2`): stage 1 is the plain D letter (n=200, accuracy
47.0%); stage 2 sends the same D page with that letter and asks only for a
confidence percentage (temp 0, max_tokens 32, thinking off). 200/200 items
scored, 0 unparseable confidence (none imputed), 0 stage-2 replies printed a
letter (0 disagreed with stage 1). Mean stated confidence **88.6%** against
**47.0%** accuracy: **overconfident by +41.6 points**; ECE 42.1 points; Brier
0.4112. End pile-up reported as-is: 4 items said 0%, 21 said 100%; most
answers sit at 80-100%. Single-call vs two-stage side by side: accuracy 31.5%
vs 47.0%, mean confidence 77.0% vs 88.6%, ECE 46.0 vs 42.1 points.

## 2026-12-30 - English formats rebuilt to T-001 parity

- `formats_en/` rebuilt to T-001 parity: B renders text block only (no figure),
  D renders the figure at native source pixel width with text wrapping, widened
  pages for 15 sources wider than the content column (recorded in
  `formats_en/D_native_width_widened_en.json`). Option labels stay Latin A/B/C/D.
- 136 items rendered (A/B/D). `formats_en/verify_formats_en.py` exits 0
  (OVERALL PASS): B no figure, D native width, no answer key, Latin labels.
- `formats_en/FORMAT_AUDIT_EN.md` written (counts, widened ids, median PNG sizes,
  commands).
- EN page rows re-measured on new renders: Tesseract `ben+eng --psm 11`
  (Recall 74.3 vs 71.2, F1 74.9 vs 72.6) and RapidOCR (Recall 58.4 vs 54.5,
  F1 65.3 vs 61.9). Run/scores files: `ocr/*_en_page_t001_*`.
  `ocr/PAGE_ROWS_EN_T001.md` written; DeepSeek V4.1 Flash and dots.ocr not
  re-measured (DeepSeek needs a free-tier app session; dots.ocr weights gone).
- Bangla side untouched (`ocr/PAGE_ROWS_T001.md` cited, not rewritten).

## 2026-12-31 - T-012 proposed model trained on Kaggle T4

- QLoRA on `Qwen/Qwen2.5-VL-3B-Instruct` (LoRA r=16, alpha=32, dropout 0.05 on
  q,k,v,o + MLP, vision tower frozen, 4-bit NF4, AdamW 1e-4, seed 20261005),
  trained on Kaggle T4 because the local 8 GB Pascal cannot hold the recipe
  reliably. Kernel `amaggle/bangla-mcq-t012-qlora` v2 COMPLETE 01:43 Dhaka;
  dataset `amaggle/bangla-mcq-t012` v2 private, 402 files.
- Split train 1,216 / val 135 / test 200. The test set is the frozen T-004
  pilot: the prediction id set was asserted identical (200/200) and disjoint
  from train and val. No test item entered training or model selection.
- Test accuracy **73.5% (147/200), 95% CI [67.0, 79.5]**, extraction 100%
  (all 200 outputs a single braced letter, 4 distinct strings). Macro F1 73.9%
  (CI [67.4, 79.7]) and macro recall 74.3% (CI [68.0, 80.1]) against C_BN's
  75.5% and 73.6% (C_BN revised 2027-01-01, see below); weighted F1 73.6%.
  Model size 2.06 B parameters, 29.93 M trainable, 114.3 MB adapter. Paired
  against qwen C_BN: **-2.0 points, 95% CI [-10.0, +6.0]**, not excluding zero.
  Per-item agreement 61.5% (both right 116, ours only 31, baseline only 35,
  both wrong 18).
- Compute: 78 min wall clock, 5.18 GB peak VRAM, 29,933,568 trainable of
  2,063,958,016. Early stop after 2 epochs (val 80.74% then 78.52%); the adapter
  fits the 1,216 training items almost exactly, so the best adapter is epoch 0
  and more capacity is not the lever — more data is.
- Error redistribution, not removal: Biology +11.1 and photo +5.3, Chemistry
  -17.3 and formula -17.9 against C_BN. Clears the majority floor (31.0%) and
  meets the pre-registered threshold (within 5 points of C_BN, actual -2.0)
  without improving on the baseline.
- Bundle in `kaggle/` (builder, training script with a `TRAIN_MAX_SECONDS`
  guard, kernel metadata, README); artifacts in `kaggle/output/`. Runbook
  §16.8 added: queued kernels count against the 2-session cap, so a stray probe
  kernel can keep a real run QUEUED indefinitely.
- Adapter published as a public Hugging Face model repo,
  `abdu11ahmahm00d/bangla-mcq-qlora-qwen2.5-vl-3b`, so it can be shared by link
  instead of carried locally: adapter, tokenizer/processor configs, model card,
  aggregate metrics, training script. Per-item predictions were left out on
  purpose - publishing them would release the pilot's answer key, and that set
  is the benchmark's held-out test data.

## 2027-01-01 - C_BN baseline parser fix (owner decision)

- Owner chose to fix the parser rather than keep the frozen row: 4 C_BN replies
  in the T-001 record were correct answers written as Bangla-script Latin
  letters (`{ড}` = D, `{ব}` = B) that `eval/extract_answer.py` could not map
  (ক/খ/গ/ঘ only). Added `ড`→D and `ব`→B to `BN_LETTER`; tests added to
  `eval/test_extract.py` (46/46 pass). Vendored copy in
  `english_arm/extract_answer.py` synced; 0 of 400 EN replies change under the
  new mapping.
- Rescored `eval/qwen3.5-4b-hauhaucs_t001.json` and
  `eval/qwen3.5-4b-hauhaucs_t001_scores.json` from the stored raw replies (only
  the 4 C predictions changed). C_BN: 73.5% (147/200, 98% extraction) ->
  **75.5% (151/200, 100% extraction)**, 95% CI [69.5, 81.5], macro P 82.0,
  macro R 73.6, macro F1 75.1, weighted F1 75.0. A_BN, B, D unchanged.
- Ripples propagated: `eval/PROPOSED_MODEL.md` §9 (table, per-class, paired
  stats, per-subject and per-visual-type tables, reading),
  `tasks/scheduled/T-012.md`, this log, `WORK_QUEUE.md`,
  `eval/RUN_qwen3.5-4b_t001.md` (C row, format contrasts A-C +1.0 CI
  [-4.5, +6.5] not resolved; B-C -29.5 resolved; D-C -28.5 resolved),
  `eval/POSITION_BIAS.md`, `eval/TRANSLATION_RESULTS.md` (C_BN 75.5,
  C_EN - C_BN +12.0 CI [+5.5, +18.5], 37/13/150, C_BN - A_BN -1.0).
- T-012 vs C_BN paired difference becomes **-2.0 points, 95% CI [-10.0, +6.0]**
  (both right 116, ours only 31, baseline only 35, both wrong 18; agreement
  61.5%). The fine-tune still meets the within-5-points threshold.
- The pre-T-001 published files (`eval/qwen3.5-4b-hauhaucs.json` and
  `_scores.json`) still hold 4 unparsed replies from that run and were left
  untouched: they record a different render and are reference-only.

## 2027-01-01 - T-011 and T-005 results (Freebuff session 1)

T-011 (optional) ROC/AUC on the format-D verbalized confidence
(`eval/AUC_CONVERGENCE.md`, `eval/auc_convergence.py`, `eval/auc_convergence.png`;
source `eval/qwen3.5-4b-hauhaucs_t001_confD2.json`, n=200, 0 dropped):
- AUC **0.6444**, 95% CI [0.5732, 0.7150] (bootstrap over items, 1,000
  resamples, seed 20261005). The CI excludes 0.5, so the gate sentence ("no
  evidence the model distinguishes its own correct answers") is not triggered:
  stated confidence ranks correct above incorrect answers better than chance,
  but weakly.
- Convergence on the first k items in run order, k = 10..200: settling
  **k = 190** (delta < 0.02 over trailing 20 items for every later grid point;
  delta at k=200 is 0.01996). Stage-1 accuracy 47.0%.
- Independent recompute by the orchestrator matched AUC to 4 decimals and the
  CI to +-0.004 (bootstrap stream ordering only).

T-005 option shuffle, Split-MM only, same 200 ids, 3 permutations
(`eval/SHUFFLE_RESULTS.md`, `eval/shuffle_run.py`,
`eval/shuffle_20261006.json`, `eval/shuffle_20261007.json`,
`eval/shuffle_20261008.json`; 200 items each, 100% extraction):
- accuracy 76.5% / 74.0% / 73.0%, pooled **74.5%** (447/600) vs unshuffled C
  75.5%; paired delta **-1.0 pp, 95% CI [-7.0, +5.2]** (pooled, 10,000
  resamples, seed 20261005; per seed +1.0 [-6.5, +8.5], -1.5 [-8.5, +5.5],
  -2.5 [-10.0, +5.0]). Shuffling the options does not change accuracy.
- same-content consistency 67.0% / 69.5% / 63.5%, pooled **66.7%** (400/600):
  one third of the chosen contents change when the letters move.
- per-position accuracy (pooled): A 96.5% (137/142), B 77.2% (105/136), C 62.8%
  (98/156), D 64.5% (107/166). A strong A-position advantage survives shuffling.
- predicted-letter distribution (pooled) 248/127/115/110 vs key 142/136/156/166,
  **TVD 0.177** (per seed 0.170/0.190/0.180; unshuffled C reference 0.165). The
  A skew is a position preference, not an option-content effect.
- VMMU reference (`SPEC_SECONDARY_ANALYSES.md` 5): shuffle -0.33 pp. Ours -1.0
  pp pooled; both null.
- Orchestrator recompute from the three json files matched every number above.

## 2027-01-01 - T-010 results tables, transfer verdicts, figures

- `eval/RESULTS_TABLES.md` (new): main MCQ table (A/B/C/D n=200 with 95% CIs and
  extraction, majority/random baselines, T-012 QLoRA 73.5% [67.0, 79.5],
  A_EN 83.0% / C_EN 87.5%, T-009 full-set row marked NOT YET PRODUCED), the
  VMMU-vs-ours transfer table, and the two figure captions.
- VMMU transfer verdicts: option shuffle (A.2) **transfers** (pooled delta
  -1.0 pp CI [-7.2, +5.2], but predicted-letter A share 41.3% and TVD 0.177:
  position skew persists); verbalized confidence + ECE (A.4) **transfers**
  (mean conf 88.6%, accuracy 47.0%, ECE 42.1 pts CI [35.3, 48.9] vs VMMU 80.69
  / 32.02); English translation (4.4) **does not transfer** (+12.0 pp CI
  [+5.5, +18.5] vs VMMU -2.30); image-required split (A.1) **untestable** -
  T-008 waits on T-002 human labels (0/200 filled), no number invented.
- Figures: `eval/fig_position_accuracy.png` (accuracy by ground-truth letter,
  A/B/C/D, n=200) and `eval/fig_translation_contrasts.png` (three paired
  translation contrasts with 95% CI error bars); generated by
  `eval/make_figures.py`; `eval/CONFIDENCE_D2.png` pointed to for the reliability
  diagram.
- Orchestrator recompute matched the new CIs to within +-0.5 pp (bootstrap
  stream ordering only): T-004 A 76.5 [70.5, 82.0/82.5], B 46.0 [39.5, 53.0],
  C 75.5 [69.5, 81.5], D 47.0 [40.0, 54.0]; C_EN 87.5 [83.0, 92.0] ext 97.5;
  A_EN 83.0 [77.5, 88.0]; ECE CI [35.5, 48.9]; position table and translation
  contrasts matched exactly. Fixed one alt-text sentence (C is highest on gt A,
  B and D; A is highest on gt C).

## 2027-01-01 - T-009 full-set ablation complete (1,551 x 4)

- `eval/qwen3.5-4b-hauhaucs_full.json` (new, 1,551 items x 4 formats = 6,204
  outputs), driver `eval/fullset_run.py` (new), scores
  `eval/qwen3.5-4b-hauhaucs_full_scores.json`, report `eval/FULLSET_RESULTS.md`
  (new). Protocol identical to T-004 (`eval/pilot_format.py`): same prompt,
  qwen3.5-4b-hauhaucs Q4_K_M on llama.cpp :8085, temp 0, thinking off
  (chat_template_kwargs enable_thinking=false), max_tokens 256.
- Per-format accuracy (%): A text-only 79.9, B text-in-image 50.4,
  C split-MM 81.0, D integrated-MM 55.0. Extraction 100.0% every format,
  6,204 scored outputs. Paired contrasts vs C: A -1.1 pp [-2.8, +0.5],
  B -30.6 [-33.4, -27.7], D -26.0 [-28.9, -23.1] (10,000 bootstrap resamples,
  seed 20261005, percentile).
- Pilot vs full: on the same 200 pilot ids the full-set C matches pilot C exactly
  (75.5%, paired delta +0.0 pp, 95% CI [-2.5, +2.5]). Overall full-set C 81.0%
  (n=1,551) vs pilot 75.5% (n=200) = +5.5 pp, a sample-composition difference
  (the pilot is a balanced stratified subset), not a re-run drift.
- Sanity gates (`eval/sanity_gates.py`, G5 using the T-001 repeat 100.0%): G0-G6
  all PASS, verdict ADMISSIBLE. Wall clock finished 2027-01-01 18:41:59 Dhaka;
  summed per-call model time 255.4 min.
- Reliability note: the :8085 server crashed once near the end (items 1448-1550,
  all four formats erroring), so 104 items (103 all-error + 1 partial) were
  removed and re-run after restarting the server; the committed run file has no
  errors, every reply finished "stop", and re-extraction from the raw replies
  reproduces every stored prediction (0 mismatches). Orchestrator recompute
  matched every accuracy, extraction, CI, contrast and gate exactly.
- `eval/RESULTS_TABLES.md`: the "not available" T-009 row is replaced with the
  four n=1,551 rows (accuracy, 95% CI, extraction) and the pilot-vs-full note.
  `WORK_QUEUE.md` item 3 ticked.

## 2027-01-01 - dots.ocr page row re-measured on T-001 layout

- Weights re-downloaded to `D:\llms\Offlines` (Q4_K_M 1.12 GB, mmproj-Q8_0
  1.34 GB); served on llama.cpp :8083 and run over the 136 T-001 page renders
  with `ocr/dots_ocr_t001.py` (OCR-mode prompt "Use OCR mode to extract the text
  from the image.", temp 0). Finished 2027-01-01 19:22 Dhaka. Artefacts:
  `ocr/dots_ocr_page_t001_run.json`, `ocr/dots_ocr_page_t001_scores.json`,
  scorer `ocr/score_dots_page_t001.py`.
- Metrics (n=136, page D): Recall 73.9, F1 77.0, CER-seq 35.7, bagCER 22.0,
  WER 35.5, BLEU 58.6, ANLS-W 59.4, ANLS-C 62.2. Versus the pre-T-001 table B
  row: Recall +2.9, F1 +3.0, bagCER -1.6, BLEU +2.6; CER-seq, WER, ANLS-W and
  ANLS-C within 1 point. 0 errors, 0 empty transcripts; independent recompute
  from raw hyps matched the score file on all eight metrics.
- `ocr/PAGE_ROWS_T001.md` dots section updated from BLOCKED to the measured row;
  `ocr/OCR_TABLE.md` (canonical pre-T-001) left untouched; `BLOCKERS.md`
  resolution noted; `WORK_QUEUE.md` item 6 records the run.
