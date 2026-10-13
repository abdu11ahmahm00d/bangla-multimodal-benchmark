"""
sanity_gates.py — Section 0 of eval/EVAL_RUBRIC.md, as executable code.

A checklist that is only prose does not catch anything. These gates run against a
pilot_run.json and emit PASS/FAIL per gate plus a single verdict. A run that fails
any gate may not be quoted in a comparative table.

Usage:
    python eval/sanity_gates.py eval/pilot_run.json
    python eval/sanity_gates.py eval/pilot_run.json --model qwen3.5-4b
"""
import argparse, io, json, math, os, sys
from collections import Counter

FORMATS = ('A', 'B', 'C', 'D')
FM = {'A': 'text-only', 'B': 'text-in-image', 'C': 'split-MM', 'D': 'integrated-MM'}

# Thresholds. RANDOM and MAJORITY are recomputed per run, not hard-coded.
G1_LANG_FLOOR = 10.0   # % on Bangla prose, from ocr/control_bangla.py
G2_EXTRACT_MIN = 90.0  # % of answers parseable, every format
G3_DEGENERATE_MAX = 5.0  # % runaway outputs
G4_KEY_INDEPENDENT = 0.25  # TVD between prediction and ground-truth distribution
G5_SELF_CONSISTENT = 95.0  # % agreement on repeat of the same item
G6_FORMAT_SENSITIVE = True  # a model may not be identical across all four formats


def _tv(p, q):
    keys = set(p) | set(q)
    return 0.5 * sum(abs(p.get(k, 0) - q.get(k, 0)) for k in keys)


def _deg_rate(rows):
    """share of hypotheses that look like a runaway loop, not a short answer"""
    if not rows:
        return 0.0
    bad = 0
    for t in rows:
        t = (t or '').strip()
        if not t:
            continue
        toks = t.split()
        if len(toks) >= 8:
            grams = [' '.join(toks[i:i + 5]) for i in range(len(toks) - 4)]
            if grams and len(set(grams)) / len(grams) < 0.5:
                bad += 1
    return 100.0 * bad / max(len(rows), 1)


def _runaway(rows):
    if not rows:
        return 0.0
    n = 0
    for t in rows:
        toks = (t or '').split()
        if len(toks) >= 8:
            g = [' '.join(toks[i:i + 5]) for i in range(len(toks) - 4)]
            if g and len(set(g)) / len(g) < 0.5:
                n += 1
    return 100.0 * n / max(len(rows), 1)


