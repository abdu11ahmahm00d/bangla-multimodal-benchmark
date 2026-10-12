import json, os, random
from collections import Counter, defaultdict

recs = json.load(open('pipeline/out/master.json', encoding='utf-8'))['records']
imgs = defaultdict(set)
for r in recs:
    if r.get('img'):
        imgs[r['img']].add(r['visual_type'])

files = []
for dp, _, fn in os.walk('collected bangla data'):
    for f in fn:
        if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            files.append(os.path.join(dp, f))
base = {os.path.basename(f).lower() for f in files}
ref = {os.path.basename(i).lower() for i in imgs}
print('=== IMAGES ON DISK vs REFERENCED ===')
print('  files on disk         :', len(files))
print('  distinct filenames    :', len(base))
print('  referenced by dataset :', len(ref))
print('  on disk, unreferenced :', len(base - ref))

print()
print('=== IMAGE TYPE MIX (distinct referenced figures) ===')
t = Counter()
for i, ts in imgs.items():
    t[list(ts)[0]] += 1
n = sum(t.values())
for k, v in t.most_common():
    print('  %-12s %4d  %5.1f%%' % (k, v, 100 * v / n))
print('  %-12s %4d' % ('TOTAL', n))

print()
print('=== QUESTIONS PER FIGURE ===')
per = Counter(r['img'] for r in recs if r.get('img'))
print('  distinct figures:', len(per), ' questions:', sum(per.values()),
      ' mean %.2f q/fig' % (sum(per.values()) / len(per)))
print('  max on one figure:', max(per.values()))

print()
print('=== PAIRED POWER (bootstrap, 2000 resamples) ===')
sc = json.load(open('ocr/dots_ocr_scores.json', encoding='utf-8'))
rows = sc if isinstance(sc, list) else sc.get('results', [])
bysys = defaultdict(dict)
for r in rows:
    bysys[r.get('system')][r['id']] = r['cer']
print('  systems in scores file:', list(bysys.keys()))
if len(bysys) >= 2:
    names = list(bysys.keys())
    a, b = names[0], names[1]
    common = sorted(set(bysys[a]) & set(bysys[b]))
    da = [bysys[a][i] for i in common]
    db = [bysys[b][i] for i in common]
    dis = [abs(x - y) for x, y in zip(da, db)]
    print('  paired on n =', len(common))
    print('  figures differing by >20 CER points: %d (%.0f%%)' % (
        sum(1 for x in dis if x > 20), 100 * sum(1 for x in dis if x > 20) / len(dis)))
    random.seed(11)
    for nm, d in ((a, da), (b, db)):
        bs = sorted(sum(random.choice(d) for _ in d) / len(d) for _ in range(2000))
        print('    %-10s mean CER %5.1f   95%% CI [%5.1f, %5.1f]  (+/-%.1f)' % (
            nm, sum(d) / len(d), bs[50], bs[1950], (bs[1950] - bs[50]) / 2))
    diff = [x - y for x, y in zip(da, db)]
    bs = sorted(sum(random.choice(diff) for _ in diff) / len(diff) for _ in range(2000))
    lo, hi = bs[50], bs[1950]
    print('  paired diff (%s - %s): %+.1f  95%% CI [%+.1f, %+.1f]  excludes zero: %s' % (
        a, b, sum(diff) / len(diff), lo, hi, lo > 0 or hi < 0))