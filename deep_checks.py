import json, sys, io, os, re, glob
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

M = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\master_clean.json', encoding='utf-8'))

print('=' * 100)
print('A. EXCEL ARTIFACTS / FORMULA INJECTION')
print('=' * 100)
art = re.compile(r'#(REF|VALUE|DIV/0|NAME\?|N/A|NUM|NULL)!|#ERROR!|^=')
hits = [m for m in M if any(art.search(str(m[k] or '')) for k in
        ['question', 'option_a', 'option_b', 'option_c', 'option_d', 'description'])]
print(f'  rows containing Excel error artifacts: {len(hits)}')
for m in hits[:10]:
    print(f'    [{m["_who"]}] {m["question"][:50]}')
    for c in 'abcd':
        v = str(m['option_' + c] or '')
        if art.search(v):
            print(f'       {c.upper()}) {v!r}')

print()
print('=' * 100)
print('B. "NONE OF THE ABOVE" / COP-OUT ANSWERS')
print('=' * 100)
NONE_PATS = ['কোনটিই নয়', 'কোনটিই নয় বা', 'কোনোটিই নয়', 'এর কোনোটিই নয়', 'কোনটিই না']
none_gt = [m for m in M if m['ground_truth'].strip().upper() == 'C' and
           any(p in (m['option_c'] or '') for p in NONE_PATS)]
none_any = [m for m in M if any(p in str(m[f'option_{c}'] or '') for c in 'abcd' for p in NONE_PATS)]
none_as_gt = []
for m in M:
    g = m['ground_truth'].strip().upper()
    if g in list('ABCD'):
        if any(p in str(m['option_' + g.lower()] or '') for p in NONE_PATS):
            none_as_gt.append(m)
print(f'  rows offering a "none of the above" option : {len(none_any)}')
print(f'  rows where "none of the above" IS the answer: {len(none_as_gt)}')
for m in none_as_gt[:12]:
    print(f'    [{m["_who"]}] GT={m["ground_truth"]} | {m["question"][:60]}')

print()
print('=' * 100)
print('C. OPTION-LENGTH BIAS  (correct answer systematically longest?)')
print('=' * 100)
for who in sorted(set(m['_who'] for m in M)):
    sub = [m for m in M if m['_who'] == who]
    longest_is_gt = 0
    usable = 0
    for m in sub:
        opts = {c: (m['option_' + c] or '').strip() for c in 'abcd'}
        lens = {c: len(v) for c, v in opts.items()}
        if len(set(lens.values())) < 2:
            continue
        usable += 1
        mx = max(lens.values())
        cand = [c for c, v in lens.items() if v == mx]
        if m['ground_truth'].strip().upper() in cand:
            longest_is_gt += 1
    if usable:
        print(f'  {who:<10} correct-is-longest {longest_is_gt}/{usable} = {100*longest_is_gt/usable:.1f}%')

tot_l = tot_u = 0
for m in M:
    lens = {c: len((m['option_' + c] or '').strip()) for c in 'abcd'}
    if len(set(lens.values())) < 2:
        continue
    tot_u += 1
    if m['ground_truth'].strip().upper() in [c for c, v in lens.items() if v == max(lens.values())]:
        tot_l += 1
print(f'  {"ALL":<10} correct-is-longest {tot_l}/{tot_u} = {100*tot_l/tot_u:.1f}%  (25% chance baseline)')

print()
print('=' * 100)
print('D. IS THE IMAGE ACTUALLY NEEDED? (question text already names everything)')
print('=' * 100)
# heuristic: does question reference the figure/image at all, and does it name concrete labels?
ref_pats = ['চিত্র', 'ছবি', 'সারণি', 'প্রদর্শিত', 'নিচের চিত্র', 'চিত্রে']
no_ref = [m for m in M if not any(p in m['question'] for p in ref_pats)]
print(f'  questions that never reference a figure/table/image: {len(no_ref)} of {len(M)} ({100*len(no_ref)/len(M):.1f}%)')
for w, n in Counter(m['_who'] for m in no_ref).most_common():
    print(f'      {w}: {n}')
for m in no_ref[:8]:
    print(f'      [{m["_who"]}] {m["question"][:75]}')

