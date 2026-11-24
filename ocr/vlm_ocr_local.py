import io, json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import cer as cer_seq, cer_bag, token_f1, bleu, words as W
from paths import resolve_image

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
# 'clean' = verified-clean only (n=126), which is a ROBUSTNESS CHECK: it moves recall by
# ~1 point and leaves every ranking intact (BASELINE.md section 3). Never promote 126 to
# the headline basis.
BASIS = os.environ.get('OCR_BASIS', 'all')
_bad = ('unreadable', 'missing-ref', 'exclude')

# INPUT CONDITION. This is part of the result, not a convenience setting.
#   'figure' (default) = the bare source figure crop stored in ocr_subset.json['img']
#                        (~225-255 px wide).
#   'page'             = the Integrated-MM render (format D) in
#                        formats/integrated_mm/<id>.png (1000 px page: question +
#                        ka/kha/ga/gha options + figure). This is what dots.ocr,
#                        the page-Tesseract row and Gemini read.
# Runs on different inputs are NOT comparable. See BASELINE.md.
INPUT = os.environ.get('OCR_INPUT', 'figure')
IMG_ROOT = os.path.join(ROOT, 'formats', 'integrated_mm')
IMG_ROOT_EN = os.path.join(ROOT, 'formats_en', 'integrated_mm')
REFMODE = os.environ.get('OCR_REF', 'page')


def image_for(r):
    if INPUT == 'page':
        return os.path.join(IMG_ROOT, r['id'] + '.png')
    if INPUT == 'page_en':
        return os.path.join(IMG_ROOT_EN, r['id'] + '.png')
    return resolve_image(r)

if BASIS == 'clean':
    rows = [r for r in json.load(open(SUB, encoding='utf-8'))
            if r.get('reference') and r.get('verdict') not in _bad]
else:
    rows = [r for r in json.load(open(SUB, encoding='utf-8')) if r.get('reference')]

print('%d scoreable figures (basis=%s)' % (len(rows), BASIS), flush=True)
print('model=%s out=%s thinking=%s maxtok=%d budget=%.0f'
      % (MODEL, OUT, THINKING, MAXTOK, BUDGET), flush=True)
print('input=%s  (figure=source crop, page=Integrated-MM render, '
      'page_en=English Integrated-MM render)' % INPUT, flush=True)
if INPUT != REFMODE:
    print('WARNING: input=%s but the scorer reference is OCR_REF=%s. A %s-input run '
          'scored against the %s reference is penalised for text it never saw or never '
          'had to read. Set OCR_REF=%s when scoring, or use the same condition. '
          'See BASELINE.md section 5.' % (INPUT, REFMODE, INPUT, REFMODE, INPUT),
          flush=True)
json.dump({'model': MODEL, 'out': OUT_NAME, 'input': INPUT, 'prompt': PROMPT,
           'max_tokens': MAXTOK, 'thinking': THINKING, 'basis': BASIS,
           'scorer_reference': REFMODE, 'n_scoreable': len(rows),
           'started': time.strftime('%Y-%m-%d %H:%M:%S'),
           'note': 'input condition is part of the result; do not compare across inputs'},
          open(os.path.join(ROOT, 'ocr', '%s_runmeta.json' % OUT_NAME), 'w',
               encoding='utf-8'), ensure_ascii=False, indent=1)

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
    img = image_for(r)
    if not os.path.exists(img):
        run[r['id']] = {'hyp': '', 'err': 'missing image: %s' % img}; continue
    mime = mimetypes.guess_type(img)[0] or 'image/png'
    with open(img, 'rb') as fh:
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