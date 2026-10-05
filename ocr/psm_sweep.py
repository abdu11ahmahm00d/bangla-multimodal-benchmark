"""
psm_sweep.py — was PSM 6 the reason the figures scored so badly?

PSM 6 assumes one uniform block of text. That is right for a page of prose and
wrong for a diagram with scattered callout labels. This re-runs the whole
subset under each mode and reports the script split for each, so the headline
number can be defended or retracted.
"""
import json, os, sys, io, time
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import score_one, aggregate, normalise

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
rows = [r for r in rows if isinstance(r.get('reference'), str)
        and r['reference'].strip() and not r['reference'].startswith('[')
        and os.path.exists(r['img'])]
print(f'{len(rows)} scoreable figures')

PSMS = [3, 4, 6, 11, 12]
hyp = {p: {} for p in PSMS}

for n, r in enumerate(rows, 1):
    for p in PSMS:
        try:
            hyp[p][r['id']] = normalise(
                pytesseract.image_to_string(r['img'], lang='ben+eng',
                                            config=f'--psm {p}'))
        except Exception as e:
            hyp[p][r['id']] = ''
    if n % 30 == 0:
        print(f'  {n}/{len(rows)}', flush=True)
        json.dump(hyp, open(os.path.join(OUT, 'psm_sweep.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)

json.dump(hyp, open(os.path.join(OUT, 'psm_sweep.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)

BN = lambda s: sum(1 for c in s if '\u0980' <= c <= '\u09ff')
LAT = lambda s: sum(1 for c in s if c.isascii() and c.isalnum())
byimg = {r['id']: r for r in rows}

print('\n' + '=' * 96)
print('PSM SWEEP — Tesseract 5.5.0 (ben+eng) over the same 131 figures')
print('=' * 96)
print(f'{"psm":>4}{"mode":>26}{"BLEU":>8}{"F1":>8}{"bagCER":>9}{"seqCER":>9}'
      f'{"WER":>8}{"BN words":>12}{"EN words":>11}')
print('-' * 96)
MODE = {3: 'auto page segmentation', 4: 'single column of variable size',
        6: 'one uniform block', 11: 'sparse text', 12: 'sparse + OSD'}
best = None
for p in PSMS:
    scores = [score_one(byimg[i]['reference'], hyp[p][i])
              for i in byimg if i in hyp[p]]
    a = aggregate(scores)
    hb = hl = tb = tl = 0
    for i in byimg:
        ref = byimg[i]['reference']
        hset = set(hyp[p].get(i, '').split())
        for w in ref.split():
            if BN(w):
                tb += 1; hb += w in hset
            elif LAT(w):
                tl += 1; hl += w in hset
    print(f'{p:>4}{MODE[p]:>26}{a["bleu"]:>8.2f}{a["f1"]:>8.2f}'
          f'{a["cer"]:>9.2f}{a["cer_seq"]:>9.2f}{a["wer"]:>8.2f}'
          f'{hb}/{tb} {hb/max(1,tb)*100:4.1f}%{hl}/{tl} {hl/max(1,tl)*100:4.1f}%')
    if best is None or a['f1'] > best[1]:
        best = (p, a['f1'], a)

print('-' * 96)
print(f'best mode: psm {best[0]}  (token-F1 {best[1]:.2f}, bag-CER {best[2]["cer"]:.2f})')

# the control, for reference
print('\nfor comparison, the clean-English control at 300 DPI scored:')
print('  BLEU 100.00  token-F1 100.00  CER 1.27  WER 0.00')
print('  -> Tesseract itself is fine. Any gap on the figures is figure geometry,')
print('     not a broken English model.')