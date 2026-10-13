import base64, json, os, sys, io, time, urllib.request
sys.path.insert(0, os.getcwd()); sys.path.insert(0, 'ocr')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from ovis_post import clean
from metrics import (normalise, words as W, token_f1, cer, cer_bag, wer, bleu,
                     anls, classify_hypothesis)
from collections import Counter, defaultdict
import random

PORT = 8084
OUT = 'ocr/ovisocr2_run.json'
PROMPT = ('Transcribe all text visible in this image. Output only the transcribed text, '
          'one text item per line. No markup, no image tags, no headings.')
SAMPLE_N = 48
MAXTOK = 1024

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
figs = {i: r['reference'] for i, r in sub.items() if r.get('reference') and i in master}

def full_reference(q):
    r = master[q]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd'] + [figs[q]]
    return '\n'.join(p for p in parts if p and p.strip())

def ask(img):
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    mime = 'image/png' if img.lower().endswith('.png') else 'image/jpeg'
    body = json.dumps({'model': 'local', 'messages': [{'role': 'user', 'content': [
        {'type': 'text', 'text': PROMPT},
        {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}}]}],
        'max_tokens': MAXTOK, 'temperature': 0}).encode()
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=body, headers={'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    ch = r['choices'][0]
    return (ch['message']['content'] or ''), r['usage']['completion_tokens'], ch.get('finish_reason')

# stratified sample by visual_type, proportional, floor 3
byt = defaultdict(list)
for q in figs:
    byt[master[q]['visual_type']].append(q)
random.seed(20261006)
sample = []
tot = len(figs)
for t in sorted(byt, key=lambda x: -len(byt[x])):
    n = max(3, round(SAMPLE_N * len(byt[t]) / tot))
    n = min(n, len(byt[t]))
    sample += random.sample(byt[t], n)
sample = sorted(sample)

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
print('sample %d of %d, %d already done\n' % (len(sample), len(figs), len(run)), flush=True)
T0 = time.time()
for i, q in enumerate(sample, 1):
    if q in run and run[q].get('hyp_clean') is not None:
        continue
    t0 = time.time()
    try:
        raw, tok, fin = ask(master[q]['img'])
        run[q] = {'raw': raw, 'tokens': tok, 'finish': fin,
                  'hyp_clean': normalise(clean(raw)),
                  'secs': round(time.time() - t0, 1)}
    except Exception as e:
        run[q] = {'hyp_clean': '', 'error': '%s: %s' % (type(e).__name__, str(e)[:100]),
                  'secs': round(time.time() - t0, 1)}
    if i % 8 == 0:
        json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %3d/%3d  %.1fs elapsed' % (i, len(sample), time.time() - T0), flush=True)
json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

ids = sorted(run)
scored, bytype = [], defaultdict(list)
for q in ids:
    r, h = full_reference(q), run[q].get('hyp_clean', '')
    rw = W(r)
    if not rw:
        continue
    s = {'recall': 100 * sum((Counter(rw) & Counter(W(h))).values()) / len(rw),
         'f1': token_f1(r, h), 'cer_seq': cer(r, h), 'cer_bag': cer_bag(r, h),
         'wer': wer(r, h), 'bleu': bleu(r, h), 'anls_w': anls(r, h, 'word'),
         'anls_c': anls(r, h, 'char'), 'degen': classify_hypothesis(run[q].get('raw', ''))}
    scored.append(s)
    bytype[master[q]['visual_type']].append(s)
k = lambda m: sum(x[m] for x in scored) / len(scored)
dg = Counter(x['degen'] for x in scored)
print('\novisocr2 n=%d  recall %5.1f  F1 %5.1f  CERseq %5.1f  CERbag %5.1f  WER %5.1f'
      '  BLEU %5.1f  ANLS-W %5.1f  ANLS-C %5.1f' % (
          len(scored), k('recall'), k('f1'), k('cer_seq'), k('cer_bag'), k('wer'),
          k('bleu'), k('anls_w'), k('anls_c')))
print('degenerate output: %d ok, %d empty, %d runaway  (%.0f%% degenerate)' % (
    dg['ok'], dg['empty'], dg['runaway'], 100 * (len(scored) - dg['ok']) / len(scored)))
print('\nby visual_type:')
for t in sorted(bytype, key=lambda x: -len(bytype[x])):
    v = bytype[t]
    print('  %-10s n=%2d  recall %5.1f  CERbag %5.1f  degenerate %d/%d' % (
        t, len(v), sum(x['recall'] for x in v) / len(v),
        sum(x['cer_bag'] for x in v) / len(v),
        sum(1 for x in v if x['degen'] != 'ok'), len(v)))