"""
pilot_format.py — four-format pilot with qwen3.5-4b via llama.cpp.

The question this answers: does the format a question arrives in change what a
general VLM can do with it? Everything else in the project is validation of the
dataset; this is the first run of the actual experiment.

Formats, per VMMU:
  A  text_only        question text, no image
  B  text_in_image    question and figure rendered into one image, figure below
  C  split_mm         question as text, figure as a separate image
  D  integrated_mm    question and figure in one image, text flowing round it

Formats B and D are pre-rendered PNGs for every question. C and A are built from
the JSON, so nothing needs rendering for those.

Reported per format: accuracy over all questions, the extraction rate, and
accuracy over the questions that actually parsed. The middle number is the one
that gets left out of papers and it is the one that distinguishes "cannot
reason about this" from "did not answer in a form we can read".
"""
import base64, io, json, os, random, sys, time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_answer import extract, score

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval')
PORT = os.environ.get('VLM_PORT', '8085')
URL = 'http://127.0.0.1:%s/v1/chat/completions' % PORT
MODEL = os.environ.get('VLM_MODEL', 'qwen3.5-4b-hauhaucs')
RUN_NAME = os.environ.get('VLM_RUN_NAME', MODEL)
# thinking off is the default for every model served here. It is set per
# model below where a template needs it explicitly.
THINKING = os.environ.get('VLM_THINKING', 'off') == 'on'
FORMATS = ('A', 'B', 'C', 'D')
SEED = int(os.environ.get('VLM_SEED', '20261005'))

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
# Not a token budget in the API-quota sense -- this runs offline. The cap exists
# because generation, not vision encoding, dominates wall clock here: prompt eval
# runs at ~166 tok/s (3.5s for 584 tokens) while completion crawls. Without a cap
# the model runs to 1024 tokens on a minority of items and returns nothing
# parseable. 256 leaves room for the brief explanation a model volunteers before
# its letter, and caps the runaway tail. Any item truncated at the cap is
# counted and reported, never silently scored.
MAXTOK = int(sys.argv[2]) if len(sys.argv) > 2 else 256
TIMEOUT = 180
BUDGET = float(sys.argv[3]) if len(sys.argv) > 3 else 210.0
T0 = time.time()

PROMPT = (
    'চিত্রসহ বহুনির্বাচনি প্রশ্ন। শুধু উত্তরের অক্ষরটি লিখুন, কোনো ব্যাখ্যা'
    ' নয়। আপনার উত্তর কোঁকড়া বন্ধনীতে লিখুন, যেমন: {ক}'
)

def sha(path):
    import hashlib
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]

def img_b64(path):
    with open(path, 'rb') as fh:
        return base64.b64encode(fh.read()).decode('ascii')

_GEN = None


def _gen():
    global _GEN
    if _GEN is None:
        import sys as _s
        _s.path.insert(0, ROOT)
        from secrets_loader import key
        from google import genai
        _GEN = genai.Client(api_key=key('Google AI Studio General'))
    return _GEN


def _ask_gemini(prompt_text, image_path=None, max_tokens=None):
    """Closed-model backend. Identical seed, sampling and rubric as the local
    runs, so results are paired against them question for question."""
    import mimetypes
    from google.genai import types as gt
    mt = max_tokens or MAXTOK
    parts = []
    if image_path and os.path.exists(image_path):
        with open(image_path, 'rb') as fh:
            mime = mimetypes.guess_type(image_path)[0] or 'image/png'
            parts.append(gt.Part.from_bytes(data=fh.read(), mime_type=mime))
    parts.append(gt.Part.from_text(text=prompt_text))
    cfg = gt.GenerateContentConfig(temperature=0, max_output_tokens=mt)
    if not THINKING:
        try:
            cfg.thinking_config = gt.ThinkingConfig(thinking_budget=0)
        except Exception:
            pass
    try:
        r = _gen().models.generate_content(
            model=MODEL, contents=[gt.Content(role='user', parts=parts)], config=cfg)
    except Exception as e:
        # RETURN THE MESSAGE, NOT THE WRAPPER CLASS. A Discarded 429 vs a
        # malformed prompt are different problems and look identical here.
        return '[ERROR %s]' % (str(e).split('{')[0].strip()[:120],), 0, False
    txt = ''
    try:
        txt = r.text or ''
    except Exception:
        try:
            txt = ''.join(pp.text or '' for pp in r.candidates[0].content.parts)
        except Exception:
            txt = ''
    u = getattr(r, 'usage_metadata', None)
    ct = int(getattr(u, 'candidates_token_count', 0) or 0) if u else 0
    return txt.strip(), ct, ct >= mt


