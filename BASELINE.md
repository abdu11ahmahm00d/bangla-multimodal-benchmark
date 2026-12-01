# THE BASELINE — read this before running any model

**This is the only baseline document.** If another file in this repository describes a
different sample, input or reference, this file wins; those files are history and live in
`Archive/` and `stale/` (do not use them).

Absolute path: `C:\Users\YourName\Documents\3rd_paper\BASELINE.md`
Live check of every number below: `py -X utf8 ocr/check_baseline.py`

**Canonical state (2026-12-01).** Every OCR system ran the full 136. The canonical scores
are in `README.md` and `ocr/OCR_TABLE.md`; `AGENTS.md` states the same for new sessions.
Anything under `stale/` is void and must not be quoted.

---

## 0. The two different "fours" — the one thing that gets confused

| | What it is | Values | Used where |
|---|---|---|---|
| **Four formats** (A/B/C/D) | *how the same question is delivered* | **4** | the format ablation; 1,551 renders each; **NOT** what the OCR table measures |
| **Visual types** | *what the figure is* | **7** | the stratification axis of the OCR sample |

**Four formats, seven visual types.** The OCR baseline uses **one** format (D) and **all
seven** visual types. Never say "four types of images" when you mean the OCR sample.

---

## 1. The corpus

```
pipeline/out/master.json
  1,551 questions        Biology 592 · Chemistry 577 · Physics 343 · BGS 39
  401 distinct figures   mean 3.87 questions per figure, max 20
  436 image files        collected bangla data/<annotator>/images/   (36 unreferenced)
  answer key             A 468 · B 564 · C 352 · D 167   (B 36.4%, D 10.8% — skewed)
```

Visual types over the collection: diagram 968 · formula 235 · photo 154 · table 111 ·
graph 46 · circuit 32 · flowchart 5.

---

## 2. The four formats — 1,551 renders each

Built by `formats/build_formats.py` (Chromium: Bangla needs HarfBuzz shaping; PIL breaks
conjuncts). `formats/manifest.json` is the join key — one row per record, all four formats.

| | Format | The model receives | Path | On disk |
|---|---|---|---|---|
| **A** | Text-only | question + options as text, no image | `formats/text_only/{id}.txt` | 1,551 |
| **B** | Text-in-image-MM | question + options **as pixels**, figure below | `formats/text_in_image_mm/{id}.png` | 1,551 |
| **C** | Split-MM | question as text, figure as a **separate file** | `pipeline/out/master.json` + source image | 1,551 (no render) |
| **D** | Integrated-MM | question text **wrapping around** the figure, one page | `formats/integrated_mm/{id}.png` | 1,551 |

**D is the page the OCR experiment is scored on.** Renders are 1000 px wide; a source figure
crop is ~225–255 px wide. Options print as ক/খ/গ/ঘ; `manifest.json` carries both
`ground_truth` (A–D) and `ground_truth_bn`.

---

## 3. The OCR sample — the baseline

Seeded draw (seed **20261005**), stored in `ocr/ocr_subset.json`.

```
155 figures   transcribed by Gemini
 └─ 136       carry a reference   ← PRIMARY BASIS, n=136
     └─ 126   verdict ok/partial  ← ROBUSTNESS CHECK (never the headline)
```

- **136 questions on 136 distinct figures** — verified one per figure, so figures do not
  cluster and no figure-level correction is needed inside this sample.
- Every system is scored on the same 136 references; `n` per system is what it actually ran.
- 10 of the 136 are not real OCR items (4 no embedded text, 3 unreadable, 3 missing-ref).
  They stay in the primary basis, and leave it in the robustness basis.
- Verified-clean subset moves recall by 0.8–1.0 points and changes no ranking. It is a
  check, never the number you quote.

**Visual types of the 136** (floor of 8 per type):

| diagram | formula | table | photo | graph | circuit | flowchart |
|---|---|---|---|---|---|---|
| 77 | 21 | 17 | 10 | 6 | 3 | 2 |

**Subjects of the 136:** Biology 52 · Chemistry 51 · Physics 30 · BGS 3. BGS n=3 supports no
per-domain claim.

**Reference verdicts (all 136 checked by eye):** 113 ok · 13 partial · 4 exclude ·
3 unreadable · 3 missing-ref. Measured defect rate **19%**, so CER is quoted as an **upper
bound**. Reference provenance: Gemini, image only, never shown the question or options
(otherwise it could reconstruct illegible labels from context): 132 rows
`gemini-3.1-flash-lite-preview`, 11 `gemini-2.5-flash`, 4 `gemini-flash-latest`, 8 unrecorded.

Rebuilding this sample is **forbidden** without restating n and re-running every system.
`ocr/build_subset.py` is at `TARGET=210` and would draw a different set — the warning in
that file is load-bearing.

---

## 4. Input condition — state it with every number

There are two legitimate input conditions. A run belongs to exactly one of them, and **runs
on different inputs are never comparable.**

