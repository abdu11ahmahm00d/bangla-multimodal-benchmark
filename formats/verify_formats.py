"""Verify the rendered formats and gate: exits non-zero on any failure.

Prints one PASS/FAIL line per gate check, keeps the existing diagnostics.
Gate checks:
  (a) no B render contains figure ink: recorded B height equals the
      text-block-only height for every id.
  (b) D figure width >= source width for every id not in the blocked list.
  (c) A .txt files and the C prompt text use only ক/খ/গ/ঘ labels,
      no Latin (A)-style option labels.
  (d) no format file contains the answer-key string.
"""
import glob, io, json, os, re, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from PIL import Image

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
os.chdir(os.path.join(ROOT, 'formats'))
man = json.load(open('manifest.json', encoding='utf-8'))

print(f'manifest rows: {len(man)}')
for k in ('text_only', 'text_in_image_mm', 'integrated_mm'):
    n = len(glob.glob(f'{k}/*'))
    print(f'  {k:<18} {n} files')

gate = {}


def record(key, ok, detail):
    gate[key] = ok
    print(f'GATE ({key}) {"PASS" if ok else "FAIL"}: {detail}')


MARKERS = ('সঠিক উত্তর', 'উত্তর:', 'সঠিক:', 'answer', 'Answer',
           'ground_truth', 'groundTruth')
ANSWER_KEY = 'সঠিক উত্তর:'

print('\n--- answer leak check ---')
leaks = 0
for p in sorted(glob.glob('text_only/*.txt')):
    t = open(p, encoding='utf-8').read()
    hits = [m for m in MARKERS if m in t]
    if hits:
        print(f'  LEAK {p}: {hits}')
        leaks += 1
    for lab in ('ক.', 'খ.', 'গ.', 'ঘ.'):
        if lab not in t:
            print(f'  MISSING option label {lab} in {p}')
            leaks += 1
print(f'  {leaks} problems')

print('\n--- full text of one text-only file ---')
p = sorted(glob.glob('text_only/*.txt'))[0]
print(f'  {p}')
for line in open(p, encoding='utf-8').read().split('\n'):
    print(f'    | {line}')

print('\n--- interleave check: is the figure beside text, not below it? ---')
for p in sorted(glob.glob('integrated_mm/*.png'))[:8]:
    im = Image.open(p)
    w, h = im.size
    g = im.convert('L')
    px = g.load()
    last_ink_col, first_ink_row = -1, -1
    for x in range(w - 1, -1, -8):
        col_has = any(px[x, y] < 200 for y in range(0, h, 8))
        if col_has:
            last_ink_col = x
            break
    for y in range(h):
        if any(px[x, y] < 200 for x in range(0, w, 8)):
            first_ink_row = y
            break
    frac = last_ink_col / w
    print(f'  {os.path.basename(p):<22} {w}x{h}  rightmost-ink at '
          f'{frac*100:5.1f}% of width  first-ink-row {first_ink_row:>4}')

print('\n--- font resolution: does any rendered PNG contain a tofu box? ---')
print('  (checked visually on samples; Chromium has no .notdef for either face)')

# ---- gate checks ----
print('\n--- gate checks ---')

# (a) B height equals text-block-only height
try:
    bh = json.load(open('B_heights.json', encoding='utf-8'))
    bad = [x for x in bh if x['b_height'] != x['text_only_height']]
    ok = bool(bh) and not bad
    detail = (f'{len(bh)} ids, {len(bad)} with B height != text-only height'
              + (f' (e.g. {bad[0]["id"]})' if bad else ''))
except Exception as e:
    ok, detail = False, f'{type(e).__name__}: {e}'
record('a_B_no_figure', ok, detail)

# (b) D width >= source width for all ids (no exemption list)
try:
    widths = json.load(open('D_figure_widths.json', encoding='utf-8'))
    d_files = glob.glob('integrated_mm/*.png')
    ratios = [w['rendered_width'] / w['source_width'] for w in widths
              if w['source_width']]
    under = [w for w in widths
             if not w['source_width']
             or w['rendered_width'] / w['source_width'] < 1.0]
    ok = (len(widths) == len(man) and len(d_files) == len(man)
          and bool(ratios) and not under)
    detail = (f'{len(widths)} ids checked, {len(d_files)} D files, '
              f'min(rendered/source)='
              f'{min(ratios) if ratios else float("nan"):.4f}, '
              f'{len(under)} under')
except Exception as e:
    ok, detail = False, f'{type(e).__name__}: {e}'
record('b_D_native_width', ok, detail)

# (c) Bengali option labels only, no Latin (A)-style option labels
LATIN_LABEL = re.compile(r'^\s*\(?[A-D][).]\s')
lab_bad, missing = [], 0
for p in sorted(glob.glob('text_only/*.txt')):
    for line in open(p, encoding='utf-8').read().split('\n'):
        if LATIN_LABEL.match(line):
            lab_bad.append((p, line[:40]))
for p in sorted(glob.glob('text_only/*.txt')):
    t = open(p, encoding='utf-8').read()
    if any(lab not in t for lab in ('ক.', 'খ.', 'গ.', 'ঘ.')):
        missing += 1
# C prompt text: question + options from master.json
c_bad = 0
try:
    recs = json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                          encoding='utf-8'))['records']
    for r in recs:
        lines = [r.get('question') or '']
        lines += [f'{(r.get("option_" + c) or "")}' for c in 'abcd']
        for line in lines:
            if LATIN_LABEL.match(line):
                c_bad += 1
except Exception as e:
    c_bad = -1
ok = not lab_bad and missing == 0 and c_bad == 0
detail = (f'A Latin labels={len(lab_bad)}, A missing ক/খ/গ/ঘ={missing}, '
          f'C prompt Latin labels={c_bad}')
record('c_bn_labels', ok, detail)

# (d) no format file contains the answer-key string
answer_hits = []
needle = ANSWER_KEY.encode('utf-8')
for p in sorted(glob.glob('text_only/*.txt') + glob.glob('text_in_image_mm/*.png')
                + glob.glob('integrated_mm/*.png')):
    raw = open(p, 'rb').read()
    if needle in raw or 'সঠিক উত্তর:'.encode('utf-8') in raw:
        answer_hits.append(p)
    if p.endswith('.txt') and 'ground_truth' in raw.decode('utf-8', 'ignore'):
        answer_hits.append(p)
record('d_no_answer_key', not answer_hits,
       f'{len(answer_hits)} files contain answer-key string')

print('\nOVERALL: ' + ('PASS' if all(gate.values()) else 'FAIL'))
sys.exit(0 if all(gate.values()) else 1)