def ask(prompt_text, image_path=None, max_tokens=None):
    content = [{'type': 'text', 'text': prompt_text}]
    if image_path:
        mt = 'image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
        content.append({'type': 'image_url',
                        'image_url': {'url': 'data:%s;base64,%s' % (mt, img_b64(image_path))}})
    body = json.dumps({
        'model': MODEL, 'messages': [{'role': 'user', 'content': content}],
        'temperature': 0.0, 'max_tokens': max_tokens or MAXTOK, 'stream': False,
        # qwen3.5 has thinking on by default. Left enabled it spends the whole
        # budget on reasoning_content and returns an EMPTY content field, so the
        # extractor sees nothing. Answer extraction must disable it.
        'chat_template_kwargs': {'enable_thinking': THINKING},
    }).encode('utf-8')
    req = urllib.request.Request(URL, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    ch = data['choices'][0]
    msg = ch['message']
    txt = msg.get('content') or ''
    think = msg.get('reasoning_content') or ''
    return ((txt if txt.strip() else think),
            data.get('usage', {}).get('completion_tokens', 0),
            ch.get('finish_reason'))

BACKEND = os.environ.get('VLM_BACKEND', 'local')
if BACKEND == 'gemini':
    ask = _ask_gemini
    print('backend: gemini (%s)' % MODEL)


def main():
    blob = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'master.json'),
                          encoding='utf-8'))
    master = blob['records']          # master.json wraps the list in a header
    fd = os.path.join(ROOT, 'formats')
    have = {r['id'] for r in master
            if os.path.exists(os.path.join(fd, 'integrated_mm', r['id'] + '.png'))
            and os.path.exists(os.path.join(fd, 'text_in_image_mm', r['id'] + '.png'))
            and r.get('img') and os.path.exists(r['img'])}
    pool = sorted(have)
    rng = random.Random(20261005)
    # Balanced sampling. The collection's answer key is skewed (B 36.4% /
    # D 10.8%), so an unstratified draw lets key frequency masquerade as a
    # format effect -- a model that avoids D scores well without reading
    # anything at all. Round-robin over (answer key x visual type) cells makes
    # both dimensions even: a quarter of the sample carries each key, and rare
    # visual types stay represented rather than being rounded off.
    rec = {r['id']: r for r in master}
    cells = {}
    for qid in pool:
        r = rec[qid]
        cells.setdefault((r['ground_truth'], r['visual_type']), []).append(qid)
    # Shuffle within each cell under the fixed seed. SORTING was the bug:
    # ids sort alphabetically, so the round-robin drained BGS, then Biology,
    # then Chemistry, and an interrupted run held zero Physics.
    _rng = random.Random(SEED)
    for key in cells:
        cells[key].sort()
        _rng.shuffle(cells[key])
    order = sorted(cells)
    cursor = dict.fromkeys(order, 0)
    sample = []
    while len(sample) < N:
        progressed = False
        for key in order:
            if len(sample) >= N:
                break
            lst = cells[key]
            if cursor[key] < len(lst):
                sample.append(lst[cursor[key]])
                cursor[key] += 1
                progressed = True
        if not progressed:
            break
    # NO sort() here. The round-robin order is the balanced order; sorting
    # it alphabetically is what made an interrupted run BGS+Biology only.
    from collections import Counter as _C
    _gtd = _C(rec[q]['ground_truth'] for q in sample)
    _vtd = _C(rec[q]['visual_type'] for q in sample)
    print('sampled %d: answer key %s' % (len(sample),
          dict((k, _gtd[k]) for k in 'ABCD')), flush=True)
    print('          visual types %s' % dict(_vtd), flush=True)
    rec = {r['id']: r for r in master}
    print('%d questions with all 4 formats; %d sampled, stratified by visual type'
          % (len(pool), len(sample)), flush=True)
    print('max_tokens=%d  budget=%.0fs  temp=0\n' % (MAXTOK, BUDGET), flush=True)

    RUN = os.path.join(OUT, RUN_NAME + '.json')
    run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}

    for qid in sample:
        if qid not in run:
            r = rec[qid]
            q, opts = r['question'], {k: r.get('option_' + k.lower(), '') for k in 'ABCD'}
            fC = r['img']        # already absolute in master.json
            per = {}
            body_txt = q + '\n' + '\n'.join('(%s) %s' % (k, opts[k]) for k in 'ABCD') + '\n'
            specs = {
                'A': (body_txt + PROMPT, None),
                'B': (PROMPT, os.path.join(fd, 'text_in_image_mm', qid + '.png')),
                'C': (body_txt + PROMPT, fC),
                'D': (PROMPT, os.path.join(fd, 'integrated_mm', qid + '.png')),
            }
            for f in FORMATS:
                try:
                    txt, ntok, fin = ask(specs[f][0], specs[f][1])
                except Exception as e:
                    per[f] = {'raw': '', 'pred': None, 'method': None, 'ct': 0,
                              'finish': 'error:%s' % type(e).__name__, 'secs': 0.0}
                else:
                    pred, method = extract(txt)
                    per[f] = {'raw': txt[:4000], 'pred': pred, 'method': method,
                              'ct': ntok, 'finish': fin}
                per[f]['secs'] = round(time.time() - T0, 1)
            run[qid] = {'gt': r['ground_truth'], 'subject': r['subject'],
                        'visual_type': r['visual_type'], 'formats': per}
            json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            got = ' '.join('%s=%s' % (f, run[qid]['formats'][f]['pred'] or '-') for f in FORMATS)
            print('  %s  gt=%s  %s' % (qid, r['ground_truth'], got), flush=True)
        if time.time() - T0 > BUDGET:
            print('\n-- budget reached, checkpoint saved --', flush=True)
            break

    print('\n' + '=' * 74)
    print('PILOT  n=%d  %s  temp=0  thinking=%s  max_tokens=%d' % (len(run), RUN_NAME, THINKING, MAXTOK))
    print('=' * 74)
    print('%-8s %8s %10s %12s %10s' % ('format', 'accuracy', 'extraction', 'acc|parsed', 'mean ct'))
    print('-' * 74)
    table = {}
    for f in FORMATS:
        done = [v for v in run.values() if f in v['formats']]
        pairs = [(v['formats'][f]['pred'], v['gt']) for v in done]
        s = score(pairs)
        ct = sum(v['formats'][f]['ct'] for v in done) / max(len(done), 1)
        table[f] = s
        print('%-8s %7.1f%% %9.1f%% %11.1f%% %10.0f'
              % (f, s['accuracy_all'], s['extraction_rate'],
                 s['accuracy_of_extracted'], ct))
    print('-' * 74)
    names = {'A': 'text only', 'B': 'text-in-image', 'C': 'split-MM', 'D': 'integrated-MM'}
    base = table['C']['accuracy_all']
    print('vs split-MM (C):')
    for f in FORMATS:
        print('  %-14s %+.1f points' % (names[f], table[f]['accuracy_all'] - base))
    caps = {}
    for f in FORMATS:
        for v in run.values():
            if v['formats'][f]['finish'] == 'length':
                caps.setdefault(f, 0)
                caps[f] += 1
    if caps:
        print('\nhit the token cap (thinking mode): %s' % caps)
    json.dump(table, open(os.path.join(OUT, RUN_NAME + '_scores.json'), 'w',
                          encoding='utf-8'), indent=1)

if __name__ == '__main__':
    main()