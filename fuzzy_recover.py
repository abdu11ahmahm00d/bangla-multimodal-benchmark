import json, sys, io, os, glob, re
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))

disk = defaultdict(list)
for c in os.listdir(ROOT):
    cp = os.path.join(ROOT, c)
    if not os.path.isdir(cp):
        continue
    for p in glob.glob(os.path.join(cp, '**', '*'), recursive=True):
        if os.path.isfile(p) and p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            disk[c].append(p)

def norm(s):
    s = os.path.basename(s.strip())
    s = os.path.splitext(s)[0].lower()
    s = re.sub(r'[^a-z0-9]', '', s)
    return s

print('=' * 100)
print('FUZZY IMAGE RECOVERY for the 187 unresolved refs')
print('=' * 100)
recovered, unrecovered = {}, []
for m in M:
    if m['_resolve'] != 'MISSING':
        continue
    ref = m['image_file']
    n = norm(ref)
    cands = []
    for p in disk.get(m['_who'], []):
        b = os.path.basename(p)
        nb = norm(b)
        if nb == n:
            cands.append((0, p))
        elif nb.startswith(n) or n.startswith(nb):
            cands.append((1, p))
        else:
            # token overlap: compare the page-number core, e.g. "bio_page8_102a"
            core = re.sub(r'(diagram|photo|table|formula|flowchart|graph|circuit)', '', nb)
            core = re.sub(r'(bio|chem|physics|bgs|pg|page)', '', core)
            if core and (core in nb or nb in core):
                cands.append((2, p))
            elif n and len(n) > 6 and (n[-6:] in nb):
                cands.append((3, p))
    if cands:
        cands.sort()
        recovered.setdefault((m['_who'], ref.strip()), cands[0][1])
    else:
        unrecovered.append((m['_who'], ref.strip()))

print(f'  unique unresolved refs : {len({(m["_who"], m["image_file"].strip()) for m in M if m["_resolve"] == "MISSING"})}')
print(f'  refs with a fuzzy match : {len(recovered)}')
print(f'  refs with NO candidate  : {len(unrecovered)}')
print(f'  questions recoverable   : {sum(1 for m in M if m["_resolve"] == "MISSING" and (m["_who"], m["image_file"].strip()) in recovered)}')

print('\n  examples of recoverable (ref -> matched file):')
for (w, r), p in list(recovered.items())[:25]:
    print(f'    [{w}] {r!r}\n        -> {os.path.basename(p)}')

print('\n  genuinely absent (no candidate at all):')
for w, r in unrecovered[:30]:
    print(f'    [{w}] {r!r}')

print()
print('=' * 100)
print('NUHA NAMING CONVENTION COLLISION')
print('=' * 100)
nuha_refs = Counter(m['image_file'].strip() for m in M if m['_who'] == 'Nuha')
nuha_disk = sorted(os.path.basename(p) for p in disk['Nuha'])
print(f'  unique refs in xlsx   : {len(nuha_refs)}')
print(f'  unique files on disk  : {len(nulha_disk)}')
for kw in ['diagram', 'photo', 'table', 'formula', 'flowchart']:
    r = sum(1 for k in nuha_refs if kw in k.lower())
    d = sum(1 for k in nuha_disk if kw in k.lower())
    print(f'    {kw:<10} refs={r:<5} files={d}')
print('\n  refs containing BOTH a duplicate-name marker and no extension:')
odd = [k for k in nuha_refs if not k.lower().endswith(('.png', '.jpg', '.jpeg'))]
print(f'    {len(odd)}  e.g. {odd[:8]}')