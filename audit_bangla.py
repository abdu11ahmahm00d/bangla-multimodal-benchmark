import sys, io, os, json, glob
from collections import Counter
import openpyxl

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

def load_xlsx(path):
    """Return (headers, rows) as list of dicts, all sheets."""
    wb = openpyxl.load_workbook(path, data_only=True)
    out = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        # find header row = first row with >=3 non-empty cells
        hdr_idx = None
        for i, r in enumerate(rows[:6]):
            non_empty = [c for c in r if c not in (None, '')]
            if len(non_empty) >= 3:
                hdr_idx = i
                break
        if hdr_idx is None:
            continue
        headers = [str(c).strip() if c is not None else f'col{j}' for j, c in enumerate(rows[hdr_idx])]
        data = []
        for r in rows[hdr_idx+1:]:
            if all(c in (None, '') for c in r):
                continue
            d = {}
            for j, h in enumerate(headers):
                d[h] = r[j] if j < len(r) else None
            data.append(d)
        out.append((ws.title, headers, data))
    return out

print('=' * 100)
print('INVENTORY: collected bangla data')
print('=' * 100)

contributors = sorted([d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d))])
files_root = [f for f in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, f))]

print(f'\nContributors: {len(contributors)} -> {contributors}')
if files_root:
    print(f'Root-level files: {files_root}')

total_imgs = 0
summary = []

for c in contributors:
    cpath = os.path.join(ROOT, c)
    xlsxs = glob.glob(os.path.join(cpath, '**', '*.xlsx'), recursive=True)
    imgs = [p for p in glob.glob(os.path.join(cpath, '**', '*'), recursive=True)
            if os.path.isfile(p) and p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    pdfs = glob.glob(os.path.join(cpath, '**', '*.pdf'), recursive=True)
    total_imgs += len(imgs)
    summary.append((c, xlsxs, imgs, pdfs))

print(f'\n{"Contributor":<14} {"XLSX":<6} {"Images":<8} {"PDFs":<6} Ext')
print('-' * 100)
for c, xlsxs, imgs, pdfs in summary:
    ext = Counter(os.path.splitext(p)[1].lower() for p in imgs)
    exts = ', '.join(f'{k}:{v}' for k, v in sorted(ext.items()))
    print(f'{c:<14} {len(xlsxs):<6} {len(imgs):<8} {len(pdfs):<6} {exts}')

print(f'\nTOTAL IMAGES: {total_imgs}')

# per contributor image dir naming
print('\n' + '=' * 100)
print('FOLDER STRUCTURE PER CONTRIBUTOR')
print('=' * 100)
for c, xlsxs, imgs, pdfs in summary:
    cpath = os.path.join(ROOT, c)
    subdirs = sorted([d for d in os.listdir(cpath) if os.path.isdir(os.path.join(cpath, d))])
    print(f'\n{c}:')
    print(f'  xlsx: {[os.path.basename(x) for x in xlsxs]}')
    print(f'  image dirs: {subdirs}')
    if len(subdirs) > 1:
        for sd in subdirs:
            n = len([p for p in glob.glob(os.path.join(cpath, sd, "**", "*"), recursive=True)
                     if os.path.isfile(p) and p.lower().endswith((".png", ".jpg", ".jpeg"))])
            print(f'    {sd}/ -> {n} images')

print('\n' + '=' * 100)
print('XLSX CONTENTS')
print('=' * 100)
for c, xlsxs, imgs, pdfs in summary:
    for x in xlsxs:
        print(f'\n--- {c} / {os.path.basename(x)} ---')
        try:
            sheets = load_xlsx(x)
        except Exception as e:
            print(f'  ERROR: {e}')
            continue
        for title, headers, data in sheets:
            print(f'  sheet "{title}": {len(data)} data rows')
            print(f'  headers: {headers}')
            nonempty = Counter()
            for h in headers:
                vals = [d.get(h) for d in data]
                ne = [v for v in vals if v not in (None, '')]
                nonempty[h] = len(ne)
            print(f'  fill rate: {dict(nonempty)}')
            if data:
                print('  --- first row ---')
                for h in headers:
                    v = data[0].get(h)
                    sv = str(v) if v is not None else 'None'
                    if len(sv) > 160:
                        sv = sv[:160] + '...'
                    print(f'    {h}: {sv}')