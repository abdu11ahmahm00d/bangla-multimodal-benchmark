"""shuffle_run.py - T-005 option shuffle on Split-MM (format C).

Resumable per item.  Usage:
  python eval/shuffle_run.py <seed> [--budget SECONDS]
  python eval/shuffle_run.py --report

For each of the 200 T-001 pilot ids (same order as
eval/qwen3.5-4b-hauhaucs_t001.json), permute the 4 option contents across
labels A-D (deterministic per item from seed + id), rebuild the format-C prompt
text with the new letter->content map, send it with the source figure, extract
the chosen letter, and score letter->content (not letter-to-letter).
"""
import base64, json, os, random, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from extract_answer import extract
# pilot_format reads sys.argv at import time (N, MAXTOK, BUDGET); hide our args.
_argv = sys.argv
sys.argv = [sys.argv[0]]
import pilot_format as pf
sys.argv = _argv

ROOT = pf.ROOT
EVAL = pf.OUT
T001 = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_t001.json')
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
LETTERS = 'ABCD'
BOOT_SEED = 20261005
N_BOOT = 10000


def load_base():
    t001 = json.load(open(T001, encoding='utf-8'))
    order = list(t001.keys())
    m = json.load(open(MASTER, encoding='utf-8'))['records']
    rec = {r['id']: r for r in m}
    return t001, order, rec


def make_perm(seed, qid):
    rng = random.Random('%s:%s' % (seed, qid))
    src = list(LETTERS)
    rng.shuffle(src)
    # perm[new_letter] = source_letter
    return {n: s for n, s in zip(LETTERS, src)}


def ask_text(prompt_text, image_path):
    """Same request shape as pilot_format.ask (temp 0, thinking off, 256 tok)."""
    content = [{'type': 'text', 'text': prompt_text}]
    if image_path:
        mt = 'image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
        content.append({'type': 'image_url',
                        'image_url': {'url': 'data:%s;base64,%s' % (mt, pf.img_b64(image_path))}})
    body = json.dumps({
        'model': pf.MODEL, 'messages': [{'role': 'user', 'content': content}],
        'temperature': 0.0, 'max_tokens': pf.MAXTOK, 'stream': False,
        'chat_template_kwargs': {'enable_thinking': pf.THINKING},
    }).encode('utf-8')
    req = urllib.request.Request(pf.URL, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=pf.TIMEOUT) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    ch = data['choices'][0]
    msg = ch['message']
    txt = msg.get('content') or ''
    think = msg.get('reasoning_content') or ''
    return ((txt if txt.strip() else think),
            data.get('usage', {}).get('completion_tokens', 0),
            ch.get('finish_reason'))


def path_for(seed):
    return os.path.join(EVAL, 'shuffle_%s.json' % seed)


def run(seed, budget):
    t001, order, rec = load_base()
    p = path_for(seed)
    if os.path.exists(p):
        blob = json.load(open(p, encoding='utf-8'))
        items = blob.get('items', {})
    else:
        blob = {'seed': seed, 'order': order, 'items': {}}
        items = blob['items']
    t0 = time.time()
    done_now = 0
    for qid in order:
        if qid in items:
            continue
        r = rec[qid]
        opts = {k: r.get('option_' + k.lower(), '') for k in LETTERS}
        gt_src = t001[qid]['gt'] if t001[qid].get('gt') == r['ground_truth'] else r['ground_truth']
        perm = make_perm(seed, qid)
        new_opts = {new: opts[src] for new, src in perm.items()}
        key = next(new for new, src in perm.items() if src == gt_src)
        q = r['question']
        body_txt = q + '\n' + '\n'.join('(%s) %s' % (k, new_opts[k]) for k in LETTERS) + '\n'
        prompt_text = body_txt + pf.PROMPT
        ts = time.time()
        try:
            txt, ntok, fin = ask_text(prompt_text, r['img'])
        except Exception as e:
            txt, ntok, fin = '', 0, 'error:%s' % type(e).__name__
        pred, method = extract(txt)
        pred_src = perm[pred] if pred in perm else None
        correct = (pred_src is not None and pred_src == gt_src)
        items[qid] = {
            'perm': perm, 'key': key, 'raw': txt[:4000], 'pred': pred,
            'method': method, 'ct': ntok, 'finish': fin,
            'secs': round(time.time() - ts, 2),
            'src_gt': gt_src, 'correct': bool(correct),
        }
        done_now += 1
        json.dump(blob, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('seed %s  %s  key=%s pred=%s %s  (%d/%d)'
              % (seed, qid, key, pred or '-', 'OK' if correct else 'x',
                 len(items), len(order)), flush=True)
        if time.time() - t0 > budget:
            print('-- budget reached, checkpoint saved (%d/%d) --' % (len(items), len(order)), flush=True)
            break
    print('DONE seed %s: %d/%d items' % (seed, len(items), len(order)), flush=True)
    return len(items), len(order)


# ---------------------------------------------------------------- report

def boot_ci(deltas, seed=BOOT_SEED, n_boot=N_BOOT):
    rng = random.Random(seed)
    n = len(deltas)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += deltas[rng.randrange(n)]
        means.append(100.0 * s / n)
    means.sort()
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot) - 1]
    return lo, hi


