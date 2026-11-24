import base64
import json
import mimetypes
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCR = os.path.join(ROOT, 'ocr')
sys.path.insert(0, OCR)

from metrics import normalise, score_one, aggregate, words as W
from textnorm import strip_markup
from paths import resolve_image

MODEL = 'qwen3.5-4b-hauhaucs'
URL = 'http://127.0.0.1:8085/v1/chat/completions'
OUT = os.path.join(OCR, 'qwen3.5-4b-hauhaucs_ocr.json')
PROMPT = 'Transcribe all text visible in this image. Output only the transcribed text, nothing else.'

sub = json.load(open(os.path.join(OCR, 'ocr_subset.json'), encoding='utf-8'))
rows = [r for r in sub if r.get('reference')]
FIG = {r['id']: r['reference'] for r in rows}
PAGE = json.load(open(os.path.join(OCR, 'ocr_page_reference.json'), encoding='utf-8'))
assert FIG and PAGE

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}

for r in rows:
    if r['id'] in run:
        continue
    img = resolve_image(r)
    if not os.path.exists(img):
        print('MISS', r['id'])
        continue
    with open(img, 'rb') as fh:
        b64 = base64.b64encode(fh.read()).decode()
    mime = mimetypes.guess_type(img)[0] or 'image/png'
    body = json.dumps({
        'model': MODEL,
        'temperature': 0,
        'max_tokens': 2000,
        'stream': False,
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}},
            {'type': 'text', 'text': PROMPT}]}],
        'chat_template_kwargs': {'enable_thinking': False},
    }).encode()
    try:
        req = urllib.request.Request(URL, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=400) as resp:
            hyp = (json.load(resp)['choices'][0]['message'].get('content') or '').strip()
    except Exception as exc:
        print('FAIL', r['id'], type(exc).__name__)
        continue
    run[r['id']] = {'hyp': hyp}
    json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%3d %s %d chars' % (len(run), r['id'], len(hyp)))


def score(ref):
    ones, rec = [], []
    for qid, v in run.items():
        hyp = str(v.get('hyp') or '')
        if qid not in ref or not hyp.strip():
            continue
        ones.append(score_one(ref[qid], strip_markup(hyp)))
        a = set(W(normalise(ref[qid])))
        b = set(W(normalise(strip_markup(hyp))))
        if a:
            rec.append(len(a & b) / len(a))
    if not ones:
        return {'n': 0, 'recall': 0, 'f1': 0, 'cer_seq': 0, 'cer': 0, 'wer': 0, 'bleu': 0, 'anls_w': 0, 'anls_c': 0}
    s = aggregate(ones)
    s['recall'] = sum(rec) / len(rec) * 100 if rec else 0
    return s


for title, ref in (('A. FIGURE-ONLY REFERENCE', FIG), ('B. FULL-PAGE REFERENCE', PAGE)):
    s = score(ref)
    print()
    print(title)
    print('%-24s %4s %7s %7s %8s %7s %7s %7s %7s %7s' % (
        'system', 'n', 'recall', 'F1', 'CER-seq', 'bagCER', 'WER', 'BLEU', 'ANLS-W', 'ANLS-C'))
    print('%-24s %4d %7.1f %7.1f %8.1f %7.1f %7.1f %7.1f %7.1f %7.1f' % (
        MODEL[:24], s['n'], s['recall'], s['f1'], s['cer_seq'], s['cer'],
        s['wer'], s['bleu'], s['anls_w'], s['anls_c']))
