"""
reference_pass2.py - independent second transcription of every figure

The reference was produced by one Gemini pass, 135 of 155 figures by
gemini-3.1-flash-lite-preview after gemini-2.5-flash hit a quota limit, and only
5 figures were ever checked by eye. VMMU had a native speaker verify all 210.

Trying to verify the reference by comparing it with Tesseract does not work and
was tried: Tesseract reads 42% of Bangla words, so low agreement is the normal
case whether or not the reference is correct. Two different questions.

So the reference needs an independent transcription, not a worse reader. This
runs a second pass with a deliberately different prompt, and then agreement
between the two passes bounds the reference's reliability. Both passes are
blind to each other, and neither is told anything about the question.
"""
import json, os, io, sys, time, base64

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper')
from secrets_loader import key as _k
import google.genai as genai

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
OUT = os.path.join(ROOT, 'reference_pass2.json')
MODEL = 'gemini-2.5-flash'

# Deliberately unlike the first pass. The first asked for a verbatim
# transcription and warned against guessing. This asks for an image-caption
# style reading with no such warning, so an error in one prompt is unlikely to
# reproduce in the other.
PROMPT = """Look at this textbook figure image. Write down every piece of text you
can see in it, exactly as printed. Include diagram labels, captions, axis titles,
table headers, table cell values, formulas, and any numbers or units. Read from
the top-left of the image and work your way down.

Do not add anything that is not printed in the image. Do not add explanations,
translations, or your own description.

Output only the text you found, one item per line."""

client = genai.Client(api_key=_k('Google AI Studio General'))

# Free-tier Gemini throttles hard. gemini-2.5-flash gave a 429 after 12 requests
# on the first attempt at this script, so requests are spaced and a 429 triggers
# backoff, then a change of model. Which model read a figure is recorded in the
# output, because a reference that is not single-model is noisier to compare.
MODELS = ['gemini-2.5-flash', 'gemini-flash-latest',
          'gemini-3.1-flash-lite-preview', 'gemini-3.5-flash', 'gemini-3.8-flash']
GAP = 1.2


def mime(path):
    ext = os.path.splitext(path)[1].lower()
    return {'.png': 'image/png', '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg', '.webp': 'image/webp'}.get(ext, 'image/png')


def transcribe(path, model):
    with open(path, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    resp = client.models.generate_content(
        model=model,
        contents=[{'role': 'user', 'parts': [
            {'inline_data': {'mime_type': mime(path), 'data': b64}},
            {'text': PROMPT},
        ]}],
    )
    return (resp.text or '').strip()


def transcribe_with_retry(path):
    """Try each model in turn, with backoff. A 429 backs off then moves on."""
    for mi, model in enumerate(MODELS):
        for attempt in range(2):
            try:
                return transcribe(path, model), model, None
            except Exception as e:
                msg = f'{type(e).__name__}: {e}'
                is_quota = '429' in msg or 'RESOURCE_EXHAUSTED' in msg
                if not (is_quota or attempt == 0):
                    return '', model, msg[:200]
                if is_quota:
                    import time as _t
                    _t.sleep(8 * (attempt + 1) * (mi + 1))
                    continue
                return '', model, msg[:200]
    return '', MODELS[-1], 'all models exhausted'


out = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
rows = json.load(open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))
todo = [r for r in rows if r.get('reference') and not out.get(r['id'], {}).get('ref2')]
print(f'{len(todo)} figures need a second transcription '
      f'({sum(1 for v in out.values() if v.get("ref2"))} already usable)')

import time
for i, r in enumerate(todo, 1):
    if not os.path.exists(r['img']):
        continue
    t = time.time()
    txt, model, err = transcribe_with_retry(r['img'])
    out[r['id']] = {'img': r['img'], 'model': model,
                    'ref2': txt, 'secs': round(time.time() - t, 1)}
    if err:
        out[r['id']]['error'] = err
    time.sleep(GAP)
    if i % 10 == 0 or i == len(todo):
        ok = sum(1 for v in out.values() if v.get('ref2'))
        print(f'  {i}/{len(todo)}   usable {ok}/{len(out)}', flush=True)
        json.dump(out, open(OUT, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)

json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ok = sum(1 for v in out.values() if v.get('ref2'))
print(f'usable {ok}/{len(out)} figures')
cnt = {}
for v in out.values():
    if v.get('ref2'):
        cnt[v['model']] = cnt.get(v['model'], 0) + 1
print('by model:', cnt)
