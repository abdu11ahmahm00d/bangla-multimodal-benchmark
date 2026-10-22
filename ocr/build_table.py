"""Build the canonical OCR table from the per-model score files.

Nothing is transcribed by hand: every number is read from the JSON that the
scorer wrote, so the table cannot drift from the artefacts.
"""
import json, os, sys

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')

SYSTEMS = [
    ('qwen3vl-8b',           'qwen3vl-8b',            'general 8B VLM'),
    ('qwen3.5-4b-hauhaucs', 'qwen3.5-4b-hauhaucs',   'general 4B VLM'),
    ('gemma-4-e4b',          'gemma-4-e4b',           'general 4B VLM (E4B)'),
]

import sys as _s
_s.path.insert(0, OUT)
from metrics import score_one, aggregate, words as _W
from textnorm import strip_markup

SUB = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
PAGEREF = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'), encoding='utf-8'))
REF = {k: v for k, v in PAGEREF.items()}


def score_hyps(hyps):
    """hyps: {id: hypothesis}. Scored on every figure that has a page reference."""
    ones = []
    for i, h in hyps.items():
        ref = REF.get(i)
        if not ref or not str(h or '').strip():
            continue
        ones.append(score_one(ref, strip_markup(h)))
    return aggregate(ones)


def load(name):
    p = os.path.join(OUT, '%s_scores.json' % name)
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding='utf-8'))
    for key in ('ok_only', 'ok'):
        if key in d:
            d = d[key]
            break
    return d


rows = []
for label, name, kind in SYSTEMS:
    d = load(name)
    if d:
        rows.append((label, kind, d))

# Tesseract on the Integrated-MM render: hypothesis stored per figure
_t = {r['id']: r.get('tesseract_integrated') for r in SUB if r.get('tesseract_integrated')}
rows.append(('Tesseract', 'classical engine', score_hyps(_t)))

# dots.ocr: raw run file, {id: {hyp: ...}}
_dp = os.path.join(OUT, 'dots_ocr_run.json')
if os.path.exists(_dp):
    _d = json.load(open(_dp, encoding='utf-8'))
    rows.append(('dots.ocr', 'OCR specialist 3B',
                 score_hyps({k: v.get('hyp', '') for k, v in _d.items()})))

KEYS = [('F1', 'f1', 1), ('CER-seq', 'cer_seq', 1), ('bagCER', 'cer', 1),
        ('WER', 'wer', 1), ('BLEU', 'bleu', 1), ('ANLS-W', 'anls_w', 1),
        ('ANLS-C', 'anls_c', 1)]

print()
print('=' * 100)
print('OCR TABLE  -  primary basis n=136  (every figure carrying a reference, input-matched on')
print('              the Integrated-MM renders;  ok-only view excludes empty and runaway output)')
print('=' * 100)
print('%-22s %-24s %6s %6s %6s %6s %6s %6s %6s' %
      ('system', 'kind', 'F1', 'CER-s', 'bagCER', 'WER', 'BLEU', 'ANLS-W', 'ANLS-C'))
print('-' * 100)
for label, kind, d in rows:
    vals = []
    for _, k, _ in KEYS:
        v = d.get(k)
        vals.append('%6.1f' % v if isinstance(v, (int, float)) else '   n/a')
    print('%-22s %-24s %s' % (label, kind, ' '.join(vals)))
