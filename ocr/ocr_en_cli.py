"""ocr_en_cli.py - Tesseract and RapidOCR on the English arm (n=136).

Same engines and settings as the canonical Bangla rows:
  Tesseract ben+eng, --psm 11
  RapidOCR (rapidocr_onnxruntime, default ONNX models)

Inputs:
  EN page (D)   formats_en/integrated_mm/<id>.png
  figure crop   english_arm/images/<id>  (byte-identical to the Bangla crops)

Scored with full_table.score against:
  A_figure   figure-only Bangla reference (identical across arms)
  B_page_en  ocr/ocr_page_reference_en.json (English question + options +
             unchanged Bangla figure text)

Usage:
  py -X utf8 ocr/ocr_en_cli.py [MARCH]

Checkpoints into ocr/ocr_en_cli_run.json after every item; writes
ocr/ocr_en_cli_scores.json when finished.
"""
import io, json, os, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

from metrics import normalise
from textnorm import strip_markup
from full_table import score as score_ref, FIGREF

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

PAGE_REF = json.load(open(os.path.join(ROOT, 'ocr_page_reference_en.json'),
                          encoding='utf-8'))
MANIFEST = [json.loads(l) for l in
            open(os.path.join(PROJECT, 'english_arm', 'data', 'manifest.jsonl'),
                 encoding='utf-8')]
IMG_EN = {r['id']: os.path.join(PROJECT, 'english_arm', r['image'])
          for r in MANIFEST}
RUN = os.path.join(ROOT, 'ocr_en_cli_run.json')
OUT = os.path.join(ROOT, 'ocr_en_cli_scores.json')
EN_PAGE = os.path.join(PROJECT, 'formats_en', 'integrated_mm')

ids = sorted(q for q in PAGE_REF
             if os.path.exists(os.path.join(EN_PAGE, q + '.png'))
             and os.path.exists(IMG_EN[q]))

JOBS = ('tesseract_page_en', 'tesseract_figure',
        'rapidocr_page_en', 'rapidocr_figure')

run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
for j in JOBS:
    run.setdefault(j, {})

MARCH = int(sys.argv[1]) if len(sys.argv) > 1 else 0
BUDGET = float(os.environ.get('CLI_BUDGET', '7200'))
T0 = time.time()

_rapid = None


def rapid():
    global _rapid
    if _rapid is None:
        _rapid = RapidOCR()
    return _rapid


def run_item(job, qid):
    if job.startswith('tesseract_'):
        path = (os.path.join(EN_PAGE, qid + '.png') if job == 'tesseract_page_en'
                else IMG_EN[qid])
        return normalise(pytesseract.image_to_string(path, lang='ben+eng',
                                                     config='--psm 11'))
    path = (os.path.join(EN_PAGE, qid + '.png') if job == 'rapidocr_page_en'
            else IMG_EN[qid])
    arr = np.array(Image.open(path).convert('RGB'))
    res, _ = rapid()(arr)
    text = '\n'.join(x[1] for x in res) if res else ''
    return normalise(text)


for job in JOBS:
    todo = [q for q in ids if not run[job].get(q, {}).get('done')]
    if MARCH:
        todo = todo[:MARCH]
    print(f'== {job}: {len(run[job])} done, {len(todo)} this batch', flush=True)
    for i, q in enumerate(todo, 1):
        t = time.time()
        try:
            hyp = run_item(job, q)
            run[job][q] = {'hyp': hyp, 'done': True,
                           'secs': round(time.time() - t, 2)}
        except Exception as e:
            run[job][q] = {'hyp': '', 'done': True, 'error':
                           f'{type(e).__name__}: {e}'[:180],
                           'secs': round(time.time() - t, 2)}
            print(f'  {i:>3}/{len(todo)} {q} FAILED', flush=True)
        if i % 10 == 0 or i == len(todo):
            print(f'  {job} {i:>3}/{len(todo)}  ({run[job][q]["secs"]}s)', flush=True)
        json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False,
                  indent=1)
        if time.time() - T0 > BUDGET:
            print(f'\n-- {BUDGET:.0f}s budget hit after {job} {i}; '
                  f'checkpoint saved --', flush=True)
            raise SystemExit(0)

meta = {
    'tesseract_page_en': ('Tesseract ben+eng (EN page)', 'EN page (D)'),
    'tesseract_figure': ('Tesseract ben+eng (figure)', 'figure crop'),
    'rapidocr_page_en': ('RapidOCR (EN page)', 'EN page (D)'),
    'rapidocr_figure': ('RapidOCR (figure)', 'figure crop'),
}
out = {}
for job in JOBS:
    recs = run[job]
    hyps = {q: v['hyp'] for q, v in recs.items()
            if str(v.get('hyp') or '').strip()}
    n_run = len(recs)
    n_empty = sum(1 for v in recs.values() if not str(v.get('hyp') or '').strip())
    n_err = sum(1 for v in recs.values() if v.get('error'))
    A = score_ref(hyps, FIGREF) if hyps else {}
    B = score_ref(hyps, PAGE_REF) if hyps else {}
    name, inp = meta[job]
    out[job] = {'system': name, 'input': inp, 'n_run': n_run,
                'n_scored': len(hyps), 'n_empty': n_empty, 'n_errors': n_err,
                'A_figure': A, 'B_page_en': B, 'run_file': 'ocr/ocr_en_cli_run.json'}
    print(f'\n{name} | {inp} | run {n_run}, scored {len(hyps)}, empty {n_empty}, '
          f'errors {n_err}')
    for title, d in (('A_figure', A), ('B_page_en', B)):
        if not d:
            print(f'  {title}: no data')
            continue
        print(f'  {title:<10} n={d.get("n")}  recall {d.get("recall", 0):.1f}  '
              f'F1 {d.get("f1", 0):.1f}  CER-seq {d.get("cer_seq", 0):.1f}  '
              f'bagCER {d.get("cer", 0):.1f}  WER {d.get("wer", 0):.1f}  '
              f'BLEU {d.get("bleu", 0):.1f}  ANLS-W {d.get("anls_w", 0):.1f}  '
              f'ANLS-C {d.get("anls_c", 0):.1f}')

json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\nwrote {RUN}\nwrote {OUT}')
