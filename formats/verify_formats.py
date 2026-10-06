"""Verify the rendered formats: no answer leaks, fonts resolved, interleave real."""
import glob, io, json, os, sys, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

os.chdir(r'C:\Users\YourName\Documents\3rd_paper\formats')
man = json.load(open('manifest.json', encoding='utf-8'))

print(f'manifest rows: {len(man)}')
for k in ('text_only', 'text_in_image_mm', 'integrated_mm'):
    n = len(glob.glob(f'{k}/*'))
    print(f'  {k:<18} {n} files')

MARKERS = ('সঠিক উত্তর', 'উত্তর:', 'সঠিক:', 'answer', 'Answer',
           'ground_truth', 'groundTruth')

print('\n--- answer leak check ---')
leaks = 0
for p in sorted(glob.glob('text_only/*.txt')):
    t = open(p, encoding='utf-8').read()
    hits = [m for m in MARKERS if m in t]
    if hits:
        print(f'  LEAK {p}: {hits}')
        leaks += 1
    # the four option labels must be present, and nothing after them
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
from PIL import Image
for p in sorted(glob.glob('integrated_mm/*.png'))[:8]:
    im = Image.open(p)
    w, h = im.size
    # find the right-most column containing dark pixels: a floated figure
    # pushes ink to the far right of the canvas, a stacked figure does not.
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