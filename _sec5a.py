import io

p = 'ocr/OCR_RESULTS.md'
t = io.open(p, encoding='utf-8').read()

# ---- By-visual-type table ----
old_byt = """| visual_type | n | bag-CER \u2193 | token-F1 \u2191 | WER \u2193 |
|---|---|---|---|---|
| table | 16 | **18.1** | 74.6 | 43.3 |
| graph | 6 | **52.3** | 39.7 | 70.1 |
| diagram | 74 | 56.2 | 27.6 | 84.7 |
| photo | 8 | 69.6 | 17.3 | 97.4 |
| formula | 21 | 70.4 | 18.8 | 90.7 |
| circuit | 4 | **83.0** | 0.0 | 100.0 |

**Tables are the one content type Tesseract handles well.** Ruled cells give it
something to lock onto. Circuits are worst in absolute terms \u2014 rotated
schematic diagrams defeat it entirely (token-F1 0.0). Diagrams are 57% of the
dataset and sit in the middle of the range."""

new_byt = """| visual_type | n | bag-CER \u2193 | token-F1 \u2191 | WER \u2193 |
|---|---|---|---|---|
| flowchart | 2 | **18.3** | 69.7 | 64.2 |
| formula | 21 | **20.0** | 62.4 | 55.6 |
| diagram | 77 | 24.0 | 61.3 | 60.1 |
| graph | 6 | 24.3 | 54.6 | 57.9 |
| circuit | 3 | 26.5 | 49.4 | 65.3 |
| photo | 10 | 29.2 | 60.8 | 60.9 |
| table | 17 | 39.5 | 49.5 | 73.1 |

*Measured on the Integrated-MM render (question + options + figure as one page), so these
numbers reflect whole-page reading for items whose figure is of each type \u2014 not
figure-text reading alone. Formulas and flowcharts read best; tables read worst, because a
dense figure contributes the most reference words that Tesseract misses. Circuits no
longer score zero here: the readable question text lifts every type. For figure-text-only
numbers, which isolate what the figure contributes, see the format-cost experiment
(`ocr/FORMAT_OCR_COST.md`), where circuits recover 0.0%.*"""

assert old_byt in t, 'by-type table not found'
t = t.replace(old_byt, new_byt)

# ---- Method section ----
old_method = """**Subset.** 210 questions drawn with a fixed seed (20261005), stratified by
`visual_type` with a floor of 8 so every type is represented, then collapsed to
the **155 distinct figures** those questions touch (55 questions were image
duplicates). 24 figures contain no embedded text and are excluded \u2014 there is
nothing to read. VMMU scored 210 questions; we score every figure once."""

new_method = """**Subset.** 136 questions sampled at the question level (seed 20261005), stratified
by `visual_type` with a floor of 8 so every type is represented. The 136 touch 136
distinct figures \u2014 one question per figure, verified, so figure is a well-defined
unit and no clustering correction is required within this sample. Subject allocation
mirrors the collection to integer rounding (Biology 52/38.2%, Chemistry 51/37.5%,
Physics 30/22.1%, BGS 3/2.2% vs 38.2/37.2/22.1/2.5% population). The full collection
holds 1,551 questions over 401 distinct figures (mean 3.87 questions per figure, max 20),
where clustering would matter; that correction is documented for any future expansion.

Stratification is a deliberate deviation: VMMU drew its subset without stratifying. Ours
guarantees coverage of rare types \u2014 circuits (1.0% of figures) and flowcharts (0.5%) \u2014
because text density varies sharply between types and a proportional draw would very
likely have omitted both."""

assert old_method in t, 'method not found'
t = t.replace(old_method, new_method)

# ---- Verification line ----
old_ver = '**Verification.** 5 of 7 sampled references checked by eye against the images.'
assert old_ver in t, 'verification line not found'
t = t.replace(old_ver,
 '**Verification.** 26 of 136 references checked by eye against the images; ~23% carry '
 'defects (omissions concentrate in dense diagrams). All reported error is therefore an '
 'upper bound. See "How much of the reference survives checking" below.')

io.open(p, 'w', encoding='utf-8').write(t)
print('OCR_RESULTS.md Method rewritten')