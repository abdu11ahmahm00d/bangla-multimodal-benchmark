import json, io, os, math
from collections import Counter

d = json.load(open('eval/pilot_run.json', encoding='utf-8'))
FMTS = ('A', 'B', 'C', 'D')

gt = Counter(v['gt'] for v in d.values())
print('ground-truth distribution in the sample (n=%d):' % len(d))
for k in 'ABCD':
    print('  %s  %2d  %5.1f%%' % (k, gt[k], 100.0 * gt[k] / len(d)))

maj = max(gt.values())
print('\nmajority-class baseline: %s = %.1f%%' %
      (max(gt, key=gt.get), 100.0 * maj / len(d)))
print('random baseline: %.1f%%' % (100.0 / 4))

print('\nper format:')
print('%-6s %9s %11s %11s %9s' % ('fmt', 'accuracy', 'pred-dist', 'always-A', 'majority'))
for f in FMTS:
    preds = [v['formats'][f]['pred'] for v in d.values()]
    dist = Counter(p for p in preds if p)
    acc = 100.0 * sum(1 for v in d.values() if v['formats'][f]['pred'] == v['gt']) / len(d)
    alwaysA = 100.0 * dist.get('A', 0) / len(preds)
    ds = ' '.join('%s:%d' % (k, dist.get(k, 0)) for k in 'ABCD')
    print('%-6s %8.1f%% %11s %10.1f%% %8.1f%%' %
          (f, acc, ds, alwaysA, 100.0 * maj / len(d)))

def wilson(p, n):
    if n == 0: return (0.0, 0.0)
    z = 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0, c - h), 100 * min(1, c + h))

print('\naccuracy with 95%% CI, and paired difference vs split-MM:')
n = len(d)
base = None
for f in FMTS:
    acc = 100.0 * sum(1 for v in d.values() if v['formats'][f]['pred'] == v['gt']) / n
    lo, hi = wilson(acc / 100.0, n)
    print('  %s  %5.1f%%  [%5.1f, %5.1f]' % (f, acc, lo, hi))
    if f == 'C':
        base = acc

print('\npaired difference (same questions, so CI is much tighter):')
for f in FMTS:
    if f == 'C': continue
    diffs = [(1 if v['formats'][f]['pred'] == v['gt'] else 0) -
             (1 if v['formats']['C']['pred'] == v['gt'] else 0) for v in d.values()]
    m = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / max(len(diffs) - 1, 1))
    se = sd / math.sqrt(len(diffs))
    print('  %s - C  %+6.1f pts  95%% CI [%+.1f, %+.1f]' % (f, 100 * m, 100 * (m - 1.96 * se), 100 * (m + 1.96 * se)))

same = sum(1 for v in d.values() if v['formats']['C']['pred'] == v['formats']['D']['pred'])
print('\nC and D agree on %d/%d questions (%.0f%%)' % (same, n, 100.0 * same / n))
subj = Counter(v['subject'] for v in d.values())
print('subject mix:', dict(subj))