| `OCR_INPUT` | Image fed | Size | What it measures |
|---|---|---|---|
| `figure` | `ocr_subset.json['img']` — the source crop under `collected bangla data/` | ~250 px | can the model read the figure alone |
| `page` | `formats/integrated_mm/{id}.png` — format D | 1000 px | can the model read the printed page (question + options + figure) |

Every run writes `ocr/<model>_runmeta.json` recording `input`, prompt, model and tokens.
Check the folder before trusting any historical row.

**Existing runs and their condition (audited):**

| input = **page** (format D) | input = **figure crop** |
|---|---|
| dots.ocr (n=136) · Tesseract `page render` row (n=136) · gemini-3.1-flash-lite (n=136) | qwen3vl-8b (n=136) · Qwen3.5-4B (n=136) · gemma-4-e4b (n=136) · nanonets-ocr2-3b (n=136) · ovisocr2 (n=136) · RapidOCR (n=136) · Tesseract `figure` row (n=136) |

Those historical runs predate `OCR_INPUT`; the mapping above was recovered from
`ocr_subset.json['img']`, from the runner each used, and from image dimensions.

**Do not read the page/crop split as model behaviour.** Same model, same pages:

| qwen3vl-8b | n | question-token recall | figure-token recall |
|---|---|---|---|
| given the **page**, asked for question + options + figure | 7 | **92.7%** | **57.2%** |
| given the **crop**, asked to transcribe | 136 | **5.5%** | 59.0% |

Given a page it transcribes the question about as completely as dots.ocr (92.7 vs 90.1) and
reads more of the figure (57.2 vs 31.7). The "VLMs ignore the question" reading is an input
artefact. The page-input probe is indicative only, but it is enough to forbid the behavioural interpretation.

---

## 5. Which reference, for which question

| Reference | File | Contains | Answers |
|---|---|---|---|
| **Figure-only** | `ocr_subset.json['reference']` | the figure's own labels | can it read a Bangla *figure*? (table A, primary) |
| **Full page** | `ocr/ocr_page_reference.json` | question + labelled options (ক/খ/গ/ঘ) + figure | can it reproduce the printed *page*? (table B) |

