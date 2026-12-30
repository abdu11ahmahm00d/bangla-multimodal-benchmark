"""confidence_ece.py — reliability table, ECE and Brier score on format D.

Mode 1 (default): eval/qwen3.5-4b-hauhaucs_t001_confD.json (contaminated
single-call run) -> eval/CONFIDENCE_D.md. Kept for reference only.

Mode 2 (`py -X utf8 eval/confidence_ece.py d2`): eval/qwen3.5-4b-hauhaucs_t001_confD2.json
(two-stage run; stage-1 letter from the plain D run, stage 2 asks only for
confidence) -> eval/CONFIDENCE_D2.md and eval/CONFIDENCE_D2.png.

Items with no parseable letter or no parseable confidence are counted and
excluded from the confidence statistics; no value is imputed.
"""
import json, math, os, sys

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval')
REF = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001.json')
MODE = 'd2' if len(sys.argv) > 1 and sys.argv[1] == 'd2' else 'd'

if MODE == 'd2':
    STORE = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001_confD2.json')
    MD = os.path.join(OUT, 'CONFIDENCE_D2.md')
    PNG = os.path.join(OUT, 'CONFIDENCE_D2.png')
else:
    STORE = os.path.join(OUT, 'qwen3.5-4b-hauhaucs_t001_confD.json')
    MD = os.path.join(OUT, 'CONFIDENCE_D.md')
    PNG = os.path.join(OUT, 'CONFIDENCE_D.png')

store = json.load(open(STORE, encoding='utf-8'))
ref = json.load(open(REF, encoding='utf-8'))
n_total = len(store)

valid, no_conf, no_letter, s2_disagree, s2_letter_count = [], [], [], 0, 0
for qid, v in store.items():
    if MODE == 'd2':
        pred = v.get('pred')
        gt = v.get('gt', ref[qid]['gt'])
    else:
        pred = v.get('pred')
        gt = v.get('gt')
    s2 = v.get('stage2_letter')
    if s2:
        s2_letter_count += 1
        if pred is not None and s2 != pred:
            s2_disagree += 1
    correct = (pred == gt) if pred else None
    if v.get('conf') is None or correct is None:
        if v.get('conf') is None:
            no_conf.append(qid)
        if correct is None:
            no_letter.append(qid)
        continue
    valid.append({'id': qid, 'conf': float(v['conf']) / 100.0,
                  'correct': 1 if correct else 0, 'gt': gt, 'pred': pred})

n = len(valid)
print('mode', MODE, 'total', n_total, 'valid', n,
      'no_conf', len(no_conf), 'no_letter', len(no_letter))
assert n > 0

mean_conf = sum(x['conf'] for x in valid) / n
acc = sum(x['correct'] for x in valid) / n
print('mean conf %.1f%%  acc %.1f%%' % (100 * mean_conf, 100 * acc))

bins = [[] for _ in range(10)]
for x in valid:
    b = min(int(x['conf'] * 10), 9)
    bins[b].append(x)

rows = []
ece = 0.0
for i, rowsb in enumerate(bins):
    if rowsb:
        mc = sum(x['conf'] for x in rowsb) / len(rowsb)
        ac = sum(x['correct'] for x in rowsb) / len(rowsb)
    else:
        mc, ac = 0.0, 0.0
    ece += (len(rowsb) / n) * abs(mc - ac)
    rows.append({'bin': '%d-%d%%' % (i * 10, (i + 1) * 10),
                 'n': len(rowsb), 'mean_conf': mc, 'acc': ac})

brier = sum((x['conf'] - x['correct']) ** 2 for x in valid) / n
n_zero = sum(1 for x in valid if round(x['conf'] * 100) == 0)
n_hundred = sum(1 for x in valid if round(x['conf'] * 100) == 100)
print('ECE %.1f pts  Brier %.4f' % (100 * ece, brier))

from collections import Counter
conf_dist = Counter(int(round(x['conf'] * 100)) for x in valid)
print('conf values', sorted(conf_dist.items()))

