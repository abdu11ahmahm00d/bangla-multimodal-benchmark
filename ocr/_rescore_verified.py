import json, random, sys
from collections import Counter
sys.path.insert(0, 'ocr')
from metrics import (normalise, words as W, token_f1, cer, cer_bag, wer,
                     bleu, anls, classify_hypothesis)

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {i: r['reference'] for i, r in sub.items() if r.get('reference') and i in master}
run = json.load(open('ocr/dots_ocr_run.json', encoding='utf-8'))

def ref_for(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return '\n'.join(p for p in parts if p and p.strip())

ALL = sorted(i for i in run if i in figs)
VERIFIED = [i for i in ALL if sub[i].get('verified')]
CLEAN = [i for i in VERIFIED if sub[i].get('verdict') in ('ok', 'partial')]

def block(ids, label):
    print('=== %s (n=%d) ===' % (label, len(ids)))
    res = {}
    for nm, get in (('tesseract', lambda i: sub[i].get('tesseract_integrated', '')),
                    ('dots.ocr',  lambda i: run[i].get('hyp', ''))):
        acc = []
        for i in ids:
            r = ref_for(i)
            h = normalise(get(i))
            rw = W(r)
            if not rw:
                continue
            acc.append({
                'recall': 100 * sum((Counter(rw) & Counter(W(h))).values()) / len(rw),
                'f1': token_f1(r, h), 'cer_seq': cer(r, h), 'cer_bag': cer_bag(r, h),
                'wer': wer(r, h), 'bleu': bleu(r, h),
                'anls_w': anls(r, h, 'word'), 'anls_c': anls(r, h, 'char'),
                'degen': classify_hypothesis(h)})
        k = lambda m: sum(x[m] for x in acc) / len(acc)
        dg = Counter(x['degen'] for x in acc)
        res[nm] = acc
        print('  %-10s recall %5.1f  F1 %5.1f  CERseq %5.1f  CERbag %5.1f'
              '  WER %5.1f  BLEU %5.1f  ANLS-W %5.1f  ANLS-C %5.1f  [ok %d empty %d]' % (
                  nm, k('recall'), k('f1'), k('cer_seq'), k('cer_bag'), k('wer'),
                  k('bleu'), k('anls_w'), k('anls_c'), dg['ok'], dg['empty']))
    a = [cer(ref_for(i), normalise(sub[i].get('tesseract_integrated', ''))) for i in ids]
    b = [cer(ref_for(i), normalise(run[i].get('hyp', ''))) for i in ids]
    d = [x - y for x, y in zip(a, b)]
    random.seed(11)
    bs = sorted(sum(random.choice(d) for _ in d) / len(d) for _ in range(4000))
    print('  paired diff (tess-dots) %+.1f  95%% CI [%+.1f, %+.1f]  excludes zero: %s' % (
        sum(d) / len(d), bs[100], bs[3900], bs[100] > 0 or bs[3900] < 0))
    print()
    return res

block(ALL, 'ALL references (previous basis)')
block(CLEAN, 'VERIFIED CLEAN subset (ok + partial)')