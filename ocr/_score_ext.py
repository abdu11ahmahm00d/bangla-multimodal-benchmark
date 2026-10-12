import json, sys
from collections import Counter
sys.path.insert(0, 'ocr')
from metrics import normalise, words as W, score_one, aggregate

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {i: r['reference'] for i, r in sub.items() if r.get('reference') and i in master}
run = json.load(open('ocr/dots_ocr_run.json', encoding='utf-8'))

def ref_for(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return '\n'.join(p for p in parts if p and p.strip())

ids = sorted(i for i in run if i in figs)
print('n =', len(ids))
out = {}
for nm, get in (('tesseract', lambda i: sub[i].get('tesseract_integrated', '')),
                ('dots.ocr',  lambda i: run[i].get('hyp', ''))):
    scores = [dict(score_one(ref_for(i), get(i)), id=i) for i in ids]
    out[nm] = {'scores': scores, 'agg': aggregate(scores)}

for nm in ('tesseract', 'dots.ocr'):
    a = out[nm]['agg']
    print('  %-10s n=%3d (ok %d, empty %d, runaway %d)' % (
        nm, a['n'], a['n_ok'], a['n_empty'], a['n_runaway']))
    print('    recall n/a  F1 %5.1f  CER %5.1f  WER %5.1f  BLEU %5.1f' % (
        a['f1'], a['cer'], a['wer'], a['bleu']))
    print('    ANLS-W %5.1f (ok-only %5.1f)   ANLS-C %5.1f (ok-only %5.1f)' % (
        a['anls_w'], a['anls_w_ok'], a['anls_c'], a['anls_c_ok']))

json.dump({k: v['agg'] for k, v in out.items()},
          open('ocr/extended_scores.json', 'w', encoding='utf-8'), indent=1)
print()
print('wrote ocr/extended_scores.json')