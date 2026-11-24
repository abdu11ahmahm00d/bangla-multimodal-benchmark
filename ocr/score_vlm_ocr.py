import io, json, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import score_one, aggregate
from textnorm import strip_markup, has_markup

# Hypothesis normalisation. 'strip' (default) extracts plain text from any
# document markup a model emits. strip_markup is a strict no-op on text with
# no tags, so plain-transcription models are bit-for-bit unaffected -- the
# count printed below proves that per run. 'raw' scores the output as emitted.
NORM = os.environ.get('OCR_NORM', 'strip')

SUB = json.load(open(os.path.join(ROOT, 'ocr', 'ocr_subset.json'), encoding='utf-8'))
# Primary basis is 'all' (every figure carrying a reference, n=136) -- the input-matched,
# VMMU-respecting sample. 'clean' (n=126) is the verified-clean ROBUSTNESS CHECK.
BASIS = os.environ.get('OCR_BASIS', 'all')
# Reference set. 'page' = question + options + figure, which is what a rendered
# page actually contains and what every system transcribes. 'figure' = figure
# text only, the correct reference for a figure-only experiment. Rendering and
# scoring must use the same one; mixing them penalises a model for correctly
# reading the question. See ocr/build_page_reference.py.
REFMODE = os.environ.get('OCR_REF', 'page')
if REFMODE == 'page_en':
    # English arm: English question + labelled options + the unchanged Bangla
    # figure text. Build with ocr/build_page_reference_en.py. See BASELINE.md.
    _p = os.path.join(ROOT, 'ocr', 'ocr_page_reference_en.json')
    _paged = json.load(open(_p, encoding='utf-8'))
    REF = {k: {'reference': v} for k, v in _paged.items()
           if BASIS == 'all' or next((r.get('verdict') for r in SUB
                                     if r.get('id') == k), None) not in
           ('unreadable', 'missing-ref', 'exclude')}
elif REFMODE == 'page':
    _p = os.path.join(ROOT, 'ocr', 'ocr_page_reference.json')
    _paged = json.load(open(_p, encoding='utf-8'))
    REF = {k: {'reference': v} for k, v in _paged.items()
           if BASIS == 'all' or next((r.get('verdict') for r in SUB
                                     if r.get('id') == k), None) not in
           ('unreadable', 'missing-ref', 'exclude')}
else:
    REF = {r['id']: r for r in SUB
           if r.get('reference') and (BASIS == 'all' or r.get('verdict') not in ('unreadable', 'missing-ref', 'exclude'))}
NAME = os.environ.get('VLM_OUT', 'qwen3.5-4b-hauhaucs')
PATH = os.path.join(ROOT, 'ocr', '%s_ocr.json' % NAME)
if not os.path.exists(PATH):
    print('no run yet: %s' % PATH); raise SystemExit
run = json.load(open(PATH, encoding='utf-8'))

raw_items = [(i, REF[i]['reference'], run[i]['hyp']) for i in run if i in REF and str(run[i].get('hyp') or '').strip()]
if NORM == 'strip':
    items = [(i, ref, strip_markup(hyp)) for i, ref, hyp in raw_items]
else:
    items = list(raw_items)
_altered = sum(1 for a, b in zip(raw_items, items) if a[2] != b[2])
_markup = sum(1 for _, _, h in raw_items if has_markup(h))
ones = [score_one(ref, hyp) for _, ref, hyp in items]
s = aggregate(ones)
n = s.get('n', 0)

def _ok(field, okonly=False):
    if okonly:
        oks = [o for o in ones if o.get('degen') == 'ok']
        return sum(o[field] for o in oks) / len(oks) if oks else 0.0
    return s.get(field, 0)

print('\n%-24s n=%-4d  [ok-only excludes %d empty / %d runaway]' % (NAME, n, s.get('n_empty', 0), s.get('n_runaway', 0)))
print('  norm=%-5s  %d/%d hypotheses contained markup, %d altered by normalisation'
      % (NORM, _markup, len(raw_items), _altered))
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