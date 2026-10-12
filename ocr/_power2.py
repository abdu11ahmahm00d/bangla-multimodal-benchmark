import json, random, sys
from collections import defaultdict, Counter
sys.path.insert(0, 'ocr')
from metrics import normalise, cer as CER

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {r['id']: r['reference'] for r in sub.values() if r.get('reference')}
run = json.load(open('ocr/dots_ocr_run.json', encoding='utf-8'))

def ref_for(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return normalise('\n'.join(p for p in parts if p and p.strip()))

ids = [i for i in run if i in master and i in figs]
data = {}
for nm, get in (('tesseract', lambda i: sub[i].get('tesseract', '')),
                ('dots.ocr',  lambda i: run[i].get('hyp', ''))):
    data[nm] = {i: CER(ref_for(i), normalise(get(i))) for i in ids}

print('=== PAIRED COMPARISON, identical inputs, n=%d ===' % len(ids))
a, b = 'tesseract', 'dots.ocr'
da, db = data[a], data[b]
dis = [abs(da[i] - db[i]) for i in ids]
n_big = sum(1 for x in dis if x > 20)
print('  figures where the two differ by >20 CER points: %d (%.0f%%)' % (n_big, 100 * n_big / len(dis)))
print('  mean |difference|: %.1f points' % (sum(dis) / len(dis)))
print()
random.seed(11)
for nm, d in ((a, da), (b, db)):
    v = [d[i] for i in ids]
    bs = sorted(sum(random.choice(v) for _ in v) / len(v) for _ in range(2000))
    print('  %-10s mean CER %5.1f   95%% CI [%5.1f, %5.1f]   +/- %.1f' % (
        nm, sum(v) / len(v), bs[50], bs[1950], (bs[1950] - bs[50]) / 2))
diff = [da[i] - db[i] for i in ids]
bs = sorted(sum(random.choice(diff) for _ in diff) / len(diff) for _ in range(2000))
lo, hi = bs[50], bs[1950]
print()
print('  paired diff (tesseract - dots): %+.1f   95%% CI [%+.1f, %+.1f]' % (
    sum(diff) / len(diff), lo, hi))
print('  interval excludes zero:', lo > 0 or hi < 0)
print()
print('=== HOW MUCH WOULD n=90 GIVE? (first 90 by id, paired) ===')
s = sorted(ids)[:90]
d90 = [da[i] - db[i] for i in s]
bs = sorted(sum(random.choice(d90) for _ in d90) / len(d90) for _ in range(2000))
print('  n=90  mean diff %+.1f   95%% CI [%+.1f, %+.1f]   width %.1f' % (
    sum(d90) / len(d90), bs[50], bs[1950], bs[1950] - bs[50]))
print('  n=136 mean diff %+.1f   95%% CI [%+.1f, %+.1f]   width %.1f' % (
    sum(diff) / len(diff), lo, hi, hi - lo))