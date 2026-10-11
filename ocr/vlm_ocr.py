"""
vlm_ocr.py - the missing comparison

Every OCR number so far comes from a 2011-era classical engine. VMMU's CER of
6.59 comes from frontier VLMs reading Vietnamese. This runs the same 136
Integrated-MM renders through gemini-2.5-flash and scores it against the same
reference, which is the only way to answer whether a VLM bridges a gap that
Tesseract cannot.

The same image, the same reference, the same four metrics. Two systems.

Quota is the constraint: the free tier returned 429 after 12 requests during the
second reference pass, so this checkpoints after every figure and can be resumed
without redoing work. Start small and scale only if quota holds.
"""
import json, io, os, sys, time, base64, random

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper')
from secrets_loader import key as _k
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper\ocr')
from metrics import words as W, cer, wer, token_f1, bleu
from collections import Counter

import google.genai as genai

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
PROJECT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'vlm_ocr_run.json')
MODEL = 'gemini-2.5-flash'
# A 429 arrived on request 2 at 0.5s, which is a per-minute rate limit rather
# than a daily allowance. Different models sit in different buckets: the Lite
# variant kept working when Flash was throttled during the reference pass. So
# fall through the list on 429, and record which model read each figure so a
# mixed-model reference stays visible.
MODELS = [MODEL, 'gemini-3.1-flash-lite-preview', 'gemini-flash-latest',
          'gemini-3.5-flash', 'gemini-3.8-flash']
GAP = 6.0

PROMPT = """This is an image of a Bangladeshi textbook question. Transcribe EVERY
piece of text you can see in the image, exactly as printed.

Include: the question text, the four answer options and their ক/খ/গ/ঘ labels, and
every label inside the figure or diagram. Keep the reading order.

Do not translate, do not explain, do not add words that are not printed. Do not
answer the question. Output only the transcription."""

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}

master = {r['id']: r for r in json.load(
    open(os.path.join(PROJECT, 'pipeline', 'out', 'master.json'),
         encoding='utf-8'))['records']}
figs = {r['id']: r['reference'] for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8')) if r.get('reference')}

sample = sorted(qid for qid in figs
               if os.path.exists(os.path.join(PROJECT, 'formats', 'integrated_mm',
                                              qid + '.png')))
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 20
random.seed(7)
random.shuffle(sample)
sample = sample[:LIMIT]

client = genai.Client(api_key=_k('Google AI Studio General'))


def full_reference(qid):
    r = master[qid]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd']
    parts.append(figs[qid])
    return '\n'.join(p for p in parts if p and p.strip())


def transcribe(qid, model):
    p = os.path.join(PROJECT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    resp = client.models.generate_content(
        model=model,
        contents=[{'role': 'user', 'parts': [
            {'inline_data': {'mime_type': 'image/png', 'data': b64}},
            {'text': PROMPT},
        ]}],
    )
    return (resp.text or '').strip()


def transcribe_any(qid):
    """Try each model in turn. A 429 is transient, so back off and try the next."""
    import time as _t
    for mi, m in enumerate(MODELS):
        for attempt in range(2):
            try:
                return transcribe(qid, m), m, None
            except Exception as e:
                msg = f'{type(e).__name__}: {e}'
                if '429' in msg or 'RESOURCE_EXHAUSTED' in msg:
                    _t.sleep(20 * (attempt + 1) * (mi + 1))
                    continue
                return '', m, msg[:180]
    return '', MODELS[-1], 'all models rate-limited'


todo = [q for q in sample if q not in run or not run[q].get('hyp')]
print(f'target {len(sample)} questions, {len(sample)-len(todo)} already done')
print(f'model: {MODEL}\n')

if not todo:
    print('nothing to do - raise the limit argument')
    sys.exit(0)

for i, q in enumerate(todo, 1):
    t = time.time()
    hyp, model, err = transcribe_any(q)
    run[q] = {'hyp': hyp, 'model': model,
              'secs': round(time.time() - t, 1)}
    if err:
        run[q]['error'] = err
    e2 = err or ''
    tag = 'QUOTA' if 'all models rate-limited' in e2 else \
          ('fail' if e2 else 'ok  ')
    which = '' if not run[q].get('model') else run[q]['model'].replace('gemini-', '')
    print(f'  [{tag}] {i}/{len(todo)}  {q}  {which:<22}{run[q]["secs"]:>5.1f}s'
          + (f'  {e2[:50]}' if e2 else ''), flush=True)
    json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if tag == 'QUOTA':
        print('\nall models rate-limited - stopping. done figures are saved.')
        break
    time.sleep(GAP)

# ------------------------------------------------------------------- scoring
rows = []
for q in run:
    if not run[q].get('hyp') or q not in master:
        continue
    ref = full_reference(q)
    rw, hw = W(ref), W(run[q]['hyp'])
    if not rw:
        continue
    rows.append({
        'id': q, 'model': run[q]['model'],
        'visual_type': master[q]['visual_type'],
        'recall': sum((Counter(rw) & Counter(hw)).values()) / len(rw) if hw else 0.0,
        'f1': token_f1(ref, run[q]['hyp']),
        'cer': cer(ref, run[q]['hyp']),
        'wer': wer(ref, run[q]['hyp']),
        'bleu': bleu(ref, run[q]['hyp']),
        'hyp_words': len(hw), 'ref_words': len(rw),
    })


def mean(rs, k):
    v = [r[k] for r in rs if r[k] is not None]
    return sum(v) / len(v) if v else float('nan')


print(f'\n{"system":<34}{"n":>4}{"recall":>9}{"F1":>8}{"CER":>8}{"WER":>8}{"BLEU":>8}')
print('-' * 79)
print(f'{"gemini-2.5-flash (VLM)":<34}{len(rows):>4}{mean(rows,"recall")*100:>8.1f}%'
      f'{mean(rows,"f1"):>8.1f}{mean(rows,"cer"):>8.1f}{mean(rows,"wer"):>8.1f}'
      f'{mean(rows,"bleu"):>8.1f}')

tess = json.load(open(os.path.join(ROOT, 'vmmu_ocr_scores.json'), encoding='utf-8'))
trows = [r for r in tess if r['id'] in {x['id'] for x in rows}]
if trows:
    print(f'{"Tesseract ben+eng (same figures)":<34}{len(trows):>4}'
          f'{mean(trows,"recall")*100:>8.1f}%{mean(trows,"f1"):>8.1f}'
          f'{mean(trows,"cer"):>8.1f}{mean(trows,"wer"):>8.1f}'
          f'{mean(trows,"bleu"):>8.1f}')
    print(f'\n{"VMMU Table 2, Vietnamese, 5 VLMs":<34}{"":>4}{"":>9}{94.30:>8.2f}'
          f'{6.59:>8.2f}{9.33:>8.2f}{89.01:>8.2f}')

json.dump(rows, open(os.path.join(ROOT, 'vlm_ocr_scores.json'), 'w',
                     encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\nwrote vlm_ocr_run.json ({len(run)} figures), vlm_ocr_scores.json')
