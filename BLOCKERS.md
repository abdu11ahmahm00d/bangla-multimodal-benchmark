# Blockers

Open problems that are parked, with enough evidence to resume without re-deriving them.

---

## 2026-12-01 — English arm cannot yield a Bangla-vs-English DeepSeek diff

**Status:** OPEN — parked for a later session.
**Source artefact:** `C:/Users/Diu/Documents/bmmu/repo/English_Translation_136.zip`
(31.94 MB, SHA-256 `1a3b6caf67ea2cb53dc912b50c3b9bc9164a7729159814660cd732b2a44dd928`).

### The problem

"Run DeepSeek V4.1 Flash on the English 136 and compare the metrics to Bangla" is
not a valid experiment in this clone. The only comparable condition is identical by
construction, and the condition where the English text actually matters has no Bangla
counterpart on disk.

### Evidence

| Fact | Value |
|---|---|
| English `figures/` byte-identical to `data/ocr136` crops (MD5) | **136 / 136** |
| English questions/options vs `ocr/english_136.json` / `formats_en/manifest_en.json` | 0 mismatches |
| English answers vs `formats_en/manifest_en.json` ground truth | 0 mismatches |
| `ocr/ocr_page_reference.json` entries | 136 |
| `ocr/ocr_page_reference_en.json` entries | 136 |
| `formats/integrated_mm/` Bangla page renders | **0 files** |
| `formats_en/` contents | `text_only/` (136 txt) + `manifest_en.json` only |
| English zip `page_layout/` renders | 136 PNG, 1000 px wide |
| Bengali font installed (`Nirmala.ttf`, `Vrinda.ttf`) | **none** |
| DeepSeek page-input run | **none** (row is figure-only, n=136) |
| DeepSeek API endpoint/key | **none** (Bangla row was a manual image pass) |

### Why re-running DeepSeek by hand does not fix it

1. **Figure arm** — the English crops are byte-identical to the Bangla crops. Same
   pixels produce the same transcription; the diff is 0.0 on every metric.
2. **Page arm** — the English question text is inside `page_layout/`, but there are no
   Bangla integrated pages (`formats/integrated_mm/` is empty) and no Bengali font to
   render them. There is nothing to subtract from.
3. The figure-only prompt never sees the question, so changing the question language
   cannot move that row.

### Interim result — identity, not a language effect

| Metric | Bangla figure | English figure | Δ |
|---|---:|---:|---:|
| n | 136 | 136 | 0 |
| Recall | 76.6 | 76.6 | 0.0 |
| F1 | 74.0 | 74.0 | 0.0 |
| CER-seq | 37.8 | 37.8 | 0.0 |
| bagCER | 20.6 | 20.6 | 0.0 |
| WER | 54.1 | 54.1 | 0.0 |
| BLEU | 57.2 | 57.2 | 0.0 |
| ANLS-W | 55.6 | 55.6 | 0.0 |
| ANLS-C | 60.2 | 60.2 | 0.0 |

Do **not** report this as "translation changes nothing" as a measured finding. It is an
input-identity result. The canonical English arm (`BASELINE.md` §8) translates questions
and options and keeps the figure crop unchanged, so the figure-OCR leaderboard is by
design unaffected.

### What would unblock it

1. Render the 136 Bangla integrated pages into `formats/integrated_mm/`
   (`formats/build_formats.py`; needs a Bengali font — download Noto Sans Bengali — plus
   the renderer/Chromium path).
2. Map the English zip `page_layout/` into `formats_en/integrated_mm/` (same 136 ids).
3. Run DeepSeek on both page arms. With an API key this is automated; without one it is
   272 manual image reads. Score with `OCR_REF=page` and `OCR_REF=page_en`.
4. Compare `page` vs `page_en`. Never compare either to the figure-crop row.

### Packaging defects in the English zip (separate, also open)

- `figures/BGS_350b6fd1.png`, `BGS_a7fe4f76.png`, `BGS_de095fb7.png` are **JPEG bytes
  with a `.png` extension** (their canonical originals are `.jpg`). Convert or rename.
- Layout does not match the harness: zip has `page_layout/` and `text_with_figure/`;
  `OCR_INPUT=page_en` expects `formats_en/integrated_mm/` and `text_in_image_mm/`.
  `questions.csv` is equivalent to `manifest_en.json` but not the expected schema.
- `questions.csv` is UTF-8 with BOM and CRLF; parsers need `utf-8-sig`.
- Translations came from two models: 120 `gemini-2.5-flash`, 16
  `gemini-3.1-flash-lite-preview`.

### Not a defect

The figure pixels are unchanged. `BASELINE.md` §8 specifies exactly that: translate
question and options, keep the visual crop. Any text inside a diagram stays Bangla
(the same asymmetry VMMU accepted).

---

## 2027-01-01 - T-008 waits on T-002 human labels, 0/200 filled

**Status:** BLOCKED - OPEN.
**Source artefact:** `eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv` (200 rows, `human_label` empty on all 200).

T-008 (image-required vs text-sufficient split) cannot run until the T-002 human labels are filled. Parked OCR rows (dots.ocr weights deleted; DeepSeek EN page needs a free-tier app session) were not attempted.

## 2027-01-01 - dots.ocr page row resolved

**Status:** RESOLVED (2027-01-01).
The `dots.ocr` page-input row on the T-001 layout was blocked on 2026-12-30
(weights deleted, port 8083 down). The weights were re-downloaded to
`D:\llms\Offlines` and the row re-measured with `ocr/dots_ocr_t001.py`: 136/136
items, 0 errors, Recall 73.9, F1 77.0, CER-seq 35.7, bagCER 22.0, WER 35.5,
BLEU 58.6, ANLS-W 59.4, ANLS-C 62.2. See `ocr/PAGE_ROWS_T001.md` and
`PROJECT_LOG.md`. The DeepSeek V4.1 Flash EN page row remains blocked (needs a
free-tier app session).
