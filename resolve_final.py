import json, sys, io, os, glob, re, itertools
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

BD = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')

def canon(s):
    """Canonical key: lowercase, strip extension, digits folded, ALL separators -> nothing."""
    s = os.path.basename(s.strip())
    s = os.path.splitext(s)[0].lower()
    s = s.translate(BD)
    s = re.sub(r'[^a-z0-9]', '', s)
    return s

def typofix(s):
    """canonical key with the observed typo variants folded together"""
    s = s.replace('flowcart', 'flowchart')
    s = re.sub(r'(photo|diagram)', 'fig', s)
    return s

# build disk index on the canonical key
idx = defaultdict(lambda: defaultdict(set))   # who -> canonkey -> {paths}
idx_typo = defaultdict(lambda: defaultdict(set))
for who, m in disk.items():
    for n, p in m.items():
        k = canon(n)
        idx[who][k].add(p)
        idx_typo[who][typofix(k)].add(p)

CLASS = Counter()
examples = defaultdict(list)
for m in M:
    if m['_resolve'] != 'MISSING':
        continue
    who = m['_who']
    ref = m['image_file'].strip()
    if not ref:
        CLASS['blank_ref'] += 1
        continue
    base = os.path.splitext(os.path.basename(ref))[0]
    if ' ' in base and len(base.split()) > 3:
        pass
    k = canon(ref)
    kt = typofix(k)
    if k in idx[who]:
        CLASS['recoverable_separator_only'] += 1
        examples['sep'].append((who, ref, sorted(os.path.basename(x) for x in idx[who][k])))
    elif kt in idx_typo[who]:
        s = idx_typo[who][kt]
        CLASS['recoverable_photo_diagram_or_typo'] += 1
        examples['typo'].append((who, ref, sorted(os.path.basename(x) for x in s)))
    else:
        # try single-character page-number difference
        nums = re.findall(r'\d+', k)
        found = []
        for kk, paths in idx[who].items():
            if canon(typofix(kk)) == kt:
                found.append((kk, paths))
            else:
                kn = re.findall(r'\d+', kk)
                if len(kn) == len(nums) and all(abs(int(a) - int(b)) <= 1 for a, b in zip(nums, kn)) \
                        and re.sub(r'\d+', '', k) == re.sub(r'\d+', '', kk):
                    found.append((kk, paths))
        if len(found) == 1:
            CLASS['recoverable_page_off_by_one'] += 1
            examples['page'].append((who, ref, sorted(os.path.basename(x) for x in found[0][1])))
        elif len(found) > 1:
            CLASS['ambiguous'] += 1
        else:
            CLASS['absent_from_submission'] += 1
            examples['absent'].append((who, ref))

tot_missing = len([m for m in M if m['_resolve'] == 'MISSING'])
print('=' * 100)
print('HONEST image-resolution breakdown (separator/typo/page normalisation, no wild guessing)')
print('=' * 100)
for k, v in CLASS.most_common():
    print(f'  {k:<42} {v:>5}')
print(f'  {"TOTAL unresolved":<42} {tot_missing:>5}')
resc = sum(v for k, v in CLASS.items() if k.startswith('recoverable'))
print(f'  {"--> recoverable with high confidence":<42} {resc:>5}  ({100*resc/tot_missing:.1f}%)')
print(f'  {"--> genuinely absent, must re-collect":<42} {tot_missing-resc:>5}')

for cat in ('sep', 'typo', 'page'):
    print(f'\n  --- {cat} examples ({len(examples[cat])}) ---')
    for who, r, cand in examples[cat][:14]:
        print(f'    [{who}] {r!r} -> {cand[:3]}')

print(f'\n  --- absent, sample ({len(examples["absent"])}) ---')
for who, r in examples['absent'][:14]:
    print(f'    [{who}] {r!r}')