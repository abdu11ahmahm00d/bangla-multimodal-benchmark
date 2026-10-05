import json, sys, io, os
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
m = json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))
recs = m['records']

print('=' * 96)
print('REPEATED QUESTION TEXT inside the master')
print('=' * 96)
byq = defaultdict(list)
for r in recs:
    byq[r['question']].append(r)

print(f'  records: {len(recs)}   distinct question strings: {len(byq)}')
rep = {q: v for q, v in byq.items() if len(v) > 1}
print(f'  question strings used more than once: {len(rep)}')
print(f'  records involved in a repeat: {sum(len(v) for v in rep.values())}')

print('\n  top repeated question strings:')
for q, v in sorted(rep.items(), key=lambda x: -len(x[1]))[:8]:
    imgs = {r['img_key'] for r in v}
    gts = Counter(r['ground_truth'] for r in v)
    whos = Counter(r['who'] for r in v)
    print(f'\n  x{len(v):<3} {q[:78]}')
    print(f'        distinct images: {len(imgs)}   ground truths: {dict(gts)}   by: {dict(whos)}')

print()
print('=' * 96)
print('SAME question + SAME options (true duplicates)?')
print('=' * 96)
exact = defaultdict(list)
for r in recs:
    exact[(r['question'], tuple(r[f'option_{c.lower()}'] for c in 'ABCD'))].append(r)
true_dupes = {k: v for k, v in exact.items() if len(v) > 1}
print(f'  exact question+options collisions: {len(true_dupes)} groups, '
      f'{sum(len(v) for v in true_dupes.values())} records')
for k, v in sorted(true_dupes.items(), key=lambda x: -len(x[1]))[:6]:
    print(f'\n  x{len(v)}  {k[0][:70]}')
    for r in v:
        print(f'      {r["who"]}/{r["file"]} sheet={r["sheet"]} row={r["row"]}  '
              f'img={os.path.basename(r["img"])}')

print()
print('=' * 96)
print('IMPACT: how many master records are exact duplicates of another?')
print('=' * 96)
n_dup_recs = sum(len(v) - 1 for v in true_dupes.values())
print(f'  {n_dup_recs} of {len(recs)} records are exact copies '
      f'({100*n_dup_recs/len(recs):.1f}%)')
print(f'  de-duplicated master would be {len(recs) - n_dup_recs}')