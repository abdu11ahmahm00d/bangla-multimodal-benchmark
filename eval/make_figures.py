"""make_figures.py - T-010 figures.

1. eval/fig_position_accuracy.png : accuracy by ground-truth letter for A/B/C/D
   (recomputed from eval/qwen3.5-4b-hauhaucs_t001.json; matches POSITION_BIAS.md §2).
2. eval/fig_translation_contrasts.png : paired translation contrasts with 95% CI
   (values from eval/TRANSLATION_RESULTS.md).
"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
EVAL = os.path.join(ROOT, 'eval')
T001 = os.path.join(EVAL, 'qwen3.5-4b-hauhaucs_t001.json')
FORMATS = ('A', 'B', 'C', 'D')
LETTERS = 'ABCD'


def position_accuracy():
    d = json.load(open(T001, encoding='utf-8'))
    acc = {f: {g: [0, 0] for g in LETTERS} for f in FORMATS}
    for qid, v in d.items():
        g = v['gt']
        for f in FORMATS:
            acc[f][g][1] += 1
            if v['formats'][f]['pred'] == g:
                acc[f][g][0] += 1
    return acc


def main():
    acc = position_accuracy()
    ns = {g: acc['A'][g][1] for g in LETTERS}
    x = np.arange(4)
    w = 0.2
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    names = {'A': 'A text-only', 'B': 'B text-in-image', 'C': 'C split-MM', 'D': 'D integrated-MM'}
    colors = {'A': '#4472c4', 'B': '#ed7d31', 'C': '#70ad47', 'D': '#a5a5a5'}
    for i, f in enumerate(FORMATS):
        vals = [100.0 * acc[f][g][0] / acc[f][g][1] for g in LETTERS]
        ax.bar(x + (i - 1.5) * w, vals, w, label=names[f], color=colors[f])
    ax.set_xticks(x)
    ax.set_xticklabels(['gt %s\n(n=%d)' % (g, ns[g]) for g in LETTERS])
    ax.set_ylabel('Accuracy (%)')
    ax.set_xlabel('Ground-truth option letter (option position in the source)')
    ax.set_title('Accuracy by ground-truth letter, qwen3.5-4b, n=200')
    ax.set_ylim(0, 100)
    ax.legend(fontsize=8, loc='upper right')
    ax.grid(axis='y', alpha=0.3)
    fig.text(0.01, 0.01, 'n = 200 items (A 62, B 51, C 48, D 39). Source: '
             'eval/qwen3.5-4b-hauhaucs_t001.json, table in eval/POSITION_BIAS.md section 2.',
             fontsize=7, color='#555555')
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(EVAL, 'fig_position_accuracy.png'), dpi=150)
    plt.close(fig)

    # translation contrasts from TRANSLATION_RESULTS.md
    rows = [
        ('C_EN - C_BN', 12.0, 5.5, 18.5),
        ('A_EN - A_BN', 6.5, 1.0, 12.0),
        ('C_EN - A_EN', 4.5, -0.5, 9.5),
    ]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    y = np.arange(len(rows))[::-1]
    for i, (lab, dlt, lo, hi) in enumerate(rows):
        ax.errorbar(dlt, y[i], xerr=[[dlt - lo], [hi - dlt]], fmt='o',
                    color='#1f4e79', capsize=4, lw=1.6, ms=6)
        ax.text(hi + 0.4, y[i], '%+.1f [%+.1f, %+.1f]' % (dlt, lo, hi),
                va='center', fontsize=8)
    ax.axvline(0, color='#999999', ls='--', lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel('Paired accuracy difference (percentage points)')
    ax.set_xlim(-4, 24)
    ax.set_title('Translation contrasts, qwen3.5-4b, n=200 (95% CI)')
    ax.grid(axis='x', alpha=0.3)
    fig.text(0.01, 0.01, 'n = 200 items per condition. 10,000 paired bootstrap resamples, '
             'seed 20261005, 95% percentile CI. Source: eval/TRANSLATION_RESULTS.md.',
             fontsize=7, color='#555555')
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(EVAL, 'fig_translation_contrasts.png'), dpi=150)
    plt.close(fig)
    print('wrote both figures')


if __name__ == '__main__':
    main()
