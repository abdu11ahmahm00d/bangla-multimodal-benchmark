"""Why do the VLMs score so much lower than the OCR engines on the page reference?

Hypotheses to separate:
  H1  the reference is right and the VLMs genuinely read the page worse
  H2  the VLMs' output is structurally different (markdown, escaping, the
      question rendered inside the image in a different order)
  H3  the OCR engines are being scored against text they did not read
"""
import json, os, sys
from collections import Counter

sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper\ocr')
from metrics import normalise, words as W

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
PAGEREF = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'), encoding='utf-8'))
SUB = {r['id']: r for r in json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))}

dots = json.load(open(os.path.join(OUT, 'dots_ocr_run.json'), encoding='utf-8'))
qwen = json.load(open(os.path.join(OUT, 'qwen3vl-8b_ocr.json'), encoding='utf-8'))

qid = 'CHEM_6ccf5827'
print('=== REFERENCE (page) ===')
print(repr(PAGEREF[qid][:200]))
print()
print('=== dots.ocr output ===')
print(repr(dots[qid]['hyp'][:200]))
print()
print('=== qwen3vl-8b output ===')
print(repr(qwen[qid]['hyp'][:300]))
print()

# how much of each hypothesis overlaps the reference, token-wise
def overlap(h):
    ref = W(normalise(PAGEREF[qid]))
    hyp = W(normalise(h))
    inter = sum((Counter(ref) & Counter(hyp)).values())
    return inter, len(ref), len(hyp)

for name, src in (('dots.ocr', dots), ('qwen3vl-8b', qwen)):
    i, r, h = overlap(src[qid]['hyp'])
    print('%-12s overlap %d / ref %d / hyp %d   recall %.1f%%  prec %.1f%%'
          % (name, i, r, h, 100*i/r if r else 0, 100*i/h if h else 0))
print()

# aggregate: are VLMs emitting the question and options at all?
def has_q(h):
    return 'শুশুস' in h or 'Mg' in h
q = [k for k in qwen if 'Mg + H' in qwen[k]['hyp'] or 'Mg + H' in PAGEREF.get(k, '')]
print('figures whose page contains the Mg+H2SO4 equation: %d' % len(q))
for k in q[:3]:
    print('  %s' % k)
    print('    ref  :', repr(PAGEREF[k][:110]))
    print('    qwen :', repr(qwen[k]['hyp'][:110]))
    print('    dots :', repr(dots[k]['hyp'][:110]) if k in dots else '(none)')
    print()
