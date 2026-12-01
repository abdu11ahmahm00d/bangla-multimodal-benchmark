# SPEC — OCR section completion and positioning

**Date:** 2026-10-12
**Status:** approved in principle; execution not started
**Goal:** reproduce VMMU in Bangla. Other papers **anchor and enhance** the work — they do
not redefine it. VMMU remains the spine: same four question representations, same diagnostic
logic, Bangla instead of Vietnamese.

---

## 0. Non-negotiable framing

- **Primary claim (B):** first Bangla benchmark to run VMMU's four-format ablation.
- **Supporting claim (C):** OCR on Bangla exam figures — anchored to IndicVisionBench, not
  to VMMU's Vietnamese numbers.
- **Dataset claim (A):** 4-option MCQ from national-curriculum sources, Bangla-native,
  not translated from English. Evidenced by ChitroJera Table 1 and BanglaVerse Table 1.
- We are **not** building a general Bangla VQA benchmark. We are building VMMU.

Every change below must serve one of those three claims. Anything that does not is out of scope.

---

## 1. Metric additions (`ocr/metrics.py`)

### 1.1 ANLS-W and ANLS-C
IndicVisionBench's OCR track reports ANLS (word and character) with WER and CER, following
OCRBench v2. We currently emit BLEU, token-F1, CER, WER.

- [x] `anls(reference, hypothesis, level='word'|'char')` — done, smoke-tested (identical 100.0, near-miss 50.0, total miss 0.0, conjunct 100.0)
  - Normalised similarity = `1 - dist/max(len(ref),len(hyp))`, threshold 0.5, mean over items.
  - Distance on the same grapheme clusters already produced by the existing `words()` /
    grapheme splitter. Word level reuses `words()`; char level reuses the grapheme list.
- [x] Emit `anls_w`, `anls_c` — done via `score_one`; all three runners route through it. Scores in `ocr/extended_scores.json`.
- [x] Existing metrics kept. Extended table in `stale/Archive/OCR_RESULTS.md` reports all nine side by side.

### 1.2 Output-degeneracy accounting
Motivated by IndicVisionBench's LLaMA-4 finding (repetition to max length "can over-penalize
models") and by dots.ocr returning `completion_tokens: 2` on 21/136 figures.

- [x] `classify_hypothesis()` in `metrics.py` — done. Current run: 136/136 ok both systems.
  - `ok` — non-empty, no runaway repetition
  - `empty` — completion_tokens <= 2, or whitespace-only output
  - `runaway` — repetition detected (a token n-gram repeats > K times, or output length hits the cap)
- [x] `aggregate` emits `n_ok/n_empty/n_runaway` plus ok-only ANLS. Zero degenerate in the current run, so headline equals ok-only; the counter stands ready for future runs.
- [x] Enforced by construction: `aggregate` separates the counts and reports both views.

---

## 2. Input matching (BLOCKING)

**Current state:** the Tesseract row in `stale/Archive/OCR_RESULTS.md` is not input-matched. Tesseract read
the bare source figure; the reference is question + options + figure. Recomputed over identical
inputs, dots.ocr scores 58.1% recall against Tesseract's 14.7% — not the 54.2% currently printed.

- [x] Re-ran Tesseract (`ben+eng`, PSM 11, `ocr/_tess_integrated.py`); 136/136 read, 0.8s mean.
      `formats/integrated_mm/{id}.png` renders.
- [x] Re-scored with the identical reference builder (`ocr/_power4.py`).
- [x] Replaced the side-by-side table in `stale/Archive/OCR_RESULTS.md` and Section 4 of `Archive/SAMPLE_DEFENSE.md`; the flipped CER ranking is documented as the correction.
- [x] Section 2 complete. Tables in `stale/Archive/OCR_RESULTS.md` and `Archive/SAMPLE_DEFENSE.md` are the quotable numbers.
- [ ] **Reopened 2026-11-12: input matching covers Tesseract only.** The four local VLM
      rows in `stale/ocr/OCR_TABLE.md` were produced by `ocr/vlm_ocr_local.py`, which reads the source
      figure crop, while dots.ocr / page-Tesseract / Gemini read the Integrated-MM page.
      Same reference, different image. Re-run the four with `OCR_INPUT=page` before any
      cross-system comparison is quoted; the per-region "figure reader" claim is confounded
      until then. Audit and decision tree: `BASELINE.md` §4.

---

## 3. Re-anchoring the OCR discussion — DONE

