"""auc_convergence.py - T-011: ROC/AUC of verbalized confidence and
metric-convergence curve on the T-006 format-D run.

Label  = 1 if the stage-1 answer is correct, 0 otherwise.
Score  = stated confidence / 100 (higher = more certain).
Items with an unparseable confidence are dropped and counted.
Order  = file order in the run file (never reshuffled between k values).
"""
import json, os, random, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
EVAL = os.path.join(ROOT, 'eval')
SRC = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_t001_confD2.json')
OUT_PNG = os.path.join(EVAL, 'auc_convergence.png')
OUT_MD = os.path.join(EVAL, 'AUC_CONVERGENCE.md')
SEED = 20261005
N_BOOT = 1000


def parse_conf(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        c = float(v)
    else:
        try:
            c = float(str(v).strip())
        except Exception:
            return None
    if not (0.0 <= c <= 100.0):
        return None
    return c


def auc_trap(y, s):
    """ROC by sweeping the threshold over observed scores; AUC by trapezoid."""
    y = np.asarray(y, dtype=float)
    s = np.asarray(s, dtype=float)
    pos, neg = y == 1, y == 0
    npos, nneg = pos.sum(), neg.sum()
    if npos == 0 or nneg == 0:
        return float('nan'), None, None
    ths = np.unique(s)[::-1]           # high -> low
    tpr = [0.0]
    fpr = [0.0]
    for t in ths:
        pred = s >= t
        tpr.append((pred & pos).sum() / npos)
        fpr.append((pred & neg).sum() / nneg)
    tpr.append(1.0)
    fpr.append(1.0)
    # trapezoid rule over the ROC curve
    a = 0.0
    for i in range(1, len(tpr)):
        a += (fpr[i] - fpr[i - 1]) * (tpr[i] + tpr[i - 1]) / 2.0
    return float(a), np.array(fpr), np.array(tpr)


def boot_ci(y, s, seed, n_boot=N_BOOT):
    rng = random.Random(seed)
    n = len(y)
    vals = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        yb = [y[i] for i in idx]
        sb = [s[i] for i in idx]
        if all(v == yb[0] for v in yb):
            continue  # single-class resample has no ROC
        a, _, _ = auc_trap(yb, sb)
        if not np.isnan(a):
            vals.append(a)
    vals = np.array(vals)
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi), len(vals)


