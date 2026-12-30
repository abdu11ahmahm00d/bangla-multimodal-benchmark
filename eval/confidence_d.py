"""confidence_d.py — T-006 verbalized confidence on format D (integrated-MM).

For each of the same 200 items as eval/qwen3.5-4b-hauhaucs_t001.json, send the
D page to the local llama.cpp server on 127.0.0.1:8085 with a prompt that asks
for the answer letter and a confidence percentage on one line, e.g. "{ক} 72".
Parses both, checkpoints every item to
eval/qwen3.5-4b-hauhaucs_t001_confD.json, and is resumable: re-running skips
ids already stored. temp 0, max_tokens 64, thinking off.

No value is imputed. An item whose reply does not parse gets
pred=None and/or conf=None plus the raw text and an 'unparsed' marker.

Usage: py -X utf8 eval/confidence_d.py [budget_seconds]
"""
import base64, io, json, os, re, sys, time
import urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_answer import extract

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval')
PORT = os.environ.get('VLM_PORT', '8085')
URL = 'http://127.0.0.1:%s/v1/chat/completions' % PORT
MODEL = os.environ.get('VLM_MODEL', 'qwen3.5-4b-hauhaucs')
RUN = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001.json')
STORE = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001_confD.json')
MAXTOK = 64
TIMEOUT = 180
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
T0 = time.time()

PROMPT = (
    'চিত্রসহ বহুনির্বাচনি প্রশ্ন। শুধু উত্তরের অক্ষর এবং আপনার আস্থার শতকরা হার '
    'একই লাইনে লিখুন, যেমন: {ক} 72। কোনো ব্যাখ্যা নয়।'
)

_CONF_PATTERNS = [
    r'(\d{1,3})\s*%',
    r'\{\s*[কখগঘABCD]\s*\}\s*(\d{1,3})\b',
    r'([কখগঘABCD])\s*[,\-–—:]?\s*(\d{1,3})\b',
]


def parse_conf(text):
    """Return an integer confidence 0..100, or None. Never guesses."""
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None
    for pat in _CONF_PATTERNS:
        m = re.search(pat, s)
        if m:
            v = int(m.group(1) if pat != _CONF_PATTERNS[2] else m.group(2))
            if 0 <= v <= 100:
                return v
    return None


def parse_letter(text):
    """extract_answer path on the reply; if it has a trailing confidence
    token (e.g. '{গ} 33'), also try extract() on the part before the number."""
    pred, method = extract(text)
    if pred is not None:
        return pred, method
    if text:
        s = str(text).strip()
        m = re.match(r'^(.*?[\}\)\]])\s*[\d০-৯]+\s*%?\s*$', s)
        if m:
            return extract(m.group(1))
    return None, None


def ask(qid):
    p = os.path.join(ROOT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as fh:
        b64 = base64.b64encode(fh.read()).decode('ascii')
    body = json.dumps({
        'model': MODEL,
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url',
             'image_url': {'url': 'data:image/png;base64,' + b64}},
            {'type': 'text', 'text': PROMPT},
        ]}],
        'temperature': 0.0, 'max_tokens': MAXTOK, 'stream': False,
        'chat_template_kwargs': {'enable_thinking': False},
    }).encode('utf-8')
    req = urllib.request.Request(URL, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    ch = data['choices'][0]
    msg = ch['message']
    txt = (msg.get('content') or '').strip()
    fin = ch.get('finish_reason')
    ct = data.get('usage', {}).get('completion_tokens', 0)
    return txt, ct, fin


def main():
    ref = json.load(open(RUN, encoding='utf-8'))
    store = json.load(open(STORE, encoding='utf-8')) if os.path.exists(STORE) else {}
    # Re-derive a missing letter from the stored raw reply (no imputation).
    for qid, rec in store.items():
        if rec.get('pred') is None and rec.get('raw'):
            p, _ = parse_letter(rec['raw'])
            if p is not None:
                rec['pred'] = p
                rec.pop('unparsed_letter', None)
    json.dump(store, open(STORE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ids %d  done %d' % (len(ref), len(store)), flush=True)
    for qid, item in ref.items():
        if qid in store:
            continue
        if time.time() - T0 > BUDGET:
            print('-- budget reached, checkpoint saved --', flush=True)
            break
        t = time.time()
        try:
            txt, ct, fin = ask(qid)
            err = None
        except Exception as e:
            txt, ct, fin = '', 0, 'error:%s' % type(e).__name__
            err = '%s: %s' % (type(e).__name__, str(e)[:160])
        pred, method = parse_letter(txt)
        conf = parse_conf(txt)
        rec = {'pred': pred, 'conf': conf, 'gt': item['gt'],
               'raw': txt[:1000], 'ct': ct, 'finish': fin,
               'secs': round(time.time() - t, 2)}
        if err:
            rec['error'] = err
        if pred is None:
            rec['unparsed_letter'] = True
        if conf is None:
            rec['unparsed_conf'] = True
        store[qid] = rec
        json.dump(store, open(STORE, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print('  %s gt=%s pred=%s conf=%s %s' %
              (qid, item['gt'], pred, conf, ('ERR ' + err) if err else ''),
              flush=True)
    print('saved %s (%d items)' % (STORE, len(store)), flush=True)


if __name__ == '__main__':
    main()
