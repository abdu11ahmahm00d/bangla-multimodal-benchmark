"""
measure_g5.py — measure self-consistency for rubric gate G5.

Re-asks a fixed subset of questions that pilot_run.json has already answered, into
a SEPARATE file, then reports agreement with the original. Temperature is 0 in both
runs; any disagreement comes from nondeterminism in the serving stack or in image
preprocessing, not from sampling.

The original file is never written to.
"""
import base64, io, json, os, random, sys, time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_answer import extract

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval')
URL = 'http://127.0.0.1:8085/v1/chat/completions'
MODEL = 'qwen3.5-4b-hauhaucs'
FORMATS = ('A', 'B', 'C', 'D')
K = int(sys.argv[1]) if len(sys.argv) > 1 else 30
BUDGET = float(sys.argv[2]) if len(sys.argv) > 2 else 200.0
T0 = time.time()

PROMPT = (
    'চিত্রসহ বহুনির্বাচনি প্রশ্ন। '
    'শুধু উত্তরের অক্ষরটি লিখুন, কোনো ব্যাখ্যা নয়। '
    'আপনার উত্তর কোঁকড়া বন্ধনীতে লিখুন, যেমন: {ক}'
)


def img_b64(path):
    with open(path, 'rb') as fh:
        return base64.b64encode(fh.read()).decode('ascii')


def ask(text, image=None):
    content = [{'type': 'text', 'text': text}]
    if image:
        mt = 'image/jpeg' if image.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
        content.append({'type': 'image_url',
                        'image_url': {'url': 'data:%s;base64,%s' % (mt, img_b64(image))}})
    body = json.dumps({
        'model': MODEL, 'messages': [{'role': 'user', 'content': content}],
        'temperature': 0.0, 'max_tokens': 256, 'stream': False,
        'chat_template_kwargs': {'enable_thinking': False},
    }).encode('utf-8')
    req = urllib.request.Request(URL, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as resp:
        d = json.loads(resp.read().decode('utf-8'))
    ch = d['choices'][0]
    txt = ch['message'].get('content') or ch['message'].get('reasoning_content') or ''
    pred, _ = extract(txt)
    return pred


def main():
    orig = json.load(open(os.path.join(OUT, 'pilot_run.json'), encoding='utf-8'))
    blob = json.load(open(os.path.join(ROOT, 'pipeline', 'out', 'master.json'),
                          encoding='utf-8'))
    rec = {r['id']: r for r in blob['records']}
    fd = os.path.join(ROOT, 'formats')

    ids = sorted(orig)[:K]
    rep_path = os.path.join(OUT, 'pilot_run_repeat.json')
    rep = json.load(open(rep_path, encoding='utf-8')) if os.path.exists(rep_path) else {}

    for qid in ids:
        if qid not in rep:
            r = rec[qid]
            q, opts = r['question'], {k: r.get('option_' + k.lower(), '') for k in 'ABCD'}
            body = q + '\n' + '\n'.join('(%s) %s' % (k, opts[k]) for k in 'ABCD') + '\n'
            specs = {
                'A': (body + PROMPT, None),
                'B': (PROMPT, os.path.join(fd, 'text_in_image_mm', qid + '.png')),
                'C': (body + PROMPT, r['img']),
                'D': (PROMPT, os.path.join(fd, 'integrated_mm', qid + '.png')),
            }
            got = {}
            for f in FORMATS:
                try:
                    got[f] = ask(specs[f][0], specs[f][1])
                except Exception:
                    got[f] = None
            rep[qid] = got
            json.dump(rep, open(rep_path, 'w', encoding='utf-8'), indent=1)
            agree = ' '.join('%s%s' % (f, '=' if got[f] == orig[qid]['formats'][f]['pred'] else '!')
                             for f in FORMATS)
            print('  %s  %s' % (qid, agree), flush=True)
        if time.time() - T0 > BUDGET:
            print('\n-- budget reached --', flush=True)
            break

    print('\n' + '=' * 66)
    print('G5 SELF-CONSISTENCY  (temp 0 in both runs)')
    print('=' * 66)
    done = [q for q in rep if q in orig]
    for f in FORMATS:
        pairs = [(orig[q]['formats'][f]['pred'], rep[q][f]) for q in done]
        same = sum(1 for a, b in pairs if a == b and a is not None)
        pct = 100.0 * same / max(len(pairs), 1)
        diff = [(a, b) for a, b in pairs if a != b]
        print('  %s  %6.1f%%  (%d/%d)' % (f, pct, same, len(pairs)))
        for a, b in diff[:4]:
            print('        %r -> %r' % (a, b))
    allp = [(orig[q]['formats'][f]['pred'], rep[q][f]) for q in done for f in FORMATS]
    s = sum(1 for a, b in allp if a == b and a is not None)
    print('  overall %.1f%%  need >= 95%%' % (100.0 * s / max(len(allp), 1)))


if __name__ == '__main__':
    main()