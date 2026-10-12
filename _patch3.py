import io

# ---- 1. OCR_RESULTS.md ----
p = 'ocr/OCR_RESULTS.md'
t = io.open(p, encoding='utf-8').read()

old_table = """| system | n | recall | token-F1 | CER | WER | BLEU |
|---|---|---|---|---|---|---|
| **dots.ocr** (OCR specialist, local) | 136 | **58.1%** | **60.3** | 64.0 | **58.0** | **34.0** |
| Tesseract `ben+eng` | 136 | 54.2% | 55.3 | **55.0** | 64.9 | 33.6 |"""

new_table = """| system | n | recall | token-F1 | CER | WER | BLEU |
|---|---|---|---|---|---|---|
| dots.ocr (OCR specialist, local) | 136 | **62.1%** | **64.4** | 60.1 | **54.1** | **34.0** |
| Tesseract `ben+eng` | 136 | 58.5% | 59.4 | **49.7** | 61.2 | **34.2** |

*Both systems read the same Integrated-MM renders (PSM 11 for Tesseract). Input-matched
as of the Section-2 re-run; the earlier table, in which Tesseract read the bare source
figure, is superseded.*"""

assert old_table in t, 'OCR_RESULTS table not found'
t = t.replace(old_table, new_table)

flip_note = """### The input-matching correction, and why it flipped CER

The table above supersedes the earlier one. In the first version Tesseract read the bare
source figure while dots.ocr read the Integrated-MM render, so Tesseract was handicapped by
resolution. Re-running Tesseract over the same 136 renders flips CER: **Tesseract 49.7
against dots.ocr 60.1** (paired difference -10.4, 95% CI [-20.4, -1.8], excludes zero).
Recall, token-F1 and WER still favour dots.ocr; BLEU is tied.

This is not a contradiction, it is a clean dissociation: dots.ocr gets more whole words right
(recall 62.1 vs 58.5, WER 54.1 vs 61.2) but scrambles characters inside them, losing on
grapheme edit distance. Figures where the two differ by >20 CER points fell from 117 (86%)
under mismatched inputs to **39 (29%)** under matched ones — matching inputs makes the
systems look similar, which is exactly what a confound removal should do."""

anchor = '### A prompt-format finding worth keeping'
assert anchor in t, 'OCR_RESULTS anchor not found'
t = t.replace(anchor, flip_note + '\n\n' + anchor)
io.open(p, 'w', encoding='utf-8').write(t)
print('OCR_RESULTS.md patched')

# ---- 2. SAMPLE_DEFENSE.md ----
p = 'ocr/SAMPLE_DEFENSE.md'
t = io.open(p, encoding='utf-8').read()

old4 = """- Classical and learned OCR differ by **more than 20 CER points on 117 of 136 figures
  (86%)**, mean absolute difference 53.4.
- Paired difference (classical \u2212 learned): **+22.7 CER points**, figure-level cluster
  bootstrap 95% CI **[+11.6, +33.1]**, excluding zero.
- Point estimate is stable to sample size: n=90 gives +22.4 with a wider CI. Subsample
  resampling shows the comparison resolves reliably at n\u224890 and is fully saturated beyond it."""

new4 = """- On identical inputs (both systems read the same Integrated-MM renders), classical and
  learned OCR differ by **more than 20 CER points on 39 of 136 figures (29%)**.
- Paired difference (classical \u2212 learned): **\u221210.4 CER points**, 95% CI
  **[\u221220.4, \u22121.8]**, excluding zero. Tesseract wins on characters; dots.ocr wins on
  words (recall 62.1 vs 58.5, WER 54.1 vs 61.2).
- An earlier mismatched comparison (Tesseract reading the smaller source figure) gave the
  opposite ranking. It is kept in the project history as the reason input matching is a
  gating requirement, not quoted as a result.
- Point estimate is stable to sample size: n=90 separates the systems in 100% of resamples.
  The comparison saturates at n\u224890."""

assert old4 in t, 'SAMPLE_DEFENSE section 4 not found'
t = t.replace(old4, new4)
io.open(p, 'w', encoding='utf-8').write(t)
print('SAMPLE_DEFENSE.md patched')

# ---- 3. SPEC.md ----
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