print()
print('=' * 100)
print('E. REPEATED IMAGE REUSE  (how many questions share one image)')
print('=' * 100)
per_img = Counter(os.path.basename(m['_img']).lower() for m in M if m['_img'])
print(f'  images used by >=1 question : {len(per_img)}')
print(f'  images used by >=5 questions: {sum(1 for v in per_img.values() if v >= 5)}')
print(f'  images used by >=10 questions:{sum(1 for v in per_img.values() if v >= 10)}')
print(f'  max questions on one image   : {max(per_img.values())}')
print('  most-reused:')
for n, c in per_img.most_common(8):
    print(f'      {c:>3}x  {n}')

print()
print('=' * 100)
print('F. IMAGE FILE / DIMENSION SANITY')
print('=' * 100)
try:
    from PIL import Image
    tiny, bad, big = [], [], []
    for p in sorted({m['_img'] for m in M if m['_img']}):
        try:
            im = Image.open(p)
            w, h = im.size
            if w < 120 or h < 120:
                tiny.append((os.path.basename(p), w, h, os.path.getsize(p)))
            elif w > 4000:
                big.append((os.path.basename(p), w, h))
        except Exception as e:
            bad.append((os.path.basename(p), str(e)))
    print(f'  unreadable images        : {len(bad)}')
    for b in bad[:10]:
        print(f'      {b}')
    print(f'  very small (<120px side) : {len(tiny)}')
    for t in sorted(tiny, key=lambda x: x[1] * x[2])[:15]:
        print(f'      {t[0]}  {t[1]}x{t[2]}  {t[3]}B')
    print(f'  oversized (>4000px)     : {len(big)}')
except ImportError:
    print('  PIL missing')

print()
print('=' * 100)
print('G. MARIA MISSING IMAGE REFS — pattern check')
print('=' * 100)
mm = [m for m in M if m['_who'] == 'Maria' and m['_resolve'] == 'MISSING']
mardisk = set()
for p in glob.glob(r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Maria\images\*'):
    mardisk.add(os.path.basename(p).lower())
print(f'  Maria missing refs: {len(mm)}')
print(f'  Maria images on disk: {len(mardisk)}')
print('  missing refs WITHOUT extension:')
noext = [m for m in mm if not os.path.splitext(m['image_file'])[1]]
print(f'      {len(noext)}')
for m in noext[:12]:
    stem = os.path.splitext(os.path.basename(m['image_file']))[0].lower()
    close = [d for d in mardisk if stem.split('_')[-1] in d]
    print(f'      {m["image_file"]!r:<28} stem-tail={stem.split("_")[-1]!r}  disk-match-candidates={close[:3]}')

print()
print('=' * 100)
print('H. JINAR CONCATENATED / MULTI-IMAGE REFS')
print('=' * 100)
jj = [m for m in M if len((m['image_file'] or '').split()) > 1 or ',' in (m['image_file'] or '')]
print(f'  refs containing whitespace/comma: {len(jj)}')
for m in jj[:8]:
    print(f'      {m["image_file"]!r}')

print()
print('=' * 100)
print('I. QUESTION TEXT QUALITY')
print('=' * 100)
short_q = [m for m in M if len(m['question']) < 25]
print(f'  questions shorter than 25 chars: {len(short_q)}')
for m in short_q[:8]:
    print(f'      [{m["_who"]}] {m["question"]!r}')
starts = Counter()
for m in M:
    w = m['question'].split()
    if w:
        starts[w[0]] += 1
print(f'  most common first words: {starts.most_common(10)}')
eng = [m for m in M if re.search(r'[A-Za-z]{4,}', m['question'])]
print(f'  questions containing a 4+ letter English run: {len(eng)}')
for m in eng[:6]:
    print(f'      [{m["_who"]}] {m["question"][:80]}')
trunc = [m for m in M if m['question'].rstrip().endswith(('…', '...', '-')) or
         any(len(m['option_' + c].rstrip()) < 3 for c in 'abcd')]
print(f'  rows with truncated question or a <3-char option: {len(trunc)}')
for m in trunc[:8]:
    print(f'      [{m["_who"]}] Q={m["question"][-30:]!r} opts={[m["option_"+c] for c in "abcd"]}')