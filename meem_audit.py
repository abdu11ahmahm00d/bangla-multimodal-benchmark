import json, sys, io, os, re
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))

print('=' * 100)
print('Meem — ALL questions (the highest-risk contributor)')
print('=' * 100)
for m in [x for x in M if x['_who'] == 'Meem']:
    g = m['ground_truth'].strip().upper()
    mark = '  <<< GT' if g in list('ABCD') else ''
    print(f'\n[{m["_row"]}] img={os.path.basename(m["_img"] or "MISSING")}  vt={m["visual_type"]!r}')
    print(f'  Q: {m["question"]}')
    for c in 'abcd':
        v = str(m['option_' + c] or '')
        hit = ' *GT*' if c == g.lower() else ''
        print(f'    {c.upper()}) {v}{hit}')
    print(f'  DESC: {m["description"][:150]}')

print()
print('=' * 100)
print('Raw bytes of Meem option_c for the equinox question (detect hidden chars)')
print('=' * 100)
tgt = [m for m in M if 'দিন ও রাত সমান' in m['question']]
for m in tgt:
    v = m['option_c']
    print(f'  row {m["_row"]}: {v!r}')
    print(f'    codepoints: {[hex(ord(ch)) for ch in v]}')
    print(f'    GT raw: {m["ground_truth"]!r}')

print()
print('=' * 100)
print('Global scan: any option containing "নয়" / "না" cop-out phrasing')
print('=' * 100)
cop = []
for m in M:
    for c in 'abcd':
        v = str(m['option_' + c] or '')
        if 'টিই ন' in v or 'কোনোটিই' in v or 'কোনটিই' in v:
            cop.append((m['_who'], m['_row'], c.upper(), v, m['ground_truth'].strip().upper()))
print(f'  rows with a cop-out-style option: {len(cop)}')
for w, r, c, v, g in cop:
    isgt = 'IS ANSWER' if c == g else ''
    print(f'    [{w} row{r}] {c}) {v!r}  GT={g}  {isgt}')