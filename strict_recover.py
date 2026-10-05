import json, sys, io, os, glob, re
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

def variants(base):
    """HIGH-CONFIDENCE name variants only. Returns a set of normalized keys."""
    stem, ext = os.path.splitext(base)
    v = {base.lower()}
    v.add(base.lower() + '.png')
    v.add(stem.lower())
    v.add(stem.lower() + '.png')
    v.add(stem.lower() + '.jpg')
    # separator normalisation: - vs _ vs space vs dot
    for ch in ('-', '_', ' ', '.', ''):
        v.add(stem.lower().replace('-', ch).replace('_', ch).replace(' ', ch).replace('.', ch))
    v.add(stem.lower().replace('-', '_') + '.png')
    v.add(stem.lower().replace('_', '-') + '.png')
    v.add(stem.lower().replace(' ', '_') + '.png')
    v.add(stem.lower().replace(' ', '') + '.png')
    # Bengali-Digit / ASCII-Digit equivalence  (Bengali ৪ = 4)
    bd = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')
    v.add(stem.lower().translate(bd) + '.png')
    v.add(stem.lower().translate(bd))
    # common typos seen in the data
    v.add(stem.lower().replace('flowcart', 'flowchart'))
    v.add(stem.lower().replace('diagram_', 'photo_'))
    v.add(stem.lower().replace('photo_', 'diagram_'))
    v.add(stem.lower().replace('diagram', 'photo') + '.png')
    v.add(stem.lower() + 'png')          # 'page_198png' -> 'page_198.png'
    v.add(stem.lower().replace('_', '') + '.png')
    return v

HIGH, LOW, FAIL = [], [], []
for m in M:
    if m['_resolve'] != 'MISSING':
        continue
    ref = m['image_file'].strip()
    hits = []
    for v in variants(os.path.basename(ref)):
        if v in disk.get(m['_who'], {}):
            hits.append(disk[m['_who']][v])
    hits = sorted(set(hits))
    key = (m['_who'], ref)
    if len(hits) == 1:
        HIGH.append((key, hits[0], m['_row']))
    elif len(hits) > 1:
        LOW.append((key, hits, m['_row']))
    else:
        FAIL.append((key, m['_row']))

hi_q = {k for k, _, _ in HIGH}
print('=' * 100)
print('STRICT image recovery for unresolved refs')
print('=' * 100)
uniq_missing = {(m['_who'], m['image_file'].strip()) for m in M if m['_resolve'] == 'MISSING'}
print(f'  unique unresolved refs      : {len(uniq_missing)}')
print(f'  refs recoverable UNAMBIGUOUS: {len(hi_q)}')
print(f'  refs recoverable AMBIGUOUS  : {len({k for k,_,_ in LOW})}')
print(f'  refs NOT recoverable        : {len(uniq_missing) - len(hi_q) - len({k for k,_,_ in LOW})}')

qok = sum(1 for m in M if m['_resolve'] == 'MISSING' and (m['_who'], m['image_file'].strip()) in hi_q)
print(f'\n  QUESTIONS rescued by strict match : {qok}')
print(f'  QUESTIONS still without an image  : {len([m for m in M if m["_resolve"]=="MISSING"]) - qok}')

print('\n  --- AMBIGUOUS (needs human choice) ---')
for (w, r), hits, row in LOW:
    print(f'    [{w}] {r!r} -> {len(hits)} candidates')
    for h in hits[:5]:
        print(f'        {os.path.basename(h)}')

print('\n  --- NOT RECOVERABLE (page genuinely absent) ---')
for (w, r), row in FAIL:
    print(f'    [{w}] {r!r}')

print()
print('=' * 100)
print('UNUSED IMAGES still left after recovery')
print('=' * 100)
used = {os.path.basename(m['_img']).lower() for m in M if m['_img']}
used |= {os.path.basename(p).lower() for _, p, _ in HIGH}
for w in sorted(disk):
    un = [os.path.basename(p) for p in disk[w].values() if os.path.basename(p).lower() not in used]
    print(f'  {w}: {len(disk[w])} on disk, {len(un)} still unreferenced')
    for u in sorted(un)[:14]:
        print(f'      {u}')