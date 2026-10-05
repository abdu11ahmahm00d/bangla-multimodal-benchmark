"""
score.py — score Tesseract against the verified reference.

Tesseract is the only system. RapidOCR was measured and dropped: 0 of 1478
Bangla reference words recovered, i.e. no Bengali capability. Its output remains
in ocr_subset.json for audit but is not scored here.

Reference figures with no embedded text are excluded: there is nothing to read,
so a CER against an empty string measures nothing.
"""
import json, os, sys, io
from collections import defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import score_one, aggregate, normalise

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))

SYS = 'tesseract'

scoreable = [r for r in rows if isinstance(r.get('reference'), str)
             and r['reference'].strip() and not r['reference'].startswith('[')
             and os.path.exists(r['img'])]

print(f'figures in subset           : {len(rows)}')
print(f'scoreable (has text)        : {len(scoreable)}')
print(f'excluded (no embedded text) : {len(rows) - len(scoreable)}')

per = []
for r in scoreable:
    h = r.get(SYS)
    if not isinstance(h, str) or h.startswith('['):
        h = ''
    d = score_one(r['reference'], h)
    d.update(id=r['id'], image=r['image_file'], visual_type=r['visual_type'],
             who=r['who'], hyp=h)
    per.append(d)

a = aggregate(per)
print('\n' + '=' * 92)
print('HEADLINE — Tesseract 5.5.0 (ben+eng, PSM 11 sparse text)')
print('=' * 92)
print(f'  BLEU       {a["bleu"]:>8.2f}')
print(f'  token-F1   {a["f1"]:>8.2f}')
print(f'  bag-CER    {a["cer"]:>8.2f}   (order-insensitive, primary)')
print(f'  seq-CER    {a["cer_seq"]:>8.2f}   (order-sensitive, for comparison)')
print(f'  WER        {a["wer"]:>8.2f}')
print(f'  n          {a["n"]:>8}')
print('\n  control: clean English prose at 300 DPI scores BLEU 100.00, '
      'F1 100.00,\n           CER 1.27, WER 0.00 — Tesseract itself is fine.')
print('  VMMU reports CER 6.59 for five proprietary VLMs on Vietnamese. Those '
      'are not\n           directly comparable, but the gap is large.')

BN = lambda s: sum(1 for c in s if '\u0980' <= c <= '\u09ff')
LAT = lambda s: sum(1 for c in s if c.isascii() and c.isalnum())
byimg = {r['id']: r for r in scoreable}
hb = hl = tb = tl = 0
for d in per:
    hs = set(d['hyp'].split())
    for w in byimg[d['id']]['reference'].split():
        if BN(w):
            tb += 1; hb += w in hs
        elif LAT(w):
            tl += 1; hl += w in hs
print(f'\n  script split — exact reference words recovered')
print(f'    Bangla       {hb}/{tb}  ({hb/max(1,tb)*100:.1f}%)')
print(f'    Latin/digits {hl}/{tl}  ({hl/max(1,tl)*100:.1f}%)')

byt = defaultdict(list)
for d in per:
    byt[d['visual_type']].append(d)
print('\n' + '=' * 92)
print('BY VISUAL TYPE   (bag-CER lower is better)')
print('=' * 92)
print(f'{"visual_type":<13}{"n":>4}{"bag-CER":>10}{"token-F1":>11}{"WER":>8}')
print('-' * 92)
type_rows = []
for t in sorted(byt):
    if len(byt[t]) < 3:
        continue
    at = aggregate(byt[t])
    print(f'{t:<13}{len(byt[t]):>4}{at["cer"]:>10.1f}{at["f1"]:>11.1f}{at["wer"]:>8.1f}')
    type_rows.append({'visual_type': t, 'n': len(byt[t]), **at})

print('\n' + '=' * 92)
print('CER vs TEXT DENSITY')
print('=' * 92)
buckets = defaultdict(list)
for d in per:
    n = d['ref_words']
    b = ('<10 words' if n < 10 else '10-40' if n < 40
         else '40-100' if n < 100 else '100+')
    buckets[b].append(d['cer'])
for b in ('<10 words', '10-40', '40-100', '100+'):
    if buckets[b]:
        print(f'  {b:<10} n={len(buckets[b]):>3}   mean CER '
              f'{sum(buckets[b])/len(buckets[b]):6.1f}%')

empty = sum(1 for d in per if not d['hyp'].strip())
perfect = sum(1 for d in per if d['cer'] < 1)
total = sum(1 for d in per if d['cer'] > 99)
print(f'\n  returned empty      : {empty}/{len(per)}')
print(f'  near-perfect (<1%)  : {perfect}/{len(per)}')
print(f'  total miss (>99%)   : {total}/{len(per)}')

print('\n' + '=' * 92)
print('WORST CASES')
print('=' * 92)
for d in sorted(per, key=lambda x: -x['cer'])[:6]:
    print(f"\n  {d['image']}  [{d['visual_type']}]  CER {d['cer']:.0f}%  "
          f"{d['ref_words']} reference words")
    print(f"    hyp: {d['hyp'][:66]!r}")

json.dump({'headline': a, 'psm': 11, 'script_split': {
               'bangla': [hb, tb], 'latin': [hl, tl]},
           'by_type': type_rows, 'per_figure': per,
           'dropped_systems': {'rapidocr': '0/1478 Bangla words recovered; '
                                          'no Bengali capability'}},
          open(os.path.join(OUT, 'ocr_scores.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\nwrote {OUT}\\ocr_scores.json')