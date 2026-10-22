"""Build a consistent reference for a RENDERED-PAGE experiment.

What the models actually see
----------------------------
The Integrated-MM render contains the question, the four options and the
figure, all in one image. Every system reads that whole page:

  dots.ocr / Tesseract on the render : question + options + figure
  VLMs on the render                   : question + options + figure

But `ocr_subset.json`'s `reference` field holds the FIGURE TEXT ONLY. Scoring
page-level output against a figure-only reference is a category error: the
model is penalised for correctly transcribing the question and options that
the reference does not contain. That is why the rendered-page Tesseract row
scored CER 485 while the figure-only row scored CER 49.7 — same model, same
figure, incomparable references.

So the reference for this table is the full page text:

    reference_page = question + options + figure_reference

built identically for every system, so the comparison is like-for-like.
`ocr_subset.json` keeps the figure-only reference, which is the correct
reference for a FIGURE-ONLY experiment and is used in the format-cost
analysis. Two experiments, two references, each internally consistent.
"""
import json, os, sys

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
sys.path.insert(0, OUT)

SUB = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
_m = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'master.json'), encoding='utf-8'))
_records = _m['records'] if isinstance(_m, dict) else _m
MASTER = {r['id']: r for r in _records}


SUBROWS = {r['id']: r for r in SUB if isinstance(r, dict) and r.get('id')}


BAN = {'a': 'ক', 'b': 'খ', 'c': 'গ', 'd': 'ঘ'}


def page_reference(qid):
    """question + options + figure reference, for one figure.

    The option labels ক/খ/গ/ঘ are printed in the render and every system
    transcribes them, so the reference must contain them. An earlier version
    listed the option text bare ("Mg\\nH\\nS\\nO") while the systems wrote
    "ক. Mg\\nখ. H", which destroyed token-level F1 for reasons that had nothing
    to do with reading ability. The label is part of the printed text.
    """
    m = MASTER.get(qid)
    s = SUBROWS.get(qid)
    if not m or not s or not s.get('reference'):
        return None
    parts = [m.get('question') or '']
    for c in 'abcd':
        v = m.get('option_' + c)
        if v:
            parts.append('%s. %s' % (BAN[c], v))
    parts.append(s['reference'])
    return '\n'.join(p for p in parts if p and p.strip())


def build(out_name='ocr_page_reference.json'):
    refs = {}
    for qid in SUBROWS:
        r = page_reference(qid)
        if r:
            refs[qid] = r
    p = os.path.join(OUT, out_name)
    json.dump(refs, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote %s  (%d page references)' % (os.path.basename(p), len(refs)))
    if refs:
        k = list(refs)[0]
        print('  sample %s: %r' % (k, refs[k][:140]))
    return refs


if __name__ == '__main__':
    build()
