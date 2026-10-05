import sys, io, os, json, glob, hashlib, re
from collections import Counter, defaultdict
import openpyxl

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
OUT = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit'
os.makedirs(OUT, exist_ok=True)

CANON = ['subject', 'visual_type', 'question', 'option_a', 'option_b', 'option_c',
         'option_d', 'ground_truth', 'description', 'image_file']
POSITIONAL = {'subject': 1, 'visual_type': 2, 'question': 3, 'option_a': 4, 'option_b': 5,
              'option_c': 6, 'option_d': 7, 'ground_truth': 8, 'description': 9, 'image_file': 10}

def t(v):
    return '' if v is None else str(v).strip()

# ---------- image index ----------
disk = defaultdict(dict)
for c in sorted(os.listdir(ROOT)):
    cp = os.path.join(ROOT, c)
    if not os.path.isdir(cp):
        continue
    for p in glob.glob(os.path.join(cp, '**', '*'), recursive=True):
        if os.path.isfile(p) and p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            disk[c][os.path.basename(p).lower()] = p

def resolve(who, ref):
    """Resolve an image_file reference to a real path. Handles missing extension + case."""
    if not ref:
        return None, 'blank'
    r = ref.strip().replace('\\', '/')
    base = os.path.basename(r)
    cands = [base]
    if not os.path.splitext(base)[1]:
        cands += [base + '.png', base + '.jpg', base + '.jpeg']
    for cand in cands:
        if cand.lower() in disk.get(who, {}):
            return disk[who][cand.lower()], 'exact'
    low = {k: v for k, v in disk.get(who, {}).items()}
    for cand in cands:
        if cand.lower() in low:
            return low[cand.lower()], 'case'
    for who2, m in disk.items():
        for cand in cands:
            if cand.lower() in m:
                return m[cand.lower()], f'other:{who2}'
    return None, 'MISSING'

# ---------- parse ----------
def parse(xl):
    wb = openpyxl.load_workbook(xl, data_only=True)
    recs = []
    for ws in wb.worksheets:
        if ws.title.strip().lower() in ('instructions', 'guide'):
            continue
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if len(rows) < 2:
            continue
        hidx = None
        cmap = None
        for i, r in enumerate(rows[:8]):
            h = [t(c).lower().replace(' ', '_') for c in r]
            cm = {}
            for j, n in enumerate(h):
                if n in CANON and n not in cm:
                    cm[n] = j
            if all(f'option_{c}' in cm for c in 'abcd'):
                hidx, cmap = i, cm
                break
        if hidx is None:
            hidx, cmap = 0, dict(POSITIONAL)
        for ri in range(hidx + 1, len(rows)):
            r = rows[ri]
            if all(c in (None, '') for c in r):
                continue
            def g(k):
                j = cmap.get(k)
                return t(r[j]) if j is not None and j < len(r) else ''
            rec = {k: g(k) for k in CANON}
            rec['id'] = t(r[0]) if r else ''
            rec['_sheet'] = ws.title
            rec['_row'] = ri + 1
            recs.append(rec)
    return recs

files = sorted(glob.glob(os.path.join(ROOT, '*', '*.xlsx')))
master = []
for xl in files:
    who = os.path.basename(os.path.dirname(xl))
    base = os.path.basename(xl)
    for rec in parse(xl):
        if not rec['question'] or not all(rec[f'option_{c}'] for c in 'abcd'):
            continue
        path, how = resolve(who, rec['image_file'])
        rec.update(_who=who, _file=base, _img=path or '', _resolve=how)
        master.append(rec)

print('=' * 100)
print('CORRECTED PARSE — complete questions only')
print('=' * 100)
byfile = Counter((m['_who'], m['_file']) for m in master)
for (w, b), n in sorted(byfile.items()):
    print(f'  {w}/{b}: {n}')

# dedupe: identical question+options+image.
# Preference: prefer the canonical filename over a "Copy of ..." duplicate, then richer record.
def rank(m):
    stale = 1 if m['_file'].lower().startswith('copy of') else 0
    rich = sum(1 for k in CANON if m.get(k))
    return (stale, -rich)

sig = defaultdict(list)
for m in master:
    k = hashlib.md5((m['question'] + '|' + '|'.join(m[f'option_{c}'] for c in 'abcd') + '|' +
                     os.path.basename(m['_img']).lower()).encode()).hexdigest()
    sig[k].append(m)
uniq = []
for k, v in sig.items():
    v.sort(key=rank)
    uniq.append(v[0])
