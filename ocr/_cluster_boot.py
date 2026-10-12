import json, random, sys
from collections import defaultdict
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

# CLUSTER KEY = the figure. Two questions on the same figure share the same
# reference and often the same OCR difficulty, so they are not independent.
cluster = {}
for i in ids:
    cluster.setdefault(master[i]['img'], []).append(i)
clusters = list(cluster.values())
print('=== CLUSTER STRUCTURE ===')
print('  questions/figures :', len(ids), '/', len(clusters))
sizes = sorted((len(v) for v in clusters), reverse=True)
print('  questions per figure: max %d, %d figures with >1' % (sizes[0], sum(1 for s in sizes if s > 1)))
print('  NOTE: in this subset most figures carry 1 question, so clustering')
print('        changes little here -- but it is the correct unit and the')
print('        full dataset has 3.87 q/fig where it would matter.\n')

tess = {i: CER(ref_for(i), normalise(sub[i].get('tesseract', ''))) for i in ids}
dots = {i: CER(ref_for(i), normalise(run[i].get('hyp', ''))) for i in ids}

def boot(pairs, n=4000, seed=11):
    random.seed(seed)
    out = []
    for _ in range(n):
        s = []
        for _ in range(len(clusters)):
            c = random.choice(clusters)
            s.extend(pairs[i] for i in c)
        out.append(sum(s) / len(s))
    out.sort()
    return out[100], out[n // 2 - 1], out[-100]

lo, mid, hi = boot({i: tess[i] - dots[i] for i in ids})
print('=== CLUSTER BOOTSTRAP, paired difference (tesseract - dots) ===')
print('  point estimate %+.1f' % (sum(tess[i] - dots[i] for i in ids) / len(ids)))
print('  95%% CI [%+.1f, %+.1f]  (width %.1f)' % (lo, hi, hi - lo))
print('  excludes zero:', lo > 0 or hi < 0)
print()
for nm, d in (('tesseract', tess), ('dots.ocr', dots)):
    lo, mid, hi = boot({i: d[i] for i in ids})
    print('  %-10s mean %5.1f   95%% CI [%5.1f, %5.1f]' % (
        nm, sum(d[i] for i in ids) / len(ids), lo, hi))
print()
print('=== SENSITIVITY: what n is actually needed? ===')
random.seed(3)
for n in (20, 40, 60, 90, 136):
    covers = 0
    for _ in range(400):
        picked = random.sample(ids, n)
        d = [tess[i] - dots[i] for i in picked]
        s = sorted(sum(random.choice(d) for _ in d) / len(d) for _ in range(600))
        if s[50] > 0 or s[-50] < 0:
            covers += 1
    print('  n=%3d -> separates the two systems in %3.0f%% of resamples' % (n, 100 * covers / 400))