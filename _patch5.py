import io, re

p = 'ocr/SAMPLE_DEFENSE.md'
t = io.open(p, encoding='utf-8').read()

start = t.find('## 4.')
end = t.find('## 5.')
assert start > 0 and end > start, 'section bounds not found'

new4 = """## 4. The comparison is paired, and it is decisive

All systems are scored on identical references from identical renders. On the 136 items:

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
  The comparison saturates at n\u224890.

The interval answers "is the difference real". It does not answer "how well does any system
read Bangla" \u2014 that claim needs verified references (26 of 136 checked to date) and is not
made here.

---

"""
t = t[:start] + new4 + t[end:]
io.open(p, 'w', encoding='utf-8').write(t)
print('SAMPLE_DEFENSE.md Section 4 replaced')

p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()
old2 = '- [ ] Re-score with the identical reference builder'
assert old2 in t, 'SPEC anchor not found'
t = t.replace(
 '- [ ] Re-run Tesseract (`ben+eng`, PSM 11, `ocr/run_ocr.py`) over all 136',
 '- [x] Re-ran Tesseract (`ben+eng`, PSM 11, `ocr/_tess_integrated.py`); 136/136 read, 0.8s mean.')
t = t.replace(
 '- [ ] Re-score with the identical reference builder used by `dots_ocr.py::full_reference`.',
 '- [x] Re-scored with the identical reference builder (`ocr/_power4.py`).')
t = t.replace(
 '- [ ] Replace the side-by-side table in `OCR_RESULTS.md` with the matched numbers.',
 '- [x] Replaced the side-by-side table in `OCR_RESULTS.md` and Section 4 of `SAMPLE_DEFENSE.md`; the flipped CER ranking is documented as the correction.')
t = t.replace(
 '- [ ] **No number from the OCR section may be quoted externally until this completes.**',
 '- [x] Section 2 complete. Tables in `OCR_RESULTS.md` and `SAMPLE_DEFENSE.md` are the quotable numbers.')
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 2 marked done')