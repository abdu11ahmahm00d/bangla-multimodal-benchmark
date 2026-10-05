import sys, io, os, json, glob, hashlib, re
from collections import Counter, defaultdict
import openpyxl

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

def raw_rows(path, sheet=None):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    return [list(r) for r in ws.iter_rows(values_only=True)], ws.title

def trim(v):
    if v is None:
        return ''
    return str(v).strip()

# ---------- 1. RAW LAYOUT PROBE ----------
print('=' * 110)
print('1. RAW LAYOUT PROBE (first 3 rows per sheet, raw cells, no merging)')
print('=' * 110)
for xl in sorted(glob.glob(os.path.join(ROOT, '*', '*.xlsx'))):
    who = os.path.basename(os.path.dirname(xl))
    print(f'\n>>> {who} / {os.path.basename(xl)}')
    wb = openpyxl.load_workbook(xl, data_only=True)
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if not rows:
            print(f'  [{ws.title}] EMPTY')
            continue
        hdr = rows[0]
        nz = sum(1 for c in hdr if c not in (None, ''))
        print(f'  [{ws.title}] rows={len(rows)} header_nonempty={nz}')
        for ri, r in enumerate(rows[:4]):
            cells = [trim(c)[:28] for c in r]
            while cells and cells[-1] == '':
                cells.pop()
            print(f'    r{ri}: {cells}')

# ---------- 2. STRUCTURED VALIDATION ----------
CANON = ['subject', 'visual_type', 'question', 'option_a', 'option_b', 'option_c',
         'option_d', 'ground_truth', 'description', 'image_file']

def canon_header(row):
    """Map a raw header row to canonical names, tolerating merged/duplicated headers."""
    h = [trim(c).lower().replace(' ', '_') for c in row]
    out = {}
    for i, name in enumerate(h):
        if name in CANON and name not in out:
            out[name] = i
    return out, h

def extract(path):
    """Yield (sheet, rowidx, record dict) for every row that has a question AND 4 options."""
    wb = openpyxl.load_workbook(path, data_only=True)
    recs = []
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if len(rows) < 2:
            continue
        # find header row
        hidx = None
        cmap = None
        for i, r in enumerate(rows[:8]):
            cm, h = canon_header(r)
            if 'question' in cm or ('option_a' in cm and 'option_d' in cm):
                hidx, cmap = i, cm
                break
        if hidx is None:
            # merged-header fallback: question is the widest run of identical non-empty header cells
            h = [trim(c).lower() for c in rows[0]]
            runs = []
            cur, start = None, 0
            for i, v in enumerate(h + [None]):
                if v != cur:
                    if cur:
                        runs.append((cur, start, i - 1))
                    cur, start = v, i
            question_run = max((r for r in runs if r[0] not in ('', 'option_a', 'option_b', 'option_c', 'option_d')),
                               key=lambda r: r[2] - r[1], default=None)
            if not question_run:
                continue
            _, qs, qe = question_run
            cmap = {'question': qs}
            for j, v in enumerate(h):
                if v in CANON and v not in cmap:
                    cmap[v] = j
            hidx = 0
        for ri in range(hidx + 1, len(rows)):
            r = rows[ri]
            def g(k):
                j = cmap.get(k)
                return trim(r[j]) if j is not None and j < len(r) else ''
            rec = {k: g(k) for k in CANON}
            rec['_sheet'] = ws.title
            rec['_row'] = ri + 1
            recs.append(rec)
    return recs

all_recs = defaultdict(list)
files_idx = {}
for xl in sorted(glob.glob(os.path.join(ROOT, '*', '*.xlsx'))):
    who = os.path.basename(os.path.dirname(xl))
    base = os.path.basename(xl)
    for rec in extract(xl):
        rec['_file'] = base
        rec['_who'] = who
        all_recs[(who, base)].append(rec)

# index every image on disk per contributor
disk = {}
for c in os.listdir(ROOT):
    cp = os.path.join(ROOT, c)
    if not os.path.isdir(cp):
        continue
    for p in glob.glob(os.path.join(cp, '**', '*'), recursive=True):
        if os.path.isfile(p) and p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            disk.setdefault(c, {})[os.path.basename(p).lower()] = p
allnames = {os.path.basename(p).lower() for m in disk.values() for p in m.values()}

print('\n' + '=' * 110)
print('2. VALIDATION PER SUBMISSION FILE')
print('=' * 110)

total_q = 0
problems = defaultdict(list)
gt_dist = Counter()
vt_dist = Counter()
subj_dist = Counter()

