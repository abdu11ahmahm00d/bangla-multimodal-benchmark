import io

p = 'ocr/SAMPLE_DEFENSE.md'
t = io.open(p, encoding='utf-8').read()

old4 = """All systems are scored on identical references from identical renders. On the 136 items:

- Classical and learned OCR differ by **more than 20 CER points on 117 of 136 figures
  (86%)**, mean absolute difference 53.4.
- Paired difference (classical \u2212 learned): **+22.7 CER points**, figure-level cluster
  bootstrap 95% CI **[+11.6, +33.1]**, excluding zero.
- Point estimate is stable to sample size: n=90 gives +22.4 with a wider CI. Subsample
  resampling shows the comparison resolves reliably at n\u224890 and is fully saturated beyond it."""

new4 = """All systems are scored on identical references from identical renders. On the 136 items:

- Classical and learned OCR differ by **more than 20 CER points on 39 of 136 figures
  (29%)**. Matching inputs makes the systems look similar, which is what a confound
  removal should do.
- Paired difference (classical \u2212 learned): **\u221210.4 CER points**, 95% CI
  **[\u221220.4, \u22121.8]**, excluding zero. Tesseract wins on characters (CER 49.7 vs 60.1);
  dots.ocr wins on words (recall 62.1 vs 58.5, WER 54.1 vs 61.2).
- An earlier mismatched run (Tesseract reading the smaller source figure) gave the opposite
  CER ranking. It is kept in project history as the reason input matching gates every
  comparison, not quoted as a result.
- Point estimate is stable to sample size: n=90 separates the systems in 100% of resamples.
  The comparison saturates at n\u224890."""

assert old4 in t, 'section 4 still not found'
t = t.replace(old4, new4)
io.open(p, 'w', encoding='utf-8').write(t)
print('SAMPLE_DEFENSE.md patched')

p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()
old2 = '- [ ] Re-score with the identical reference builder used by `dots_ocr.py::full_reference`.\n- [ ] Replace the side-by-side table in `OCR_RESULTS.md` with the matched numbers.\n- [ ] **No number from the OCR section may be quoted externally until this completes.**'
new2 = ('- [x] Re-ran Tesseract over all 136 renders (PSM 11, `ocr/_tess_integrated.py`); 136/136 read, 0.8s mean.\n'
        '- [x] Re-scored with the identical reference builder used by `dots_ocr.py::full_reference` (`ocr/_power4.py`).\n'
        '- [x] Replaced the side-by-side table in `OCR_RESULTS.md` with the matched numbers; the flipped CER ranking is documented as the correction.\n'
        '- [x] Section 2 complete. Tables in `OCR_RESULTS.md` and `SAMPLE_DEFENSE.md` are the quotable numbers.')
assert old2 in t, 'SPEC section 2 not found'
t = t.replace(old2, new2)
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 2 marked done')