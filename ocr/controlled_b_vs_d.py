"""
controlled_b_vs_d.py — strictly controlled B vs D comparison.

The first pass was confounded. Formats B and D embedded the figure at
different widths (760px container in B, 920px in D), so D's figure received
about 21% more pixels — yet D still read worse. That points at layout, but a
confounded comparison cannot carry the claim.

This re-renders D with the figure element forced to exactly the width it has
in B, so the ONLY difference between the two pages is:

  B   text block, full width, figure centred BELOW
  D   figure floated right at identical size, text wrapping around it

Same source pixels, same rendered size, same font. Layout is the only variable.

Run after build_formats.py and format_ocr_cost.py.
"""
import base64, html, io, json, os, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r'C:\Users\YourName\Documents\3rd_paper'
sys.path.insert(0, HERE)
from metrics import normalise

from playwright.sync_api import sync_playwright

FONTS = os.path.join(ROOT, 'fonts')
BOLD, BENG = (os.path.join(FONTS, 'NotoSans-Regular.ttf'),
              os.path.join(FONTS, 'NotoSansBengali-Regular.ttf'))
URLB = 'file:///' + BOLD.replace('\\', '/')
URLG = 'file:///' + BENG.replace('\\', '/')

# Figure box width, identical in both arms. build_formats.py gives B a 760px
# container with no padding inside it, so the figure renders at 760px.
FIG_W = 760

CSS = """
@font-face{font-family:'Noto';src:url('%s') format('truetype')}
@font-face{font-family:'NotoBeng';src:url('%s') format('truetype')}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Noto','NotoBeng',sans-serif;background:#fff;padding:26px}
.q{font-size:20px;line-height:1.55;margin-bottom:10px}
.opts{list-style:none;font-size:17px;line-height:1.5}
.opts li{margin:2px 0}
.figwrap{width:%dpx}
.figwrap img{width:100%%;height:auto;display:block}
.D .figwrap{float:right;margin:4px 0 10px 22px}
.D .q,.D .opts{width:100%%}
""" % (URLB, URLG, FIG_W)

BAN = {'A': 'ক', 'B': 'খ', 'C': 'গ', 'D': 'ঘ'}
OUT = os.path.join(HERE, 'controlled')
os.makedirs(OUT, exist_ok=True)

master = {r['id']: r for r in
          json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                         encoding='utf-8'))['records']}
rows = [r for r in json.load(open(os.path.join(HERE, 'format_ocr_cost.json'),
                                  encoding='utf-8'))
        if r.get('q_words') and os.path.exists(r['img'])]
print(f'{len(rows)} items; figure fixed at {FIG_W}px in both arms')


def doc(r, variant):
    b64 = base64.b64encode(open(r['img'], 'rb').read()).decode()
    items = ''.join(f'<li>{BAN[c]}. {html.escape(master[r["id"]]["option_" + c.lower()] or "")}</li>'
                    for c in 'ABCD')
    cls = ' class="D"' if variant == 'D' else ''
    fig = f'<div class="figwrap"><img src="data:image/png;base64,{b64}"></div>'
    q = f'<div class="q">{html.escape(master[r["id"]]["question"])}</div>'
    o = f'<ol class="opts">{items}</ol>'
    # D floats the figure FIRST so text wraps around it; B puts it last so the
    # layout is strictly sequential.
    body = fig + q + o if variant == 'D' else q + o + fig
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8">'
            f'<style>{CSS}</style></head><body{cls}>{body}</body></html>')


with sync_playwright() as p:
    chrome = (os.path.expanduser(
        r'~\.cache\hyperframes\chrome\chrome-headless-shell\win64-152.0.7977.30'
        r'\chrome-headless-shell-win64\chrome-headless-shell.exe'))
    try:
        br = p.chromium.launch(executable_path=chrome)
    except Exception:
        br = p.chromium.launch()

    t0 = time.time()
    for i, r in enumerate(rows, 1):
        rid = r['id']
        for variant in ('B', 'D'):
            path = os.path.join(OUT, f'{variant}_{rid}.png')
            if os.path.exists(path):
                continue
            pg = br.new_page(viewport={'width': 1000, 'height': 400})
            pg.set_content(doc(r, variant), wait_until='load')
            pg.wait_for_function(
                'Array.from(document.images).every(i => i.complete)', timeout=15000)
            h = max(120, min(3000, pg.evaluate(
                'Math.ceil(document.documentElement.scrollHeight)')))
            pg.set_viewport_size({'width': 1000, 'height': h})
            pg.wait_for_timeout(60)
            pg.screenshot(path=path)
            pg.close()
        if i % 25 == 0 or i == len(rows):
            print(f'  {i}/{len(rows)}  {time.time()-t0:.0f}s', flush=True)

    br.close()