png_written = False
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5.2, 5.2), dpi=150)
    ax.plot([0, 1], [0, 1], '--', color='gray', lw=1, label='perfect calibration')
    xs = [r['mean_conf'] for r in rows if r['n']]
    ys = [r['acc'] for r in rows if r['n']]
    ns = [r['n'] for r in rows if r['n']]
    ax.plot(xs, ys, 'o-', color='#1f77b4', label='format D')
    for x, y, k in zip(xs, ys, ns):
        ax.annotate('n=%d' % k, (x, y), textcoords='offset points',
                    xytext=(5, 4), fontsize=7)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xlabel('Mean stated confidence')
    ax.set_ylabel('Accuracy')
    ax.set_title('Format D reliability (n=%d), ECE = %.1f pts' % (n, 100 * ece))
    ax.legend(loc='upper left', fontsize=8)
    fig.tight_layout()
    fig.savefig(PNG)
    plt.close(fig)
    png_written = True
    print('wrote', PNG)
except ImportError:
    print('matplotlib not installed; PNG skipped')

orig_acc = 100.0 * sum(1 for v in ref.values()
                       if v['formats']['D']['pred'] == v['gt']) / len(ref)

L = []
if MODE == 'd2':
    L.append('# Verbalized confidence on format D — two-stage, clean (T-006)')
    L.append('')
    L.append('Model: qwen3.5-4b-hauhaucs Q4_K_M on llama.cpp, port 8085, '
             'temp 0, max_tokens 32, thinking off. Stage 1 is NOT re-asked: the '
             'answer letter is the plain format-D prediction from '
             '`eval/qwen3.5-4b-hauhaucs_t001.json`. Stage 2 sends the same D '
             'page plus one line naming the model\'s own stage-1 letter and asks '
             'only for a confidence percentage 0-100, with no new letter. '
             'Parsing and scoring: `eval/confidence_ece.py d2`.')
    L.append('Run: `eval/qwen3.5-4b-hauhaucs_t001_confD2.json`.')
    L.append('')
    L.append('| item count | n |')
    L.append('|---|---|')
    L.append('| total items | %d |' % n_total)
    L.append('| scored (stage-1 letter + confidence parsed) | %d |' % n)
    L.append('| no parseable confidence (stays unscored, never imputed) | %d |' % len(no_conf))
    L.append('| no stage-1 letter | %d |' % len(no_letter))
    L.append('| stage-2 replies that printed a letter | %d |' % s2_letter_count)
    L.append('| stage-2 letters that disagreed with stage 1 | %d |' % s2_disagree)
    L.append('')
    if no_conf:
        L.append('Ids with no parseable confidence (excluded, not imputed): '
                 + ', '.join('`%s`' % q for q in no_conf))
        L.append('')
    L.append('## Reliability table (10 bins, scored items)')
    L.append('')
    L.append('| bin | n | mean confidence | accuracy | gap (conf − acc) |')
    L.append('|---|---|---|---|---|')
    for r in rows:
        gap = (r['mean_conf'] - r['acc']) * 100 if r['n'] else 0.0
        L.append('| %s | %d | %.1f%% | %.1f%% | %+.1f |' % (
            r['bin'], r['n'], 100 * r['mean_conf'], 100 * r['acc'], gap))
    L.append('')
    L.append('## Summary')
    L.append('')
    L.append('- Stage-1 format-D accuracy on the scored items: **%.1f%%** '
             '(plain D run accuracy: %.1f%%)' % (100 * acc, orig_acc))
    L.append('- Mean stated confidence: **%.1f%%**' % (100 * mean_conf))
    L.append('- Calibration gap (mean confidence − accuracy): **%+.1f points**' % (
        100 * (mean_conf - acc)))
    L.append('- ECE (10 bins): **%.1f points**' % (100 * ece))
    L.append('- Brier score for the stage-1 letter being right: **%.4f**' % brier)
    L.append('- Stage-2 letters that disagreed with stage 1: **%d** '
             '(of %d items)' % (s2_disagree, n_total))
    L.append('- Stated confidence exactly 0: **%d**; exactly 100: **%d** '
             '(pile-up at the ends is reported as-is, not smoothed)' % (
                 n_zero, n_hundred))
    L.append('')
    infl = 100 * (mean_conf - acc)
    L.append('## Is the model calibrated when the answer is not re-elicited?')
    L.append('')
    if infl > 2:
        v = ('**Overconfident.** With the answer fixed from the plain D run, the '
             'model states %.1f%% average confidence while it is right on %.1f%% '
             'of those items: inflated by **%+.1f points**. ' % (
                 100 * mean_conf, 100 * acc, infl))
    elif infl < -2:
        v = ('**Underconfident.** Mean stated confidence %.1f%% sits below '
             'accuracy %.1f%% by **%+.1f points**. ' % (
                 100 * mean_conf, 100 * acc, infl))
    else:
        v = ('**Calibrated.** Mean stated confidence %.1f%% is within 2 points '
             'of accuracy %.1f%% (gap %+.1f points). ' % (
                 100 * mean_conf, 100 * acc, infl))
    L.append(v + 'Mean confidence is also %+.1f points above the 47.0%% plain '
             'accuracy the paper quotes for format D, because stated confidence '
             'is %.0f%% and the accuracy is only %.0f%%.' % (
                 100 * mean_conf - orig_acc, 100 * mean_conf, 100 * acc))
    L.append(' This run uses format D with temp 0 and the unshuffled option '
             'order; see `eval/POSITION_BIAS.md`.')
    L.append('')
    L.append('## Contaminated single-call vs clean two-stage')
    L.append('')
    L.append('| elicitation | items | accuracy | mean confidence | ECE |')
    L.append('|---|---|---|---|---|')
    L.append('| single call: letter + confidence together | 200 | 31.5% | 77.0% | 46.0 pts |')
    L.append('| two-stage: plain D letter, then confidence only | %d | %.1f%% | %.1f%% | %.1f pts |' % (
        n, 100 * acc, 100 * mean_conf, 100 * ece))
    L.append('')
    L.append('The single-call row is the contaminated evidence in '
             '`eval/CONFIDENCE_D.md`: asking for confidence in the same call '
             'changed the answering process (D accuracy fell from 47.0% to '
             '31.5%, only 75 of 200 letters matched the plain run). It is kept '
             'untouched for reference and is not used for the calibration claim.')
    L.append('')
    if png_written:
        L.append('![Reliability diagram](CONFIDENCE_D2.png)')
        L.append('')
