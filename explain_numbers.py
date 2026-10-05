import json, sys, io, os, re
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))

print('=' * 100)
print('1. MARIA — Excel #ERROR! cells, exact sheet+row (spreadsheet content, not vision)')
print('=' * 100)
for m in M:
    if m['_who'] != 'Maria':
        continue
    hits = [f'{c.upper()}={m["option_"+c]!r}' for c in 'abcd' if '#ERROR' in str(m['option_' + c] or '')]
    if hits:
        print(f'\n  sheet={m["_sheet"]!r}  row={m["_row"]}  id={m["id"]}')
        print(f'  Q: {m["question"]}')
        for c in 'abcd':
            print(f'    {c.upper()}) {m["option_" + c]}')
        print(f'  GT={m["ground_truth"]}   BAD CELLS: {"  ".join(hits)}')

print()
print('=' * 100)
print('2. QUESTIONS WITH NO RESOLVABLE IMAGE  (the "image-less" set)')
print('=' * 100)
broken = [m for m in M if m['_resolve'] != 'exact']
print(f'  total: {len(broken)}  ({100*len(broken)/len(M):.1f}% of {len(M)})')
print(f'  by contributor: {dict(Counter(m["_who"] for m in broken))}')
print(f'  by subject    : {dict(Counter(m["subject"].lower() for m in broken))}')
print(f'\n  breakdown of failure type:')
print(f'    blank image_file cell : {len([m for m in broken if not m["image_file"].strip()])}')
print(f'    named but not on disk : {len([m for m in broken if m["image_file"].strip()])}')
print(f'\n  distinct filenames involved: {len({m["image_file"].strip() for m in broken})}')
print('\n  every distinct broken filename, with how many questions depend on it:')
for f, c in Counter(m['image_file'].strip() for m in broken).most_common():
    who = {m['_who'] for m in broken if m['image_file'].strip() == f}
    tag = '(BLANK)' if not f else ''
    print(f'    {c:>3} q  [{",".join(who)}]  {f!r} {tag}')

print()
print('=' * 100)
print('3. QUESTIONS WHOSE TEXT NAMES NO FIGURE  (deixis without a figure number)')
print('=' * 100)
FIG = re.compile(r'(চিত্র|ছবি|ফলক|সারণি|সারণি|টেবিল|ছক|প্রক্রিয়া|লেখচিত্র)', re.I)
NUMF = re.compile(r'(চিত্র|ছবি|ফলক)\s*(অনুযায়ী\s*)?[০-৯0-9]', re.I)
nofig = [m for m in M if not FIG.search(m['question'])]
nonum = [m for m in M if not NUMF.search(m['question'])]
print(f'  question text contains NO figure-word at all      : {len(nofig)}  ({100*len(nofig)/len(M):.1f}%)')
print(f'    by contributor: {dict(Counter(m["_who"] for m in nofig))}')
print(f'  question text names a figure but NO figure NUMBER: {len(nonum)}  ({100*len(nonum)/len(M):.1f}%)')
print(f'\n  of the "no figure-word" group, how many use a bare spatial deixis (নিচের/উপরের/চিত্রে)?')
deix = [m for m in nofig if re.search(r'(নিচের|উপরের)', m['question'])]
print(f'    {len(deix)}  ({100*len(deix)/len(M):.1f}% of the whole dataset)')
print(f'    examples:')
for m in deix[:8]:
    print(f'      [{m["_who"]}] {m["question"]}')
print(f'\n  cross-tab: bare-deixis AND no resolvable image ->')
both = [m for m in M if re.search(r'(নিচের|উপরের)', m['question']) and m['_resolve'] != 'exact']
print(f'    {len(both)} questions are doubly broken (unresolvable deixis AND no image file)')