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
- [x] Existing metrics kept. Extended table in `OCR_RESULTS.md` reports all nine side by side.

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

**Current state:** the Tesseract row in `ocr/OCR_RESULTS.md` is not input-matched. Tesseract read
the bare source figure; the reference is question + options + figure. Recomputed over identical
inputs, dots.ocr scores 58.1% recall against Tesseract's 14.7% — not the 54.2% currently printed.

- [x] Re-ran Tesseract (`ben+eng`, PSM 11, `ocr/_tess_integrated.py`); 136/136 read, 0.8s mean.
      `formats/integrated_mm/{id}.png` renders.
- [x] Re-scored with the identical reference builder (`ocr/_power4.py`).
- [x] Replaced the side-by-side table in `OCR_RESULTS.md` and Section 4 of `SAMPLE_DEFENSE.md`; the flipped CER ranking is documented as the correction.
- [x] Section 2 complete. Tables in `OCR_RESULTS.md` and `SAMPLE_DEFENSE.md` are the quotable numbers.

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
- [ ] Micro-fix outstanding: the Tesseract `same figures` row in the VLM table still
  reflects the n=28 subset; Gemini is now n=29. Re-score on the identical 29 before quoting.

## 4. RIBES (conditional)

- [ ] Only if a translation experiment is actually run: add RIBES alongside BLEU, because
      BLEU under-serves Indic morpho-conjuncts (IndicVisionBench uses both).
- [ ] We already normalise conjuncts for CER; reuse that for the RIBES tokenizer path.
- [ ] **Do not start this speculatively.** No translation experiment is currently scheduled.

---

## 5. Restate the subset as a question-level sample — DONE

- [x] Method section in `OCR_RESULTS.md` rewritten: question-level sample (seed 20261005),
  136 questions on 136 distinct figures (verified, one per figure), subject allocation
  mirroring the collection (52/51/30/3), full-dataset sharing rate stated (1,551 over 401,
  mean 3.87, max 20).
- [x] Stratification deviation declared: by `visual_type` with floor of 8; VMMU did not
  stratify. Rare-type oversampling justified by where the finding lives.
- [x] By-visual-type table recomputed on the final subset over Integrated-MM renders, with
  the caption stating it measures whole-page reading, not figure-text alone. Cross-pointer
  to `FORMAT_OCR_COST.md` for the figure-only numbers.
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

- [ ] Follow ChitroJera's Ethical Statement structure: disclose that an LLM (Gemini) was used
      for reference transcription and question drafting, name the ACL AI Assistance policy, and
      record human verification counts.
- [ ] State the standard-Bangla-only scope as a limitation, citing BanglaVerse's finding that
      standard-Bangla-only evaluation **overestimates** capability relative to dialects.
- [ ] Use ChitroJera Table 1 and BanglaVerse Table 1 to evidence the translation-critique:
      prior Bangla VQA is translated from English, so it measures translation quality rather
      than Bangla capability. Connect to VMMU's own -2.3pp translation result.

---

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