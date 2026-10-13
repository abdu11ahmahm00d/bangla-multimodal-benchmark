import base64, json, os, sys, io, time, urllib.request
sys.path.insert(0, os.getcwd())
sys.path.insert(0, 'ocr')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from ovis_post import clean
from metrics import normalise, words as W, token_f1, cer, cer_bag, wer, bleu, anls, classify_hypothesis
from collections import Counter

PORT = 8084
OUT = 'ocr/ovisocr2_run.json'
BUDGET = float(os.environ.get('OVIS_BUDGET', '200'))
PROMPT = ('Use OCR mode to extract the text from the image.')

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
        'max_tokens': 3072, 'temperature': 0}).encode()
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=body, headers={'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=600).read())
    ch = r['choices'][0]
    return (ch['message']['content'] or ''), r['usage']['completion_tokens'], ch.get('finish_reason')

run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
sample = sorted(figs)
todo = [q for q in sample if not run.get(q, {}).get('hyp_clean')]
print('%d figures, %d done, %d this batch, budget %.0fs\n' % (
    len(sample), len(run), len(todo), BUDGET), flush=True)
T0 = time.time()

for i, q in enumerate(todo, 1):
    img = master[q]['img']
    t0 = time.time()
    try:
        raw, tok, fin = ask(img)
        rec = {'raw': raw, 'tokens': tok, 'finish': fin,
               'hyp_clean': normalise(clean(raw)), 'secs': round(time.time() - t0, 1)}
    except Exception as e:
        rec = {'hyp_clean': '', 'error': '%s: %s' % (type(e).__name__, str(e)[:120]),
               'secs': round(time.time() - t0, 1)}
    run[q] = rec
    if i % 10 == 0 or i == len(todo):
        json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if i % 10 == 0 or i == len(todo):
        print('  %3d/%3d  %s  %.1fs' % (i, len(todo), q, rec.get('secs', 0)), flush=True)
    if time.time() - T0 > BUDGET:
        print('-- budget reached after %d figures; checkpoint saved --' % i, flush=True)
        break

json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# score what is done, on the same footing as dots/tesseract
ids = sorted(run)
scored = []
for q in ids:
    r, h = full_reference(q), run[q].get('hyp_clean', '')
    rw = W(r)
    if not rw:
        continue
    scored.append({'recall': 100 * sum((Counter(rw) & Counter(W(h))).values()) / len(rw),
                   'f1': token_f1(r, h), 'cer_seq': cer(r, h), 'cer_bag': cer_bag(r, h),
                   'wer': wer(r, h), 'bleu': bleu(r, h),
                   'anls_w': anls(r, h, 'word'), 'anls_c': anls(r, h, 'char'),
                   'degen': classify_hypothesis(run[q].get('raw', ''))})
if scored:
    k = lambda m: sum(x[m] for x in scored) / len(scored)
    dg = Counter(x['degen'] for x in scored)
    print('\novisocr2 n=%d  recall %5.1f  F1 %5.1f  CERseq %5.1f  CERbag %5.1f'
          '  WER %5.1f  BLEU %5.1f  ANLS-W %5.1f  ANLS-C %5.1f  [ok %d empty %d runaway %d]' % (
              len(scored), k('recall'), k('f1'), k('cer_seq'), k('cer_bag'), k('wer'),
              k('bleu'), k('anls_w'), k('anls_c'), dg['ok'], dg['empty'], dg['runaway']))
print('wrote', OUT)