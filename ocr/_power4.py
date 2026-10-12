import json, random, sys
from collections import Counter
sys.path.insert(0, 'ocr')
from metrics import normalise, words as W, token_f1, cer, wer, bleu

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
sysdata = {
    'tesseract': {i: normalise(sub[i].get('tesseract_integrated', '')) for i in ids},
    'dots.ocr':  {i: normalise(run[i].get('hyp', '')) for i in ids},
}
print('=== INPUT-MATCHED: both systems read the same Integrated-MM renders, n=%d ===' % len(ids))
allrec = {}
for nm, d in sysdata.items():
    rec, f1, ce, we, bl = [], [], [], [], []
    for i in ids:
        r = ref_for(i)
        h = d[i]
        rw = W(r)
        if not rw:
            continue
        rec.append(100 * sum((Counter(rw) & Counter(W(h))).values()) / len(rw))
        f1.append(token_f1(r, h)); ce.append(cer(r, h)); we.append(wer(r, h)); bl.append(bleu(r, h))
    allrec[nm] = rec
    print('  %-10s n=%3d  recall %5.1f  F1 %5.1f  CER %5.1f  WER %5.1f  BLEU %5.1f' % (
        nm, len(rec), sum(rec) / len(rec), sum(f1) / len(f1), sum(ce) / len(ce),
        sum(we) / len(we), sum(bl) / len(bl)))

print()
a = {i: cer(ref_for(i), sysdata['tesseract'][i]) for i in ids}
b = {i: cer(ref_for(i), sysdata['dots.ocr'][i]) for i in ids}
diff = [a[i] - b[i] for i in ids]
dis = [abs(x) for x in diff]
print('  figures differing by >20 CER points: %d (%.0f%%)' % (
    sum(1 for x in dis if x > 20), 100 * sum(1 for x in dis if x > 20) / len(dis)))
random.seed(11)
bs = sorted(sum(random.choice(diff) for _ in diff) / len(diff) for _ in range(4000))
print('  paired diff (tesseract - dots): %+.1f   95%% CI [%+.1f, %+.1f]   excludes zero: %s' % (
    sum(diff) / len(diff), bs[100], bs[3900], bs[100] > 0 or bs[3900] < 0))
print()
print('  per-system CER CIs:')
for nm, d in (('tesseract', a), ('dots.ocr', b)):
    v = [d[i] for i in ids]
    bs = sorted(sum(random.choice(v) for _ in v) / len(v) for _ in range(4000))
    print('    %-10s mean %5.1f   95%% CI [%5.1f, %5.1f]' % (
        nm, sum(v) / len(v), bs[100], bs[3900]))

json.dump({'ids': ids, 'tesseract': a, 'dots': b}, open('ocr/matched_power.json', 'w'), indent=1)
print()
print('wrote ocr/matched_power.json')