def report(seeds):
    t001, order, rec = load_base()
    base_correct = {}
    base_content = {}
    for qid in order:
        f = t001[qid]['formats']['C']
        pred = f.get('pred')
        orig = t001[qid]['gt']
        gt = rec[qid]['ground_truth']
        base_correct[qid] = (pred == gt)
        base_content[qid] = rec[qid].get('option_' + pred.lower(), '') if pred else None
    base_acc = 100.0 * sum(base_correct.values()) / len(order)

    perms = {}
    for s in seeds:
        p = path_for(s)
        if not os.path.exists(p):
            print('missing', p)
            continue
        blob = json.load(open(p, encoding='utf-8'))
        if len(blob['items']) == len(order):
            perms[s] = blob

    def metrics(items, label):
        ids = [q for q in order if q in items]
        n = len(ids)
        ext = sum(1 for q in ids if items[q]['pred'])
        corr = sum(1 for q in ids if items[q]['correct'])
        deltas = [(1.0 if items[q]['correct'] else 0.0) - (1.0 if base_correct[q] else 0.0)
                  for q in ids]
        lo, hi = boot_ci(deltas)
        same, same_n = 0, 0
        for q in ids:
            pr = items[q]['pred']
            if not pr:
                continue
            r = rec[q]
            c = r.get('option_' + items[q]['perm'][pr].lower(), '')
            if base_content[q] is None:
                continue
            same_n += 1
            if c == base_content[q]:
                same += 1
        pred_dist = {L: 0 for L in LETTERS}
        key_dist = {L: 0 for L in LETTERS}
        pos = {L: [0, 0] for L in LETTERS}
        for q in ids:
            pr = items[q]['pred']
            key = items[q]['key']
            key_dist[key] += 1
            pos[key][1] += 1
            if pr:
                pred_dist[pr] += 1
                if items[q]['correct']:
                    pos[key][0] += 1
        tvd = 0.5 * sum(abs(pred_dist[L] / n - key_dist[L] / n) for L in LETTERS)
        return {'label': label, 'n': n, 'ext': 100.0 * ext / n, 'acc': 100.0 * corr / n,
                'n_correct': corr, 'delta': 100.0 * sum(deltas) / n, 'lo': lo, 'hi': hi,
                'same': same, 'same_n': same_n, 'same_pct': 100.0 * same / same_n if same_n else 0,
                'pred_dist': pred_dist, 'key_dist': key_dist, 'pos': pos, 'tvd': tvd,
                'deltas': deltas}

    rows = []
    for s in sorted(perms):
        rows.append(metrics(perms[s]['items'], 'seed %s' % s))
    # pooled: average delta over all permutations, bootstrap resampling items
    if perms:
        pooled_ids = list(order)
        pooled_deltas_per_item = []
        for q in pooled_ids:
            vals = []
            for s in sorted(perms):
                it = perms[s]['items'].get(q)
                if it:
                    vals.append((1.0 if it['correct'] else 0.0) - (1.0 if base_correct[q] else 0.0))
            pooled_deltas_per_item.append(sum(vals) / len(vals) if vals else 0.0)
        rng = random.Random(BOOT_SEED)
        n = len(pooled_ids)
        bs = []
        for _ in range(N_BOOT):
            ssum = 0.0
            for _ in range(n):
                ssum += pooled_deltas_per_item[rng.randrange(n)]
            bs.append(100.0 * ssum / n)
        bs.sort()
        plo, phi = bs[int(0.025 * N_BOOT)], bs[int(0.975 * N_BOOT) - 1]
        # pooled raw numbers
        tot_items = sum(len(perms[s]['items']) for s in perms)
        tot_corr = sum(1 for s in perms for it in perms[s]['items'].values() if it['correct'])
        tot_ext = sum(1 for s in perms for it in perms[s]['items'].values() if it['pred'])
        same = sum(r['same'] for r in rows)
        same_n = sum(r['same_n'] for r in rows)
        pred_dist = {L: sum(r['pred_dist'][L] for r in rows) for L in LETTERS}
        key_dist = {L: sum(r['key_dist'][L] for r in rows) for L in LETTERS}
        tvd = 0.5 * sum(abs(pred_dist[L] / tot_items - key_dist[L] / tot_items) for L in LETTERS)
        pooled = {'label': 'pooled (%d permutations)' % len(perms), 'n': tot_items,
                  'ext': 100.0 * tot_ext / tot_items, 'acc': 100.0 * tot_corr / tot_items,
                  'n_correct': tot_corr, 'delta': 100.0 * sum(pooled_deltas_per_item) / n,
                  'lo': plo, 'hi': phi, 'same': same, 'same_n': same_n,
                  'same_pct': 100.0 * same / same_n if same_n else 0,
                  'pred_dist': pred_dist, 'key_dist': key_dist, 'tvd': tvd,
                  'pos': {L: [sum(r['pos'][L][0] for r in rows),
                              sum(r['pos'][L][1] for r in rows)] for L in LETTERS}}
    else:
        pooled = None

    L = []
    L.append('# Option shuffle on Split-MM (T-005)\n')
    L.append('Protocol: `eval/shuffle_run.py`, same 200 T-001 pilot ids, format C '
             '(question text + source figure only), same model qwen3.5-4b-hauhaucs, temp 0, '
             'thinking off, max_tokens 256. Option contents are permuted across labels A-D '
             'per item (deterministic from seed + item id); the key is remapped; the chosen '
             'letter is scored by its content, not letter-to-letter.\n')
    L.append('Unshuffled C baseline recomputed from `eval/qwen3.5-4b-hauhaucs_t001.json`: '
             '**%.1f%%** (n=%d).\n' % (base_acc, len(order)))
    if len(perms) < 3:
        L.append('**Caveat:** fewer than 3 permutations finished (%d); single-draw caveat '
                 'applies.\n' % len(perms))
    L.append('Bootstrap: over items, %d resamples, seed %d, percentile. Pooled row '
             'resamples the 200 items and keeps all %d permutations per item.\n'
             % (N_BOOT, BOOT_SEED, len(perms)))
    L.append('## 1. Accuracies, extraction, paired delta vs unshuffled C\n')
    L.append('| run | n | accuracy | extraction | delta vs C (pp) | 95% CI |')
    L.append('|---|---|---|---|---|---|')
    L.append('| unshuffled C (baseline) | %d | %.1f%% | - | - | - |' % (len(order), base_acc))
    for r in rows + ([pooled] if pooled else []):
        L.append('| %s | %d | %.1f%% (%d) | %.1f%% | %+.2f | [%+.2f, %+.2f] |'
                 % (r['label'], r['n'], r['acc'], r['n_correct'], r['ext'],
                    r['delta'], r['lo'], r['hi']))
    L.append('')
    L.append('## 2. Same-content consistency\n')
    L.append('Share of items where the chosen option *content* equals the content chosen '
             'in unshuffled C (letter->content mapped in both).\n')
    L.append('| run | same content | n with both parsed | share |')
    L.append('|---|---|---|---|')
    for r in rows + ([pooled] if pooled else []):
        L.append('| %s | %d | %d | %.1f%% |' % (r['label'], r['same'], r['same_n'], r['same_pct']))
    L.append('')
    L.append('## 3. Per-position accuracy (accuracy by the letter where the correct option sits)\n')
    L.append('| run | A | B | C | D |')
    L.append('|---|---|---|---|---|')
    for r in rows + ([pooled] if pooled else []):
        cells = []
        for L_ in LETTERS:
            c, t = r['pos'][L_]
            cells.append('%.1f%% (%d/%d)' % (100.0 * c / t, c, t) if t else '-')
        L.append('| %s | %s |' % (r['label'], ' | '.join(cells)))
    L.append('')
    L.append('## 4. Predicted-letter vs key-letter distributions; TVD\n')
    L.append('TVD = 0.5 * sum_L |p_pred(L) - p_key(L)|.\n')
    L.append('| run | predicted A/B/C/D | key A/B/C/D | TVD |')
    L.append('|---|---|---|---|')
    for r in rows + ([pooled] if pooled else []):
        pd = '/'.join('%d' % r['pred_dist'][L_] for L_ in LETTERS)
        kd = '/'.join('%d' % r['key_dist'][L_] for L_ in LETTERS)
        L.append('| %s | %s | %s | %.3f |' % (r['label'], pd, kd, r['tvd']))
    # unshuffled C reference for context
    upred = {L_: 0 for L_ in LETTERS}
    ukey = {L_: 0 for L_ in LETTERS}
    for q in order:
        pr = t001[q]['formats']['C'].get('pred')
        if pr:
            upred[pr] += 1
        ukey[rec[q]['ground_truth']] += 1
    utvd = 0.5 * sum(abs(upred[L_] / len(order) - ukey[L_] / len(order)) for L_ in LETTERS)
    L.append('| unshuffled C (reference) | %s | %s | %.3f |'
             % ('/'.join('%d' % upred[L_] for L_ in LETTERS),
                '/'.join('%d' % ukey[L_] for L_ in LETTERS), utvd))
    L.append('')
    L.append('Files: ' + ', '.join('`eval/shuffle_%s.json`' % s for s in sorted(perms)) + '. '
             'Each holds seed, the 200-item order, and per item: permutation new->source '
             'letter, remapped key, raw, pred (new letter), method, ct, finish, secs.\n')
    open(os.path.join(EVAL, 'SHUFFLE_RESULTS.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print('wrote SHUFFLE_RESULTS.md with', len(perms), 'permutations')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if args[0] == '--report':
        seeds = []
        for fn in sorted(os.listdir(EVAL)):
            if fn.startswith('shuffle_') and fn.endswith('.json'):
                seeds.append(fn[len('shuffle_'):-len('.json')])
        report(seeds)
        return
    seed = args[0]
    budget = 540.0
    if '--budget' in args:
        budget = float(args[args.index('--budget') + 1])
    run(seed, budget)


if __name__ == '__main__':
    main()