for (who, base), recs in sorted(all_recs.items()):
    diskmap = disk.get(who, {})
    n = len(recs)
    has_q = [r for r in recs if r['question']]
    full = [r for r in recs if r['question'] and all(r[f'option_{c}'] for c in 'abcd')]
    gt_ok = [r for r in full if r['ground_truth'].upper() in list('ABCD')]
    img_named = [r for r in full if r['image_file']]
    img_found = [r for r in img_named if r['image_file'].lower() in diskmap]
    img_found_any = [r for r in img_named if r['image_file'].lower() in allnames]
    dup_ans = [r for r in full if len({r[f'option_{c}'].strip().lower() for c in 'abcd'}) < 4]
    desc = [r for r in full if len(r['description']) > 20]
    blank_vt = [r for r in full if not r['visual_type']]

    print(f'\n--- {who} / {base} ---')
    print(f'  rows parsed           : {n}')
    print(f'  has question text     : {len(has_q)}')
    print(f'  complete (q+4 options): {len(full)}')
    print(f'  valid ground_truth    : {len(gt_ok)}   dist={dict(Counter(r["ground_truth"].upper() for r in gt_ok))}')
    print(f'  has image_file        : {len(img_named)}')
    print(f'  image exists in own folder : {len(img_found)}')
    print(f'  image exists ANYWHERE      : {len(img_found_any)}')
    print(f'  duplicate option text : {len(dup_ans)}')
    print(f'  description >20 chars : {len(desc)}')
    print(f'  blank visual_type     : {len(blank_vt)}')
    print(f'  subjects              : {dict(Counter(r["subject"] for r in full))}')
    print(f'  visual_types          : {dict(Counter(r["visual_type"] for r in full))}')

    miss = [r['image_file'] for r in img_named if r['image_file'].lower() not in allnames]
    if miss:
        print(f'  MISSING IMAGE FILES   : {len(miss)} e.g. {miss[:6]}')
        problems[who].append(f'{base}: {len(miss)} missing images')

    # unused images
    used = {r['image_file'].lower() for r in img_named}
    unused = [os.path.basename(p) for n2, p in diskmap.items() if n2 not in used]
    print(f'  images on disk unused : {len(unused)}')

    total_q += len(full)
    for r in full:
        if r['ground_truth'].upper() in list('ABCD'):
            gt_dist[r['ground_truth'].upper()] += 1
        vt_dist[r['visual_type'] or '(blank)'] += 1
        subj_dist[r['subject'] or '(blank)'] += 1

print('\n' + '=' * 110)
print('3. AGGREGATE')
print('=' * 110)
print(f'  TOTAL complete questions across all files : {total_q}')
print(f'  ground_truth distribution                 : {dict(gt_dist)}')
print(f'  subject distribution                      : {dict(subj_dist)}')
print(f'  visual_type distribution                  : {dict(vt_dist)}')
print(f'  images on disk total                      : {sum(len(m) for m in disk.values())}')
print(f'  unique image filenames on disk            : {len(allnames)}')

# ---------- 4. DUPLICATE CROSS-FILE CONTENT ----------
print('\n' + '=' * 110)
print('4. DUPLICATE / OVERLAP BETWEEN SUBMISSION FILES')
print('=' * 110)
sig = defaultdict(list)
for (who, base), recs in sorted(all_recs.items()):
    for r in recs:
        if r['question'] and all(r[f'option_{c}'] for c in 'abcd'):
            key = hashlib.md5((r['question'] + '|' + '|'.join(r[f'option_{c}'] for c in 'abcd')).encode('utf-8')).hexdigest()
            sig[key].append((who, base, r['_sheet'], r['_row'], r['image_file']))
dupes = {k: v for k, v in sig.items() if len(v) > 1}
print(f'  duplicated question+options signatures: {len(dupes)} (covering {sum(len(v) for v in dupes.values())} rows)')
pairc = Counter()
for v in dupes.values():
    srcs = sorted({(w, b) for w, b, *_ in v})
    for i in range(len(srcs)):
        for j in range(i + 1, len(srcs)):
            pairc[(srcs[i], srcs[j])] += 1
for k, c in pairc.most_common(20):
    print(f'    {k[0][0]}/{k[0][1]} <-> {k[1][0]}/{k[1][1]} : {c} shared questions')

# duplicate images by content hash
print('\n  duplicate IMAGE FILES (identical bytes, different names):')
h2n = defaultdict(list)
for who, m in disk.items():
    for n, p in m.items():
        h = hashlib.md5(open(p, 'rb').read()).hexdigest()
        h2n[h].append(f'{who}/{os.path.basename(p)}')
dups = {h: v for h, v in h2n.items() if len(v) > 1}
print(f'    {len(dups)} content-identical groups, {sum(len(v) for v in dups.values())} files involved')
for h, v in list(dups.items())[:15]:
    print(f'      {v}')

json.dump({'problems': {k: v for k, v in problems.items()}}, open(r'C:\Users\YourName\Documents\3rd_paper\audit_problems.json', 'w'), indent=2)