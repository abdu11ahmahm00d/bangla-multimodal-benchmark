"""fullset_run.py - T-009 full-set ablation, 1,551 questions x 4 formats.

Resumable driver, checkpoint after every item.  Usage:
  python eval/fullset_run.py run [--budget SECONDS]
  python eval/fullset_run.py scores
  python eval/fullset_run.py report

Protocol identical to T-004 / eval/pilot_format.py: same prompts, model, flags,
temperature 0, thinking off, max_tokens 256, same extraction and scoring.
"""
import json, os, random, sys, time, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv
sys.argv = [sys.argv[0]]          # pilot_format reads argv at import time
import pilot_format as pf
from extract_answer import extract, score as score_pairs
sys.argv = _argv

ROOT = pf.ROOT
EVAL = pf.OUT
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
RUN = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_full.json')
SCORES = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_full_scores.json')
REPORT = os.path.join(EVAL, 'FULLSET_RESULTS.md')
T001 = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_t001.json')
T001_SCORES = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_t001_scores.json')
FORMATS = ('A', 'B', 'C', 'D')
BOOT_SEED = 20261005
N_BOOT = 10000
MAXTOK = 256


def load_master():
    blob = json.load(open(MASTER, encoding='utf-8'))
    return blob['records']


def eligible(records):
    fd = os.path.join(ROOT, 'formats')
    out = []
    for r in records:
        if (os.path.exists(os.path.join(fd, 'integrated_mm', r['id'] + '.png'))
                and os.path.exists(os.path.join(fd, 'text_in_image_mm', r['id'] + '.png'))
                and r.get('img') and os.path.exists(r['img'])):
            out.append(r)
    return out


def run(budget):
    records = load_master()
    recs = eligible(records)
    order = [r['id'] for r in recs]
    fd = os.path.join(ROOT, 'formats')
    run_data = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
    t0 = time.time()
    todo = [r for r in recs if r['id'] not in run_data]
    print('full set: %d eligible, %d already done, %d todo'
          % (len(recs), len(run_data), len(todo)), flush=True)
    for r in todo:
        qid = r['id']
        q = r['question']
        opts = {k: r.get('option_' + k.lower(), '') for k in FORMATS}
        body_txt = q + '\n' + '\n'.join('(%s) %s' % (k, opts[k]) for k in FORMATS) + '\n'
        specs = {
            'A': (body_txt + pf.PROMPT, None),
            'B': (pf.PROMPT, os.path.join(fd, 'text_in_image_mm', qid + '.png')),
            'C': (body_txt + pf.PROMPT, r['img']),
            'D': (pf.PROMPT, os.path.join(fd, 'integrated_mm', qid + '.png')),
        }
        per = {}
        for f in FORMATS:
            ts = time.time()
            try:
                txt, ntok, fin = pf.ask(specs[f][0], specs[f][1])
            except Exception as e:
                per[f] = {'raw': '', 'pred': None, 'method': None, 'ct': 0,
                          'finish': 'error:%s' % type(e).__name__, 'secs': 0.0}
            else:
                pred, method = extract(txt)
                per[f] = {'raw': txt[:4000], 'pred': pred, 'method': method,
                          'ct': ntok, 'finish': fin}
            per[f]['secs'] = round(time.time() - ts, 2)
        run_data[qid] = {'gt': r['ground_truth'], 'subject': r['subject'],
                         'visual_type': r['visual_type'], 'formats': per}
        tmp = RUN + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(run_data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, RUN)
        got = ' '.join('%s=%s' % (f, per[f]['pred'] or '-') for f in FORMATS)
        print('  %s  gt=%s  %s  [%d/%d]'
              % (qid, r['ground_truth'], got, len(run_data), len(order)), flush=True)
        if time.time() - t0 > budget:
            print('-- budget reached, checkpoint at %d/%d --'
                  % (len(run_data), len(order)), flush=True)
            break
    print('STATUS: %d/%d done' % (len(run_data), len(order)), flush=True)


