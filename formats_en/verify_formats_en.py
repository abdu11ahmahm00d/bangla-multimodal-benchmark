"""Verify the English rendered formats and gate: exits non-zero on any failure.

Prints one PASS/FAIL line per gate check.

Gate checks:
  (a) every B render's height equals a text-block-only render at width 1000.
  (b) every D figure width >= its source width, all 136, no exemption list.
  (c) no format file contains the answer-key string.
  (d) every A .txt and the EN prompt text use Latin A/B/C/D labels only.
"""
import glob, io, json, os, re, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from PIL import Image

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
os.chdir(os.path.join(ROOT, 'formats_en'))
man = json.load(open('manifest_en.json', encoding='utf-8'))

print('manifest rows: %d' % len(man))
for k in ('text_only', 'text_in_image_mm', 'integrated_mm'):
    n = len(glob.glob('%s/*' % k))
    print('  %-18s %d files' % (k, n))

gate = {}


def record(key, ok, detail):
    gate[key] = ok
    print('GATE (%s) %s: %s' % (key, 'PASS' if ok else 'FAIL', detail))


MARKERS = ('ground_truth', 'groundTruth', 'সঠিক উত্তর')

print('\n--- answer leak check ---')
leaks = 0
for p in sorted(glob.glob('text_only/*.txt')):
    t = open(p, encoding='utf-8').read()
    hits = [m for m in MARKERS if m in t]
    if hits:
        print('  LEAK %s: %s' % (p, hits))
        leaks += 1
print('  %d problems' % leaks)

print('\n--- gate checks ---')

# (a) B height equals text-block-only height
try:
    bh = json.load(open('B_heights_en.json', encoding='utf-8'))
    bad = [x for x in bh if x['b_height'] != x['text_only_height']]
    ok = bool(bh) and not bad and len(bh) == len(man)
    detail = '%d ids, %d with B height != text-only height' % (len(bh), len(bad))
except Exception as e:
    ok, detail = False, '%s: %s' % (type(e).__name__, e)
record('a_B_no_figure', ok, detail)

# (b) D width >= source width for all ids, no exemption list
try:
    widths = json.load(open('D_figure_widths_en.json', encoding='utf-8'))
    d_files = glob.glob('integrated_mm/*.png')
    ratios = [w['rendered_width'] / w['source_width'] for w in widths
              if w['source_width']]
    under = [w for w in widths
             if not w['source_width']
             or w['rendered_width'] / w['source_width'] < 1.0]
    ok = (len(widths) == len(man) and len(d_files) == len(man)
          and bool(ratios) and not under)
    detail = ('%d ids checked, %d D files, min(rendered/source)=%.4f, %d under'
              % (len(widths), len(d_files),
                 min(ratios) if ratios else float('nan'), len(under)))
except Exception as e:
    ok, detail = False, '%s: %s' % (type(e).__name__, e)
record('b_D_native_width', ok, detail)

# (c) no format file contains the answer-key string
answer_hits = []
for p in sorted(glob.glob('text_only/*.txt') + glob.glob('text_in_image_mm/*.png')
                + glob.glob('integrated_mm/*.png')):
    raw = open(p, 'rb').read()
    for m in MARKERS:
        if m.encode('utf-8') in raw:
            answer_hits.append(p)
            break
    if p.endswith('.txt'):
        try:
            if 'ground_truth' in raw.decode('utf-8', 'ignore'):
                if p not in answer_hits:
                    answer_hits.append(p)
        except Exception:
            pass
record('c_no_answer_key', not answer_hits,
       '%d files contain answer-key string' % len(answer_hits))

# (d) Latin A/B/C/D labels only in A .txt and EN prompt text
LATIN_LABEL = re.compile(r'^\s*\(?[A-D][).]\s')
lab_bad, missing = [], 0
for p in sorted(glob.glob('text_only/*.txt')):
    for line in open(p, encoding='utf-8').read().split('\n'):
        if LATIN_LABEL.match(line):
            pass
    t = open(p, encoding='utf-8').read()
    for lab in ('A.', 'B.', 'C.', 'D.'):
        if lab not in t:
            missing += 1
            break
# Bengali labels must not appear
bn_bad = 0
for p in sorted(glob.glob('text_only/*.txt')):
    t = open(p, encoding='utf-8').read()
    if any(lab in t for lab in ('ক.', 'খ.', 'গ.', 'ঘ.')):
        bn_bad += 1
# EN prompt text
prompt_bad = 0
try:
    tr = json.load(open(os.path.join(ROOT, 'ocr', 'english_136.json'),
                        encoding='utf-8'))
    for qid, e in tr.items():
        if set(e.get('options_en', {}).keys()) != set('ABCD'):
            prompt_bad += 1
except Exception as e:
    prompt_bad = -1
ok = (bn_bad == 0 and missing == 0 and prompt_bad == 0)
detail = ('A Bengali labels=%d, A missing Latin labels=%d, '
          'EN prompt bad=%d' % (bn_bad, missing, prompt_bad))
record('d_latin_labels', ok, detail)

print('\nOVERALL: ' + ('PASS' if all(gate.values()) else 'FAIL'))
sys.exit(0 if all(gate.values()) else 1)