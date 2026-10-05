"""Audit every descriptor-tier recovery, and look for more patterns in what is left."""
import json, os, sys, io, glob
from collections import defaultdict, Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']
q = json.load(open(os.path.join(PIPE, 'quarantine.json'), encoding='utf-8'))['records']

# ---------------------------------------------------------------- 1. audit ---
print('=' * 104)
print('1. EVERY DESCRIPTOR-TIER RECOVERY — is the matched file really the right one?')
print('=' * 104)
desc = [r for r in m if r.get('img_method') == 'descriptor']
pairs = Counter((r['who'], r['sheet'], r['image_file'],
                 os.path.basename(r['img'])) for r in desc)
for (who, sheet, ref, got), n in sorted(pairs.items()):
    flag = '' if ref.strip().lower() == got.lower() else '   descriptor differs'
    print(f'  {who:5} {" ".join(sheet.split()):>10}  sheet says {ref}')
    print(f'        folder has {got}{flag}   ({n} row(s))')
print(f'\n  {len(desc)} rows, {len(pairs)} distinct names')

# ------------------------------------------- 2. what is still missing -------
print()
print('=' * 104)
print('2. STILL MISSING — grouped by shape, to look for another pattern')
print('=' * 104)
miss = [r for r in q if 'image_missing' in r['quarantine']]
bysheet = defaultdict(set)
for r in miss:
    bysheet[(r['who'], ' '.join(r['sheet'].split()))].add(r['image_file'].strip())

for (who, sheet) in sorted(bysheet):
    nrows = sum(1 for r in miss if r['who'] == who
                and ' '.join(r['sheet'].split()) == sheet)
    print(f'\n  {who} / {sheet}   ({len(bysheet[(who, sheet)])} names, {nrows} rows)')
    for ref in sorted(bysheet[(who, sheet)]):
        sug = [r for r in miss if r['who'] == who
               and ' '.join(r['sheet'].split()) == sheet
               and r['image_file'].strip() == ref]
        cand = sug[0].get('img_suggest') or []
        c = (', '.join(os.path.basename(x) for x in cand)) if cand else '(nothing close)'
        print(f'      {ref:42} -> {c}')

# ---------------------------------- 3. page-shift pattern per chapter -------
print()
print('=' * 104)
print('3. PAGE-SHIFT PATTERN — for each contributor, is the sheet consistently')
print('   one page (or a fixed amount) away from the folder?')
print('=' * 104)
for who in sorted({r['who'] for r in miss}):
    who_dir = os.path.join(ROOT, who)
    disk = set()
    for p in glob.glob(os.path.join(who_dir, '**', '*'), recursive=True):
        if os.path.isfile(p) and any(t in os.path.basename(p).lower()
                                     for t in ('.png', '.jpg', '.jpeg', '.webp')):
            disk.add(os.path.basename(p))
    shifts = defaultdict(list)
    for r in miss:
        if r['who'] != who:
            continue
        ref = os.path.basename(r['image_file'].strip())
        mnum = re_page = None
        import re as _re
        pg = _re.search(r'(\d+)', ref)
        if not pg:
            continue
        want = int(pg.group(1))
        got = []
        for f in disk:
            g = _re.search(r'(\d+)', f)
            if g and abs(int(g.group(1)) - want) <= 2:
                got.append(int(g.group(1)) - want)
        for d in set(got):
            shifts[d].append(ref)
    if shifts:
        print(f'\n  {who}:')
        for d in sorted(shifts):
            uniq = sorted(set(shifts[d]))
            tag = 'exact match' if d == 0 else f'sheet is {-d:+d} vs folder'
            print(f'      shift {d:+d}  {len(shifts[d]):>3} rows, '
                  f'{len(uniq)} distinct   {tag}')
            for u in uniq[:6]:
                print(f'            {u}')