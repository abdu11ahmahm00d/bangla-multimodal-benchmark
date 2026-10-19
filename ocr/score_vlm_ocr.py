import io, json, os, sys
from collections import defaultdict

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import score_one, aggregate

SUB = json.load(open(os.path.join(ROOT, 'ocr', 'ocr_subset.json'), encoding='utf-8'))
# Primary basis is 'all' (every figure carrying a reference, n=136) -- the input-matched,
# VMMU-respecting sample. 'clean' (n=126) is the verified-clean ROBUSTNESS CHECK.
BASIS = os.environ.get('OCR_BASIS', 'all')
REF = {r['id']: r for r in SUB
       if r.get('reference') and (BASIS == 'all' or r.get('verdict') not in ('unreadable', 'missing-ref', 'exclude'))}
NAME = os.environ.get('VLM_OUT', 'qwen3.5-4b-hauhaucs')
PATH = os.path.join(ROOT, 'ocr', '%s_ocr.json' % NAME)
if not os.path.exists(PATH):
    print('no run yet: %s' % PATH); raise SystemExit
run = json.load(open(PATH, encoding='utf-8'))

items = [(i, REF[i]['reference'], run[i]['hyp']) for i in run if i in REF and str(run[i].get('hyp') or '').strip()]
ones = [score_one(ref, hyp) for _, ref, hyp in items]
s = aggregate(ones)
n = s.get('n', 0)

def _ok(field, okonly=False):
    if okonly:
        oks = [o for o in ones if o.get('degen') == 'ok']
        return sum(o[field] for o in oks) / len(oks) if oks else 0.0
    return s.get(field, 0)

print('\n%-24s n=%-4d  [ok-only excludes %d empty / %d runaway]' % (NAME, n, s.get('n_empty', 0), s.get('n_runaway', 0)))
print('  %-10s %8s %8s   %-10s %8s' % ('metric', 'all', 'ok-only', 'metric', 'all/ok'))
for label, field, fmt in (('F1', 'f1', '%.1f'), ('CER-seq', 'cer_seq', '%.1f'), ('bagCER', 'cer', '%.1f'),
                          ('WER', 'wer', '%.1f'), ('BLEU', 'bleu', '%.1f'), ('ANLS-W', 'anls_w', '%.1f'),
                          ('ANLS-C', 'anls_c', '%.1f')):
    print('  %-10s %8s %8s' % (label, fmt % _ok(field), fmt % _ok(field, True)))

bytype = defaultdict(list)
for i, ref, hyp in items:
    bytype[REF[i].get('visual_type', '?')].append((ref, hyp))
print('  by visual_type (F1 all):', {k: round(sum(score_one(r, h)['f1'] for r, h in v) / len(v), 1)
                        for k, v in sorted(bytype.items())})
bysub = defaultdict(list)
for i, ref, hyp in items:
    bysub[REF[i].get('subject', '?')].append((ref, hyp))
print('  by subject (F1 all):', {k: round(sum(score_one(r, h)['f1'] for r, h in v) / len(v), 1)
                        for k, v in sorted(bysub.items())})

import json as _json
out = {'name': NAME, 'n': n, 'n_empty': s.get('n_empty', 0), 'n_runaway': s.get('n_runaway', 0),
       'all': {f: _ok(f) for f in ('f1', 'cer_seq', 'cer', 'wer', 'bleu', 'anls_w', 'anls_c')},
       'ok_only': {f: _ok(f, True) for f in ('f1', 'cer_seq', 'cer', 'wer', 'bleu', 'anls_w', 'anls_c')}}
_json.dump(out, open(PATH.replace('_ocr.json', '_scores.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nwrote %s' % PATH.replace('_ocr.json', '_scores.json'))