else:
    L.append('# Verbalized confidence on format D (T-006)')
    L.append('')
    L.append('Model: qwen3.5-4b-hauhaucs Q4_K_M on llama.cpp, port 8085, '
             'temp 0, max_tokens 64, thinking off. Prompt asks for the answer '
             'letter and a confidence percentage in one line, e.g. `{ক} 72`.')
    L.append('Run: `eval/qwen3.5-4b-hauhaucs_t001_confD.json`. '
             'Scoring: `eval/confidence_ece.py`.')
    L.append('')
    L.append('| item count | n |')
    L.append('|---|---|')
    L.append('| total items | %d |' % n_total)
    L.append('| scored (letter + confidence parsed) | %d |' % n)
    L.append('| no parseable confidence | %d |' % len(no_conf))
    L.append('| no parseable letter | %d |' % len(no_letter))
    L.append('')
    L.append('## Reliability table (10 bins, scored items)')
    L.append('')
    L.append('| bin | n | mean confidence | accuracy | gap (conf − acc) |')
    L.append('|---|---|---|---|---|')
    for r in rows:
        gap = (r['mean_conf'] - r['acc']) * 100 if r['n'] else 0.0
        L.append('| %s | %d | %.1f%% | %.1f%% | %+.1f |' % (
            r['bin'], r['n'], 100 * r['mean_conf'], 100 * r['acc'], gap))
    L.append('')
    L.append('## Summary')
    L.append('')
    L.append('- Mean stated confidence: **%.1f%%**' % (100 * mean_conf))
    L.append('- Accuracy (same scored items): **%.1f%%**' % (100 * acc))
    L.append('- Overconfidence (mean confidence − accuracy): **%+.1f points**' % (
        100 * (mean_conf - acc)))
    L.append('- ECE (10 bins): **%.1f points**' % (100 * ece))
    L.append('- Brier score for the letter being right: **%.4f**' % brier)
    L.append('')
    L.append('## Does 47% accuracy come with calibrated confidence?')
    L.append('')
    infl = 100 * (mean_conf - acc)
    L.append('**No.** Confidence is inflated. The model states %.1f%% on '
             'average while it is right on %.1f%% of the same items, an '
             'overconfidence of %+.1f points. This single-call prompt changed '
             'the answering process (accuracy %.1f%% vs 47.0%% plain D; only '
             '%d of %d letters match). See `eval/CONFIDENCE_D2.md` for the '
             'clean two-stage measurement.' % (
                 100 * mean_conf, 100 * acc, infl, 100 * acc,
                 sum(1 for q, v in store.items()
                     if v.get('pred') == ref[q]['formats']['D']['pred']),
                 len(store)))
    L.append('')
    if png_written:
        L.append('![Reliability diagram](CONFIDENCE_D.png)')
        L.append('')

open(MD, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('wrote', MD)
