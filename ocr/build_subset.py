"""Build the OCR evaluation subset.

VMMU used a 210-question subset for its OCR experiment (Section 4.1). Same size
so the numbers are comparable. The draw is stratified by visual_type with a
floor, because text density varies enormously between a chromosome diagram and
a bar chart, and a purely proportional draw would put 60% of the sample on one
type. Deviation from VMMU is documented in the report.
"""
import json, os, sys, io, random
from collections import defaultdict, Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
os.makedirs(OUT, exist_ok=True)

TARGET = 210
SEED = 20261005
FLOOR = 8
# WARNING: running this file today does NOT reproduce the stored sample. The artefacts in
# use are ocr/ocr_subset.json (155 rows) with 136 references, and TARGET=210 would draw a
# different set. Every reported number rests on the stored 136; do not regenerate the
# subset without restating n and re-running every system. See BASELINE.md §8.

master = json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                        encoding='utf-8'))['records']
print(f'clean dataset: {len(master)} rows')

by_type = defaultdict(list)
for r in master:
    by_type[r['visual_type']].append(r)

print('\nvisual_type distribution in the clean set:')
for t, rows in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
    print(f'  {t:<12} {len(rows):>5}')

# allocation: floor per type, remainder proportional
types = sorted(by_type)
quota = {t: min(FLOOR, len(by_type[t])) for t in types}
left = TARGET - sum(quota.values())
pool_total = sum(max(0, len(by_type[t]) - quota[t]) for t in types)
for t in types:
    avail = max(0, len(by_type[t]) - quota[t])
    quota[t] += round(left * avail / pool_total) if pool_total else 0
# correct rounding drift
while sum(quota.values()) != TARGET:
    diff = TARGET - sum(quota.values())
    t = max(types, key=lambda x: len(by_type[x]) - quota[x])
    quota[t] += 1 if diff > 0 else -1
    if quota[t] < 1:
        quota[t] = 1

print(f'\nallocation of {TARGET}:')
for t in types:
    print(f'  {t:<12} {quota[t]:>4}')

rng = random.Random(SEED)
picked = []
for t in types:
    pool = sorted(by_type[t], key=lambda r: r['id'])
    picked.extend(rng.sample(pool, quota[t]))

# keep one entry per distinct image: the OCR cost is per image, not per question
seen_img, subset = set(), []
for r in sorted(picked, key=lambda r: (r['visual_type'], r['id'])):
    key = r['img']
    if key in seen_img:
        continue
    seen_img.add(key)
    subset.append(r)

print(f'\n{len(picked)} questions drawn -> {len(subset)} distinct images '
      f'({len(picked) - len(subset)} questions dropped as image duplicates)')
print('  (VMMU scored 210 questions; we score every distinct figure they touch)')

print('\nsubset by contributor:')
for w, n in Counter(r['who'] for r in subset).most_common():
    print(f'  {w:<10} {n}')
print('\nsubset by visual_type:')
for t, n in Counter(r['visual_type'] for r in subset).most_common():
    print(f'  {t:<12} {n}')

rows = [{
    'id': r['id'], 'who': r['who'], 'sheet': ' '.join(r['sheet'].split()),
    'row': r['row'], 'subject': r['subject'], 'visual_type': r['visual_type'],
    'img': r['img'], 'image_file': os.path.basename(r['img']),
    'question': r['question'], 'options': {c: r['option_' + c] for c in 'abcd'},
    'ground_truth': r['ground_truth'],
    'reference': None,        # filled by transcribe_reference.py
    'reference_checked': False,
    'tesseract': None,
    'rapidocr': None,
} for r in subset]

json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\nwrote {OUT}\\ocr_subset.json')