"""translate_english.py - the English arm of the baseline.

VMMU §4.4: "We translate the Split-MM text component (i.e., questions & options)
into English while keeping the visual evidence crop unchanged."

Same here, for the 136-item baseline, so every model can be run a second time on
an English rendering of the same 136 figures. Translated: question + four
options. NOT translated: the figure pixels, so text inside a diagram stays
Bangla. That asymmetry is inherent to the design and is recorded in BASELINE.md.

Text is resolved from pipeline/out/master.json by id, because five rows of
ocr_subset.json are reference-only stubs with no question or options.

Output: ocr/english_136.json   {id: {question_en, options_en{A..D}, model}}
Resumable; re-running skips completed ids.

    py -X utf8 ocr/translate_english.py
    TRANS_BUDGET=240 TRANS_BATCH=8 py -X utf8 ocr/translate_english.py
"""
import io, json, os, re, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from secrets_loader import key as _key

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr', 'english_136.json')
SUB = os.path.join(ROOT, 'ocr', 'ocr_subset.json')
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
BUDGET = float(os.environ.get('TRANS_BUDGET', '240'))
BATCH = int(os.environ.get('TRANS_BATCH', '8'))
GAP = float(os.environ.get('TRANS_GAP', '0.5'))
MAX_ATTEMPTS = 3

MODELS = ['gemini-2.5-flash', 'gemini-3.1-flash-lite-preview', 'gemini-flash-latest']

PROMPT = """Translate each Bangla multiple-choice question below into English.

Rules:
- Translate the question and all four options faithfully; keep the same option order.
- Keep numbers, units, chemical formulas and symbols exactly as printed.
- Transliterate proper nouns (place, person, monument names) into English.
- Do not explain, do not answer, do not add or drop content.
- Output JSON only, no markdown fence, no text before or after.

Return exactly this shape, one object per input id:
{"items": [{"id": "<id>", "question_en": "...",
            "options_en": {"A": "...", "B": "...", "C": "...", "D": "..."}}]}

INPUT ITEMS:
"""

BANGLA = re.compile(r'[\u0980-\u09FF]')


def tasks():
    """One task per baseline item, with question/options resolved from master."""
    master = {r['id']: r for r in json.load(
        open(MASTER, encoding='utf-8'))['records']}
    out, missing = [], []
    for r in json.load(open(SUB, encoding='utf-8')):
        if not r.get('reference'):
            continue
        m = master.get(r['id']) or {}
        q = r.get('question') or m.get('question') or ''
        opts = {c: (r.get('options', {}).get(c.lower())
                    or m.get('option_' + c.lower()) or '') for c in 'ABCD'}
        if not q.strip() or not all(v.strip() for v in opts.values()):
            missing.append(r['id'])
            continue
        out.append({'id': r['id'], 'question': q.strip(), 'options': opts})
    if missing:
        print('no question text for %d ids (skipped): %s'
              % (len(missing), ', '.join(missing)))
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
    data = json.loads(txt)
    items = data.get('items') if isinstance(data, dict) else data
    out = {}
    for it in items or []:
        qid = it.get('id')
        q = (it.get('question_en') or '').strip()
        op = it.get('options_en') or {}
        opts = {k: str(op.get(k, '')).strip() for k in 'ABCD'}
        if qid not in want_ids or not q or not all(opts.values()):
            continue
        out[qid] = {'question_en': q, 'options_en': opts,
                    'has_bangla': bool(BANGLA.search(q + ''.join(opts.values())))}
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
                for v in got.values():
                    v['model'] = model
                return got, None
            err = '%s returned nothing usable' % model
        except Exception as e:
            err = '%s: %s' % (type(e).__name__, str(e)[:120])
            time.sleep(2 + mi * 3)
    return {}, err


def main():
    import google.genai as genai
    client = genai.Client(api_key=_key('Google AI Studio General'))

    all_tasks = tasks()
    store = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    attempts = {}
    todo = [t for t in all_tasks if t['id'] not in store]
    print('%d baseline items, %d translated, %d to go'
          % (len(all_tasks), len(store), len(todo)))

    t0 = time.time()
    while todo and time.time() - t0 < BUDGET:
        batch, todo = todo[:BATCH], todo[BATCH:]
        got, err = call(client, batch)
        for qid, v in got.items():
            store[qid] = v
        missing = [t for t in batch if t['id'] not in got]
        if missing:
            attempts[batch[0]['id']] = attempts.get(batch[0]['id'], 0) + 1
            print('  miss %d/%d  %s' % (len(missing), len(batch), err or 'partial'))
            # one singleton retry if the whole batch failed; otherwise a later batch
            retry = [t for t in missing if attempts.get(t['id'], 0) < MAX_ATTEMPTS]
            for t in retry:
                attempts[t['id']] = attempts.get(t['id'], 0) + 1
            todo = todo + retry          # to the BACK, never the front
        print('  %d/%d  %ds' % (len(store), len(all_tasks), int(time.time() - t0)),
              flush=True)
        json.dump(store, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(GAP)

    json.dump(store, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bang = [k for k, v in store.items() if v.get('has_bangla')]
    miss = [t['id'] for t in all_tasks if t['id'] not in store]
    print('\ntranslated %d/%d' % (len(store), len(all_tasks)))
    if bang:
        print('  %d contain Bangla characters: %s' % (len(bang), ', '.join(bang[:8])))
    if miss:
        print('  still missing %d: %s' % (len(miss), ', '.join(miss[:8])))


if __name__ == '__main__':
    main()
