"""image_required_judge.py - T-002 three-way image-required judge pass.

For each of the 200 items in eval/qwen3.5-4b-hauhaucs_t001.json, judge whether
the question can be answered from the Bangla text (question + four options)
alone, or whether it requires the associated figure. Judge input is text only;
no figure is ever sent. The judge classifies sufficiency; it does not solve.

Labels (exact): image-required | text-sufficient | ambiguous. Each item gets a
required one-line reason.

Output: pipeline/out/image_required.json  (JSON list, 200 objects)
  {id, judge_label, judge_reason, human_label: null, human_reason: null,
   source: "gemini:<model>"}
Also: eval/IMAGE_REQUIRED_HUMAN_REVIEW.csv with blank human columns (blind).

Resumable: skips ids already present with a valid label + non-empty reason.
Checkpoint every batch. Retry failed items up to MAX_ATTEMPTS. Cap runtime.

Usage:
    py -X utf8 eval/image_required_judge.py [budget_seconds]
    JUDGE_BATCH=8 JUDGE_BUDGET=600 py -X utf8 eval/image_required_judge.py
"""
import csv, io, json, os, re, sys, time, random

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from secrets_loader import key as _key

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT_DIR = os.path.join(ROOT, 'pipeline', 'out')
OUT = os.path.join(OUT_DIR, 'image_required.json')
CSV_OUT = os.path.join(ROOT, 'eval', 'IMAGE_REQUIRED_HUMAN_REVIEW.csv')
RUN = os.path.join(ROOT, 'eval', 'qwen3.5-4b-hauhaucs_t001.json')
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
BUDGET = float(os.environ.get('JUDGE_BUDGET', os.environ.get('TRANS_BUDGET', '600')))
try:
    if len(sys.argv) > 1:
        BUDGET = float(sys.argv[1])
except ValueError:
    pass
BATCH = int(os.environ.get('JUDGE_BATCH', '8'))
GAP = float(os.environ.get('JUDGE_GAP', '0.5'))
MAX_ATTEMPTS = int(os.environ.get('JUDGE_MAX_ATTEMPTS', '3'))

MODELS = ['gemini-2.5-flash', 'gemini-3.1-flash-lite-preview']
LABELS = {'image-required', 'text-sufficient', 'ambiguous'}

PROMPT = """You are a judge for a Bangla multiple-choice dataset. For each item below you
receive ONLY the Bangla question and its four options. You do NOT see any figure or
image. Classify whether the question can be answered correctly from this text alone.

Labels (use exactly one):
- image-required: the question cannot be answered correctly without the associated
  figure/image (it refers to a diagram, graph, table, photo, map, or visual detail
  that the text does not fully specify).
- text-sufficient: the question can be answered correctly from the text alone; no
  figure is needed.
- ambiguous: from the text alone you cannot tell whether a figure is needed.

Hard rules:
- Classify sufficiency only. Do NOT answer the question. Do NOT pick an option.
- Base the decision only on the provided question and options.
- Give a required one-line reason per item.
- Output JSON only, no markdown fence, no text before or after.

Return exactly this shape:
{"items": [{"id": "<id>", "judge_label": "<label>", "judge_reason": "<one line>"}]}

INPUT ITEMS:
"""


def sample_ids():
    ref = json.load(open(RUN, encoding='utf-8'))
    return list(ref.keys())


def master_index():
    d = json.load(open(MASTER, encoding='utf-8'))
    recs = d['records'] if isinstance(d, dict) and 'records' in d else d
    return {r['id']: r for r in recs}


def tasks():
    midx = master_index()
    out = []
    for qid in sample_ids():
        m = midx.get(qid) or {}
        q = (m.get('question') or '').strip()
        opts = {c: (m.get('option_' + c.lower()) or '').strip() for c in 'abcd'}
        opts = {c.upper(): v for c, v in opts.items()}
        if not q.strip() or not all(v.strip() for v in opts.values()):
            # still include; mark missing so we can report
            pass
        out.append({'id': qid, 'question': q, 'options': opts})
    return out


def build_prompt(rows):
    parts = [PROMPT]
    for r in rows:
        parts.append('id: %s\nquestion: %s\nA: %s\nB: %s\nC: %s\nD: %s\n---' % (
            r['id'], r['question'], r['options']['A'], r['options']['B'],
            r['options']['C'], r['options']['D']))
    return '\n'.join(parts)


def parse(txt, want_ids):
    txt = (txt or '').strip()
    if txt.startswith('```'):
        txt = re.sub(r'^```[a-zA-Z]*\s*|\s*```$', '', txt)
    try:
        data = json.loads(txt)
    except Exception:
        return {}
    items = data.get('items') if isinstance(data, dict) else data
    out = {}
    for it in items or []:
        qid = it.get('id')
        label = (it.get('judge_label') or '').strip()
        reason = (it.get('judge_reason') or '').strip()
        if qid not in want_ids:
            continue
        if label not in LABELS:
            continue
        if not reason:
            continue
        out[qid] = {'judge_label': label, 'judge_reason': reason}
    return out


