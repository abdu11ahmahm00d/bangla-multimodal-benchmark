"""Show what the automatic repairs and overrides actually changed."""
import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
recs = json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))['records']

print('=' * 92)
print('AUTOMATIC REPAIR — Excel #ERROR! cells recovered from their own formula')
print('=' * 92)
n = 0
for r in recs:
    if r.get('repaired_cells'):
        n += 1
        print(f"\n  {r['who']}/{r['sheet']} row {r['row']}  ->  {r['repaired_cells']}")
        print(f"    Q: {r['question'][:70]}")
        for c in 'abcd':
            print(f"      {c.upper()}) {r['option_' + c]}")
        print(f"    answer = {r['ground_truth']}")
print(f'\n  {n} rows repaired')

print()
print('=' * 92)
print('HAND-CHECKED OVERRIDES now in the dataset')
print('=' * 92)
m = 0
for r in recs:
    ov = r.get('overrides')
    if not ov:
        continue
    m += 1
    print(f"\n  {r['who']}/{r['sheet']} row {r['row']}  "
          f"[{ov.get('confidence', '?')}] {ov.get('decided_by', '')}")
    print(f"    Q: {r['question'][:70]}")
    print(f"    image: {os.path.basename(r['img'])}")
    print(f"    type : {r['visual_type']}   subject: {r['subject']}")
    print(f"    why  : {ov.get('reason', '')[:150]}")
print(f'\n  {m} overrides applied and now clean')

print()
print('=' * 92)
print('STILL QUARANTINED — grouped by what it now takes')
print('=' * 92)
q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))['records']
from collections import Counter, defaultdict
c = Counter(t for r in q for t in r['quarantine'])
print()
for t, k in c.most_common():
    print(f'  {k:>4}  {t}')