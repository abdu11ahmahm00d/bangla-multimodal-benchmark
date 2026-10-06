"""Is the figure at the same scale in format C as in B/D?

format C is the raw source file. Formats B and D embed it in an HTML page
where .figwrap img { max-width:100% } rescales it to the container width. If
that upscale or downscale differs between formats, any difference in OCR
accuracy is a resolution effect, not a layout effect.

Compares the figure's on-page pixel width against its source width.
"""
import glob, io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r'C:\Users\YourName\Documents\3rd_paper'

rows = json.load(open(os.path.join(HERE, 'format_ocr_cost.json'),
                      encoding='utf-8'))
live = [r for r in rows if r.get('q_words')]

print(f'{len(live)} items\n')

print(f'{"format":<24}{"median width":>14}{"mean scale vs C":>18}')
print('-' * 56)

# page container widths from build_formats.py
CONTAINER = {'B': 760, 'D': 920}   # D has float/padding eating width

src_w = []
for r in live:
    if os.path.exists(r['img']):
        src_w.append(Image.open(r['img']).size[0])

import statistics as st
print(f'{"C (source figure)":<24}{st.median(src_w):>14.0f}{1.0:>18.2f}x')

for f, container in CONTAINER.items():
    ratios = []
    for r in live:
        if not os.path.exists(r['img']):
            continue
        sw = Image.open(r['img']).size[0]
        # the rendered page is 1000px wide; the figure occupies the container
        ratios.append(container / sw)
    print(f'{f + " (in page)":<24}{container:>14.0f}'
          f'{st.median(ratios):>17.2f}x')

print('\nfigure widths in the source images:')
qs = st.quantiles(src_w, n=4)
print(f'  min {min(src_w)}  q1 {qs[0]:.0f}  median {st.median(src_w):.0f}'
      f'  q3 {qs[2]:.0f}  max {max(src_w)}')

up = sum(1 for r in live if os.path.exists(r['img'])
         and CONTAINER['B'] / Image.open(r['img']).size[0] > 1.0)
print(f'\nitems whose figure is UPSCALED in B: {up}/{len(live)}')

# the real question: does page width correlate with B-vs-C figure recall?
print('\ncorrelate figure source width with (B figure recall - C figure recall):')
import re
from collections import Counter
BAN = re.compile(r'[ঀ-৿]')
import sys as _s
_s.path.insert(0, HERE)
from metrics import normalise


def toks(s):
    return normalise(s or '').split()


def recall(hyp, ref):
    if not ref:
        return None
    have, hit = Counter(hyp), 0
    for w, n in Counter(ref).items():
        hit += min(n, have.get(w, 0))
    return 100.0 * hit / len(ref)


buckets = {}
for r in live:
    if not os.path.exists(r['img']):
        continue
    sw = Image.open(r['img']).size[0]
    b = recall(toks(r.get('ocr_B')), r['fig_words'])
    c = recall(toks(r.get('ocr_C')), r['fig_words'])
    if b is None or c is None:
        continue
    k = 'source < 400px' if sw < 400 else ('400-800px' if sw < 800 else '> 800px')
    buckets.setdefault(k, []).append(b - c)

print(f'  {"bucket":<16}{"n":>4}{"mean B-C figure recall":>26}')
for k in ('source < 400px', '400-800px', '> 800px'):
    v = buckets.get(k) or []
    if v:
        print(f'  {k:<16}{len(v):>4}{sum(v)/len(v):>+25.2f}')