print(f'\n  raw complete            : {len(master)}')
print(f'  after question+opts+img dedupe: {len(uniq)}')

# per-contributor after dedupe (canonical preferred, so "Copy of" is folded in automatically)
print('\n  per contributor (deduped, canonical file preferred):')
clean = [m for m in uniq if not m['_file'].lower().startswith('copy of')]
print(f'    surviving in canonical-named files: {len(clean)}')
for w, n in Counter(m['_who'] for m in uniq).most_common():
    sub = Counter(m['subject'].lower() for m in uniq if m['_who'] == w)
    files = Counter(m['_file'] for m in uniq if m['_who'] == w)
    print(f'      {w:<10} {n:>4}   subjects={dict(sub)}  from={dict(files)}')

# image resolution
print('\n' + '=' * 100)
print('IMAGE RESOLUTION')
print('=' * 100)
res = Counter(m['_resolve'] for m in clean)
print(f'  {dict(res)}')
miss = [m for m in clean if m['_resolve'] == 'MISSING']
print(f'  MISSING image refs: {len(miss)} of {len(clean)}')
for w, n in Counter(m['_who'] for m in miss).most_common():
    print(f'      {w}: {n} missing')
print('  sample missing refs:')
for m in miss[:12]:
    print(f'      [{m["_who"]}] {m["image_file"]!r}')

used = {os.path.basename(m['_img']).lower() for m in clean if m['_img']}
print(f'\n  unique images referenced: {len(used)}')
print(f'  images on disk: {sum(len(v) for v in disk.values())}')
unused = []
for w, m in disk.items():
    for n, p in m.items():
        if n not in used:
            unused.append(f'{w}/{os.path.basename(p)}')
print(f'  UNUSED images on disk: {len(unused)}')
for u in unused[:25]:
    print(f'      {u}')

# answer balance
print('\n' + '=' * 100)
print('ANSWER KEY BALANCE (clean set)')
print('=' * 100)
gt = Counter(m['ground_truth'].strip().upper() for m in clean)
tot = sum(gt.values())
for k in 'ABCD':
    print(f'  {k}: {gt[k]:>4}  ({100*gt[k]/tot:5.1f}%)   ideal 25.0%')
print(f'  total: {tot}')

print('\n  ground_truth letter casing:', dict(Counter(('upper' if m['ground_truth'].strip().isupper() else 'lower/mixed') for m in clean)))

# visual type + subject vocabulary
print('\n  subject raw values:', dict(Counter(m['subject'] for m in clean)))
print('\n  visual_type raw values:')
for k, v in Counter(m['visual_type'] for m in clean).most_common():
    print(f'      {k!r:<26} {v}')

AGREED = {'diagram', 'table', 'graph', 'formula', 'map', 'circuit'}
off = Counter(m['visual_type'] for m in clean if m['visual_type'].lower() not in AGREED)
print(f'\n  OFF-taxonomy visual_type values: {sum(off.values())} rows')
for k, v in off.most_common():
    print(f'      {k!r:<26} {v}')

# duplicate option text / suspicious
dupopt = [m for m in clean if len({m[f'option_{c}'].strip().lower() for c in 'abcd'}) < 4]
print(f'\n  rows with duplicate option text: {len(dupopt)}')
for m in dupopt[:8]:
    print(f'      [{m["_who"]}] {m["question"][:60]}... opts={[m[f"option_{c}"] for c in "abcd"]}')

# description quality
print('\n  description length stats:')
dl = sorted(len(m['description']) for m in clean)
print(f'      min={dl[0]} p10={dl[len(dl)//10]} median={dl[len(dl)//2]} max={dl[-1]}')
short = [m for m in clean if len(m['description']) < 60]
print(f'      rows with description < 60 chars: {len(short)}')

# ---- write master + verification sample ----
json.dump(clean, open(os.path.join(OUT, 'master_clean.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(miss, open(os.path.join(OUT, 'missing_images.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

sample = []
for w in sorted(set(m['_who'] for m in clean)):
    pool = [m for m in clean if m['_who'] == w and m['_img']]
    step = max(1, len(pool) // 4)
    sample += pool[::step][:4]
json.dump(sample, open(os.path.join(OUT, 'visual_verify_sample.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\nWROTE {OUT}\\master_clean.json  ({len(clean)} records)')
print(f'WROTE {OUT}\\visual_verify_sample.json  ({len(sample)} records for my own eyes)')