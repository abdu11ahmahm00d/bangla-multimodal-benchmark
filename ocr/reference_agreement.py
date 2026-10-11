"""
reference_agreement.py - bound the reference's reliability without a human

Two blind Gemini transcriptions of every figure, different models and different
prompts. Word-level agreement between them is an upper bound on how often the
reference is wrong: if the two passes disagree on a word, at least one of them is
wrong, so the reference cannot be more reliable than the agreement rate.

It is an upper bound, not an error rate. Both passes can share the same error,
especially where a figure is genuinely blurry -- they read the same blur the same
way. So the human sample below calibrates the agreement measure against truth.
"""
import json, os, io, sys, random
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = {r['id']: r for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))}
p2 = json.load(open(os.path.join(ROOT, 'reference_pass2.json'), encoding='utf-8'))

both = [i for i, r in p2.items() if r.get('ref2')
        and rows[i].get('reference')]
print(f'figures with two independent transcriptions: {len(both)}')

vals, w1, w2 = [], [], []
for i in both:
    a, b = W(rows[i]['reference']), W(p2[i]['ref2'])
    if not a or not b:
        continue
    inter = sum((Counter(a) & Counter(b)).values())
    agree = inter / len(a)
    vals.append(agree)
    w1 += a
    w2 += b

if vals:
    vals.sort()
    n = len(vals)
    mean = sum(vals) / n
    med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    print(f'\nshare of reference words the second pass also read:')
    print(f'  mean  {mean*100:.1f}%')
    print(f'  median{med*100:.1f}%')
    print(f'  p10   {vals[int(n*0.10)]*100:.1f}%   p90 {vals[int(n*0.90)]*100:.1f}%')

pool1, pool2 = Counter(w1), Counter(w2)
inter = sum((pool1 & pool2).values())
print(f'\ncorpus-level agreement (all words pooled):')
print(f'  pass 1 distinct words : {len(pool1)}')
print(f'  pass 2 distinct words : {len(pool2)}')
print(f'  shared                : {len(pool1 & pool2)}')
print(f'  Jaccard               : {len(pool1 & pool2)/len(pool1 | pool2)*100:.1f}%')

print(f'\nhow many figures are corroborated:')
for lo, hi in ((0.0, .25), (.25, .5), (.5, .75), (.75, .9), (.9, 1.01)):
    print(f'  {lo*100:3.0f}-{hi*100 if hi < 1.1 else 100:3.0f}%  '
          f'{sum(1 for v in vals if lo <= v < hi):>4}')

# Stratified sample for human verification: cover each agreement band and each
# visual type, so a human read of this sample estimates the true error rate.
random.seed(20261006)
sample = []
for lo, hi, take in ((0.0, .25, 8), (.25, .5, 5), (.5, .75, 5),
                     (.75, .9, 3), (.9, 1.01, 3)):
    band = [i for i in both if lo <= (sum((Counter(W(rows[i]['reference'])) &
                                           Counter(W(p2[i]['ref2']))).values())
                                      / max(1, len(W(rows[i]['reference'])))) < hi]
    random.shuffle(band)
    sample += band[:take]
sample = list(dict.fromkeys(sample))

print(f'\nhuman verification sample: {len(sample)} figures '
      f'(stratified across agreement bands, seed 20261006)')
json.dump([{'id': i, 'img': rows[i]['img'],
            'visual_type': rows[i]['visual_type'],
            'agreement': round(sum((Counter(W(rows[i]['reference'])) &
                                    Counter(W(p2[i]['ref2']))).values())
                               / max(1, len(W(rows[i]['reference']))), 3),
            'ref1': rows[i]['reference'], 'ref2': p2[i]['ref2'],
            'human_verdict': None, 'human_correction': None} for i in sample],
          open(os.path.join(ROOT, 'reference_human_check.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote reference_human_check.json')
