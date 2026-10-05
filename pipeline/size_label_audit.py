import json, os, sys, io
from collections import defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']

print('DISTINCT FIGURES behind each visual_type — this is the size of the label audit')
print('=' * 92)
by_type = defaultdict(lambda: defaultdict(set))
rows_by_type = defaultdict(int)
for r in m:
    vt = r.get('visual_type') or '(blank)'
    rows_by_type[vt] += 1
    if r.get('img'):
        by_type[vt][os.path.basename(r['img'])].add(r['who'])

print(f'{"visual_type":<12} {"rows":>6} {"distinct figures":>18}   contributors')
for vt in sorted(by_type, key=lambda t: -len(by_type[t])):
    figs = by_type[vt]
    who = sorted({w for s in figs.values() for w in s})
    print(f'{vt:<12} {rows_by_type[vt]:>6} {len(figs):>18}   {", ".join(who)}')

print()
print('THE NON-CORE LABELS ARE THE PROBLEM. The six agreed types were never disputed;')
print('these are the escape hatches and the auto-guessed values:')
print('=' * 92)
suspect_types = [t for t in by_type
                 if t not in ('diagram', 'table', 'graph', 'formula', 'circuit')]
tot_rows = sum(rows_by_type[t] for t in suspect_types)
tot_figs = sum(len(by_type[t]) for t in suspect_types)
print(f'  rows              : {tot_rows}')
print(f'  distinct figures  : {tot_figs}')
print()
print('Per label:')
for t in sorted(suspect_types, key=lambda x: -rows_by_type[x]):
    print(f'  {t:<12} {rows_by_type[t]:>5} rows  {len(by_type[t]):>4} figures')

# where the label disagrees with the filename descriptor
print()
print('WHERE THE LABEL AND THE FILENAME DISAGREE — a reliable error signal')
print('=' * 92)
DESCR = ('photo', 'diagram', 'flowchart', 'formula', 'table', 'graph',
         'circuit', 'chart', 'map', 'reaction')
mismatch = defaultdict(lambda: defaultdict(set))
for r in m:
    fn = os.path.basename(r.get('img') or '')
    vt = r.get('visual_type') or ''
    stem = os.path.splitext(fn)[0].lower()
    found = {d for d in DESCR if d in stem}
    if found and vt and vt not in found:
        mismatch[vt][fn] = None
for vt in sorted(mismatch, key=lambda v: -len(mismatch[v])):
    print(f'  visual_type={vt:<10} filename says something else   {len(mismatch[vt])} figures')
    for f in list(mismatch[vt])[:4]:
        print(f'        {f}')
if not mismatch:
    print('  none')