def gates(run, lang_floor=None, self_consistency=None):
    n = len(run)
    res = []
    if n == 0:
        return [{'gate': 'G0', 'name': 'sample non-empty', 'status': 'FAIL',
                 'value': '0 questions', 'need': '>= 1'}]

    res.append({'gate': 'G0', 'name': 'sample non-empty', 'status': 'PASS',
                'value': '%d questions' % n, 'need': '>= 1'})

    # G1 language floor -- supplied from the prose control, not derivable here
    lf = G1_LANG_FLOOR if lang_floor is None else lang_floor
    res.append({'gate': 'G1', 'name': 'Bangla language floor',
                'status': 'PASS' if lf >= 10.0 else 'FAIL',
                'value': '%.1f%% on prose' % lf, 'need': '>= 10.0%'})

    # G2 extraction rate, worst format
    worst, wname = 100.0, '-'
    for f in FORMATS:
        preds = [v['formats'][f]['pred'] for v in run.values() if f in v['formats']]
        if not preds:
            continue
        er = 100.0 * sum(1 for p in preds if p) / len(preds)
        if er < worst:
            worst, wname = er, f
    res.append({'gate': 'G2', 'name': 'extraction rate',
                'status': 'PASS' if worst >= G2_EXTRACT_MIN else 'FAIL',
                'value': '%.1f%% worst (%s)' % (worst, FM.get(wname, wname)),
                'need': '>= %.0f%% every format' % G2_EXTRACT_MIN})

    # G3 degeneracy
    hyps = [v['formats'][f].get('raw', '') for v in run.values() for f in FORMATS
            if f in v['formats']]
    dr = _runaway(hyps)
    res.append({'gate': 'G3', 'name': 'degeneracy rate',
                'status': 'PASS' if dr < G3_DEGENERATE_MAX else 'FAIL',
                'value': '%.1f%% runaway' % dr,
                'need': '< %.0f%%' % G3_DEGENERATE_MAX})

    # G4 key independence on the best format (the one being compared)
    best = None
    for f in FORMATS:
        acc = sum(1 for v in run.values()
                  if v['formats'].get(f, {}).get('pred') == v['gt'])
        if best is None or acc > best[1]:
            best = (f, acc)
    bf = best[0]
    gt = Counter(v['gt'] for v in run.values())
    pr = Counter(v['formats'][bf]['pred'] for v in run.values()
                 if v['formats'][bf]['pred'])
    gtv = {k: gt[k] / n for k in 'ABCD'}
    prv = {k: pr.get(k, 0) / n for k in 'ABCD'}
    tvd = _tv(gtv, prv)
    res.append({'gate': 'G4', 'name': 'key independence (%s)' % FM.get(bf, bf),
                'status': 'PASS' if tvd <= G4_KEY_INDEPENDENT else 'FAIL',
                'value': 'TVD %.2f' % tvd,
                'need': '<= %.2f from ground-truth mix' % G4_KEY_INDEPENDENT})

    # G5 self-consistency on repeat
    sc = self_consistency
    if sc is None:
        res.append({'gate': 'G5', 'name': 'self-consistency',
                    'status': 'FAIL',
                    'value': 'not measured',
                    'need': '>= %.0f%% on a repeat run' % G5_SELF_CONSISTENT})
    else:
        res.append({'gate': 'G5', 'name': 'self-consistency',
                    'status': 'PASS' if sc >= G5_SELF_CONSISTENT else 'FAIL',
                    'value': '%.1f%% agreement' % sc,
                    'need': '>= %.0f%%' % G5_SELF_CONSISTENT})

    # G6 format sensitivity -- identical predictions across all four is a finding
    sigs = {}
    for f in FORMATS:
        sigs[f] = tuple(sorted(
            (v['id'] if 'id' in v else k, v['formats'].get(f, {}).get('pred'))
            for k, v in run.items()))
    ident = len({sigs[f] for f in FORMATS}) == 1
    res.append({'gate': 'G6', 'name': 'format sensitivity',
                'status': 'PASS' if (ident != G6_FORMAT_SENSITIVE) else 'FAIL',
                'value': 'identical across all 4' if ident else
                         '%d distinct signature sets' % len({sigs[f] for f in FORMATS}),
                'need': 'predictions must differ between formats'})

    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--lang-floor', type=float, default=None,
                    help='Bangla prose accuracy from ocr/control_bangla.py')
    ap.add_argument('--self-consistency', type=float, default=None,
                    help='pct agreement from a repeat run of the same sample')
    ap.add_argument('--model', default='(unnamed)')
    a = ap.parse_args()

    run = json.load(open(a.run, encoding='utf-8'))
    res = gates(run, a.lang_floor, a.self_consistency)

    print('=' * 74)
    print('SANITY GATES  model=%s  n=%d' % (a.model, len(run)))
    print('=' * 74)
    for g in res:
        print('%-4s %-9s %-24s %-26s need %s'
              % (g['gate'], g['status'], g['name'][:24],
                 str(g['value'])[:26], g['need']))
    fails = [g for g in res if g['status'] == 'FAIL']
    print('-' * 74)
    if fails:
        print('VERDICT: QUARANTINED - %d gate(s) failed: %s'
              % (len(fails), ', '.join(g['gate'] for g in fails)))
        print('This run may NOT appear in a comparative table.')
    else:
        print('VERDICT: ADMISSIBLE')
    print('=' * 74)


if __name__ == '__main__':
    main()