"""
verified_vs_all.py - do the reference defects bias the headline OCR numbers?

The Tesseract scores were computed against every reference, verified or not. If
the references I checked are defective in a pattern -- and they look like it,
with the omissions concentrated in dense diagrams -- then the headline numbers
are pessimistic, because a reference that omits a label cannot score that label
as recovered.

This compares Tesseract's scores on the verified subset against the full set.
The difference is the size of the bias, and its sign tells us which way it runs.
"""
import json, io, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import normalise, words as W, cer as cer_seq, token_f1, bleu

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = {r['id']: r for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))}
verdicts = json.load(open(os.path.join(ROOT, 'reference_check_state.json'),
                          encoding='utf-8'))


def agg(items):
    tot = {'n': 0, 'ref': 0, 'hyp': 0, 'inter': 0, 'edits': 0,
           'bleu': 0.0, 'f1': 0.0}
    from collections import Counter
    for r in items:
        truth, hyp = r['reference'], r['tesseract']
        rw, hw = W(truth), W(hyp)
        if not rw or not hw:
            continue
        tot['n'] += 1
        tot['ref'] += len(rw)
        tot['hyp'] += len(hw)
        tot['inter'] += sum((Counter(rw) & Counter(hw)).values())
        tot['edits'] += cer_seq(truth, hyp)
        tot['bleu'] += bleu(truth, hyp)
        tot['f1'] += token_f1(truth, hyp)
    if not tot['n']:
        return None
    p = tot['inter'] / tot['ref']
    rc = tot['inter'] / tot['hyp']
    return {
        'n': tot['n'],
        'word_recall': p * 100,
        'word_precision': rc * 100,
        'token_f1': tot['f1'] / tot['n'],
        'cer_seq': tot['edits'] / tot['n'],
        'bleu': tot['bleu'] / tot['n'],
    }


allfig = [r for r in rows.values() if r.get('reference') and r.get('tesseract')]
verified = [rows[k] for k in verdicts if k in rows]
clean = [rows[k] for k in verdicts if verdicts[k]['verdict'] == 'ok']
imperfect = [rows[k] for k, v in verdicts.items()
             if k in rows and v['verdict'] != 'ok']

print(f'Tesseract on {len(allfig)} references, all unverified  vs  the '
      f'{len(verified)} I checked by eye\n')
print(f'{"set":<34}{"n":>4}{"word recall":>13}{"F1":>8}{"CER":>8}{"BLEU":>8}')
print('-' * 75)
for label, items in (('all references (as published)', allfig),
                     ('verified by eye', verified),
                     ('  - verdict ok only', clean),
                     ('  - verdict partial/unreadable', imperfect)):
    a = agg(items)
    if not a:
        continue
    print(f'{label:<34}{a["n"]:>4}{a["word_recall"]:>12.1f}%'
          f'{a["token_f1"]:>8.1f}{a["cer_seq"]:>8.1f}{a["bleu"]:>8.1f}')

print()
a1, a2 = agg(allfig), agg(clean)
if a1 and a2:
    print(f'effect of verifying the reference:')
    print(f'  word recall  {a1["word_recall"]:.1f}%  ->  {a2["word_recall"]:.1f}%'
          f'   ({a2["word_recall"]-a1["word_recall"]:+.1f} points)')
    print(f'  token-F1     {a1["token_f1"]:.1f}  ->  {a2["token_f1"]:.1f}'
          f'   ({a2["token_f1"]-a1["token_f1"]:+.1f})')
    print(f'  CER          {a1["cer_seq"]:.1f}  ->  {a2["cer_seq"]:.1f}'
          f'   ({a2["cer_seq"]-a1["cer_seq"]:+.1f})')

print()
by_v = {}
for k, v in verdicts.items():
    if k in rows:
        by_v.setdefault(v['verdict'], []).append(rows[k])
print(f'defect rate among verified, by verdict:')
for k, v in sorted(by_v.items()):
    print(f'  {k:<12}{len(v):>4}')
print(f'\nso the published set is {len(verified)}/{len(allfig)} = '
      f'{len(verified)/len(allfig)*100:.0f}% verified, and the unverified '
      f'remainder should be assumed to carry the same defect rate.')
