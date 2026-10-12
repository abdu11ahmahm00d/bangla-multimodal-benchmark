"""
dots_ocr.py - OCR specialist on the same 136 Integrated-MM renders

dots.ocr (rednote-hilab) is a 3B OCR-specialised VLM. Q4_K_M weights plus the
Q8_0 vision projector, served through llama.cpp CUDA on :8083.

Same 136 questions, same reference (question + options + figure labels), same
four metrics as the Tesseract and Gemini runs, so it joins the same table.

Two reliability features carried over because the Qwen run taught us they are
mandatory here:
  - checkpoint after EVERY figure, not every 10: a killed run otherwise discards
    all of its work, which is how the Qwen run sat at 10/136 for an hour while
    the server kept burning CPU
  - an internal wall-clock budget so the run finalises cleanly before the 300s
    tool cap instead of being killed mid-request
"""
import base64, io, json, os, sys, time
import urllib.request
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W, cer, wer, token_f1, bleu

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
PROJECT = r'C:\Users\YourName\Documents\3rd_paper'
URL = 'http://127.0.0.1:8083/v1/chat/completions'
RUN = os.path.join(ROOT, 'dots_ocr_run.json')
MODEL = 'dots.ocr Q4_K_M (local, llama.cpp CUDA)'

# dots.ocr is trained with mode-prefixed instructions. A free-form prompt like
# "Transcribe all text visible..." returns EOS after 2 completion_tokens on 21 of
# 136 figures -- it declines rather than transcribes. Its documented OCR-mode
# instruction reliably produces output, so that is what is used here. The whole
# set is re-run under one prompt rather than mixing two, which would make the
# aggregate meaningless.
PROMPT = 'Use OCR mode to extract the text from the image.'

master = {r['id']: r for r in json.load(
    open(os.path.join(PROJECT, 'pipeline', 'out', 'master.json'),
         encoding='utf-8'))['records']}
figs = {r['id']: r['reference'] for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8')) if r.get('reference')}

sample = sorted(qid for qid in figs
                if os.path.exists(os.path.join(PROJECT, 'formats', 'integrated_mm',
                                               qid + '.png')))
run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
todo = [q for q in sample if not run.get(q, {}).get('hyp')]

MARCH = int(sys.argv[1]) if len(sys.argv) > 1 else 20
BUDGET = float(os.environ.get('DOTS_BUDGET', '210'))
T0 = time.time()
if MARCH:
    todo = todo[:MARCH]

print(f'{len(sample)} questions, {len(run)} done, {len(todo)} this batch, '
      f'budget {BUDGET:.0f}s\n', flush=True)


def full_reference(qid):
    r = master[qid]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd']
    parts.append(figs[qid])
    return '\n'.join(p for p in parts if p and p.strip())


def ask(qid):
    p = os.path.join(PROJECT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        'model': 'dots.ocr',
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url',
             'image_url': {'url': 'data:image/png;base64,' + b64}},
            {'type': 'text', 'text': PROMPT},
        ]}],
        'temperature': 0.0,
        'max_tokens': 2048,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())


for i, q in enumerate(todo, 1):
    t = time.time()
    try:
        out = ask(q)
        run[q] = {'hyp': out['choices'][0]['message'].get('content', '').strip(),
                  'model': MODEL, 'secs': round(time.time() - t, 1)}
        print(f'  {i:>3}/{len(todo)}  {q}  {run[q]["secs"]:>5.1f}s', flush=True)
    except Exception as e:
        run[q] = {'hyp': '', 'model': MODEL,
                  'error': f'{type(e).__name__}: {e}'[:180],
                  'secs': round(time.time() - t, 1)}
        print(f'  {i:>3}/{len(todo)}  {q}  FAILED', flush=True)
    json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if time.time() - T0 > BUDGET:
        print(f'\n-- {BUDGET:.0f}s budget hit after {i}; checkpoint saved --',
              flush=True)
        break

rows = []
for q in run:
    if not run[q].get('hyp') or q not in master:
        continue
    ref, hyp = full_reference(q), run[q]['hyp']
    rw, hw = W(ref), W(hyp)
    if not rw:
        continue
    rows.append({'id': q, 'model': 'dots.ocr',
                 'visual_type': master[q]['visual_type'],
                 'recall': sum((Counter(rw) & Counter(hw)).values()) / len(rw)
                           if hw else 0.0,
                 'f1': token_f1(ref, hyp), 'cer': cer(ref, hyp),
                 'wer': wer(ref, hyp), 'bleu': bleu(ref, hyp)})


def mean(rs, k):
    v = [r[k] for r in rs if r[k] is not None]
    return sum(v) / len(v) if v else float('nan')


print(f'\n{"system":<36}{"n":>4}{"recall":>9}{"F1":>8}{"CER":>8}{"WER":>8}{"BLEU":>8}')
print('-' * 81)
if rows:
    print(f'{"dots.ocr (OCR specialist, local)":<36}{len(rows):>4}'
          f'{mean(rows,"recall")*100:>8.1f}%{mean(rows,"f1"):>8.1f}'
          f'{mean(rows,"cer"):>8.1f}{mean(rows,"wer"):>8.1f}{mean(rows,"bleu"):>8.1f}')
ids = {r['id'] for r in rows}
for f, lbl in (('vmmu_ocr_scores.json', 'Tesseract ben+eng'),
               ('vlm_ocr_scores.json', 'gemini-3.1-flash-lite'),
               ('qwen3vl_ocr_scores.json', 'Qwen3-VL-8B (n=10 only)')):
    try:
        sub = [r for r in json.load(open(os.path.join(ROOT, f),
                                         encoding='utf-8')) if r['id'] in ids]
    except Exception:
        continue
    if not sub:
        continue
    print(f'{lbl + ", same figures":<36}{len(sub):>4}{mean(sub,"recall")*100:>8.1f}%'
          f'{mean(sub,"f1"):>8.1f}{mean(sub,"cer"):>8.1f}{mean(sub,"wer"):>8.1f}'
          f'{mean(sub,"bleu"):>8.1f}')

json.dump(rows, open(os.path.join(ROOT, 'dots_ocr_scores.json'), 'w',
                     encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\nwrote dots_ocr_run.json, dots_ocr_scores.json')
