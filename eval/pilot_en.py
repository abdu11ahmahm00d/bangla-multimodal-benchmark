"""
pilot_en.py -- English conditions C_EN and A_EN for the 200-item sample.

Adapted from eval/pilot_format.py. Runs two conditions per item:
  C_EN  English text (question_en + options_en A-D) + the same figure image
  A_EN  the same English text, no image

Local llama.cpp server only. Checkpoint per item, resumable.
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
THINKING = os.environ.get('VLM_THINKING', 'off') == 'on'
SEED = int(os.environ.get('VLM_SEED', '20261005'))
MAXTOK = int(sys.argv[2]) if len(sys.argv) > 2 else 256
TIMEOUT = 180
BUDGET = float(sys.argv[3]) if len(sys.argv) > 3 else 7200.0
T0 = time.time()

PROMPT_EN = (
    'Multiple-choice question. Write only the answer letter, no explanation. '
    'Write your answer in curly braces, e.g. {A}.'
)

def img_b64(path):
    with open(path, 'rb') as fh:
        return base64.b64encode(fh.read()).decode('ascii')

def ask(prompt_text, image_path=None, max_tokens=None):
    content = [{'type': 'text', 'text': prompt_text}]
    if image_path:
        mt = 'image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
        content.append({'type': 'image_url',
                        'image_url': {'url': 'data:%s;base64,%s' % (mt, img_b64(image_path))}})
    body = json.dumps({
        'model': MODEL, 'messages': [{'role': 'user', 'content': content}],
        'temperature': 0.0, 'max_tokens': max_tokens or MAXTOK, 'stream': False,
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

def main():
    t001 = json.load(open(os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001.json'),
                          encoding='utf-8'))
    trans = json.load(open(os.path.join(OUT, 'translation_en.json'),
                           encoding='utf-8'))
    blob = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'master.json'),
                          encoding='utf-8'))
    recs = {r['id']: r for r in blob['records']}

    ids = list(t001.keys())
    print('items: %d' % len(ids), flush=True)
    print('max_tokens=%d  budget=%.0fs  temp=0' % (MAXTOK, BUDGET), flush=True)

    RUN = os.path.join(OUT, RUN_NAME + '.json')
    run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}

    n_done = 0
    for qid in ids:
        if qid in run and isinstance(run[qid], dict) and 'formats' in run[qid] \
                and 'C_EN' in run[qid]['formats'] and 'A_EN' in run[qid]['formats']:
            n_done += 1
            continue
        if qid not in t001:
            print('MISSING t001: %s' % qid, flush=True)
            continue
        if qid not in trans:
            print('MISSING translation: %s' % qid, flush=True)
            continue
        if qid not in recs:
            print('MISSING master: %s' % qid, flush=True)
            continue
        r = recs[qid]
        trow = t001[qid]
        gt = trow['gt']
        subject = trow['subject']
        visual_type = trow['visual_type']
        img_path = r['img']
        q_en = trans[qid]['question_en']
        opts_en = trans[qid]['options_en']
        body_txt = q_en + '\n' + '\n'.join('(%s) %s' % (k, opts_en[k]) for k in 'ABCD') + '\n'
        prompt = body_txt + PROMPT_EN

        per = {}
        specs = {
            'C_EN': (prompt, img_path),
            'A_EN': (prompt, None),
        }
        for f in ('C_EN', 'A_EN'):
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
        run[qid] = {'gt': gt, 'subject': subject, 'visual_type': visual_type,
                    'formats': per}
        json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        got = ' '.join('%s=%s' % (f, run[qid]['formats'][f]['pred'] or '-') for f in ('C_EN', 'A_EN'))
        print('  %s  gt=%s  %s' % (qid, gt, got), flush=True)
        n_done += 1
        if time.time() - T0 > BUDGET:
            print('\n-- budget reached, checkpoint saved --', flush=True)
            break

    print('\n' + '=' * 74)
    print('PILOT_EN  n=%d  %s  temp=0  thinking=%s  max_tokens=%d' % (len(run), RUN_NAME, THINKING, MAXTOK))
    print('=' * 74)
    table = {}
    for f in ('C_EN', 'A_EN'):
        done = [v for v in run.values() if f in v['formats']]
        pairs = [(v['formats'][f]['pred'], v['gt']) for v in done]
        s = score(pairs)
        ct = sum(v['formats'][f]['ct'] for v in done) / max(len(done), 1)
        table[f] = s
        print('%-8s %7.1f%% %9.1f%% %11.1f%% %10.0f'
              % (f, s['accuracy_all'], s['extraction_rate'],
                 s['accuracy_of_extracted'], ct))
    json.dump(table, open(os.path.join(OUT, RUN_NAME + '_scores.json'), 'w',
                          encoding='utf-8'), indent=1)
    print('done items: %d' % n_done, flush=True)

if __name__ == '__main__':
    main()
