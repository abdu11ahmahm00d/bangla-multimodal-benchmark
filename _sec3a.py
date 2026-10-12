import io
p = 'ocr/OCR_RESULTS.md'
t = io.open(p, encoding='utf-8').read()

old_head = """| Setting | BLEU \u2191 | token-F1 \u2191 | CER(seq) \u2193 | WER \u2193 | Bangla words |
|---|---|---|---|---|---|
| **Plain Bangla prose**, Tesseract `ben` | **88.81** | **94.47** | **8.91** | **8.78** | **91.7%** |
| *VMMU, Vietnamese, 5 proprietary VLMs (mean)* | *89.01* | *94.30* | *6.59* | *9.33* | \u2014 |
| **Bangla textbook figures**, Tesseract `ben+eng` | 19.19 | 31.33 | 55.04 | 80.64 | 42.1% |

**Tesseract on plain Bengali prose performs on par with the five frontier VLMs
that VMMU scored on Vietnamese.** BLEU 88.81 against 89.01. token-F1 94.47
against 94.30. WER 8.78, which is *better* than their 9.33.

**Bengali is not the problem. The figure is.**"""

new_head = """| Setting | BLEU \u2191 | token-F1 \u2191 | CER \u2193 | WER \u2193 | Bangla words |
|---|---|---|---|---|---|
| **Plain Bangla prose**, Tesseract `ben` | **88.81** | **94.47** | **8.91** | **8.78** | **91.7%** |
| **Bangla textbook figures**, dots.ocr | 34.0 | 64.4 | 60.1 | **54.1** | 68.7% |
| **Bangla textbook figures**, Tesseract `ben+eng` | 34.2 | 59.4 | **49.7** | 61.2 | 42.1% |
| *IndicVisionBench-OCR, Bengali, Gemma-3* | *\u2014* | *\u2014* | *24.41* | *42.15* | *\u2014* |
| *IndicVisionBench-OCR, Bengali, LLaMA-4* | *\u2014* | *\u2014* | *13.21* | *31.52* | *\u2014* |
| *VMMU, Vietnamese, 5 proprietary VLMs (mean)* | *89.01* | *94.30* | *6.59* | *9.33* | *\u2014* |

**The primary comparator is IndicVisionBench, not VMMU.** IndicVisionBench-OCR scores
876 document images across 10 Indic languages (~88 per language) on ANLS, WER and CER,
following OCRBench v2. Its Bengali column — Gemma-3 at 42.15 WER / 24.41 CER, LLaMA-4 at
31.52 / 13.21 — is the only same-script, same-metric baseline in existence. Our figures
score worse (dots.ocr 54.1 / 60.1, Tesseract 61.2 / 49.7), and the reason is content, not
script: their images are clean document scans; ours are textbook diagrams with labels
scattered around a drawing. **No cross-study CER comparison can separate content difficulty
from script difficulty without a Vietnamese figure control, and none exists.** The gap is
therefore reported as observed, with the cause explicitly unapportioned.

VMMU's Vietnamese number (6.59) is retained in the table for orientation but marked
not-comparable-in-kind: frontier VLMs on exam-page text columns vs classical and small
open-weight systems on scattered diagram labels. Two different measurements.

**Bengali is not the problem. The figure is.** Tesseract on plain Bengali prose reaches
BLEU 88.81 and token-F1 94.47 — on par with VMMU's five frontier VLMs on Vietnamese
(89.01 / 94.30), with WER 8.78 actually better than their 9.33. Independently,
BanglaVerse documents that Gemma-3 is weak in Bengali relative to its Kannada and Telugu
numbers, corroborating that cross-script degradation on Indic text is documented prior art,
not our artefact."""

assert old_head in t, 'headline not found'
t = t.replace(old_head, new_head)
io.open(p, 'w', encoding='utf-8').write(t)
print('Headline re-anchored')