- [x] Headline table now leads with IndicVisionBench-OCR Bengali (Gemma-3 42.15/24.41,
  LLaMA-4 31.52/13.21, GPT-4o 55.51/32.68, 876 images). VMMU's Vietnamese 6.59 retained
  for orientation, marked not-comparable-in-kind.
- [x] Content-difficulty caveat stated in the Headline and abstract-level summary: clean
  document scans vs scattered diagram labels; cross-study CER comparison cannot separate
  content from script without a Vietnamese figure control, which does not exist.
- [x] BanglaVerse's Gemma-3 Bengali weakness cited as independent corroboration of
  cross-script degradation.
- [x] VLM contender table re-anchored: Gemini 27.2 sits between IndicVisionBench Bengali
  and our classical systems, consistent with partial bridging on harder content.
- [x] **Superseded.** The whole table was rebuilt with one consistent reference set and
      correct per-system n. The Gemini rows are now split by model
      (gemini-3.1-flash-lite and gemini-2.5-flash, each n=136), and every system is scored
      against BOTH the figure-only and the page reference. See `stale/ocr/OCR_TABLE.md` and
      `Archive/13-reference-artefact.md`.

## 4. RIBES (conditional)

- [ ] Only if a translation experiment is actually run: add RIBES alongside BLEU, because
      BLEU under-serves Indic morpho-conjuncts (IndicVisionBench uses both).
- [ ] We already normalise conjuncts for CER; reuse that for the RIBES tokenizer path.
- [ ] **Do not start this speculatively.** No translation experiment is currently scheduled.

---

## 5. Restate the subset as a question-level sample — DONE

- [x] Method section in `stale/Archive/OCR_RESULTS.md` rewritten: question-level sample (seed 20261005),
  136 questions on 136 distinct figures (verified, one per figure), subject allocation
  mirroring the collection (52/51/30/3), full-dataset sharing rate stated (1,551 over 401,
  mean 3.87, max 20).
- [x] Stratification deviation declared: by `visual_type` with floor of 8; VMMU did not
  stratify. Rare-type oversampling justified by where the finding lives.
- [x] By-visual-type table recomputed on the final subset over Integrated-MM renders, with
  the caption stating it measures whole-page reading, not figure-text alone. Cross-pointer
  to `Archive/FORMAT_OCR_COST.md` for the figure-only numbers.
- [x] Verification line updated: 26 of 136, ~23% defects, error as upper bound.
- [x] Mid-execution correction recorded: the proportional re-sample initially collided on
  two figures (picker excluded used questions but not used figures); both re-picked to
  distinct figures of the same type, preserving 136/136. Picker fixed, not just the data.

## 6. Reference verification — DONE

- [x] All 136 references verified by eye against the figures, dense diagrams first.
      Verdicts: 113 ok, 13 partial, 4 exclude, 3 unreadable, 3 missing-ref. **126 scoreable.**
- [x] Corrected references recorded where the defect was a single-token slip; original kept
      beside the correction so the change is auditable. No contributor file was touched.
- [x] Re-scored on the verified-clean subset and compared to the all-reference basis.
      Recall moves 0.8 / 1.0 points; the paired CER difference moves 1.5 points, same
      direction. **Ranking and magnitudes hold** — the upper-bound caveat was conservative
      and never load-bearing.
- [x] Superseded the earlier "defects cost 12 points" reading, which was a composition
      artefact of comparing across verdict classes rather than within type.
- [x] Recorded the failure mode that actually matters: reference **inference** on an
      illegible plaque (`BGS_350b6fd1`), which is worse than omission because it invents
      content that cannot be scored honestly in either direction.

## 7. Ethics and positioning

- [x] Follow ChitroJera's Ethical Statement structure: disclose that an LLM (Gemini) was used
      for reference transcription and question drafting, name the ACL AI Assistance policy, and
      record human verification counts.
- [x] State the standard-Bangla-only scope as a limitation, citing BanglaVerse's finding that
      standard-Bangla-only evaluation **overestimates** capability relative to dialects.
- [x] Use ChitroJera Table 1 and BanglaVerse Table 1 to evidence the translation-critique:
      prior Bangla VQA is translated from English, so it measures translation quality rather
      than Bangla capability. Connect to VMMU's own -2.3pp translation result.

### 7.1 Draft ethical statement (for the paper)

