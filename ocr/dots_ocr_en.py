"""dots_ocr_en.py - dots.ocr page-input OCR on the English-arm pages (n=136).

Same weights, prompt, decoding (temp 0, max_tokens 2048) and scoring path as
ocr/dots_ocr.py, the canonical Bangla run. Differences, both by design:

  input      formats_en/integrated_mm/<id>.png  (English question + options,
             Bangla figure text - the figure crop is unchanged)
  reference  ocr/ocr_page_reference_en.json for the full-page score (English
             question + labels + Bangla figure text); the figure-only score
             uses the same Bangla figure reference as full_table.py table A

Scores are computed with full_table.score so the numbers are directly
comparable to the canonical OCR_TABLE.md rows (table A = figure-only
reference, table B = full-page reference).

Usage:
  py -X utf8 ocr/dots_ocr_en.py [MARCH]

MARCH (default: all remaining) caps how many items are processed in this call.
Checkpoints after every item into ocr/dots_ocr_en_run.json; writes
ocr/dots_ocr_en_scores.json with both references.
"""
import base64, io, json, os, sys, time
import urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
from metrics import words as W, normalise
from textnorm import strip_markup
from full_table import score as score_ref, FIGREF

URL = 'http://127.0.0.1:8085/v1/chat/completions'
RUN = os.path.join(ROOT, 'dots_ocr_en_run.json')
OUT = os.path.join(ROOT, 'dots_ocr_en_scores.json')
MODEL = 'dots.ocr Q4_K_M (local, llama.cpp CUDA)'
IMG_DIR = os.path.join(PROJECT, 'formats_en', 'integrated_mm')
PROMPT = 'Use OCR mode to extract the text from the image.'
MAXTOK = 2048

PAGE_REF = json.load(open(os.path.join(ROOT, 'ocr_page_reference_en.json'),
                          encoding='utf-8'))
TRANS = json.load(open(os.path.join(ROOT, 'english_136.json'),
                       encoding='utf-8'))

sample = sorted(qid for qid in PAGE_REF
                if os.path.exists(os.path.join(IMG_DIR, qid + '.png')))
run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
todo = [q for q in sample
        if not run.get(q, {}).get('hyp') or run[q].get('error')]

MARCH = int(sys.argv[1]) if len(sys.argv) > 1 else 0
BUDGET = float(os.environ.get('DOTS_BUDGET', '210'))
T0 = time.time()
if MARCH:
    todo = todo[:MARCH]

print(f'{len(sample)} questions, {len(run)} done, {len(todo)} this batch, '
      f'budget {BUDGET:.0f}s\n', flush=True)


def ask(qid):
    p = os.path.join(IMG_DIR, qid + '.png')
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        'model': 'dots.ocr',
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url',
             'image_url': {'url': 'data:image/png;base64,' + b64}},
            {'type': 'text', 'text': PROMPT},
        ]}],
        'temperature': 0.0,
        'max_tokens': MAXTOK,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())


for i, q in enumerate(todo, 1):
    t = time.time()
    try:
        out = ask(q)
        ch = out['choices'][0]
        run[q] = {'hyp': (ch['message'].get('content') or '').strip(),
                  'model': MODEL, 'secs': round(time.time() - t, 1),
                  'finish': ch.get('finish_reason'),
                  'ct': int((out.get('usage') or {}).get('completion_tokens', 0) or 0)}
        print(f'  {i:>3}/{len(todo)}  {q}  {run[q]["secs"]:>5.1f}s  '
              f'ct={run[q]["ct"]}', flush=True)
    except Exception as e:
        run[q] = {'hyp': '', 'model': MODEL,
                  'error': f'{type(e).__name__}: {e}'[:180],
                  'secs': round(time.time() - t, 1)}
        print(f'  {i:>3}/{len(todo)}  {q}  FAILED', flush=True)
    json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if time.time() - T0 > BUDGET:
        print(f'\n-- {BUDGET:.0f}s budget hit after {i}; checkpoint saved --',
              flush=True)
        break

hyps = {q: v['hyp'] for q, v in run.items()
        if str(v.get('hyp') or '').strip() and q in PAGE_REF}
n_err = sum(1 for v in run.values() if v.get('error'))
n_empty = sum(1 for v in run.values() if not str(v.get('hyp') or '').strip())
print(f'\nrun: {len(run)} records, {n_err} errors, {n_empty} empty, '
      f'{len(hyps)} usable of {len(sample)}')

A = score_ref(hyps, FIGREF)      # figure-only reference (table A; VMMU-aligned)
B = score_ref(hyps, PAGE_REF)    # EN full-page reference (table B analogue)

# per-region scope: English question tokens vs Bangla figure tokens
qrec, frec = [], []
for qid, h in hyps.items():
    ht = set(W(normalise(strip_markup(h))))
    qt = set(W(normalise((TRANS.get(qid) or {}).get('question_en') or '')))
    ft = set(W(normalise(FIGREF.get(qid) or '')))
    if qt:
        qrec.append(len(qt & ht) / len(qt))
    if ft:
        frec.append(len(ft & ht) / len(ft))
qr = sum(qrec) / len(qrec) * 100 if qrec else None
fr = sum(frec) / len(frec) * 100 if frec else None
produced = ('page' if qr is not None and fr is not None and qr > fr * 1.5
            else 'figure' if qr is not None and fr is not None and fr > qr * 1.5
            else 'mixed' if qr is not None and fr is not None else '?')

out = {'system': 'dots.ocr (EN page input)', 'kind': 'OCR specialist 3B (local)',
       'n': len(hyps), 'n_errors': n_err, 'n_empty': n_empty,
       'produces': produced, 'question_recall_en': qr, 'figure_recall': fr,
       'A_figure': A, 'B_page_en': B,
       'page_reference': 'ocr/ocr_page_reference_en.json',
       'run_file': 'ocr/dots_ocr_en_run.json'}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

for title, d in (('A. figure-only reference (table A)', A),
                 ('B. EN full-page reference (table B analogue)', B)):
    print(f'\n{title}  n={d.get("n")}')
    print(f'{"recall":>8} {"F1":>8} {"CER-seq":>8} {"bagCER":>8} '
          f'{"WER":>8} {"BLEU":>8} {"ANLS-W":>8} {"ANLS-C":>8}')
    print(f'{d.get("recall", 0):>8.1f} {d.get("f1", 0):>8.1f} '
          f'{d.get("cer_seq", 0):>8.1f} {d.get("cer", 0):>8.1f} '
          f'{d.get("wer", 0):>8.1f} {d.get("bleu", 0):>8.1f} '
          f'{d.get("anls_w", 0):>8.1f} {d.get("anls_c", 0):>8.1f}')
print(f'\nproduces={produced}  question_recall_en={qr}  figure_recall={fr}')
print(f'\nwrote {RUN}\nwrote {OUT}')
