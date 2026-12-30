"""Tesseract ben+eng, psm 11, on the CURRENT T-001 English integrated_mm renders.

Writes a NEW run file and never touches any existing EN run or scores file.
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

PAGE_REF = json.load(open(os.path.join(OUT, 'ocr_page_reference_en.json'),
                          encoding='utf-8'))
ids = sorted(PAGE_REF)
EN_PAGE = os.path.join(ROOT, 'formats_en', 'integrated_mm')
run_path = os.path.join(OUT, 'tesseract_en_page_t001_run.json')
run = json.load(open(run_path, encoding='utf-8')) if os.path.exists(run_path) else {}
print('ids', len(ids), 'done', len(run))

for i, qid in enumerate(ids, 1):
    if qid in run and run[qid].get('hyp'):
        continue
    f = os.path.join(EN_PAGE, qid + '.png')
    if not os.path.exists(f):
        print('  missing', f)
        continue
    t = time.time()
    hyp = normalise(pytesseract.image_to_string(f, lang='ben+eng', config='--psm 11'))
    run[qid] = {'hyp': hyp, 'psm': 11, 'lang': 'ben+eng', 'secs': round(time.time() - t, 1)}
    json.dump(run, open(run_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if i % 20 == 0 or i == len(ids):
        print('  %d/%d' % (i, len(ids)), flush=True)
print('wrote', run_path, len(run))