"""translate_en.py - T-003 audited English translation of the 200 Split-MM texts.

Translates question + four options BN->EN for the 200 items in
eval/qwen3.5-4b-hauhaucs_t001.json, resolving Bangla source from
pipeline/out/master.json. Figure crop is untouched (not handled here).

Output: eval/translation_en.json  {id: {question_en, options_en{A..D},
        translator_model, translated_at, source_sha256}}
Also: eval/TRANSLATION_AUDIT_EN.md

Resumable; checkpoint every batch; retry defects (duplicate/empty options,
Bangla-digit residuals). Excluded items counted. Secondary NMT (IndicTrans2/
NLLB) is NOT run this session and is recorded as not run in the audit.

Usage:
    py -X utf8 eval/translate_en.py [budget_seconds]
    TRANS_BATCH=8 TRANS_BUDGET=600 py -X utf8 eval/translate_en.py
"""
import csv, hashlib, io, json, os, random, re, sys, time
from datetime import datetime, timezone

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from secrets_loader import key as _key

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval', 'translation_en.json')
AUDIT = os.path.join(ROOT, 'eval', 'TRANSLATION_AUDIT_EN.md')
RUN = os.path.join(ROOT, 'eval', 'qwen3.5-4b-hauhaucs_t001.json')
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
EXCLUDED_PATH = os.path.join(ROOT, 'eval', '_translation_excluded.json')
ATTEMPTS_PATH = os.path.join(ROOT, 'eval', '_translation_attempts.json')

BUDGET = float(os.environ.get('TRANS_BUDGET', '600'))
try:
    if len(sys.argv) > 1:
        BUDGET = float(sys.argv[1])
except ValueError:
    pass
BATCH = int(os.environ.get('TRANS_BATCH', '8'))
GAP = float(os.environ.get('TRANS_GAP', '0.5'))
MAX_ATTEMPTS = int(os.environ.get('TRANS_MAX_ATTEMPTS', '3'))

MODELS = ['gemini-2.5-flash', 'gemini-3.1-flash-lite-preview', 'gemini-flash-latest']

PROMPT = """Translate each Bangla multiple-choice question below into English.

Rules:
- Translate the question and all four options faithfully; keep the same option order.
- Convert any Bangla digits (০-৯) to Latin digits (0-9) consistently; never mix.
- Keep numbers, units, chemical formulas and symbols exactly as printed.
- Transliterate proper nouns (place, person, monument names) into English.
- Do not include option labels (A/B/C/D) in the translated text.
- Do not explain, do not answer, do not add or drop content.
- Output JSON only, no markdown fence, no text before or after.

Return exactly this shape, one object per input id:
{"items": [{"id": "<id>", "question_en": "...",
            "options_en": {"A": "...", "B": "...", "C": "...", "D": "..."}}]}

INPUT ITEMS:
"""

BANGLA = re.compile(r'[\u0980-\u09FF]')
BANGLA_DIGITS = re.compile(r'[\u09E6-\u09EF]')


def sample_ids():
    return list(json.load(open(RUN, encoding='utf-8')).keys())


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
            # include with what we have; will likely fail gate and be excluded
            pass
        out.append({'id': qid, 'question': q, 'options': opts, 'master': m})
    return out


def source_sha256(q, opts):
    canon = json.dumps({'question': q, 'options': opts}, ensure_ascii=False,
                       sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canon.encode('utf-8')).hexdigest()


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
        q = (it.get('question_en') or '').strip()
        op = it.get('options_en') or {}
        opts = {k: str(op.get(k, '')).strip() for k in 'ABCD'}
        if qid not in want_ids or not q or not all(opts.values()):
            continue
        # distinct check
        vals = [opts[k] for k in 'ABCD']
        if len(set(vals)) != 4:
            continue
        bd_resid = bool(BANGLA_DIGITS.search(q + ''.join(vals)))
        leftover = bool(BANGLA.search(q + ''.join(vals)))
        out[qid] = {
            'question_en': q,
            'options_en': opts,
            'has_bangla_digit_residual': bd_resid,
            'has_leftover_bangla': leftover,
        }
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
                    v['translator_model'] = model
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
    if not isinstance(data, dict):
        return {}
    # validate shape; drop defects for retry
    store = {}
    for qid, v in data.items():
        if not isinstance(v, dict):
            continue
        if not v.get('question_en') or not isinstance(v.get('options_en'), dict):
            continue
        opts = v['options_en']
        if not all(opts.get(k, '').strip() for k in 'ABCD'):
            continue
        if len(set(opts[k] for k in 'ABCD')) != 4:
            continue
        store[qid] = v
    return store