def call(client, rows):
    err = None
    for mi, model in enumerate(MODELS):
        try:
            resp = client.models.generate_content(
                model=model, contents=[build_prompt(rows)],
                config={'temperature': 0, 'response_mime_type': 'application/json',
                        'max_output_tokens': 4096})
            got = parse(resp.text, {r['id'] for r in rows})
            if got:
                return got, model, None
            err = '%s returned nothing usable' % model
        except Exception as e:
            err = '%s: %s' % (type(e).__name__, str(e)[:120])
            time.sleep(2 + mi * 3)
    return {}, None, err


def load_store():
    if not os.path.exists(OUT):
        return {}
    try:
        data = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        return {}
    store = {}
    if isinstance(data, list):
        for obj in data:
            if not isinstance(obj, dict):
                continue
            qid = obj.get('id')
            label = obj.get('judge_label')
            reason = obj.get('judge_reason')
            if qid and label in LABELS and reason:
                store[qid] = {'judge_label': label, 'judge_reason': reason,
                              'source_model': obj.get('source', '').split(':', 1)[-1] or None}
    elif isinstance(data, dict):
        for qid, v in data.items():
            if isinstance(v, dict) and v.get('judge_label') in LABELS and v.get('judge_reason'):
                store[qid] = {'judge_label': v['judge_label'],
                              'judge_reason': v['judge_reason'],
                              'source_model': None}
    return store


def write_store(store):
    os.makedirs(OUT_DIR, exist_ok=True)
    sample = sample_ids()
    out_list = []
    for qid in sample:
        if qid in store:
            rec = store[qid]
            model = rec.get('source_model') or 'gemini-2.5-flash'
            out_list.append({
                'id': qid,
                'judge_label': rec['judge_label'],
                'judge_reason': rec['judge_reason'],
                'human_label': None,
                'human_reason': None,
                'source': 'gemini:%s' % model,
            })
    json.dump(out_list, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def write_csv():
    midx = master_index()
    rows = []
    for qid in sample_ids():
        m = midx.get(qid) or {}
        rows.append({
            'id': qid,
            'question_bn': (m.get('question') or '').strip(),
            'option_a_bn': (m.get('option_a') or '').strip(),
            'option_b_bn': (m.get('option_b') or '').strip(),
            'option_c_bn': (m.get('option_c') or '').strip(),
            'option_d_bn': (m.get('option_d') or '').strip(),
            'human_label': '',
            'human_reason': '',
        })
    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    with open(CSV_OUT, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['id', 'question_bn', 'option_a_bn',
                                           'option_b_bn', 'option_c_bn',
                                           'option_d_bn', 'human_label',
                                           'human_reason'])
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    import google.genai as genai
    client = genai.Client(api_key=_key('Google AI Studio General'))

    all_tasks = tasks()
    store = load_store()
    # attempts tracking in a sidecar
    attempts_path = os.path.join(OUT_DIR, '_image_required_attempts.json')
    attempts = json.load(open(attempts_path, encoding='utf-8')) if os.path.exists(attempts_path) else {}

    todo_ids = [t['id'] for t in all_tasks if t['id'] not in store]
    # map id->task
    tmap = {t['id']: t for t in all_tasks}
    print('%d sample items, %d judged, %d to go' % (len(all_tasks), len(store), len(todo_ids)), flush=True)

    t0 = time.time()
    # work queue of ids
    queue = list(todo_ids)
    while queue and time.time() - t0 < BUDGET:
        batch_ids = queue[:BATCH]
        queue = queue[BATCH:]
        batch = [tmap[i] for i in batch_ids]
        got, model, err = call(client, batch)
        for qid, v in got.items():
            store[qid] = {'judge_label': v['judge_label'],
                          'judge_reason': v['judge_reason'],
                          'source_model': model}
        # retry accounting
        missing = [i for i in batch_ids if i not in got]
        if missing:
            print('  miss %d/%d  %s' % (len(missing), len(batch), err or 'partial'), flush=True)
            retry = []
            for i in missing:
                attempts[i] = attempts.get(i, 0) + 1
                if attempts[i] < MAX_ATTEMPTS:
                    retry.append(i)
            # to the back
            queue = queue + retry
        write_store(store)
        json.dump(attempts, open(attempts_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %d/%d  %ds' % (len(store), len(all_tasks), int(time.time() - t0)), flush=True)
        time.sleep(GAP)

    write_store(store)
    json.dump(attempts, open(attempts_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # write csv (blank human columns) if not exists; always ensure present
    if not os.path.exists(CSV_OUT):
        write_csv()

    # report
    from collections import Counter
    c = Counter(v['judge_label'] for v in store.values())
    miss = [i for i in sample_ids() if i not in store]
    print('\njudged %d/%d' % (len(store), len(all_tasks)))
    print('counts:', dict(c))
    print('missing:', len(miss))
    if miss:
        print('  missing ids:', ', '.join(miss[:20]))


if __name__ == '__main__':
    main()
