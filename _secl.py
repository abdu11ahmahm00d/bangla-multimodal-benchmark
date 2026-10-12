import io

p = 'ocr/OCR_RESULTS.md'
t = io.open(p, encoding='utf-8').read()

old_table = """| system | n | recall | token-F1 | CER | WER | BLEU |
|---|---|---|---|---|---|---|
| dots.ocr (OCR specialist, local) | 136 | **62.1%** | **64.4** | 60.1 | **54.1** | **34.0** |
| Tesseract `ben+eng` | 136 | 58.5% | 59.4 | **49.7** | 61.2 | **34.2** |

*Both systems read the same Integrated-MM renders (PSM 11 for Tesseract). Input-matched
as of the Section-2 re-run; the earlier table, in which Tesseract read the bare source
figure, is superseded.*"""

new_table = """| system | n | recall | token-F1 | CER-seq | CER-bag | WER | BLEU | ANLS-W | ANLS-C |
|---|---|---|---|---|---|---|---|---|---|
| dots.ocr (local) | 136 | **62.1** | **64.4** | 60.1 | **24.5** | **54.1** | 34.0 | **36.6** | **45.5** |
| Tesseract `ben+eng` | 136 | 58.5 | 59.4 | **49.7** | 25.6 | 61.2 | **34.2** | 19.4 | 34.9 |
| degeneracy | | | | | | | | ok 136 / empty 0 / runaway 0, both systems | |

*Both systems read the same Integrated-MM renders (PSM 11 for Tesseract). Input-matched
as of the Section-2 re-run; the earlier table, in which Tesseract read the bare source
figure, is superseded. CER-seq is order-sensitive Levenshtein over graphemes; CER-bag is
the order-insensitive multiset version and is the primary figure-OCR measure, since diagram
labels have no true reading order. ANLS-W/C follow OCRBench v2 (threshold 0.5, mean over
items); ok-only columns equal the headline here because neither system produced a
degenerate hypothesis in this run.*

*Reading the dissociation: dots.ocr wins on words (recall, F1, WER, both ANLS) and Tesseract
wins on sequence CER, while bag-CER is nearly tied (24.5 vs 25.6). ANLS is the sharpest
separator — dots.ocr nearly doubles Tesseract on ANLS-W (36.6 vs 19.4) — because the 0.5
threshold zeroes total misses, which is most of what separates the two on hard figures.*"""

assert old_table in t, 'results table not found'
t = t.replace(old_table, new_table)
io.open(p, 'w', encoding='utf-8').write(t)
print('OCR_RESULTS.md extended table done')

p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()

old1 = '### 1. Metric additions (`ocr/metrics.py`)'
assert old1 in t, 'spec section 1 not found'
i = t.find(old1)
j = t.find('### 2.')
assert j > i, 'spec section 2 not found'
new1 = """### 1. Metric additions (`ocr/metrics.py`) — DONE

- [x] `anls(reference, hypothesis, level='word'|'char')` in `metrics.py`, reusing the
  existing `levenshtein`, `words`, and `\\X` grapheme splitter. Threshold 0.5, mean over
  items, reported as percentage. Smoke-tested: identical 100.0, near-miss 50.0, total
  miss 0.0, conjunct identity 100.0.
- [x] `classify_hypothesis()` returning ok / empty / runaway (5-gram x6 repetition test
  past 50 words). `score_one` emits `degen`; `aggregate` emits `n_ok/n_empty/n_runaway`
  plus ok-only ANLS. Current run: 136/136 ok on both systems — the counter is in place
  for future runs, where the 21 dots.ocr empties under the old prompt would have been
  caught.
- [x] `score.py`, `dots_ocr.py`, `qwen3vl_ocr.py` all route through `score_one`, so they
  inherit the new fields. Extended scores in `ocr/extended_scores.json`.

"""
t = t[:i] + new1 + t[j:]
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 1 marked done')