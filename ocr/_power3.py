import json, random, sys
from collections import Counter, defaultdict
sys.path.insert(0, 'ocr')
from metrics import (normalise, words as W, token_f1, cer, wer, bleu)

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {i: r['reference'] for i, r in sub.items() if r.get('reference') and i in master}
run = json.load(open('ocr/dots_ocr_run.json', encoding='utf-8'))

def ref_for(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return normalise('\n'.join(p for p in parts if p and p.strip()))

ids = sorted(i for i in run if i in figs)
tess = {i: normalise(sub[i].get('tesseract', '')) for i in ids}
hyp  = {i: normalise(run[i].get('hyp', '')) for i in ids}

print('=== PROPORTIONAL SUBSET (n=%d), paired on identical references ===' % len(ids))
c = Counter(master[i]['subject'] for i in ids)
for k, v in c.most_common():
    print('  %-10s %3d  %5.1f%%' % (k, v, 100 * v / len(ids)))

print()
for nm, d in (('tesseract', tess), ('dots.ocr', hyp)):
    rec, f1, ce, we, bl = [], [], [], [], []
    for i in ids:
        r = ref_for(i)
        if not r:
            continue
        h = d[i]
        rw, hw = W(r), W(h)
        rec.append(100 * sum((Counter(rw) & Counter(hw)).values()) / len(rw) if rw else 0)
        f1.append(token_f1(r, h)); ce.append(cer(r, h)); we.append(wer(r, h)); bl.append(bleu(r, h))
    print('  %-10s n=%3d  recall %5.1f  F1 %5.1f  CER %5.1f  WER %5.1f  BLEU %5.1f' % (
        nm, len(rec), sum(rec) / len(rec), sum(f1) / len(f1), sum(ce) / len(ce),
        sum(we) / len(we), sum(bl) / len(bl)))

print()
tess_c = {i: cer(ref_for(i), tess[i]) for i in ids}
dots_c = {i: cer(ref_for(i), hyp[i]) for i in ids}
diff = [tess_c[i] - dots_c[i] for i in ids]
dis = [abs(x) for x in diff]
print('  figures differing by >20 CER points: %d (%.0f%%)' % (
    sum(1 for x in dis if x > 20), 100 * sum(1 for x in dis if x > 20) / len(dis)))
random.seed(11)
bs = sorted(sum(random.choice(diff) for _ in diff) / len(diff) for _ in range(4000))
lo, hi = bs[100], bs[3900]
print('  paired diff (tesseract - dots): %+.1f   95%% CI [%+.1f, %+.1f]   excludes zero: %s' % (
    sum(diff) / len(diff), lo, hi, lo > 0 or hi < 0))

json.dump({'ids': ids,
           'allocation': dict(c),
           'tesseract': tess_c, 'dots': dots_c,
           'mean_diff': sum(diff) / len(diff), 'ci': [lo, hi]},
          open('ocr/subset_power.json', 'w', encoding='utf-8'), indent=1)
print()
print('wrote ocr/subset_power.json')