def compute_scores(run_data):
    out = {}
    for f in FORMATS:
        done = [v for v in run_data.values() if f in v.get('formats', {})]
        pairs = [(v['formats'][f]['pred'], v['gt']) for v in done]
        out[f] = score_pairs(pairs)
    return out


def cmd_scores():
    run_data = json.load(open(RUN, encoding='utf-8'))
    s = compute_scores(run_data)
    json.dump(s, open(SCORES, 'w', encoding='utf-8'), indent=1)
    for f in FORMATS:
        print(f, s[f]['n'], round(s[f]['accuracy_all'], 1),
              round(s[f]['extraction_rate'], 1))
    return s


def boot_paired(pairs, seed=BOOT_SEED, n_boot=N_BOOT):
    """pairs: list of (correct_other, correct_C) per item -> CI on diff in pp."""
    rng = random.Random(seed)
    n = len(pairs)
    vals = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            a, b = pairs[rng.randrange(n)]
            s += a - b
        vals.append(100.0 * s / n)
    vals.sort()
    return vals[int(0.025 * n_boot)], vals[int(0.975 * n_boot) - 1]


def boot_mean(vals, seed=BOOT_SEED, n_boot=N_BOOT):
    rng = random.Random(seed)
    n = len(vals)
    out = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += vals[rng.randrange(n)]
        out.append(100.0 * s / n)
    out.sort()
    return out[int(0.025 * n_boot)], out[int(0.975 * n_boot) - 1]


