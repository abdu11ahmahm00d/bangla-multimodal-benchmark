"""Score EN page runs (Tesseract, RapidOCR) on T-001 layout against
ocr/ocr_page_reference_en.json. Writes NEW scores files only.
"""
import io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
sys.path.insert(0, OUT)
import full_table as ft
from textnorm import strip_markup

# Override references for EN
PAGEREF_EN = json.load(open(os.path.join(OUT, 'ocr_page_reference_en.json'),
                            encoding='utf-8'))

from metrics import score_one, aggregate, normalise


def evaluate(run_file, out_scores):
    p = os.path.join(OUT, run_file)
    d = json.load(open(p, encoding='utf-8'))
    hyps = {k: (v.get('hyp') or '') for k, v in d.items()
            if k in PAGEREF_EN and isinstance(v, dict)
            and str(v.get('hyp') or '').strip()}
    ones = []
    for qid, h in hyps.items():
        r = PAGEREF_EN.get(qid)
        if not r or not str(h or '').strip():
            continue
        ones.append(score_one(r, strip_markup(h)))
    agg = aggregate(ones)
    rec = []
    for qid, h in hyps.items():
        r = PAGEREF_EN.get(qid)
        if not r or not str(h or '').strip():
            continue
        a = set(normalise(r).split())
        b = set(normalise(strip_markup(h)).split())
        if a:
            rec.append(len(a & b) / len(a))
    if rec:
        agg['recall'] = sum(rec) / len(rec) * 100
    out = {'run_file': run_file, 'n_scored': len(hyps),
           'n_items': len(d), 'scores': agg}
    json.dump(out, open(os.path.join(OUT, out_scores), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    keys = ['recall', 'f1', 'cer_seq', 'cer', 'wer', 'bleu', 'anls_w', 'anls_c', 'n']
    print(run_file, 'scored', len(hyps),
          {k: (round(agg[k], 2) if isinstance(agg.get(k), (int, float)) else agg.get(k))
           for k in keys})
    print('wrote', out_scores)


evaluate('tesseract_en_page_t001_run.json', 'tesseract_en_page_t001_scores.json')
evaluate('rapidocr_en_page_t001_run.json', 'rapidocr_en_page_t001_scores.json')