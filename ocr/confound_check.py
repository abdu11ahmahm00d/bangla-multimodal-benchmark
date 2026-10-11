"""confound_check.py - is the verdict effect real, or is it visual_type in disguise?"""
import json, io, os, sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = {r['id']: r for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))}
vd = json.load(open(os.path.join(ROOT, 'reference_check_state.json'), encoding='utf-8'))


def recall(r):
    rw, hw = W(r['reference']), W(r['tesseract'])
    if not rw or not hw:
        return None
    return sum((Counter(rw) & Counter(hw)).values()) / len(rw)


print('verdict composition by visual_type (the confound):')
for v in ('ok', 'partial', 'unreadable'):
    c = Counter(rows[k]['visual_type'] for k, val in vd.items()
                if val['verdict'] == v and k in rows)
    print(f'  {v:<12}', dict(c))

print()
print('recall by verdict x visual_type:')
print(f'{"verdict":<12}{"type":<10}{"n":>3}   mean recall')
for v in ('ok', 'partial', 'unreadable'):
    by = defaultdict(list)
    for k, val in vd.items():
        if val['verdict'] == v and k in rows:
            x = recall(rows[k])
            if x is not None:
                by[rows[k]['visual_type']].append(x)
    for t, xs in sorted(by.items()):
        print(f'{v:<12}{t:<10}{len(xs):>3}   {sum(xs)/len(xs)*100:>6.1f}%')

# the same figure set, but split by type only, to expose whether type explains it
print()
print('recall by visual_type, all verified figures (ignoring verdict):')
by = defaultdict(list)
for k in vd:
    if k in rows:
        x = recall(rows[k])
        if x is not None:
            by[rows[k]['visual_type']].append(x)
for t, xs in sorted(by.items()):
    print(f'  {t:<10}{len(xs):>3}   {sum(xs)/len(xs)*100:>6.1f}%')
