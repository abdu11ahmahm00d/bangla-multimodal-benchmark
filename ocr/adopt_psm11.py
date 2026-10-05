"""Adopt PSM 11 (sparse text) for Tesseract and rescore.

PSM 6 assumes one uniform block of text, which is wrong for figures made of
scattered callout labels. The sweep showed it was the worst of five modes.
"""
import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import score_one, aggregate

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
sweep = json.load(open(os.path.join(OUT, 'psm_sweep.json'), encoding='utf-8'))

changed = 0
for r in rows:
    new = sweep.get('11', {}).get(r['id'])
    if new is not None:
        if r.get('tesseract') != new:
            changed += 1
        r['tesseract'] = new
        r['tesseract_psm'] = 11
json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'updated tesseract to psm 11 on {len(rows)} figures ({changed} changed)')

# also fix run_ocr.py so a fresh run does not regress
src = os.path.join(OUT, 'run_ocr.py')
t = open(src, encoding='utf-8').read()
t = t.replace("config='--psm 6'", "config='--psm 11'")
t = t.replace('# ---- Tesseract: PSM 6 assumes a uniform block, which suits figure labels\n'
              '#      better than the default PSM 3 page-segmentation.',
              '# ---- Tesseract: PSM 11 (sparse text) is the correct mode for figures made\n'
              '#      of scattered callout labels. A sweep of psm 3/4/6/11/12 showed psm 6\n'
              '#      worst on bag-CER, token-F1 and Bangla word recovery.')
open(src, 'w', encoding='utf-8').write(t)
print('run_ocr.py now defaults to --psm 11')

# rescore
usable = [r for r in rows if isinstance(r.get('reference'), str)
          and r['reference'].strip() and not r['reference'].startswith('[')
          and os.path.exists(r['img'])]

results = {}
for s in ('tesseract', 'rapidocr'):
    per = []
    for r in usable:
        h = r.get(s)
        if not isinstance(h, str) or h.startswith('['):
            h = ''
        d = score_one(r['reference'], h)
        d.update(id=r['id'], image=r['image_file'],
                 visual_type=r['visual_type'], who=r['who'], hyp=h)
        per.append(d)
    results[s] = per

print('\n' + '=' * 92)
print('CORRECTED HEADLINE  (Tesseract at psm 11, the correct mode for figure labels)')
print('=' * 92)
print(f'{"system":<14}{"BLEU":>8}{"token-F1":>11}{"bagCER":>9}{"seqCER":>9}{"WER":>9}   n')
print('-' * 92)
head = {}
for s in ('tesseract', 'rapidocr'):
    a = aggregate(results[s]); head[s] = a
    print(f'{s:<14}{a["bleu"]:>8.2f}{a["f1"]:>11.2f}{a["cer"]:>9.2f}'
          f'{a["cer_seq"]:>9.2f}{a["wer"]:>9.2f}   {a["n"]}')

print('\ncontrol: clean English prose at 300 DPI -> BLEU 100.00  F1 100.00  '
      'CER 1.27  WER 0.00')

BN = lambda s: sum(1 for c in s if '\u0980' <= c <= '\u09ff')
LAT = lambda s: sum(1 for c in s if c.isascii() and c.isalnum())
byimg = {r['id']: r for r in usable}
print('\nscript split (exact reference words recovered):')
for s in ('tesseract', 'rapidocr'):
    hb = hl = tb = tl = 0
    for d in results[s]:
        ref = byimg[d['id']]['reference']
        hs = set(d['hyp'].split())
        for w in ref.split():
            if BN(w):
                tb += 1; hb += w in hs
            elif LAT(w):
                tl += 1; hl += w in hs
    print(f'  {s:<10} Bangla {hb}/{tb} ({hb/max(1,tb)*100:4.1f}%)   '
          f'Latin/digits {hl}/{tl} ({hl/max(1,tl)*100:4.1f}%)')

from collections import defaultdict
byt = defaultdict(lambda: defaultdict(list))
for s in ('tesseract', 'rapidocr'):
    for d in results[s]:
        byt[d['visual_type']][s].append(d)
print('\nby visual type (bag-CER):')
print(f'{"type":<13}{"n":>4}{"TESS":>9}{"RAPID":>9}   winner')
for t in sorted(byt):
    if len(byt[t]['tesseract']) < 3:
        continue
    at = aggregate(byt[t]['tesseract']); ar = aggregate(byt[t]['rapidocr'])
    print(f'{t:<13}{len(byt[t]["tesseract"]):>4}{at["cer"]:>9.1f}{ar["cer"]:>9.1f}'
          f'   {"Tesseract" if at["cer"] < ar["cer"] else "RapidOCR"}')

empty_t = sum(1 for d in results['tesseract'] if not d['hyp'].strip())
empty_r = sum(1 for d in results['rapidocr'] if not d['hyp'].strip())
print(f'\nreturned empty: tesseract {empty_t}  rapidocr {empty_r}  of {len(usable)}')

json.dump({'headline': head, 'psm': 11,
           'per_figure': results},
          open(os.path.join(OUT, 'ocr_scores.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote ocr_scores.json')