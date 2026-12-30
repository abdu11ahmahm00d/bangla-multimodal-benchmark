"""Tesseract ben+eng, psm 11, on the CURRENT T-001 integrated_mm renders.

Same engine, flags and img2txt path as ocr/_tess_integrated.py; writes a NEW
run file and never touches ocr_subset.json or any old run file.
"""
import io, json, os, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import normalise

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

page_ref = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'),
                          encoding='utf-8'))
ids = sorted(page_ref)
run_path = os.path.join(OUT, 'tesseract_page_t001_run.json')
run = json.load(open(run_path, encoding='utf-8')) if os.path.exists(run_path) else {}
print('ids', len(ids), 'done', len(run))
for i, qid in enumerate(ids, 1):
    if qid in run and run[qid].get('hyp'):
        continue
    f = os.path.join(ROOT, 'formats', 'integrated_mm', qid + '.png')
    t = time.time()
    hyp = normalise(pytesseract.image_to_string(f, lang='ben+eng', config='--psm 11'))
    run[qid] = {'hyp': hyp, 'psm': 11, 'lang': 'ben+eng', 'secs': round(time.time() - t, 1)}
    json.dump(run, open(run_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if i % 20 == 0 or i == len(ids):
        print('  %d/%d' % (i, len(ids)), flush=True)
print('wrote', run_path, len(run))
