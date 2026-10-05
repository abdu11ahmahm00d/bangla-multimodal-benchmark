import json, sys, io, os, glob
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))

disk = defaultdict(dict)
for c in os.listdir(ROOT):
    cp = os.path.join(ROOT, c)
    if not os.path.isdir(cp):
        continue
    for p in glob.glob(os.path.join(cp, '**', '*'), recursive=True):
        if os.path.isfile(p) and p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            disk[c][os.path.basename(p).lower()] = p

print('=' * 92)
print('IMAGE / QUESTION RECONCILIATION')
print('=' * 92)
print(f'  questions in clean dataset            : {len(M)}')

per_who = {}
for w in sorted({m['_who'] for m in M}):
    qs = [m for m in M if m['_who'] == w]
    resolved = [m for m in qs if m['_resolve'] == 'exact']
    names = {os.path.basename(m['_img']).lower() for m in resolved}
    ondisk = disk[w]
    unused = [n for n in ondisk if n not in names]
    used_count = Counter(os.path.basename(m['_img']).lower() for m in resolved)
    per_who[w] = (len(qs), len(resolved), len(names), len(ondisk), len(unused), used_count)
    print(f'\n  --- {w} ---')
    print(f'    questions                     : {len(qs)}')
    print(f'    questions whose image resolves: {len(resolved)}')
    print(f'    distinct images actually used  : {len(names)}')
    print(f'    images sitting in their folder : {len(ondisk)}')
    print(f'    images NEVER used by any question: {len(unused)}')
    if resolved:
        avg = len(resolved) / len(names)
        print(f'    questions per image            : {avg:.1f}x average, max {max(used_count.values())}')
        dist = Counter(used_count.values())
        print(f'    reuse histogram (q per image -> #images): '
              + ', '.join(f'{k}q:{v}' for k, v in sorted(dist.items())))

print('\n' + '=' * 92)
print('TOTALS')
print('=' * 92)
tq = sum(v[0] for v in per_who.values())
tres = sum(v[1] for v in per_who.values())
tnames = sum(v[2] for v in per_who.values())
tdisk = sum(v[3] for v in per_who.values())
tunused = sum(v[4] for v in per_who.values())
print(f'  questions                       : {tq}')
print(f'  questions with a resolvable image: {tres}   ({100*tres/tq:.1f}%)')
print(f'  questions with broken/absent img : {tq-tres}   ({100*(tq-tres)/tq:.1f}%)')
print(f'  distinct images used            : {tnames}')
print(f'  total images on disk            : {tdisk}')
print(f'  images never referenced         : {tunused}')
print(f'  avg questions per used image    : {tres/tnames:.1f}')

print('\n  TOP REUSED IMAGES:')
allused = Counter()
for w, v in per_who.items():
    for n, c in v[5].items():
        allused[f'{w}/{n}'] = c
for n, c in allused.most_common(12):
    print(f'    {c:>3}x  {n}')

print('\n  THE 118 UNUSED IMAGES (all contributors):')
for w in sorted(per_who):
    qs = [m for m in M if m['_who'] == w]
    names = {os.path.basename(m['_img']).lower() for m in qs if m['_img']}
    un = sorted(n for n in disk[w] if n not in names)
    print(f'\n    {w}  ({len(un)} unused of {len(disk[w])}):')
    for n in un:
        print(f'        {n}')