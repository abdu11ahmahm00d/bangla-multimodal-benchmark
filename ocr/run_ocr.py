"""
run_ocr.py — run Tesseract over the subset figures.

Tesseract is the only OCR system in this experiment. RapidOCR was measured and
dropped: it recovered 0 of 1478 Bangla reference words (0.0%) while reading
Latin/chemical notation at 70.2%, i.e. it has no Bengali capability at all.
Its output stays in ocr_subset.json under 'rapidocr' so the discarded
comparison remains auditable, but nothing re-runs it.

Tesseract is the CONTENDER. Gemini produced the reference and is therefore never
scored against itself.

Tesseract uses ben+eng because textbook figures mix Bangla with Latin chemical
notation, subscripts and numbers. Dropping eng would penalise it for reading
"H2O" as illegible when the glyphs are perfectly clear.

Page segmentation is PSM 11 (sparse text). A sweep of psm 3/4/6/11/12 over these
figures showed psm 6 -- which assumes a single uniform block -- was the worst
mode, understating English word recovery by 15 points. Do not change this
without re-running ocr/psm_sweep.py.
"""
import json, os, sys, io, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import normalise

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

print('tesseract  :', pytesseract.get_tesseract_version())
langs = pytesseract.get_languages(config='')
print('langs      :', 'ben OK' if 'ben' in langs else 'ben MISSING',
      '|', 'eng OK' if 'eng' in langs else 'eng MISSING')
if 'eng' not in langs:
    print('  WARNING: eng.traineddata is absent from TESSDATA_PREFIX, so Tesseract '
          'will silently miss all Latin and chemical notation. Copy it from '
          r'C:\Program Files\Tesseract-OCR\tessdata.')

rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
todo = [r for r in rows if r.get('tesseract') is None]
print(f'\n{len(rows)} figures, {len(todo)} still need OCR  (PSM 11)\n')

for i, r in enumerate(todo, 1):
    if not os.path.exists(r['img']):
        r['tesseract'] = '[MISSING IMAGE]'
        continue
    t = time.time()
    try:
        r['tesseract'] = normalise(
            pytesseract.image_to_string(r['img'], lang='ben+eng', config='--psm 11'))
        r['tesseract_psm'] = 11
        r['tesseract_secs'] = round(time.time() - t, 1)
    except Exception as e:
        r['tesseract'] = f'[TESSERACT FAILED: {type(e).__name__}]'
    if i % 25 == 0 or i == len(todo):
        print(f'  {i}/{len(todo)}', flush=True)
        json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w',
                             encoding='utf-8'), ensure_ascii=False, indent=1)

json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
ok = [r for r in rows if isinstance(r['tesseract'], str)
      and not r['tesseract'].startswith('[')]
print(f'\ntesseract produced output on {len(ok)}/{len(rows)} figures, '
      f'mean {sum(r.get("tesseract_secs", 0) for r in rows)/len(rows):.1f}s/figure')
print('rapidocr: not re-run (dropped; see module docstring)')