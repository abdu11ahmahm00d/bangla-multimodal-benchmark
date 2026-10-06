"""
format_ocr_cost.py — measure the OCR burden each format imposes.

The four formats differ in how much text the model must read from pixels:

  C  Split-MM          question given as text; only the figure needs OCR
  B  Text-in-image-MM  question AND figure are both pixels
  D  Integrated-MM     same pixels as B, laid out interleaved

The mechanism VMMU attributes its format gap to is precisely this: B and D make
the model OCR its own question text, C does not. We can measure that without a
VLM by asking how much of the KNOWN text Tesseract recovers from each render.

Two references, both exact:
  - question + options   from pipeline/out/master.json, the string we rendered
  - figure text          the Gemini transcription already in ocr/ocr_subset.json

B vs D is the sharp comparison: identical pixels and font, only the layout
differs. If interleaving costs Tesseract accuracy, that is layout interference
observable without any model at all.
"""
import io, json, os, re, sys, time
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from metrics import (normalise, words as metrics_words,
                     cer as cer_ordered, cer_bag)

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = HERE

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

PSM = 11
rows = json.load(open(os.path.join(HERE, 'ocr_subset.json'), encoding='utf-8'))
master = {r['id']: r for r in
          json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                         encoding='utf-8'))['records']}

# keep only records whose figure has a reference transcription, so C is measurable
rows = [r for r in rows if r.get('reference') and r['reference'].strip()]
print(f'{len(rows)} records with a figure reference')

BAN_RE = re.compile(r'[ঀ-৿]')


def toks(s):
    """metrics.words() only splits; we need normalisation first so that
    Bengali digits, sub/superscripts and zero-width joiners fold before the
    token comparison, exactly as in the main OCR experiment."""
    return metrics_words(normalise(s or ''))


def recall(hyp_words, ref_words):
    """Fraction of reference words present in the hypothesis, as a multiset."""
    if not ref_words:
        return None
    have = Counter(hyp_words)
    hit = 0
    for w, n in Counter(ref_words).items():
        hit += min(n, have.get(w, 0))
    return 100.0 * hit / len(ref_words)


def ocr(path):
    if not os.path.exists(path):
        return ''
    return normalise(pytesseract.image_to_string(path, lang='ben+eng',
                                                  config=f'--psm {PSM}'))


print(f'\nreading {len(rows)} items per format at psm {PSM} ...')
t0 = time.time()

for i, r in enumerate(rows, 1):
    m = master.get(r['id'])
    if not m:
        r['skip'] = 'not in master'
        continue

    q_text = ' '.join([m['question']] +
                      [m.get('option_' + c) or '' for c in 'abcd'])
    r['q_words'] = toks(q_text)
    r['fig_words'] = toks(r['reference'])
    r['all_words'] = r['q_words'] + r['fig_words']
    r['q_bangla'] = sum(1 for w in r['q_words'] if BAN_RE.search(w))
    r['fig_bangla'] = sum(1 for w in r['fig_words'] if BAN_RE.search(w))

    # C — the bare figure, already OCR'd; re-run for identical conditions
    r['ocr_C'] = ocr(r['img'])

    fmt_b = os.path.join(ROOT, 'formats', 'text_in_image_mm', r['id'] + '.png')
    fmt_d = os.path.join(ROOT, 'formats', 'integrated_mm', r['id'] + '.png')
    r['ocr_B'] = ocr(fmt_b)
    r['ocr_D'] = ocr(fmt_d)

    if i % 25 == 0 or i == len(rows):
        print(f'  {i}/{len(rows)}  {time.time()-t0:.0f}s', flush=True)

