import json, os, sys, io
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'

m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']
q = json.load(open(os.path.join(PIPE, 'quarantine.json'), encoding='utf-8'))['records']


def reasons(r):
    v = r.get('quarantine')
    return v if isinstance(v, list) else [v]


print('per contributor (clean):')
for w, n in Counter(r['who'] for r in m).most_common():
    print(f'  {w:<12} {n}')

print('\nvisual_type_conf on clean set:')
for c, n in Counter(r['visual_type_conf'] for r in m).most_common():
    print(f'  {c:<12} {n}')

print('\nimg_method on clean set:')
for c, n in Counter(r['img_method'] for r in m).most_common():
    print(f'  {c:<12} {n}')

print('\nquarantine reasons:')
for c, n in Counter(x for r in q for x in reasons(r)).most_common():
    print(f'  {c:<20} {n}')

BUCKET = {
    'image_missing': 'file',
    'image_ambiguous': 'name',
    'image_blank': 'file',
    'no_subject': 'content',
    'no_visual_type': 'content',
    'no_description': 'content',
    'incomplete_row': 'content',
    'duplicate_options': 'content',
}
bucket = Counter()
for r in q:
    for reason in reasons(r):
        bucket[BUCKET.get(reason, 'other')] += 1
print('\nwhat the held-back rows need:')
for k, n in bucket.most_common():
    print(f'  {k:<10} {n}')

gt = Counter(r['ground_truth'] for r in m)
tot = sum(gt.values())
print('\nanswer key:', '  '.join(
    f'{k} {gt[k]} ({gt[k]/tot*100:.1f}%)' for k in sorted(gt)))
print('total clean:', tot, ' quarantined:', len(q))

print('\nvisual_type on clean set:')
for c, n in Counter(r['visual_type'] for r in m).most_common():
    print(f'  {c:<12} {n}')

vtg = defaultdict(set) if False else None
figs = {}
for r in m:
    if r.get('img'):
        figs.setdefault(r['visual_type'], set()).add(os.path.basename(r['img']))
print('\ndistinct figures per non-core label (the label audit):')
for t in sorted(figs, key=lambda t: -len(figs[t])):
    if t in ('diagram', 'table', 'graph', 'formula', 'circuit'):
        continue
    rows = sum(1 for r in m if r['visual_type'] == t)
    print(f'  {t:<12} {rows:>4} rows  {len(figs[t]):>3} figures')