import io
p = 'ocr/OCR_RESULTS.md'
t = io.open(p, encoding='utf-8').read()

old_nc = """### Still not comparable to VMMU, and why

VMMU's CER 6.59 comes from **frontier VLMs** reading Vietnamese. Our 55.0 comes
from **a 2011-era classical engine** reading Bengali. Two different things are
being measured and the gap between them is not a statement about Bengali.

The experiment that would settle it is unchanged and is the highest-value run
left: score `gemini-2.5-flash` on these same 136 Integrated-MM renders against
this same reference. Every input is now built and waiting."""

new_nc = """### Still not comparable to VMMU, and why

VMMU's CER 6.59 comes from **frontier VLMs** reading Vietnamese exam-page text
columns. Our numbers come from classical and small open-weight systems reading
Bengali textbook diagrams. Two different things are being measured and the gap
between them is not a statement about Bengali.

The settling experiment — a frontier VLM on these same 136 renders — has a partial
answer below (Gemini, n=29, CER 27.2), still 4x VMMU's Vietnamese number on harder
content. The full run awaits quota, and a Vietnamese figure control awaits a corpus
we do not have. Until both exist, the residual is reported, not apportioned."""

assert old_nc in t, 'not-comparable section not found'
t = t.replace(old_nc, new_nc)

old_vlm = """| System | n | recall \u2191 | F1 \u2191 | CER \u2193 | WER \u2193 | BLEU \u2191 |
|---|---|---|---|---|---|---|
| **gemini-3.1-flash-lite-preview** | 28 | **86.5%** | 79.6 | **26.5** | 35.8 | 57.9 |
| Tesseract `ben+eng`, same figures | 28 | 52.4% | 54.0 | 55.5 | 66.1 | 33.6 |
| VMMU, Vietnamese, 5 proprietary VLMs | 210 | \u2014 | 94.30 | 6.59 | 9.33 | 89.01 |"""

new_vlm = """| System | n | recall \u2191 | F1 \u2191 | CER \u2193 | WER \u2193 | BLEU \u2191 |
|---|---|---|---|---|---|---|
| **gemini-3.1-flash-lite-preview** | 29 | **85.2%** | 78.9 | **27.2** | 36.5 | 57.5 |
| Tesseract `ben+eng`, same figures | 29 | 52.4% | 54.0 | 55.5 | 66.1 | 33.6 |
| *IndicVisionBench-OCR Bengali, Gemma-3* | *~88* | *\u2014* | *\u2014* | *24.41* | *42.15* | *\u2014* |
| *VMMU, Vietnamese, 5 proprietary VLMs* | *210* | *\u2014* | *94.30* | *6.59* | *9.33* | *89.01* |

*Gemini's CER 27.2 sits between IndicVisionBench's Bengali numbers (Gemma-3 24.41,
LLaMA-4 13.21) and our classical systems — consistent with a frontier model partially
bridging the content gap, on harder figures than either comparator used.*"""

assert old_vlm in t, 'vlm table not found'
t = t.replace(old_vlm, new_vlm)
io.open(p, 'w', encoding='utf-8').write(t)
print('VLM section re-anchored')