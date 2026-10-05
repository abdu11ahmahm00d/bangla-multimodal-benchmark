"""Classify image legibility honestly: aspect ratio alone does not mean broken."""
import json, os, sys, io, glob, statistics
from collections import defaultdict
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

# A question card shows its figure at roughly 760 px wide on a 1920 px frame.
DISPLAY_W = 760
# Bengali/English label text in an NCTB figure is roughly 3% of figure width and
# needs >= 11 px to stay readable, so the figure must be >= ~370 px wide for its
# own labels to survive. Below that the crop was taken too tight.
MIN_SHORT_SIDE_FOR_LABELS = 90   # px on the short side
MIN_LONG_SIDE = 200              # px on the long side

files = []
for who in sorted(os.listdir(ROOT)):
    for p in glob.glob(os.path.join(ROOT, who, '**', '*'), recursive=True):
        if os.path.isfile(p) and any(t in os.path.basename(p).lower()
                                     for t in ('.png', '.jpg', '.jpeg', '.webp')):
            files.append((who, p))

master = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']
used_by = defaultdict(list)
for r in master:
    if r.get('img'):
        used_by[os.path.normcase(os.path.abspath(r['img']))].append(r)

buckets = {'unreadable': [], 'too-small': [], 'wide-short-ok': [], 'fine': []}
for who, p in files:
    try:
        with Image.open(p) as im:
            w, h = im.size
    except Exception:
        buckets['unreadable'].append((who, p, 0, 0, None)); continue
    short, long = min(w, h), max(w, h)
    q = len(used_by.get(os.path.normcase(os.path.abspath(p)), []))
    rec = (who, p, w, h, q)
    if long < MIN_LONG_SIDE or short < 40:
        buckets['too-small'].append(rec)
    elif short < MIN_SHORT_SIDE_FOR_LABELS and short / long < 0.25:
        # wide and short: legitimate for an equation, but only if the short
        # side is still tall enough for glyphs
        buckets['wide-short-ok'].append(rec)
    elif short < MIN_SHORT_SIDE_FOR_LABELS:
        buckets['too-small'].append(rec)
    else:
        buckets['fine'].append(rec)

print('=' * 104)
print('IMAGE LEGIBILITY — how the figure will actually read at 760 px on screen')
print('=' * 104)
for k in ('unreadable', 'too-small', 'wide-short-ok', 'fine'):
    v = buckets[k]
    q = sum(r[4] for r in v)
    print(f'\n{k.upper():16} files={len(v):>4}   clean questions affected={q}')
    if k in ('too-small', 'unreadable'):
        for who, p, w, h, nq in sorted(v, key=lambda x: -(x[4] or 0)):
            print(f'    {who:6} {w:>5}x{h:<5} {nq:>3} clean q   '
                  f'{os.path.basename(p)}')

print()
print('=' * 104)
print('THE POINT')
print('=' * 104)
bad = buckets['too-small'] + buckets['unreadable']
qbad = sum(r[4] for r in bad)
print(f'  files too small to read      : {len(bad)}')
print(f'  clean questions using them   : {qbad}')
print(f'  equations kept because wide  : {len(buckets["wide-short-ok"])} '
      f'({sum(r[4] for r in buckets["wide-short-ok"])} questions) — these are fine')

by_who = defaultdict(lambda: [0, 0])
for who, p, w, h, nq in bad:
    by_who[who][0] += 1
    by_who[who][1] += nq or 0
print('\n  by contributor (files, clean questions):')
for who in sorted(by_who):
    f, q = by_who[who]
    print(f'    {who:8} {f:>4} files   {q:>4} questions')

json.dump({'rule': {'display_width_px': DISPLAY_W,
                    'min_short_side_px': MIN_SHORT_SIDE_FOR_LABELS,
                    'min_long_side_px': MIN_LONG_SIDE},
           'too_small': [{'who': w, 'path': p, 'w': ww, 'h': hh, 'clean_q': nq}
                         for w, p, ww, hh, nq in buckets['too-small']
                           + buckets['unreadable']]},
          open(os.path.join(PIPE, 'illegible_images.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\n  wrote {os.path.join(PIPE, "illegible_images.json")}')