"""Gemini 3.1 Flash Lite, page input, on the CURRENT T-001 integrated_mm renders.

Same model, prompt and call shape as ocr/vlm_ocr.py (the runner that produced
the page row). Writes a NEW run file and checkpoints every item.
"""
import base64, io, json, os, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper')
from secrets_loader import key as _k
import google.genai as genai
from google.genai import types as gtypes

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
MODEL = 'gemini-3.1-flash-lite-preview'
RUN = os.path.join(OUT, 'gemini-3.1-flash-lite_page_t001_run.json')
PROMPT = """This is an image of a Bangladeshi textbook question. Transcribe EVERY
piece of text you can see in the image, exactly as printed.

Include: the question text, the four answer options and their ক/খ/গ/ঘ labels, and
every label inside the figure or diagram. Keep the reading order.

Do not translate, do not explain, do not add words that are not printed. Do not
answer the question. Output only the transcription."""

client = genai.Client(api_key=_k('Google AI Studio General'),
                      http_options=gtypes.HttpOptions(timeout=120000))
page_ref = json.load(open(os.path.join(OUT, 'ocr_page_reference.json'),
                          encoding='utf-8'))
ids = sorted(page_ref)
run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
T0 = time.time()
print('ids', len(ids), 'done', len([q for q in ids if run.get(q, {}).get('hyp')]),
      flush=True)


def transcribe(qid):
    p = os.path.join(ROOT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    resp = client.models.generate_content(
        model=MODEL,
        contents=[{'role': 'user', 'parts': [
            {'inline_data': {'mime_type': 'image/png', 'data': b64}},
            {'text': PROMPT},
        ]}],
    )
    return (resp.text or '').strip()


for qid in ids:
    if time.time() - T0 > BUDGET:
        print('-- budget hit --', flush=True)
        break
    if run.get(qid, {}).get('hyp'):
        continue
    t = time.time()
    err = None
    hyp = ''
    for attempt in range(4):
        try:
            hyp = transcribe(qid)
            err = None
            break
        except Exception as e:
            err = f'{type(e).__name__}: {e}'[:200]
            msg = err
            if '429' in msg or 'RESOURCE_EXHAUSTED' in msg or '503' in msg or 'UNAVAILABLE' in msg:
                time.sleep(20 * (attempt + 1))
                continue
            break
    run[qid] = {'hyp': hyp, 'model': MODEL, 'secs': round(time.time() - t, 1)}
    if err:
        run[qid]['error'] = err
    json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n = len([q for q in ids if run.get(q, {}).get('hyp')])
    print('  %s  done=%d  %s  %s' % (qid, n, run[qid]['secs'], (err or '')[:60]),
          flush=True)
    time.sleep(1.5)

print('wrote', RUN, 'items', len(run),
      'with hyp', len([q for q in ids if run.get(q, {}).get('hyp')]))
