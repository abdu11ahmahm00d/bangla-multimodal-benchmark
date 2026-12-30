"""score_en_deepseek.py - score the Freebuff/DeepSeek EN page OCR run.

Reads the append-only JSONL written by the Freebuff agent
(ocr/deepseek-v4.1-flash_en_page_hyp.jsonl), writes a run file in the
canonical shape (ocr/deepseek-v4.1-flash_en_page_run.json) and scores with
full_table.score against:
  A_figure   figure-only Bangla reference (same as OCR_TABLE table A)
  B_page_en  ocr/ocr_page_reference_en.json (EN page reference)
"""
import io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from metrics import words as W, normalise
from textnorm import strip_markup
from full_table import score as score_ref, FIGREF

JSONL = os.path.join(ROOT, 'deepseek-v4.1-flash_en_page_hyp.jsonl')
RUN = os.path.join(ROOT, 'deepseek-v4.1-flash_en_page_run.json')
OUT = os.path.join(ROOT, 'deepseek-v4.1-flash_en_page_scores.json')
PAGE_REF = json.load(open(os.path.join(ROOT, 'ocr_page_reference_en.json'),
                          encoding='utf-8'))
TRANS = json.load(open(os.path.join(ROOT, 'english_136.json'),
                       encoding='utf-8'))

recs = {}
bad = []
n_lines = 0
dups = []
if os.path.exists(JSONL):
    for ln, line in enumerate(open(JSONL, encoding='utf-8'), 1):
        s = line.strip()
        if not s:
            continue
        n_lines += 1
        try:
            d = json.loads(s)
        except Exception as e:
            bad.append((ln, str(e)[:80]))
            continue
        q = d.get('id')
        if q in recs:
            dups.append(q)
        recs[q] = {'hyp': d.get('hyp') if isinstance(d.get('hyp'), str)
                   else str(d.get('hyp') or '')}

missing = [q for q in sorted(PAGE_REF) if q not in recs]
extra = [q for q in recs if q not in PAGE_REF]
hyps = {q: v['hyp'] for q, v in recs.items()
        if q in PAGE_REF and str(v.get('hyp') or '').strip()}
n_empty = sum(1 for q, v in recs.items()
              if q in PAGE_REF and not str(v.get('hyp') or '').strip())

A = score_ref(hyps, FIGREF) if hyps else {}
B = score_ref(hyps, PAGE_REF) if hyps else {}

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

run_out = {q: {'hyp': v['hyp'], 'model': 'DeepSeek V4.1 Flash (Freebuff session)'}
           for q, v in sorted(recs.items()) if q in PAGE_REF}
json.dump(run_out, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)

out = {'system': 'DeepSeek V4.1 Flash (EN page input)',
       'kind': 'proprietary VLM (Freebuff session)',
       'n_lines': n_lines, 'n_ids': len(recs), 'n_errors': len(bad),
       'n_empty': n_empty, 'n_scored': len(hyps),
       'missing': missing, 'extra': extra, 'dups': dups,
       'bad_lines': bad,
       'question_recall_en': qr, 'figure_recall': fr,
       'A_figure': A, 'B_page_en': B,
       'page_reference': 'ocr/ocr_page_reference_en.json',
       'run_file': 'ocr/deepseek-v4.1-flash_en_page_run.json',
       'source': 'ocr/deepseek-v4.1-flash_en_page_hyp.jsonl'}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print(f'jsonl lines {n_lines}, ids {len(recs)}, bad {len(bad)}, dups {len(dups)}, '
      f'empty {n_empty}, scored {len(hyps)}, missing {len(missing)}, extra {len(extra)}')
if missing:
    print('missing ids:', missing[:20])
for title, d in (('A. figure-only reference (table A)', A),
                 ('B. EN full-page reference (table B analogue)', B)):
    if not d:
        print(title, 'no data')
        continue
    print(f'\n{title}  n={d.get("n")}')
    print(f'{"recall":>8} {"F1":>8} {"CER-seq":>8} {"bagCER":>8} '
          f'{"WER":>8} {"BLEU":>8} {"ANLS-W":>8} {"ANLS-C":>8}')
    print(f'{d.get("recall", 0):>8.1f} {d.get("f1", 0):>8.1f} '
          f'{d.get("cer_seq", 0):>8.1f} {d.get("cer", 0):>8.1f} '
          f'{d.get("wer", 0):>8.1f} {d.get("bleu", 0):>8.1f} '
          f'{d.get("anls_w", 0):>8.1f} {d.get("anls_c", 0):>8.1f}')
print(f'\nquestion_recall_en={qr}  figure_recall={fr}')
print(f'wrote {RUN}\nwrote {OUT}')
