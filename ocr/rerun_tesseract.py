"""Re-run Tesseract only, now that eng is visible. RapidOCR results are kept."""
import json, os, sys, io, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import normalise

langs = pytesseract.get_languages(config='')
print('tesseract', pytesseract.get_tesseract_version(),
      '| ben:', 'ben' in langs, '| eng:', 'eng' in langs)

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))

n = 0
for r in rows:
    if not os.path.exists(r['img']):
        continue
    t = time.time()
    try:
        r['tesseract'] = normalise(
            pytesseract.image_to_string(r['img'], lang='ben+eng', config='--psm 6'))
        r['tesseract_secs'] = round(time.time() - t, 1)
    except Exception as e:
        r['tesseract'] = f'[TESSERACT FAILED: {type(e).__name__}]'
    n += 1
    if n % 40 == 0:
        print(f'  {n}/{len(rows)}', flush=True)
        json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)

json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f're-ran tesseract on {n} figures with eng+ben')