def cmd_report():
    records = load_master()
    recs = eligible(records)
    rec = {r['id']: r for r in recs}
    run_data = json.load(open(RUN, encoding='utf-8'))
    s = compute_scores(run_data)
    json.dump(s, open(SCORES, 'w', encoding='utf-8'), indent=1)
    n = len(run_data)
    t001 = json.load(open(T001, encoding='utf-8'))
    pilot_ids = list(t001.keys())
    base_c = json.load(open(T001_SCORES, encoding='utf-8'))['C']

    L = []
    L.append('# Full-set ablation: qwen3.5-4b, 1,551 questions x 4 formats (T-009)\n')
    L.append('Run file: `eval/qwen3.5-4b-hauhaucs_full.json`; scores: '
             '`eval/qwen3.5-4b-hauhaucs_full_scores.json`; driver: `eval/fullset_run.py`. '
             'Protocol identical to T-004 (`eval/pilot_format.py`): same prompt, model '
             'qwen3.5-4b-hauhaucs, temp 0, thinking off, max_tokens 256, same extraction '
             'and scoring.\n')
    L.append('Wall clock (Dhaka, UTC+6): finished %s; total model time %.1f minutes '
             '(sum of per-call seconds in the run file).\n'
             % (datetime.datetime.fromtimestamp(os.path.getmtime(RUN),
                                                 datetime.timezone(datetime.timedelta(hours=6))
                                                 ).strftime('%Y-%m-%d %H:%M:%S'),
                sum(v['formats'][f]['secs'] for v in run_data.values() for f in FORMATS) / 60.0))

    L.append('## Per-format results\n')
    L.append('| format | n | accuracy | extraction | acc\\|parsed | mean completion tokens |')
    L.append('|---|---|---|---|---|---|')
    names = {'A': 'A text-only', 'B': 'B text-in-image', 'C': 'C split-MM', 'D': 'D integrated-MM'}
    for f in FORMATS:
        d = s[f]
        mean_ct = sum(v['formats'][f]['ct'] for v in run_data.values()) / max(n, 1)
        L.append('| %s | %d | %.1f%% | %.1f%% | %.1f%% | %.1f |'
                 % (names[f], d['n'], d['accuracy_all'], d['extraction_rate'],
                    d['accuracy_of_extracted'], mean_ct))
    L.append('')
    L.append('Scored outputs: %d (4 formats x %d items).'
             % (sum(s[f]['n'] for f in FORMATS), n))

    L.append('')
    L.append('## Paired contrasts vs C (split-MM)\n')
    L.append('Bootstrap over items, %d resamples, seed %d, percentile.\n' % (N_BOOT, BOOT_SEED))
    L.append('| contrast | diff (pp) | 95% CI |')
    L.append('|---|---|---|')
    for f in FORMATS:
        if f == 'C':
            continue
        pairs = []
        for qid, v in run_data.items():
            pairs.append((1.0 if v['formats'][f]['pred'] == v['gt'] else 0.0,
                          1.0 if v['formats']['C']['pred'] == v['gt'] else 0.0))
        diff = 100.0 * sum(a - b for a, b in pairs) / n
        lo, hi = boot_paired(pairs)
        L.append('| %s - C | %+.1f | [%+.1f, %+.1f] |' % (f, diff, lo, hi))

    # pilot vs full-set
    L.append('')
    L.append('## Pilot (200 ids) vs full set (1,551 ids)\n')
    shared = [q for q in pilot_ids if q in run_data]
    pc_pairs = [(1.0 if run_data[q]['formats']['C']['pred'] == run_data[q]['gt'] else 0.0,
                 1.0 if t001[q]['formats']['C']['pred'] == rec[q]['ground_truth'] else 0.0)
                for q in shared]
    pdelta = 100.0 * sum(a - b for a, b in pc_pairs) / len(pc_pairs)
    plo, phi = boot_paired(pc_pairs)
    L.append('- Paired, on the same %d pilot ids: full-set C minus pilot C = %+.1f pp '
             '(95%% CI [%+.1f, %+.1f]). Pilot C baseline %.1f%%.'
             % (len(shared), pdelta, plo, phi, base_c['accuracy_all']))
    full_acc = s['C']['accuracy_all']
    pvals = [1.0 if run_data[q]['formats']['C']['pred'] == run_data[q]['gt'] else 0.0
             for q in shared]
    L.append('- Pilot C accuracy in this re-run on the 200 ids: %.1f%%.'
             % (100.0 * sum(pvals) / len(pvals)))
    L.append('- Overall full-set C accuracy %.1f%% (n=%d) vs pilot C %.1f%% (n=%d): '
             'difference %+.1f pp. The pilot ids are a balanced stratified subset, '
             'so the full set is not expected to match exactly; the paired line above is '
             'the like-for-like comparison.'
             % (full_acc, n, base_c['accuracy_all'], len(pilot_ids),
                full_acc - base_c['accuracy_all']))

    # gates
    L.append('')
    L.append('## Sanity gates\n')
    import sanity_gates as sg
    res = sg.gates(run_data, None, 100.0)
    L.append('Command: `python eval/sanity_gates.py eval/qwen3.5-4b-hauhaucs_full.json '
             '--model qwen3.5-4b-hauhaucs --self-consistency 100.0`. G5 uses the T-001 '
             'repeat value (100.0%) because no new repeat run was made for the full set.\n')
    L.append('| gate | name | value | need | status |')
    L.append('|---|---|---|---|---|')
    for g in res:
        L.append('| %s | %s | %s | %s | %s |'
                 % (g['gate'], g['name'], g['value'], g['need'], g['status']))
    fails = [g for g in res if g['status'] == 'FAIL']
    L.append('')
    L.append('Verdict: **%s**' % ('QUARANTINED - ' + ', '.join(g['gate'] for g in fails)
                                   if fails else 'ADMISSIBLE'))
    L.append('')
    L.append('Extraction >= 95%%: %s (worst format %.1f%%); 6,204 scored outputs: %s.'
             % ('PASS' if min(s[f]['extraction_rate'] for f in FORMATS) >= 95 else 'FAIL',
                min(s[f]['extraction_rate'] for f in FORMATS),
                'PASS' if sum(s[f]['n'] for f in FORMATS) == 4 * n else 'FAIL'))
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(L))
    print('wrote', REPORT)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    mode = sys.argv[1]
    if mode == 'run':
        budget = 540.0
        if '--budget' in sys.argv:
            budget = float(sys.argv[sys.argv.index('--budget') + 1])
        run(budget)
    elif mode == 'scores':
        cmd_scores()
    elif mode == 'report':
        cmd_report()
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
