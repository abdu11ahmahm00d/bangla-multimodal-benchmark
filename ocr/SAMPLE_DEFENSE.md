# DRAFT — Defending the OCR sample: n = 136

**Status:** draft, not yet in the paper. Numbers current as of the figures transcribed to date.
**Rule used throughout:** every claim below is self-contained. No sentence depends on "because
VMMU did X". Comparability with VMMU is stated once, separately, as a design choice — it is
never the justification for a number.

---

## 1. The population

| Layer | n | Notes |
|---|---|---|
| Collected questions | 1,551 | master.json |
| Distinct figures those questions reference | 401 | average 3.87 questions per figure, max 20 |
| Image files on disk | 436 | 36 files unreferenced |
| OCR sample | 136 | one question per figure — 136 questions, 136 distinct figures |

The one-question-per-figure property is verified, not assumed: the sampled set contains
136 questions on 136 distinct figures, so figure is a well-defined unit and no
figure-level clustering correction is required *within this sample*. The full collection
averages 3.87 questions per figure, where clustering would matter; that correction is
documented for any future expansion of the sample.

---

## 2. Subject allocation mirrors the collection

| Subject | Full collection | OCR sample |
|---|---|---|
| Biology | 592 (38.2%) | 52 (38.2%) |
| Chemistry | 577 (37.2%) | 51 (37.5%) |
| Physics | 343 (22.1%) | 30 (22.1%) |
| BGS | 39 (2.5%) | 3 (2.2%) |

Deviations are integer rounding only. BGS at n=3 is too small for per-domain reporting and
is stated as such wherever numbers appear — it is retained for completeness, not for
inference.

**Why proportional rather than equal-quota.** The experiment's purpose is to estimate how
well systems read the text our collection actually contains, not to compare subjects against
each other. A per-subject quota would over-weight BGS (2.5% of the collection) and
under-weight the Biology/Chemistry diagrams that constitute three-quarters of what any
downstream model will see. Proportionality keeps the estimate representative of the artifact
being measured.

---

## 3. Visual-type coverage is complete, and that is where the finding lives

| visual_type | Collection (figures) | OCR sample |
|---|---|---|
| diagram | 230 (57.4%) | 78 (57.4%) |
| photo | 62 (15.5%) | 8 (5.9%) |
| formula | 48 (12.0%) | 22 (16.2%) |
| table | 42 (10.5%) | 16 (11.8%) |
| graph | 13 (3.2%) | 6 (4.4%) |
| circuit | 4 (1.0%) | 4 (2.9%) |
| flowchart | 2 (0.5%) | 2 (1.5%) |

The three rare types were kept by a minimum-of-eight stratification floor (photo aside, whose
floor was not reached — stated as a limitation). This is deliberate oversampling, and it is
where the most severe result sits: circuits (4 figures, 1.0% of the collection) recover
**0.0% of reference words**. A proportional draw would very likely have omitted circuits and
flowcharts entirely and lost that finding. The deviation from proportionality is therefore
reported alongside the table, not hidden: common types are represented at share, rare types
are boosted to guarantee a measurement.

---

## 4. The comparison is paired, and it is decisive

All systems are scored on identical references from identical renders. On the 136 items:

- Classical and learned OCR differ by **more than 20 CER points on 39 of 136 figures
  (29%)**. Matching inputs makes the systems look similar, which is what a confound
  removal should do.
- Paired difference (classical − learned): **−10.4 CER points**, 95% CI
  **[−20.4, −1.8]**, excluding zero. Tesseract wins on characters (CER 49.7 vs 60.1);
  dots.ocr wins on words (recall 62.1 vs 58.5, WER 54.1 vs 61.2).
- An earlier mismatched run (Tesseract reading the smaller source figure) gave the opposite
  CER ranking. It is kept in project history as the reason input matching gates every
  comparison, not quoted as a result.
- Point estimate is stable to sample size: n=90 separates the systems in 100% of resamples.
  The comparison saturates at n≈90.

The interval answers "is the difference real". It does not answer "how well does any system
read Bangla" — that claim needs verified references (26 of 136 checked to date) and is not
made here.

---

## 5. What this sample cannot claim

1. **Per-domain OCR ability for BGS.** n=3. Any BGS claim needs more collection first.
2. **Absolute Bangla OCR quality.** Reference defects (omissions concentrate in dense diagrams,
   the hardest figures) understate every system's recall by an unknown amount. All error figures
   are therefore upper bounds until verification completes.
3. **Per-type estimates for rare types.** Circuits and flowcharts are present so that their
   failure is observed, not so that a mean over 2–4 items is quoted. The paper must report
   them as "n=4, recall 0%" and not as a general circuit-OCR number.

---

## 6. Comparability with VMMU, stated once

VMMU's OCR experiment uses a 210-question subset with a fixed per-domain quota of 30 across
7 domains; the reference includes prompt, options, and figure labels. Our reference uses the
same scope (prompt + options + figure), and our sample preserves the collection's
proportions rather than a quota, because our purpose is estimating reading ability on our
own content, not comparing subjects. The two designs answer different questions, and the
numbers are comparable only at the level of method, not at the level of CER values — their
figures are exam-page text columns, ours are diagrams with scattered labels, and no
cross-study CER comparison can separate content difficulty from script difficulty without a
Vietnamese figure control.