def main():
    raw = json.load(open(SRC, encoding='utf-8'))
    ids = list(raw.keys())
    dropped = []
    ids_ok, y, s = [], [], []
    for qid in ids:
        it = raw[qid]
        c = parse_conf(it.get('conf'))
        if c is None:
            dropped.append(qid)
            continue
        ids_ok.append(qid)
        y.append(1.0 if it.get('pred') == it.get('gt') else 0.0)
        s.append(c / 100.0)
    n = len(ids_ok)
    auc, fpr, tpr = auc_trap(y, s)
    lo, hi, nb = boot_ci(y, s, SEED)
    acc = 100.0 * sum(y) / n

    # Convergence in file order: k = 10, 20, ..., n
    ks = [k for k in range(1, n + 1) if k % 10 == 0]
    auc_k, acc_k = [], []
    for k in ks:
        a, _, _ = auc_trap(y[:k], s[:k])
        auc_k.append(a)
        acc_k.append(100.0 * sum(y[:k]) / k)
    auc_k = np.array(auc_k)
    ks = np.array(ks)

    # Convergence rule: for each grid k >= 30, delta(k) = |AUC(k) - AUC(k-20)|
    # (the move over the trailing 20 items).  The settling k is the smallest k
    # such that delta(k') < 0.02 for every grid point k' >= k.
    delta = np.full(len(ks), np.nan)
    for i in range(len(ks)):
        if ks[i] >= 30:
            j = i - 2  # ks grid step is 10 -> 20 items back is 2 steps
            delta[i] = abs(auc_k[i] - auc_k[j])
    settle = None
    for i in range(len(ks)):
        if ks[i] < 30:
            continue
        if all((not np.isnan(delta[j]) and delta[j] < 0.02) for j in range(i, len(ks))):
            settle = int(ks[i])
            break

    # ---- figure: two panels ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))
    ax1.plot(fpr, tpr, color='#1f4e79', lw=2,
             label='AUC = %.3f (95%% CI %.3f-%.3f)' % (auc, lo, hi))
    ax1.plot([0, 1], [0, 1], '--', color='#999999', lw=1, label='chance')
    ax1.set_xlabel('False positive rate')
    ax1.set_ylabel('True positive rate')
    ax1.set_title('ROC: confidence vs correctness (n=%d)' % n)
    ax1.legend(loc='lower right', fontsize=8)
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1.02)
    ax1.grid(alpha=0.3)

    ax2.plot(ks, auc_k, '-o', ms=3, color='#1f4e79', label='AUC (first k items)')
    ax2.set_xlabel('k (items, run order)')
    ax2.set_ylabel('AUC', color='#1f4e79')
    ax2.tick_params(axis='y', labelcolor='#1f4e79')
    ax2.set_ylim(0.35, 0.95)
    ax2.grid(alpha=0.3)
    ax2b = ax2.twinx()
    ax2b.plot(ks, acc_k, '-s', ms=3, color='#c55a11', label='running accuracy (%)')
    ax2b.set_ylabel('Running accuracy (%)', color='#c55a11')
    ax2b.tick_params(axis='y', labelcolor='#c55a11')
    ax2.set_title('AUC and accuracy vs n (n=%d)' % n)
    if settle is not None:
        ax2.axvline(settle, color='#777777', ls=':', lw=1)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2b.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc='lower right', fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=140)
    plt.close(fig)

    gate_hit = (lo <= 0.5 <= hi)
    L = []
    L.append('# ROC/AUC and convergence of verbalized confidence (T-011)\n')
    L.append('Source: `eval/qwen3.5-4b-hauhaucs_t001_confD2.json` (format D, two-stage '
             'confidence). Label = stage-1 answer correct; score = stated confidence / 100.\n')
    L.append('| item | value |')
    L.append('|---|---|')
    L.append('| total items in file | %d |' % len(ids))
    L.append('| dropped (unparseable conf) | %d |' % len(dropped))
    L.append('| n scored | %d |' % n)
    L.append('| stage-1 accuracy | %.1f%% |' % acc)
    L.append('| AUC (trapezoid over swept thresholds) | %.4f |' % auc)
    L.append('| AUC 95%% CI (bootstrap over items, %d resamples, seed %d) | %.4f - %.4f |'
             % (N_BOOT, SEED, lo, hi))
    L.append('| bootstrap resamples usable | %d |' % nb)
    L.append('')
    L.append('## Convergence\n')
    L.append('AUC and running accuracy recomputed on the first k items, k = 10, 20, ..., '
             '%d, in the run file order (no reshuffle between k).\n' % n)
    L.append('Rule: delta(k) = |AUC(k) - AUC(k-20)| on the 10-item grid; the settling k is '
             'the smallest k >= 30 such that delta(k\') < 0.02 for every grid point k\' >= k '
             'and all later points.\n')
    if settle is not None:
        L.append('- Convergence k: **%d** (after this point AUC moves < 0.02 over any '
                 'trailing 20 items).\n' % settle)
    else:
        L.append('- Convergence k: none; AUC still moves >= 0.02 over a trailing 20-item '
                 'window at the end of the run.\n')
    L.append('| k | AUC(k) | accuracy(k) | delta over trailing 20 |')
    L.append('|---|---|---|---|')
    for i in range(len(ks)):
        d = '' if np.isnan(delta[i]) else '%.4f' % delta[i]
        L.append('| %d | %.4f | %.1f%% | %s |' % (ks[i], auc_k[i], acc_k[i], d))
    L.append('')
    L.append('## Gate\n')
    if gate_hit:
        L.append('The AUC 95% CI includes 0.5: no evidence the model distinguishes its own '
                 'correct answers.\n')
    else:
        L.append(('The AUC 95%% CI (%.4f-%.4f) excludes 0.5 (does not include 0.5), so the '
                  'gate is not triggered.\n') % (lo, hi))
    L.append('![ROC and convergence](auc_convergence.png)\n')
    open(OUT_MD, 'w', encoding='utf-8').write('\n'.join(L))

    print('n=%d dropped=%d acc=%.1f AUC=%.4f CI=[%.4f,%.4f] nb=%d settle=%s gate=%s'
          % (n, len(dropped), acc, auc, lo, hi, nb, settle, gate_hit))


if __name__ == '__main__':
    main()