def is_defect(v):
    if not isinstance(v, dict):
        return True
    q = v.get('question_en', '')
    opts = v.get('options_en', {})
    if not q or not isinstance(opts, dict):
        return True
    vals = [str(opts.get(k, '')).strip() for k in 'ABCD']
    if not all(vals) or len(set(vals)) != 4:
        return True
    if BANGLA_DIGITS.search(q + ''.join(vals)):
        return True
    return False


def load_excluded():
    if not os.path.exists(EXCLUDED_PATH):
        return []
    try:
        return json.load(open(EXCLUDED_PATH, encoding='utf-8'))
    except Exception:
        return []


def save_excluded(excl):
    json.dump(excl, open(EXCLUDED_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def load_attempts():
    if not os.path.exists(ATTEMPTS_PATH):
        return {}
    try:
        return json.load(open(ATTEMPTS_PATH, encoding='utf-8'))
    except Exception:
        return {}


def write_store(store):
    json.dump(store, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def write_audit(store, excluded, attempts):
    tmap = {t['id']: t for t in tasks()}
    midx = master_index()
    # model counts
    from collections import Counter
    models = Counter(v.get('translator_model') for v in store.values())
    # dates
    dates = [v.get('translated_at') for v in store.values() if v.get('translated_at')]
    last_date = max(dates) if dates else ''
    # gate counts
    total = len(sample_ids())
    four_distinct = sum(1 for v in store.values()
                        if len(set(v['options_en'][k] for k in 'ABCD')) == 4
                        and all(v['options_en'][k].strip() for k in 'ABCD'))
    bd_resid = sum(1 for v in store.values()
                    if BANGLA_DIGITS.search(v['question_en'] + ''.join(v['options_en'][k] for k in 'ABCD')))
    leftover = sum(1 for v in store.values()
                   if BANGLA.search(v['question_en'] + ''.join(v['options_en'][k] for k in 'ABCD')))
    # random 10
    rng = random.Random(20261005)
    avail = [qid for qid in store.keys()]
    pick = rng.sample(avail, min(10, len(avail))) if avail else []

    lines = []
    lines.append('# TRANSLATION_AUDIT_EN — T-003 English translation audit')
    lines.append('')
    lines.append('Translator: LLM via Google AI Studio (Gemini). Secondary NMT '
                 '(IndicTrans2 / NLLB-200) was NOT run this session (no offline NMT '
                 'installed); recorded as not run.')
    lines.append('')
    lines.append('Translator model counts: ' + ', '.join('%s=%d' % (m, n) for m, n in models.items()))
    lines.append('Last translated_at: %s' % last_date)
    lines.append('')
    lines.append('## Gate counts')
    lines.append('')
    lines.append('- Sample ids: %d' % total)
    lines.append('- Translated (stored): %d' % len(store))
    lines.append('- Excluded (duplicate/defect after retries): %d' % len(excluded))
    lines.append('- Items with exactly 4 distinct non-empty options: %d' % four_distinct)
    lines.append('- Items with Bangla-digit residuals: %d' % bd_resid)
    lines.append('- Items with leftover Bangla characters: %d' % leftover)
    lines.append('')
    lines.append('## Excluded items')
    lines.append('')
    if excluded:
        for e in excluded:
            lines.append('- %s: %s' % (e.get('id'), e.get('reason')))
    else:
        lines.append('None.')
    lines.append('')
    lines.append('## Random sample (seed 20261005) — Bangla source vs English translation')
    lines.append('')
    for qid in pick:
        v = store[qid]
        m = midx.get(qid) or {}
        q_bn = (m.get('question') or '').strip()
        opts_bn = {c: (m.get('option_' + c.lower()) or '').strip() for c in 'abcd'}
        opts_bn = {c.upper(): opts_bn[c] for c in opts_bn}
        bn_cell = q_bn + '<br>' + '<br>'.join('%s. %s' % (c, opts_bn[c]) for c in 'ABCD')
        en_cell = v['question_en'] + '<br>' + '<br>'.join('%s. %s' % (c, v['options_en'][c]) for c in 'ABCD')
        lines.append('### %s' % qid)
        lines.append('')
        lines.append('| Field | Bangla source | English translation |')
        lines.append('|---|---|---|')
        lines.append('| question+options | %s | %s |' % (bn_cell, en_cell))
        lines.append('')

    open(AUDIT, 'w', encoding='utf-8').write('\n'.join(lines))


def main():
    import google.genai as genai
    client = genai.Client(api_key=_key('Google AI Studio General'))

    all_tasks = tasks()
    tmap = {t['id']: t for t in all_tasks}
    store = load_store()
    excluded = load_excluded()
    excluded_ids = {e['id'] for e in excluded}
    attempts = load_attempts()

    # Build todo: items not stored and not excluded
    todo = [t for t in all_tasks
            if t['id'] not in store and t['id'] not in excluded_ids]
    # Also re-queue stored defects for retry
    for qid in list(store.keys()):
        if is_defect(store[qid]):
            attempts[qid] = attempts.get(qid, 0)
            if attempts[qid] < MAX_ATTEMPTS:
                attempts[qid] += 1
                todo.append(tmap[qid])
                del store[qid]
            else:
                # exclude
                excluded.append({'id': qid, 'reason': 'defect after retries'})
                excluded_ids.add(qid)
                del store[qid]
    # dedup todo
    seen = set()
    todo2 = []
    for t in todo:
        if t['id'] in seen:
            continue
        seen.add(t['id'])
        todo2.append(t)
    todo = todo2

    write_store(store)
    save_excluded(excluded)
    json.dump(attempts, open(ATTEMPTS_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('%d sample items, %d translated, %d excluded, %d to go'
          % (len(all_tasks), len(store), len(excluded), len(todo)), flush=True)

    t0 = time.time()
    queue = list(todo)
    while queue and time.time() - t0 < BUDGET:
        batch = queue[:BATCH]
        queue = queue[BATCH:]
        batch_ids = [t['id'] for t in batch]
        got, model, err = call(client, batch)
        for qid, v in got.items():
            t = tmap[qid]
            q = t['question']
            opts = t['options']
            rec = {
                'question_en': v['question_en'],
                'options_en': v['options_en'],
                'translator_model': v.get('translator_model', model),
                'translated_at': datetime.now(timezone.utc).isoformat(),
                'source_sha256': source_sha256(q, opts),
            }
            if is_defect(rec):
                # retry later
                attempts[qid] = attempts.get(qid, 0) + 1
                if attempts[qid] < MAX_ATTEMPTS:
                    queue.append(tmap[qid])
                else:
                    excluded.append({'id': qid, 'reason': 'defect after retries'})
                    excluded_ids.add(qid)
            else:
                store[qid] = rec
        missing = [i for i in batch_ids if i not in got]
        if missing:
            print('  miss %d/%d  %s' % (len(missing), len(batch), err or 'partial'), flush=True)
            for i in missing:
                attempts[i] = attempts.get(i, 0) + 1
                if attempts[i] < MAX_ATTEMPTS:
                    queue.append(tmap[i])
                else:
                    if i not in excluded_ids:
                        excluded.append({'id': i, 'reason': 'no parse after retries'})
                        excluded_ids.add(i)
        write_store(store)
        save_excluded(excluded)
        json.dump(attempts, open(ATTEMPTS_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %d/%d  %ds' % (len(store), len(all_tasks), int(time.time() - t0)), flush=True)
        time.sleep(GAP)

    write_store(store)
    save_excluded(excluded)
    json.dump(attempts, open(ATTEMPTS_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # final defect sweep: exclude any remaining defects that exhausted attempts
    # (already handled). Report.
    bd_resid = sum(1 for v in store.values()
                    if BANGLA_DIGITS.search(v['question_en'] + ''.join(v['options_en'][k] for k in 'ABCD')))
    leftover = sum(1 for v in store.values()
                   if BANGLA.search(v['question_en'] + ''.join(v['options_en'][k] for k in 'ABCD')))
    print('\ntranslated %d/%d  excluded %d' % (len(store), len(all_tasks), len(excluded)))
    print('bangla-digit residuals: %d' % bd_resid)
    print('leftover bangla items: %d' % leftover)

    write_audit(store, excluded, attempts)


if __name__ == '__main__':
    main()