**Sources and licensing.** All figures originate in Bangladesh National Curriculum and
Technical Board (NCTB) Class 9-10 textbooks, obtained from the board's public
distribution. The corpus is used for academic research under fair dealing for
non-commercial research and is not redistributed with the paper; the reproduction
recipe (`pipeline/`, `ocr/`, `formats/`) regenerates it from the official source.
Mirroring VMMU's practice, which relies on Vietnam's IP Law Article 25 for
research use.

**Human contribution.** Questions and four options were written by student
annotators: Nuha 591, Jinar 576, Maria 342, Meem 39 — 1,548 questions. The
remaining 3 are the worked template the authors produced to show the annotators
the required format, and are not independent data. Annotators worked from a
structured template and had their output checked by the authors.

**AI assistance, disclosed.** The reference transcription used as the OCR
ground truth was machine-generated and then checked by eye:

- **Machine-generated:** 128 of the 136 scored figures have a reference with a
  recorded Gemini provenance (113 from `gemini-3.1-flash-lite-preview`, 11 from
  `gemini-2.5-flash`, 4 from `gemini-flash-latest`). A further 8 carry a
  reference whose generating model was not recorded.
- **Human-verified:** 26 of 136 references were checked word by word against the
  figure by a human reader. Verdicts: 20 `ok`, 5 `partial` (omission,
  truncation, header mismatch or a single-token slip), 1 `unreadable` — an
  illegible figure, excluded from scoring rather than counted as a defect.
- **Consequence for the numbers, stated plainly.** The measured reference
  defect rate is **19%** (5 of 26 checked). Because most defects are
  single-token slips or truncation on figures with little text — not wholesale
  omission of dense diagrams — the defect inflates every system's error rate
  rather than biasing one. We therefore report CER as an **upper bound** on error
  and the verified-clean n=126 subset as a **robustness check**; the ordering and
  the magnitudes hold on both bases.
- Under the ACL AI Assistance policy, use of the models above for transcription
  and for drafting is disclosed here; the analysis, the code, and the
  verification decisions are the authors'.

**Scope limitation — standard Bangla only.** This corpus is standard Bangla.
BanglaVerse reports that *"evaluating only standard Bangla overestimates true
model capability"*, with statistically significant paired drops under dialectal
variation and the largest degradation in caption generation. Our figures come
from formal school textbooks, which are themselves standard-Bangla registers. We
therefore measure performance on the language our data contains, and make no
claim about dialectal Bangla.

**Positioning against prior Bangla VQA.** Prior Bangla VQA datasets are
translated from English, not authored in Bangla. ChitroJera's Table 1 documents
this directly for Bengali VQA v1 (5,000 items, English-derived, Google-Translate
annotated), Bengali CLEVR (12,291 items) and Bengali VQA 2.0 (13,046 items) —
alongside BanglaVerse, which is authored and contains ~32.2K artifacts across
nine domains, four languages and five dialects. A benchmark built by translating
English VQA measures translation quality as much as Bangla capability, and
VMMU found the same effect in Vietnamese: translating the benchmark into the
target language **cost 2.3 points** rather than helping.

This work is distinct on three axes: the items are **authored in Bangla** from
Bangladesh curriculum sources rather than translated; the questions are
**four-option multiple choice** with an explicit answer key, where the prior
Bangla VQA datasets are binary or free-form; and it runs **VMMU's four-format
ablation** (text-only, text-in-image, split-MM, integrated-MM) on Bangla, which
no prior Bangla benchmark does. BanglaVerse and ChitroJera remain the closest
works, and both are cited as such.


## 8. Explicitly out of scope

- New models beyond the current roster. dots.ocr vs Tesseract is sufficient for the OCR section;
  Gemini quota caps cloud models anyway.
- Dialect expansion (BanglaVerse covers it; we cite, we do not replicate).
- General open-ended VQA (LinguaMark territory).
- Changing the four formats. They are built, verified, and committed.

---

## 9. Definition of done

The OCR section is complete when:
1. ANLS-W/C and degeneracy accounting are reported;
2. all systems are scored over identical inputs (Section 2 done);
3. the discussion is anchored to IndicVisionBench with the content-difficulty caveat;
4. the subset is stated as question-level with its stratification deviation declared;
5. references are verified, or scores are explicitly restricted to the verified subset;
6. ethics, scope, and the translation critique are written up.

Items 1-3 are mechanical and cheap. Item 5 is the only expensive one and the only one where
doing less changes what may be claimed.