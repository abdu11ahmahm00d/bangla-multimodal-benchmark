import io, json, os, sys, time, urllib.request

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import cer as cer_seq, cer_bag, token_f1, bleu, words as W

OUT = os.path.join(ROOT, 'ocr', 'qwen3vl-4b-thinking_ocr.json')
SUB = os.path.join(ROOT, 'ocr', 'ocr_subset.json')
URL = 'http://127.0.0.1:8085/v1/chat/completions'
MODEL = 'qwen3vl-4b-thinking'
PROMPT = ('Transcribe all text visible in this image. '
          'Output only the transcribed text, nothing else.')
BUDGET = float(os.environ.get('OCR_BUDGET', '300'))
MAXTOK = int(os.environ.get('OCR_MAXTOK', '4096'))
TIMEOUT = 400

rows = [r for r in json.load(open(SUB, encoding='utf-8'))
        if r.get('reference') and r.get('reference_checked') not in ('unreadable', 'missing-ref')]
print('%d scoreable figures' % len(rows), flush=True)

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
todo = [r for r in rows if r['id'] not in run]
print('%d already done, %d to go' % (len(run), len(todo)), flush=True)
T0 = time.time()

import base64, mimetypes
for i, r in enumerate(todo, 1):
    if not os.path.exists(r['img']):
        run[r['id']] = {'hyp': '', 'err': 'missing image'}; continue
    mime = mimetypes.guess_type(r['img'])[0] or 'image/png'
    with open(r['img'], 'rb') as fh:
        b64 = base64.b64encode(fh.read()).decode()
    body = json.dumps({'model': MODEL, 'temperature': 0.0,
        'max_tokens': MAXTOK, 'stream': False,
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}},
            {'type': 'text', 'text': PROMPT}]}],
        'chat_template_kwargs': {'enable_thinking': True}}).encode()
    t = time.time()
    try:
        req = urllib.request.Request(URL, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            j = json.load(resp)
        m = j['choices'][0]['message']
        hyp = (m.get('content') or '').strip()
        u = j.get('usage') or {}
        run[r['id']] = {'hyp': hyp, 'ct': u.get('completion_tokens') or 0,
                        'finish': j['choices'][0].get('finish_reason'),
                        'secs': round(time.time() - t, 1)}
    except Exception as e:
        # Never persist a failure: a dead server would otherwise poison every
        # figure it touches and they would never be retried.
        print('  FAIL %s: %s' % (r['id'], type(e).__name__), flush=True)
        continue
    if True:
        print('  %d/%d  %s  %ss  ct=%s' % (i, len(todo), r['id'],
              run[r['id']].get('secs'), run[r['id']].get('ct')), flush=True)
        json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if time.time() - T0 > BUDGET:
        print('budget reached at %d figures' % i, flush=True); break

json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ok = [v for v in run.values() if not v.get('err')]
print('\ndone %d/%d, evaluated next' % (len(run), len(rows)), flush=True)