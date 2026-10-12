import io, json, sys
from collections import Counter
sys.path.insert(0, 'ocr')
from metrics import normalise, words as W, token_f1, cer_bag, wer

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {i: r['reference'] for i, r in sub.items() if r.get('reference') and i in master}
ids = sorted(figs)

def ref_for(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return normalise('\n'.join(p for p in parts if p and p.strip()))

# per-type table, Tesseract on the Integrated-MM render (the quotable numbers)
byt = {}
for i in ids:
    t = master[i]['visual_type']
    r, h = ref_for(i), normalise(sub[i].get('tesseract_integrated', ''))
    byt.setdefault(t, []).append((cer_bag(r, h), token_f1(r, h), wer(r, h)))
print('per-type (Tesseract, Integrated-MM render):')
for ttype in sorted(byt):
    v = byt[ttype]
    print('  %-10s n=%3d  bag-CER %5.1f  F1 %5.1f  WER %5.1f' % (
        ttype, len(v), sum(x[0] for x in v) / len(v),
        sum(x[1] for x in v) / len(v), sum(x[2] for x in v) / len(v)))