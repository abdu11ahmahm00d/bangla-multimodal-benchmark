"""
reference_qa.py - how reliable is the OCR reference?

VMMU had a native Vietnamese speaker verify and correct all 210 of their
reference transcriptions. We verified 5 of 131. That is the single largest
unfinished part of the OCR experiment: every BLEU / F1 / CER / WER number is
scored against these references, so if they are wrong the whole experiment is.

Full human re-verification of 131 figures is expensive, so this script triages.
It compares each Gemini reference against Tesseract's independent view of the
same figure. Where both agree, the reference is corroborated by a second,
completely different system. Where they disagree, we do not know which is right
and the figure needs eyes.

That gives an upper bound on how many figures genuinely need human review
instead of blindly checking all 131.
"""
import json, os, io, sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))

scored = [r for r in rows if r.get('reference') and r['tesseract'] is not None]
print(f'figures with both a reference and Tesseract output: {len(scored)}')

bands = []
needs_eyes = []
for r in scored:
    fr = W(r['reference'])
    ht = W(r['tesseract'])
    if not fr:
        bands.append((r, 0.0, 0))
        continue
    inter = sum((Counter(fr) & Counter(ht)).values())
    agree = inter / len(fr)
    bands.append((r, agree, len(fr)))
    if agree < 0.5:
        needs_eyes.append((r, agree))

print(f'\ncorroboration of the reference by Tesseract '
      f'(share of reference words Tesseract also read):')
for lo, hi in ((0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 0.9), (0.9, 1.01)):
    sel = [b for b in bands if lo <= b[1] < hi]
    print(f'  {lo*100:4.0f}-{hi*100 if hi<1.1 else 100:4.0f}%  {len(sel):>4} figures')

strong = [b for b in bands if b[1] >= 0.5]
print(f'\nfigures corroborated by two independent systems at 50%+: {len(strong)}')
print(f'figures needing visual verification                   : {len(needs_eyes)}')

print(f'\nthe {min(len(needs_eyes), 12)} least corroborated:')
print(f'  {"id":<22}{"agree":>7}{"ref words":>10}  image')
for r, a in sorted(needs_eyes, key=lambda x: x[1])[:12]:
    print(f'  {r["id"]:<22}{a*100:>6.0f}%{len(W(r["reference"])):>10}  '
          f'{os.path.basename(r["img"])}')

json.dump([{'id': r['id'], 'img': r['img'], 'agreement': round(a, 4),
            'reference': r['reference'], 'tesseract': r['tesseract']}
           for r, a in sorted(needs_eyes, key=lambda x: x[1])],
          open(os.path.join(ROOT, 'reference_needs_eyes.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\nwrote reference_needs_eyes.json ({len(needs_eyes)} figures)')
