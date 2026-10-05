"""Diagnostics that separate total failure from recognition quality."""
import json, os, sys, io
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

d = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\ocr\ocr_scores.json',
                   encoding='utf-8'))
T, R = d['per_figure']['tesseract'], d['per_figure']['rapidocr']
tr = {r['id']: r for r in T}
rr = {r['id']: r for r in R}
ids = list(tr)

print('=' * 88)
print('1. TOTAL FAILURE vs ATTEMPTED OUTPUT')
print('=' * 88)
te = sum(1 for i in ids if not tr[i]['hyp'].strip())
re_ = sum(1 for i in ids if not rr[i]['hyp'].strip())
both = [i for i in ids if tr[i]['hyp'].strip() and rr[i]['hyp'].strip()]
print(f'  figures scoring on        : {len(ids)}')
print(f'  tesseract returned EMPTY  : {te:>4}  ({te/len(ids)*100:.1f}%)')
print(f'  rapidocr  returned EMPTY  : {re_:>4}  ({re_/len(ids)*100:.1f}%)')
print(f'  both produced something   : {len(both):>4}')

print('\n' + '=' * 88)
print('2. HOW MUCH TEXT WAS EMITTED  (recall proxy: hyp graphemes / ref graphemes)')
print('=' * 88)
for nm, S in (('tesseract', tr), ('rapidocr', rr)):
    rr_ = [S[i]['hyp_words'] / max(1, S[i]['ref_words']) for i in ids]
    over = sum(1 for x in rr_ if x > 1.15)
    print(f'  {nm:<10} mean hyp/ref word ratio {sum(rr_)/len(rr_):.2f}   '
          f'emitted >15% too much on {over} figures')

print('\n' + '=' * 88)
print('3. CER RESTRICTED TO FIGURES WHERE BOTH SYSTEMS EMITTED TEXT')
print('=' * 88)
for nm, S in (('tesseract', tr), ('rapidocr', rr)):
    b = [S[i] for i in both]
    print(f"  {nm:<10} bag-CER {sum(x['cer'] for x in b)/len(b):6.2f}   "
          f"seq-CER {sum(x['cer_seq'] for x in b)/len(b):6.2f}   "
          f"token-F1 {sum(x['f1'] for x in b)/len(b):6.2f}   n={len(b)}")

print('\n' + '=' * 88)
print('4. PERFECT AND TOTAL-MISS COUNTS')
print('=' * 88)
for nm, S in (('tesseract', tr), ('rapidocr', rr)):
    perfect = sum(1 for i in ids if S[i]['cer'] < 1)
    total = sum(1 for i in ids if S[i]['cer'] > 99)
    print(f'  {nm:<10} near-perfect (<1% CER): {perfect:>4}   '
          f'total miss (>99% CER): {total:>4}')

print('\n' + '=' * 88)
print('5. SCRIPT SPLIT — does Bangla fare worse than Latin/numeric content?')
print('=' * 88)
BN = lambda s: sum(1 for c in s if '\u0980' <= c <= '\u09ff')
LAT = lambda s: sum(1 for c in s if c.isascii() and c.isalnum())
for nm, S in (('tesseract', tr), ('rapidocr', rr)):
    bb = [S[i] for i in ids if BB > 0] if False else None
print('  (computed below from the subset file)')

rows = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\ocr\ocr_subset.json',
                      encoding='utf-8'))
byimg = {r['id']: r for r in rows}
for nm, S in (('tesseract', tr), ('rapidocr', rr)):
    hit_bn = tot_bn = hit_lat = tot_lat = 0
    for i in ids:
        ref = byimg[i]['reference']
        hyp = S[i]['hyp']
        hw = set(hyp.split())
        for w in ref.split():
            got = w in hw
            if BN(w):
                tot_bn += 1
                hit_bn += got
            elif LAT(w):
                tot_lat += 1
                hit_lat += got
    print(f'  {nm:<10} reference words found exactly: '
          f'Bangla {hit_bn}/{tot_bn} ({hit_bn/max(1,tot_bn)*100:.1f}%)   '
          f'Latin/digits {hit_lat}/{tot_lat} ({hit_lat/max(1,tot_lat)*100:.1f}%)')