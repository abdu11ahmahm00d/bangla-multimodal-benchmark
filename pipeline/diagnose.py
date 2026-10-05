import json, sys, io, os, glob
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper')
from pipeline.normalise import canonical_image_key  # noqa

clean = json.load(open(os.path.join(PIPE, 'out', 'master.json'), encoding='utf-8'))
quar = json.load(open(os.path.join(PIPE, 'out', 'quarantine.json'), encoding='utf-8'))
old = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\missing_images.json', encoding='utf-8'))

print('=' * 98)
print('A. RECOVERY: the 187 refs that previously failed to resolve')
print('=' * 98)
old_pairs = defaultdict(int)
for r in old:
    who = r.get('_who') or r.get('who')
    ref = str(r.get('image_file') or '').strip()
    if who and ref:
        old_pairs[(who, ref)] += 1
print(f'  distinct (contributor, ref) that failed before : {len(old_pairs)}')
print(f'  total rows that failed before                 : {sum(old_pairs.values())}')

new_state = {}
for r in clean['records'] + quar['records']:
    new_state[(r['who'], str(r.get('image_file') or '').strip())] = r.get('img_method')

ok, bad = [], []
for k, n in old_pairs.items():
    m = new_state.get(k)
    (ok if m in ('canon', 'fuzzy', 'exact') else bad).append((k, n, m))

print(f'\n  RECOVERED (now canon/fuzzy match) : {len(ok)} distinct refs, '
      f'{sum(n for _, n, _ in ok)} rows')
print(f'  STILL UNRESOLVED (quarantined)   : {len(bad)} distinct refs, '
      f'{sum(n for _, n, _ in bad)} rows')

print('\n  --- recovered, by method ---')
for m, c in Counter(m for _, _, m in ok).most_common():
    print(f'      {m:<8} {c}')

print('\n  --- recovered examples ---')
for (w, r), n, m in ok[:20]:
    print(f'    [{w}] {r!r}  ({n} rows) via {m}')
print('\n  --- still unresolved, grouped ---')
g = defaultdict(lambda: [0, None])
for (w, r), n, m in bad:
    g[(w, r)][0] += n
    g[(w, r)][1] = m
for (w, r), (n, m) in sorted(g.items(), key=lambda x: -x[1][0])[:24]:
    print(f'    [{w}] {r!r}  ({n} rows) -> {m}')

print()
print('=' * 98)
print('B. THE 74 AMBIGUOUS — what are the competing candidates?')
print('=' * 98)
amb = defaultdict(lambda: {'cands': set(), 'rows': 0})
for r in quar['records']:
    if 'image_ambiguous' not in (r.get('quarantine') or []):
        continue
    e = amb[(r['who'], str(r.get('image_file') or '').strip())]
    e['cands'].update(r.get('img_candidates') or [])
    e['rows'] += 1
print(f'  distinct ambiguous refs: {len(amb)}')
for (w, r), e in list(sorted(amb.items(), key=lambda x: -x[1]['rows']))[:16]:
    print(f'\n  [{w}] {r!r}  ({e["rows"]} rows)')
    for c in sorted(e['cands']):
        hits = glob.glob(os.path.join(ROOT, w, '**', c), recursive=True)
        for h in hits:
            print(f'       {os.path.relpath(h, os.path.join(ROOT, w))}  ({os.path.getsize(h)} B)')

print()
print('=' * 98)
print('C. OVERLAP OF QUARANTINE REASONS (rows can fail several ways)')
print('=' * 98)
combo = Counter()
for r in quar['records']:
    combo[tuple(sorted({x.split(":")[0] for x in (r.get('quarantine') or [])}))] += 1
for k, v in combo.most_common():
    print(f'  {v:>4}  {" + ".join(k)}')

print()
print('=' * 98)
print('D. WHAT SURVIVES IF WE ONLY QUARANTINE ON HARD DEFECTS?')
print('=' * 98)
HARD = {'image_missing', 'image_ambiguous', 'image_blank', 'excel_artifact',
        'duplicate_options', 'incomplete_row', 'suspect', 'no_subject'}
soft = [r for r in quar['records'] if not ({x.split(':')[0] for x in r['quarantine']} & HARD)]
print(f'  rows blocked ONLY by soft rules '
      f'(no_visual_type / no_description): {len(soft)}')
print('    breakdown:',
      dict(Counter(x.split(":")[0] for r in soft for x in r['quarantine']
                   if x.split(":")[0] not in HARD)))
print(f'\n  master would grow from {len(clean["records"])} to '
      f'{len(clean["records"]) + len(soft)} if those are allowed through.')