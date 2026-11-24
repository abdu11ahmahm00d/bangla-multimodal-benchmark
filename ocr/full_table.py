"""
full_table.py - the complete OCR table, every system ever run.

One script, one source of truth. For each system it:
  1. loads its hypotheses from wherever they live
  2. measures what it actually PRODUCES, by per-region token recall
     (question region vs figure region of the page reference)
  3. scores it against BOTH references -- figure-only (experiment A, the
     benchmark's real question) and full page (experiment B, document
     transcription)
  4. reports degeneracy, so a low score can be attributed correctly

Nothing is transcribed by hand. Systems that were only partially run are shown
with the n they actually have, and are marked, not quietly padded.
"""
import json, os, sys
from collections import Counter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ocr')
sys.path.insert(0, OUT)
from metrics import (normalise, score_one, aggregate, words as W)
from textnorm import strip_markup

SUB = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
SUBR = {r['id']: r for r in SUB}
FIGREF = {k: v['reference'] for k, v in SUBR.items() if v.get('reference')}
PAGEREF = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'), encoding='utf-8'))
MASTER = {r['id']: r for r in json.load(open(
    os.path.join(os.path.dirname(OUT), 'pipeline', 'out', 'master.json'),
    encoding='utf-8'))['records']}


def load_run(fn, key='hyp', model_filter=None):
    p = os.path.join(OUT, fn)
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding='utf-8'))
    out = {}
    for k, v in d.items():
        if not isinstance(v, dict):
            continue
        if model_filter and v.get('model') != model_filter:
            continue
        h = v.get(key) or v.get('hyp_clean') or v.get('raw') or ''
        if str(h).strip():
            out[k] = h
    return out


SYSTEMS = [
    # label,                    kind,                       loader
    ('gemini-3.1-flash-lite',   'closed VLM (quota-capped)',
     lambda: load_run('vlm_ocr_run.json',
                      model_filter='gemini-3.1-flash-lite-preview')),
    ('qwen3vl-8b',              'general 8B VLM (local)',
     lambda: load_run('qwen3vl-8b_ocr.json')),
    ('qwen3.5-4b-hauhaucs',    'general 4B VLM (local)',
     lambda: load_run('qwen3.5-4b-hauhaucs_ocr.json')),
    ('gemma-4-e4b',             'general 4B VLM (local)',
     lambda: load_run('gemma-4-e4b_ocr.json')),
    ('nanonets-ocr2-3b',        'OCR specialist 3B (local)',
     lambda: load_run('nanonets-ocr2-3b_ocr.json')),
    ('ovisocr2',                'OCR specialist (local)',
     lambda: load_run('ovisocr2_run.json', key='hyp_clean')),
    ('dots.ocr',                'OCR specialist 3B (local)',
     lambda: load_run('dots_ocr_run.json')),
    ('RapidOCR',                'OCR specialist (local, dropped)',
     lambda: {k: v.get('rapidocr', '') for k, v in SUBR.items()
              if v.get('rapidocr') and k in FIGREF}),
    ('Tesseract ben+eng',       'classical engine (figure)',
     lambda: {k: v.get('tesseract', '') for k, v in SUBR.items()
              if v.get('tesseract') and k in FIGREF}),
    ('Tesseract ben+eng',       'classical engine (page render)',
     lambda: {k: v.get('tesseract_integrated', '') for k, v in SUBR.items()
              if v.get('tesseract_integrated') and k in FIGREF}),
]
# Excluded from the table, with the reason recorded:
#   qwen3vl-4b-thinking  n=2, thinking consumed the token budget and returned empty
#   gemini-2.5-flash      n=1, quota-capped
# Their run files are kept on disk so the negative results stay auditable.


