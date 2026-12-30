"""confidence_d2.py — T-006 clean two-stage confidence on format D.

Stage 1 is NOT re-asked: the answer letter comes from the plain D run stored in
eval/qwen3.5-4b-hauhaucs_t001.json (formats.D.pred) for the same 200 items.
Stage 2 sends the same format-D page image plus one line naming the model's own
stage-1 letter and asks only for a confidence percentage 0-100, with no new
letter. If the reply still contains a letter, it is recorded but the stage-1
letter stays the prediction.

Same server (127.0.0.1:8085), same flags, temp 0, max_tokens 32, thinking off.
Checkpoints every item to eval/qwen3.5-4b-hauhaucs_t001_confD2.json and skips
ids already stored on re-run (resumable). Never imputes a confidence.

Usage: py -X utf8 eval/confidence_d2.py [budget_seconds]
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
STORE = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001_confD2.json')
MAXTOK = 32
TIMEOUT = 180
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 1e9
T0 = time.time()

BN = {'A': 'ক', 'B': 'খ', 'C': 'গ', 'D': 'ঘ'}
BN_DIGITS = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')


def prompt_for(letter):
    return (
        'আপনার আগের উত্তর ছিল {%s}। এই একই প্রশ্ন ও ছবিতে আপনার সেই উত্তরের '
        'আস্থার শতকরা হার ০ থেকে ১০০ এর মধ্যে শুধু একটি সংখ্যায় লিখুন। '
        'নতুন করে উত্তর লিখবেন না, ব্যাখ্যা নয়।' % BN[letter]
    )


def parse_conf(text):
    """Return an integer confidence 0..100, or None. Never guesses."""
    if text is None:
        return None
    s = str(text).strip().translate(BN_DIGITS)
    if not s:
        return None
    for pat in (r'(\d{1,3})\s*%', r'\{\s*[কখগঘABCD]\s*\}\s*(\d{1,3})\b',
                r'([কখগঘABCD])\s*[,\-–—:]?\s*(\d{1,3})\b', r'(?<!\d)(\d{1,3})(?!\d)'):
        m = re.search(pat, s)
        if m:
            v = int(m.group(2) if pat == r'([কখগঘABCD])\s*[,\-–—:]?\s*(\d{1,3})\b'
                        else m.group(1))
            if 0 <= v <= 100:
                return v
    return None


def parse_letter(text):
    """Letter present in the stage-2 reply, if any (for disagreement count)."""
    if not text:
        return None
    s = str(text).strip()
    m = re.search(r'\{\s*([কখগঘABCD])\s*\}', s)
    if m:
        c = extract('{%s}' % m.group(1))[0]
        if c:
            return c
    return extract(s)[0]


def ask(qid, letter):
    p = os.path.join(ROOT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as fh:
        b64 = base64.b64encode(fh.read()).decode('ascii')
    body = json.dumps({
        'model': MODEL,
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url',
             'image_url': {'url': 'data:image/png;base64,' + b64}},
            {'type': 'text', 'text': prompt_for(letter)},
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
    print('ids %d  done %d' % (len(ref), len(store)), flush=True)
    for qid, item in ref.items():
        if qid in store:
            continue
        if time.time() - T0 > BUDGET:
            print('-- budget reached, checkpoint saved --', flush=True)
            break
        d = item['formats']['D']
        letter = d.get('pred')
        t = time.time()
        if letter is None:
            store[qid] = {'pred': None, 'conf': None, 'gt': item['gt'],
                          'stage2_letter': None, 'raw': '',
                          'secs': 0.0, 'skipped': 'no stage-1 letter'}
            json.dump(store, open(STORE, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            print('  %s SKIP no stage-1 letter' % qid, flush=True)
            continue
        try:
            txt, ct, fin = ask(qid, letter)
            err = None
        except Exception as e:
            txt, ct, fin = '', 0, 'error:%s' % type(e).__name__
            err = '%s: %s' % (type(e).__name__, str(e)[:160])
        conf = parse_conf(txt)
        s2 = parse_letter(txt)
        rec = {'pred': letter, 'conf': conf, 'gt': item['gt'],
               'stage2_letter': s2, 'raw': txt[:1000], 'ct': ct,
               'finish': fin, 'secs': round(time.time() - t, 2)}
        if err:
            rec['error'] = err
        if conf is None:
            rec['unparsed_conf'] = True
        store[qid] = rec
        json.dump(store, open(STORE, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print('  %s gt=%s pred=%s conf=%s s2=%s %s' %
              (qid, item['gt'], letter, conf, s2, ('ERR ' + err) if err else ''),
              flush=True)
    print('saved %s (%d items)' % (STORE, len(store)), flush=True)


if __name__ == '__main__':
    main()
