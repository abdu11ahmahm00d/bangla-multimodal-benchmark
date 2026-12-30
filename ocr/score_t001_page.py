"""Score T-001 page runs against ocr_page_reference.json with the same path as
ocr/full_table.py (score_one + aggregate + recall; strip_markup on hypotheses)."""
import io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
sys.path.insert(0, OUT)
import full_table as ft

PAGEREF = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'),
                         encoding='utf-8'))


def evaluate(run_file, out_scores):
    p = os.path.join(OUT, run_file)
    d = json.load(open(p, encoding='utf-8'))
    hyps = {k: (v.get('hyp') or '') for k, v in d.items()
            if k in PAGEREF and isinstance(v, dict) and str(v.get('hyp') or '').strip()}
    a = ft.score(hyps, PAGEREF)
    keys = ['recall', 'f1', 'cer_seq', 'cer', 'wer', 'bleu', 'anls_w', 'anls_c', 'n']
    print(run_file, 'scored', len(hyps), {k: (round(a[k], 2) if isinstance(a.get(k), (int, float)) else a.get(k)) for k in keys})
    out = {'run_file': run_file, 'n_scored': len(hyps),
           'n_items': len(d), 'scores': a,
           'per_item': {k: {'hyp': h} for k, h in hyps.items()}}
    json.dump(out, open(os.path.join(OUT, out_scores), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('wrote', out_scores)


evaluate('tesseract_page_t001_run.json', 'tesseract_page_t001_scores.json')
if os.path.exists(os.path.join(OUT, 'gemini-3.1-flash-lite_page_t001_run.json')):
    evaluate('gemini-3.1-flash-lite_page_t001_run.json',
             'gemini-3.1-flash-lite_page_t001_scores.json')