# ------------------------------------------------------------------ score
os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

print(f'\nOCR at psm 11 over {len(rows)} controlled pairs ...')
for i, r in enumerate(rows, 1):
    for variant in ('B', 'D'):
        p = os.path.join(OUT, f'{variant}_{r["id"]}.png')
        r['ocr_ctrl_' + variant] = normalise(
            pytesseract.image_to_string(p, lang='ben+eng', config='--psm 11')) \
            if os.path.exists(p) else ''
    if i % 40 == 0 or i == len(rows):
        print(f'  {i}/{len(rows)}', flush=True)

json.dump(rows, open(os.path.join(HERE, 'controlled_b_vs_d.json'), 'w',
                     encoding='utf-8'), ensure_ascii=False, indent=1)

import re
BAN_RE = re.compile(r'[ঀ-৿]')


def toks(s):
    return normalise(s or '').split()


def recall(hyp, ref):
    if not ref:
        return None
    have, hit = Counter(hyp), 0
    for w, n in Counter(ref).items():
        hit += min(n, have.get(w, 0))
    return 100.0 * hit / len(ref)


from collections import Counter, defaultdict
print('\n' + '=' * 84)
print('CONTROLLED B vs D — identical figure size, identical font, layout only')
print('=' * 84)
print(f'{"metric":<34}{"B":>12}{"D":>12}{"B - D":>12}')
print('-' * 84)

for label, refk in (('question+option words', 'all_words'),
                    ('figure words only', 'fig_words')):
    bs, ds = [], []
    for r in rows:
        b = recall(toks(r['ocr_ctrl_B']), r[refk])
        d = recall(toks(r['ocr_ctrl_D']), r[refk])
        if b is not None and d is not None:
            bs.append(b)
            ds.append(d)
    mb, md = sum(bs) / len(bs), sum(ds) / len(ds)
    print(f'{label:<34}{mb:>11.2f}%{md:>11.2f}%{mb-md:>+11.2f}')

# Bangla-only subset, where Tesseract is weakest
for label, refk in (('question+options, Bangla', None),):
    bs, ds = [], []
    for r in rows:
        rb = [w for w in r['all_words'] if BAN_RE.search(w)]
        if not rb:
            continue
        b = recall(toks(r['ocr_ctrl_B']), rb)
        d = recall(toks(r['ocr_ctrl_D']), rb)
        if b is not None and d is not None:
            bs.append(b)
            ds.append(d)
    mb, md = sum(bs) / len(bs), sum(ds) / len(ds)
    print(f'{label:<34}{mb:>11.2f}%{md:>11.2f}%{mb-md:>+11.2f}')

deltas = []
for r in rows:
    b = recall(toks(r['ocr_ctrl_B']), r['all_words'])
    d = recall(toks(r['ocr_ctrl_D']), r['all_words'])
    if b is not None and d is not None:
        deltas.append(b - d)
w = sum(1 for x in deltas if x > 0)
l = sum(1 for x in deltas if x < 0)
print(f'\n  B better on {w}   D better on {l}   identical on {len(deltas)-w-l}')

print('\nby visual type (all words):')
bt = defaultdict(list)
for r in rows:
    b = recall(toks(r['ocr_ctrl_B']), r['all_words'])
    d = recall(toks(r['ocr_ctrl_D']), r['all_words'])
    if b is not None and d is not None:
        bt[r['visual_type']].append(b - d)
for k in sorted(bt):
    v = bt[k]
    print(f'  {k:<13}{len(v):>4}{sum(v)/len(v):>+9.2f}')

print(f'\nwrote controlled_b_vs_d.json')