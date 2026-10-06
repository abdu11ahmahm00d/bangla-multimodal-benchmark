"""Are option texts actually intact, or is a chunk of the dataset numeral-only?"""
import json, io, os, sys, re
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
recs = json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                      encoding='utf-8'))['records']

r = next(x for x in recs if x['id'] == 'CHEM_0cc950df')
print('--- the record that rendered like numeral-only options ---')
for k in ('id', 'who', 'sheet', 'row', 'question', 'ground_truth'):
    print(f'  {k:<14} {str(r[k])[:150]!r}')
for c in 'abcd':
    print(f'  option_{c:<8} {r["option_" + c]!r}')
print(f'  description   {str(r.get("description"))[:150]!r}')

# how widespread is it? a real option has letters; numeral-only ones do not
def letters(s):
    return len(re.findall(r'[A-Za-zঀ-৿]', s or ''))

susp = []
for x in recs:
    opts = [x.get('option_' + c) or '' for c in 'abcd']
    nl = sum(letters(o) for o in opts)
    if nl <= 4:                      # four option labels' worth, nothing more
        susp.append(x)

print(f'\n--- sweep across all {len(recs)} clean records ---')
print(f'records where the four options carry <=4 letters total: {len(susp)}')
print(f'  by contributor: {Counter(x["who"] for x in susp).most_common()}')
print(f'  by subject    : {Counter(x["subject"] for x in susp).most_common()}')

short = [x for x in recs if sum(len(x.get('option_' + c) or '') for c in 'abcd') < 20]
print(f'\nrecords where all four options total under 20 characters: {len(short)}')

print('\n--- 12 examples ---')
for x in susp[:12]:
    opts = ' | '.join((x.get('option_' + c) or '')[:24] for c in 'abcd')
    print(f'  {x["id"]:<16} gt={x["ground_truth"]}  {opts}')

# do the option labels in the sheet look like Bengali/ASCII enumerations?
pat = Counter()
for x in susp:
    for c in 'abcd':
        o = (x.get('option_' + c) or '').strip()
        pat[re.sub(r'[০-৯0-9]', 'N', o)[:12]] += 1
print('\n--- option shapes (digits masked as N) ---')
for k, n in pat.most_common(12):
    print(f'  {k!r:<16} {n}')