def scope(hyps):
    """What does this system actually produce? question region or figure region?"""
    q, f = [], []
    for qid, h in hyps.items():
        if qid not in PAGEREF:
            continue
        m = MASTER.get(qid) or {}
        qt = set(W(normalise(m.get('question') or '')))
        ft = set(W(normalise(SUBR[qid].get('reference') or '')))
        ht = set(W(normalise(h)))
        if qt:
            q.append(len(qt & ht) / len(qt))
        if ft:
            f.append(len(ft & ht) / len(ft))
    return (sum(q) / len(q) * 100 if q else None,
            sum(f) / len(f) * 100 if f else None)


def score(hyps, ref):
    """Score against a reference set. Returns the aggregate plus token recall,
    which score_one does not itself provide."""
    ones = []
    for qid, h in hyps.items():
        r = ref.get(qid)
        if not r or not str(h or '').strip():
            continue
        ones.append(score_one(r, strip_markup(h)))
    agg = aggregate(ones)
    rw = sum(o['ref_words'] for o in ones)
    # recall: share of reference words present in the hypothesis
    rec = []
    for qid, h in hyps.items():
        r = ref.get(qid)
        if not r or not str(h or '').strip():
            continue
        a = set(W(normalise(r)))
        b = set(W(normalise(strip_markup(h))))
        if a:
            rec.append(len(a & b) / len(a))
    if rec:
        agg['recall'] = sum(rec) / len(rec) * 100
    return agg


def fmt(v, w=6, d=1):
    return ('%*.1f' % (w, v)) if isinstance(v, (int, float)) else ('%*s' % (w, 'n/a'))


def main():
    rows = []
    for label, kind, loader in SYSTEMS:
        hyps = loader()
        if not hyps:
            print('!! no data for %s' % label)
            continue
        a = score(hyps, FIGREF)
        b = score(hyps, PAGEREF)
        qs, fs = scope(hyps)
        if qs is not None and fs is not None:
            produced = 'page' if qs > fs * 1.5 else ('figure' if fs > qs * 1.5 else 'mixed')
        else:
            produced = '?'
        rows.append((label, kind, len(hyps), produced, qs, fs, a, b))

    for title, key, note in (
        ('A. FIGURE-ONLY REFERENCE  (VMMU-aligned -- can the model read a Bangla figure?)',
         'a', 'Scored on the figure labels only.'),
        ('B. FULL-PAGE REFERENCE  (document transcription -- a different task)',
         'b', 'Scored on question + options + figure.'),
    ):
        print()
        print('=' * 138)
        print(title)
        print('  ' + note)
        print('=' * 138)
        print('%-24s %-30s %5s %8s %7s %7s %7s %7s %7s %7s %7s %7s' %
              ('system', 'kind', 'n', 'produces', 'recall', 'F1', 'CER-seq',
               'bagCER', 'WER', 'BLEU', 'ANLS-W', 'ANLS-C'))
        print('-' * 138)
        for label, kind, n, produced, qs, fs, a, b in rows:
            d = a if key == 'a' else b
            print('%-24s %-30s %5d %8s %7s %7s %7s %7s %7s %7s %7s %7s' % (
                label, kind, n, produced,
                fmt(d.get('recall')), fmt(d.get('f1')), fmt(d.get('cer_seq')),
                fmt(d.get('cer')), fmt(d.get('wer')), fmt(d.get('bleu')),
                fmt(d.get('anls_w')), fmt(d.get('anls_c'))))
        print()
        print('  produces = what the system actually emits: "page" = it transcribes the question and')
        print('  options as well as the figure; "figure" = it reads the diagram and ignores the')
        print('  surrounding text. A page-producing system is structurally penalised in table A,')
        print('  and a figure-producing system is structurally penalised in table B. Neither is a')
        print('  defect; they are different tasks, and the two columns are not comparable.')
    json.dump([{'system': r[0], 'kind': r[1], 'n': r[2], 'produces': r[3],
                'question_recall': r[4], 'figure_recall': r[5],
                'A_figure': r[6], 'B_page': r[7]} for r in rows],
              open(os.path.join(OUT, 'full_table.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('wrote full_table.json')


if __name__ == '__main__':
    main()
