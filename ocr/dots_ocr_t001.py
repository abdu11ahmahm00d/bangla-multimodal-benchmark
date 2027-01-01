"""
dots_ocr_t001.py - dots.ocr on the T-001 page renders (136 page rows)

dots.ocr (rednote-hilab) is a 3B OCR-specialised VLM. Q4_K_M weights plus the
Q8_0 vision projector, served through llama.cpp CUDA on :8083.

Same 136 page renders (formats/integrated_mm/<qid>.png) as the other page rows
in ocr/PAGE_ROWS_T001.md, so it joins the same page table. Scoring is done by
ocr/score_dots_page_t001.py, not here.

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

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
PROJECT = r'C:\Users\YourName\Documents\3rd_paper'
URL = 'http://127.0.0.1:8083/v1/chat/completions'
RUN = os.path.join(ROOT, 'dots_ocr_page_t001_run.json')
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

print(f'\nwrote {RUN}', flush=True)