Scorer selectors: `OCR_REF=figure|page` (**check it against your run's input**),
`OCR_BASIS=all|ok` (136 / 126), `OCR_NORM=strip|raw`.

A page-input run scored against the figure reference is penalised for text it read correctly.
A figure-input run scored against the page reference is penalised for text it never saw.
Both mistakes are in this project's history; the runner now warns on a mismatch.

---

## 6. Decision tree — which baseline does this model get?

```
What are you claiming?
│
├── "model X can read a Bangla textbook figure"
│     sample    136 (seed 20261005), one question per figure
│     input     OCR_INPUT=figure      reference  OCR_REF=figure
│     compare   only against figure-input runs
│
├── "model X reproduces the printed page"   (VMMU Table 2 analogue)
│     sample    136, same ids
│     input     OCR_INPUT=page        reference  OCR_REF=page
│     compare   only against dots.ocr / Tesseract-page / Gemini
│
├── "does translating the text into English help?"   (VMMU §4.4)
│     sample    136, same ids, same figure crops
│     input     OCR_INPUT=page_en   (or Split-MM: English text + original figure)
│     reference OCR_REF=page_en
│     compare   PAIRED against the Bangla arm at the same input condition
│
├── "how much does the delivery format cost?"   (VMMU's +6pp claim)
│     sample    1,551 questions, or a balanced n=200 draw
│     input     all four formats A/B/C/D on the SAME ids
│     metric    MCQ accuracy, paired vs C, CI + majority baseline
│     status    UNRUN at scale; only qwen3.5-4b n=200 exists (secondary, pilot)
│
└── "how much text does the layout itself cost?"   (mechanism, no model)
      input     controlled B vs D at a pinned 760 px figure width
      result    interleaving costs 2.32 points of text recovery; 3.57 on Bangla
                (B better on 76 items, D on 31, identical on 29)
      script    ocr/controlled_b_vs_d.py
```

---

## 7. Run protocol — a new model follows this exactly

```powershell
# 0. one server only.  Verify: (Get-Process llama-server).Count == 1  and /health
# 1. transcribe (resumable; skips completed ids)
$env:VLM_MODEL='<model>'; $env:VLM_OUT='<model>-page'
$env:OCR_INPUT='page'; $env:OCR_BASIS='all'
$env:OCR_MAXTOK='2000'; $env:OCR_BUDGET='1500'
$env:VLM_PORT='8085'; $env:VLM_THINKING='off'
python -X utf8 -u ocr\vlm_ocr_local.py

# 2. score against the matching reference
$env:OCR_REF='page'; python -X utf8 ocr\score_vlm_ocr.py

# 3. read the canonical table: ocr/OCR_TABLE.md (n=136 everywhere)
```

Rules that are part of the protocol, not preferences:

1. **One model server at a time.** `-fa on` is not a synonym for `--flash-attn on` in
   `llama-cuda-new2`; stop the 8081 embedding server before a large model.
2. **`-c` (context) is a decoding parameter.** Re-running the same figures at a different
   `-c` changes the output. Never mix contexts within one table; record the launch line in
   the run card.
3. **`enable_thinking: false`** unless you are deliberately running the thinking arm —
   otherwise the model spends the whole budget in the reasoning channel and returns empty.
4. **Checkpoint every figure, run foreground in `OCR_BUDGET`-bounded chunks.** Detached
   children get reaped silently. Never pipe a long run through `Select-Object`/`tail`.
5. **An empty hypothesis is a retry, not a skip**, and never a data point: the runner drops
   empties at startup and does not checkpoint them.
6. **Same prompt for every item in a table.** Changing the prompt mid-run makes the
   aggregate meaningless; re-run the whole set instead.
7. **Assert zero error records** and spot-check one payload before quoting an aggregate.
   "200/200 complete" has before meant 672 error strings.
8. **Report `n` as what ran**, plus extraction rate and degeneracy. Partial rows are marked,
   never padded.

---

## 8. The English arm (VMMU §4.4)

VMMU translated the Split-MM text (questions and options) into English and kept the visual
evidence crop **unchanged**, then re-ran every VLM. Result: **−2.30 points on average**, a
drop for every model. The same arm exists here.

**What was translated:** the question and the four options, for the same 136 ids.
**What was not:** the figure pixels. Any text inside a diagram therefore stays Bangla —
the same asymmetry VMMU accepted, and the reason the figure-only reference is unchanged
between arms.

| artefact | contents |
|---|---|
| `ocr/english_136.json` | `{id: {question_en, options_en{A..D}, model}}`, 136 items |
| `formats_en/text_only/{id}.txt` | format A in English |
| `formats_en/text_in_image_mm/{id}.png` | format B in English |
| `formats_en/integrated_mm/{id}.png` | format D in English (the page the arm is scored on) |
| `formats_en/manifest_en.json` | join key, one row per item |
| `ocr/ocr_page_reference_en.json` | English question + labelled options + unchanged Bangla figure text |

Format C (Split-MM) needs no render: English question/options from `english_136.json` plus
the original figure file. That is the only arm VMMU itself ran.

```powershell
# translate (resumable, batched; TRANS_BUDGET / TRANS_BATCH cap a run)
py -X utf8 ocr\translate_english.py
# render A, B, D for the English arm
py -X utf8 formats\build_formats_en.py
# page reference for the English arm
py -X utf8 ocr\build_page_reference_en.py

# run a model on the English page
$env:VLM_OUT='<model>-page-en'; $env:OCR_INPUT='page_en'; $env:OCR_REF='page_en'
py -X utf8 -u ocr\vlm_ocr_local.py
py -X utf8 ocr\score_vlm_ocr.py
```

**Comparability rules.**

- Bangla vs English is a **paired** comparison: same 136 ids, same figure files, same
  metrics. Pair it, do not compare two independent means.
- Compare only at the **same input condition** (figure ↔ figure, page ↔ page). An English
  page run against the Bangla page run is legitimate; an English page run against a Bangla
  figure-crop run is not.
- Option labels differ by design: ک/খ/গ/ঘ in the Bangla render, A./B./C./D. in the English
  one. The page reference matches each render; the answer key (A–D internally) is unchanged.
- The figure-only reference is **identical** across arms, so a change in figure-text recall
  is a change in the model, not in the reference.
- The translation was produced by Gemini 2.5 Flash at temperature 0 with a strict JSON
  schema, eight items per request, and written to `ocr/english_136.json`. Translation
  quality was NOT human-verified: it is machine text, and that is a limitation of the arm
  to be stated wherever its numbers appear. VMMU used o3.
- Two items (BIO_620bf839, BIO_a894f0d3) keep a Bangla letter in the English question on
  purpose, because they refer to a label printed inside the figure ('ক'). Translating that
  letter away would misdescribe what the reader sees.

---

## 9. What is still wrong with the baseline, in priority order

1. **Four VLM rows sit on the wrong input** for cross-system comparison (see §4). The missing
   cell is qwen3vl-8b, qwen3.5-4b, gemma-4-e4b and nanonets re-run with `OCR_INPUT=page` at
   n=136. Budget: ~35 s/figure for the 8B, ~5 s for the 3B specialists.
2. **`build_subset.py` does not reproduce the stored sample** (`TARGET=210` vs 155 stored
   rows / 136 references). Leave the stored sample alone unless you restate n everywhere.
3. **The answer key is skewed** (B 36.4%, D 10.8%). Always quote the majority-class baseline
   next to an MCQ accuracy, and run raw then rebalanced.
4. **Tesseract has two rows** (crop n=136, page n=136). Only the page row belongs in a
   page-input table.
5. **Every system now covers the full 136.** Degenerate output (for example ovisocr2's 62%
   runaway rate) is reported as a rate, not as a reduced n.
6. **Reference defects (19%)** inflate every system's error, so CER is an upper bound and the
   126-clean subset is the check.
7. **The four-format ablation is the paper's claim and is still unrun.** The n=200
   qwen3.5-4b pilot is secondary evidence only — do not reuse it as the ablation.
8. **The English arm has no model runs yet.** Translation and renders exist; the −2.30-style
   paired comparison does not. Also machine-translated, not human-verified (§8).
