"""Classify the 105 quarantined rows: what can be fixed without a human?"""
import json, os, re, sys, io, glob
from collections import defaultdict, Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))['records']

# ---------------------------------------------------------------- 1. excel ---
print('=' * 92)
print('1. EXCEL #ERROR! — is the original formula still in the file?')
print('=' * 92)
import openpyxl
mp = os.path.join(ROOT, 'Maria', 'Maria_questions.xlsx')
wbf = openpyxl.load_workbook(mp, data_only=False)   # formulas, not values
wbv = openpyxl.load_workbook(mp, data_only=True)    # cached values
wsf, wsv = wbf['Questions'], wbv['Questions']
for row in (288, 289, 291, 297, 298):
    cells = []
    for col in 'ABCDEFGHIJK':
        f = wsf[f'{col}{row}'].value
        v = wsv[f'{col}{row}'].value
        if isinstance(v, str) and '#' in v:
            cells.append(f'{col}: formula={f!r} cached={v!r}')
    print(f'  row {row}: ' + ('; '.join(cells) if cells else 'no #ERROR found'))

# ------------------------------------------------------- 2. panel in text ---
print()
print('=' * 92)
print('2. AMBIGUOUS — does the question text itself name the panel?')
print('=' * 92)
PANEL = re.compile(r'চিত্র\s*\(?\s*([a-d])\s*\)?', re.I)
for r in q:
    if 'image_ambiguous' not in r['quarantine']:
        continue
    m = PANEL.search(r['question'])
    cands = sorted(set(r.get('img_candidates') or []))
    hit = f'panel "{m.group(1).upper()}"' if m else 'NO panel named'
    print(f'  {r["who"]:6} {r["sheet"]:>12} row {r["_row"] if "_row" in r else r["row"]:>4}'
          f'  -> {hit}')
    print(f'         q: {r["question"][:72]}')
    print(f'         candidates: {cands}')

# --------------------------------------------------- 3. blank image sibling ---
print()
print('=' * 92)
print('3. BLANK image_file — do sibling rows in the same sheet share one figure?')
print('=' * 92)
# rebuild sheet -> rows map from master + quarantine
allrows = q + json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))['records']
sheets = defaultdict(list)
for r in allrows:
    sheets[(r['who'], r['sheet'])].append(r)
for r in q:
    if 'image_blank' not in r['quarantine']:
        continue
    sibs = sheets[(r['who'], r['sheet'])]
    nearby = [s for s in sibs if abs(s['row'] - r['row']) <= 3 and s.get('image')]
    counts = Counter(s['image'] for s in nearby)
    top, n = counts.most_common(1)[0] if counts else (None, 0)
    print(f'  {r["who"]:6} {r["sheet"]:>12} row {r["row"]:>4}  '
          f'{len(nearby)} sibling rows within +/-3')
    print(f'         q: {r["question"][:72]}')
    if top:
        print(f'         most common sibling image ({n}x): {os.path.basename(top)}')
    for s in nearby:
        print(f'           row {s["row"]:>4}  {os.path.basename(s.get("image") or "-")}')

# ------------------------------------------- 4. missing + neighbour suggest ---
print()
print('=' * 92)
print('4. IMAGE_MISSING — how many have a page-neighbour candidate to confirm?')
print('=' * 92)
miss = [r for r in q if 'image_missing' in r['quarantine']]
withsug = [r for r in miss if r.get('img_suggest')]
print(f'  image_missing rows        : {len(miss)}')
print(f'  ...with a neighbour guess : {len(withsug)}  (a naming question, not a vision one)')
print(f'  ...with nothing at all    : {len(miss) - len(withsug)}  (figure never uploaded)')
bysug = Counter((r['who'], r['image_file'].strip(), tuple(r['img_suggest']))
               for r in withsug)
for (who, ref, sug), n in bysug.most_common():
    print(f'    {who:6} {ref:38} -> {", ".join(sug)}   ({n} rows)')

# ---------------------------------------------------- 5. figure_mismatch -----
print()
print('=' * 92)
print('5. FIGURE_MISMATCH — which figures do those 4 questions actually need?')
print('=' * 92)
sus = [r for r in q if any(t.startswith('suspect:') for t in r['quarantine'])]
need = set()
for r in sus:
    for kw in ('স্নায়ুতন্ত্র', 'কেন্দ্রীয়', 'স্বয়ংক্রিয়', 'মস্তিষ্ক', 'সুষম্ন'):
        if kw in r['question']:
            need.add(kw)
print(f'  {len(sus)} rows, subject matter: {sorted(need)}')
nuhadir = glob.glob(os.path.join(ROOT, 'Nuha', 'image', 'Chapter 10', '*'))
print(f'  files Nuha has for Chapter 10: {len(nuhadir)}')
for f in sorted(nuhadir):
    print(f'    {os.path.basename(f)}')

# ------------------------------------------------------ 6. no_visual_type -----
print()
print('=' * 92)
print('6. NO visual_type — needs someone to look at the figure (that is me)')
print('=' * 92)
nv = [r for r in q if 'no_visual_type' in r['quarantine']]
for r in nv:
    print(f'  {r["who"]:6} {r["sheet"]:>12} row {r["row"]:>4}  '
          f'{os.path.basename(r.get("img") or "?")}')
    print(f'         q: {r["question"][:72]}')

print()
print('=' * 92)
print('7. REMAINING')
print('=' * 92)
for t in ('duplicate_options', 'incomplete_row', 'no_subject', 'no_description'):
    rows = [r for r in q if t in r['quarantine']]
    print(f'  {t}: {len(rows)}')
    for r in rows:
        print(f'      {r["who"]}/{r["sheet"]} row {r["row"]}  q={r["question"][:56]}')