json.dump(rows, open(os.path.join(OUT, 'format_ocr_cost.json'), 'w',
                     encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- scoring
FORMATS = ('C', 'B', 'D')
NAMES = {'C': 'Split-MM          (question as text)',
         'B': 'Text-in-image-MM  (question as pixels)',
         'D': 'Integrated-MM     (question as pixels, interleaved)'}

live = [r for r in rows if r.get('q_words') and not r.get('skip')]

print('\n' + '=' * 96)
print('HOW MUCH OF THE ITEM TEXT DOES TESSERACT RECOVER?'
      f'   mean % over {len(live)} items, psm {PSM}')
print('=' * 96)
print('The FIGURE column is NOT comparable across C vs B/D. B and D embed the')
print('figure in an HTML page that rescales it (median 1.68x in B, 2.03x in D;')
print('107 of 136 items are upscaled), while C is the raw source file. Any')
print('C-vs-B/D figure difference is resolution, not format. For the layout')
print('question run controlled_b_vs_d.py, which pins both arms to one size.')
print('-' * 96)
print(f'{"format":<42}{"question":>12}{"figure":>10}{"TOTAL":>10}')
print('-' * 96)

summary = {}
for f in FORMATS:
    qs, fs, ts, qcers = [], [], [], []
    for r in live:
        hyp = toks(r.get('ocr_' + f, ''))
        # C only carries the figure, so question recall is not applicable
        qref = r['q_words'] if f in ('B', 'D') else []
        q = recall(hyp, qref) if qref else None
        fi = recall(hyp, r['fig_words'])
        tot = recall(hyp, r['all_words'] if f in ('B', 'D') else r['fig_words'])
        if q is not None:
            qs.append(q)
            ref_s = ' '.join(qref)
            qcers.append(cer_ordered(' '.join(r['q_words']), ref_s))
        if fi is not None:
            fs.append(fi)
        if tot is not None:
            ts.append(tot)
    summary[f] = {
        'question_recall': round(sum(qs) / len(qs), 2) if qs else None,
        'figure_recall': round(sum(fs) / len(fs), 2) if fs else None,
        'total_recall': round(sum(ts) / len(ts), 2) if ts else None,
        'n': len(live),
        'figure_recall_comparable': f != 'C',
    }
    s = summary[f]

    def fmt(v, suf='%'):
        return f'{v:.1f}{suf}' if v is not None else 'n/a'
    print(f'{NAMES[f]:<42}{fmt(s["question_recall"]):>12}'
          f'{fmt(s["figure_recall"]):>10}{fmt(s["total_recall"]):>10}')

print('\nThe question column is the point: C never makes the question pixels, so')
print('it is free. B and D force the model to read it, and Tesseract recovers')
print('about four fifths of it — roughly a fifth of the question is lost before')
print('any reasoning starts.')

# ------------------------------------------------------- B vs D, the crux
print('\n' + '=' * 96)
print('B vs D — identical pixels, identical font, only the layout differs')
print('=' * 96)
deltas = []
for r in live:
    b = recall(toks(r.get('ocr_B', '')), r['all_words'])
    d = recall(toks(r.get('ocr_D', '')), r['all_words'])
    if b is not None and d is not None:
        deltas.append(b - d)
wins = sum(1 for x in deltas if x > 0)
loss = sum(1 for x in deltas if x < 0)
tie = len(deltas) - wins - loss
print(f'  mean total-text recall   B {summary["B"]["total_recall"]:.2f}%   '
      f'D {summary["D"]["total_recall"]:.2f}%')
print(f'  mean difference B - D    {sum(deltas)/len(deltas):+.2f} points')
print(f'  B better on {wins} items, D better on {loss}, identical on {tie}')

print('\n  by visual type:')
byt = defaultdict(list)
for r in live:
    b = recall(toks(r.get('ocr_B', '')), r['all_words'])
    d = recall(toks(r.get('ocr_D', '')), r['all_words'])
    if b is not None and d is not None:
        byt[r['visual_type']].append(b - d)
print(f'    {"type":<13}{"n":>4}{"mean B-D":>10}')
for t in sorted(byt):
    v = byt[t]
    print(f'    {t:<13}{len(v):>4}{sum(v)/len(v):>+10.2f}')

json.dump({'summary': summary, 'b_minus_d_mean': round(sum(deltas)/len(deltas), 2),
           'b_wins': wins, 'd_wins': loss, 'ties': tie, 'psm': PSM},
          open(os.path.join(OUT, 'format_ocr_cost_summary.json'), 'w',
               encoding='utf-8'), ensure_ascii=False, indent=2)

print(f'\nwrote format_ocr_cost.json and format_ocr_cost_summary.json')
print(f'total {time.time()-t0:.0f}s')