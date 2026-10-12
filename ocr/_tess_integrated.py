import json, os, sys, io, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.join(os.getcwd(), 'ocr'))
from metrics import normalise

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
valid = [r for r in rows if r.get('reference')]
print('%d figures need Tesseract over their Integrated-MM render' % len(valid))

NOHIT, SECS = 0, 0.0
for i, r in enumerate(valid, 1):
    f = os.path.join(ROOT, 'formats', 'integrated_mm', r['id'] + '.png')
    if not os.path.exists(f):
        print('  MISSING render for %s' % r['id'])
        continue
    t = time.time()
    try:
        r['tesseract_integrated'] = normalise(
            pytesseract.image_to_string(f, lang='ben+eng', config='--psm 11'))
        r['tesseract_integrated_psm'] = 11
        SECS += time.time() - t
    except Exception as e:
        r['tesseract_integrated'] = ''
        NOHIT += 1
    if i % 30 == 0 or i == len(valid):
        print('  %d/%d' % (i, len(valid)), flush=True)
        json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w',
                             encoding='utf-8'), ensure_ascii=False, indent=1)

ok = [r for r in valid if r.get('tesseract_integrated')]
print('tesseract read its Integrated-MM render on %d/%d (%.1fs mean, %d produced nothing)' % (
    len(ok), len(valid), SECS / len(valid), len(valid) - len(ok)))
json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)