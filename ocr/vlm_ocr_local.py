import io, json, os, sys, time, urllib.request

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import cer as cer_seq, cer_bag, token_f1, bleu, words as W

MODEL = os.environ.get('VLM_MODEL', 'qwen3.5-4b-hauhaucs')
OUT_NAME = os.environ.get('VLM_OUT', MODEL)
OUT = os.path.join(ROOT, 'ocr', '%s_ocr.json' % OUT_NAME)
SUB = os.path.join(ROOT, 'ocr', 'ocr_subset.json')
URL = 'http://127.0.0.1:%s/v1/chat/completions' % os.environ.get('VLM_PORT', '8085')
THINKING = os.environ.get('VLM_THINKING', 'off') == 'on'
PROMPT = ('Transcribe all text visible in this image. '
          'Output only the transcribed text, nothing else.')
BUDGET = float(os.environ.get('OCR_BUDGET', '1500'))
MAXTOK = int(os.environ.get('OCR_MAXTOK', '2000'))
TIMEOUT = 400

# Basis selection. The project's PRIMARY basis is 'all' = every figure carrying a
# reference (n=136), which is the input-matched, VMMU-respecting sample.
# 'clean' = verified-clean only (n=126), which is a ROBUSTNESS CHECK: OCR_RESULTS.md
# records that restricting this way moves recall by ~1 point and leaves every ranking
# intact. Do not promote 126 to the headline basis.
BASIS = os.environ.get('OCR_BASIS', 'all')
_bad = ('unreadable', 'missing-ref', 'exclude')

if BASIS == 'clean':
    rows = [r for r in json.load(open(SUB, encoding='utf-8'))
            if r.get('reference') and r.get('verdict') not in _bad]
else:
    rows = [r for r in json.load(open(SUB, encoding='utf-8')) if r.get('reference')]

print('%d scoreable figures (basis=%s)' % (len(rows), BASIS), flush=True)
print('model=%s out=%s thinking=%s maxtok=%d budget=%.0f' % (MODEL, OUT, THINKING, MAXTOK, BUDGET), flush=True)

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
# drop poisoned entries: empty hyp from a length-stop must retry, never skip
poisoned = [k for k, v in run.items() if not str(v.get('hyp') or '').strip()]
for k in poisoned:
    del run[k]
if poisoned:
    print('dropped %d poisoned empty entries (will retry): %s' % (len(poisoned), poisoned[:5]), flush=True)
    json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
todo = [r for r in rows if r['id'] not in run]

# Shard across parallel workers. "VLM_SHARD=0/2" takes every second item, so
# two workers cover the set without racing on the same output file. Merge the
# shards afterwards.
_sh = os.environ.get('VLM_SHARD', '')
if _sh:
    _i, _n = (int(x) for x in _sh.split('/'))
    todo = todo[_i::_n]
    print('shard %d of %d' % (_i, _n), flush=True)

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
        'chat_template_kwargs': {'enable_thinking': THINKING}}).encode()
    t = time.time()
    try:
        req = urllib.request.Request(URL, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            j = json.load(resp)
        m = j['choices'][0]['message']
        hyp = (m.get('content') or '').strip()
        u = j.get('usage') or {}
        fin = j['choices'][0].get('finish_reason')
        if not hyp:
            print('  EMPTY %s: ct=%s finish=%s %.1fs -- not checkpointing, will retry'
                  % (r['id'], u.get('completion_tokens'), fin, time.time() - t), flush=True)
            continue
        run[r['id']] = {'hyp': hyp, 'ct': u.get('completion_tokens') or 0,
                        'finish': fin,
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