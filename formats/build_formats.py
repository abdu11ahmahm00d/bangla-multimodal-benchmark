"""
build_formats.py — generate the four VMMU question representations.

VMMU tests four ways of presenting one question. The experiment is diagnostic:
it measures whether a model's failures come from reading text, understanding
the figure, or handling the two interleaved in one image.

  A  Text-only          question + options as plain text, NO image
  B  Text-in-image-MM   question + options rendered as pixels, NO figure
  C  Split-MM           question as text, figure as a separate file
  D  Integrated-MM      question text wrapping AROUND the figure in one image,
                        figure at native source pixel width

C is what we already store. This script generates A, B and D.

Three corrections against the earlier three-question prototype:

  1. Integrated-MM is genuinely interleaved. The prototype rendered text above
     the figure for both B and D, which made the two formats near-identical and
     would have measured nothing. D now floats the figure so the question wraps
     around it, which is what a real exam page looks like and is exactly the
     layout interference VMMU attributes the 6-point gap to.

  2. No answer key anywhere in the inputs. The prototype wrote
     "সঠিক উত্তর: B" into the text-only file, which hands the model the answer.
     A benchmark cannot contain its own labels in the prompt.

  3. No colour cues. The prototype coloured options by letter (A red, B green),
     which is meaningless to a reader and a gift to a vision model. Everything
     is black.

Options render as ক/খ/গ/ঘ because that is what the source textbook uses, and
the eval prompt asks for ক/খ/গ/ঘ or A/B/C/D. ground_truth stays A-D internally
and the mapping is recorded in the manifest.

Bangla needs real OpenType shaping. PIL and matplotlib cannot do it: they emit
codepoints, so ক্ষ renders as three boxes. Chromium has HarfBuzz built in and
renders ক্ষ as one glyph. Do not rewrite this in PIL.
"""
import json, os, sys, io, time, html, base64
from collections import Counter
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
MASTER = os.path.join(ROOT, r'pipeline\out\master.json')
OUT = os.environ.get('FORMATS_OUT', os.path.join(ROOT, 'formats'))
CONTENT_W = 1000 - 64  # body width 1000 minus 32px padding on each side
FONT_LATIN = os.path.join(ROOT, r'fonts\NotoSans-Regular.ttf')
FONT_BN = os.path.join(ROOT, r'fonts\NotoSansBengali-Regular.ttf')

BAN = {'A': 'ক', 'B': 'খ', 'C': 'গ', 'D': 'ঘ'}
BAN_REV = {v: k for k, v in BAN.items()}

for d in ('integrated_mm', 'text_in_image_mm', 'text_only'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

records = json.load(open(MASTER, encoding='utf-8'))['records']
print(f'master records: {len(records)}')

missing = [r for r in records if not os.path.exists(r['img'])]
if missing:
    print(f'  WARNING: {len(missing)} records point at a missing image file')
records = [r for r in records if os.path.exists(r['img'])]
print(f'renderable: {len(records)}')

# FORMATS_LIMIT=n smoke-tests the renderer without touching the full set.
# Existing files are skipped, so a partial run is resumable and safe.
_limit = int(os.environ.get('FORMATS_LIMIT', '0'))
if _limit:
    records = records[:_limit]
    print(f'smoke test: first {_limit} only')


def font_stack():
    # Bengali face carries no Latin, Latin face carries no Bengali. Order matters:
    # the browser falls back per glyph, so Latin resolves first and Bangla second.
    return (f"@font-face{{font-family:'Bn';src:url('file:///"
            f"{FONT_BN.replace(chr(92), '/')}');font-display:block}}"
            f"@font-face{{font-family:'Lat';src:url('file:///"
            f"{FONT_LATIN.replace(chr(92), '/')}');font-display:block}}")


STYLE = """
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Lat','Bn',sans-serif;background:#fff;color:#000;
     font-size:16px;line-height:1.6;padding:28px 32px;width:1000px}
.q{font-size:17px;margin-bottom:10px}
ol{list-style:none}
li{font-size:15.5px;margin:2px 0}
.figwrap{text-align:center}
.figwrap img{max-width:100%;height:auto}
/* Integrated-MM only. The figure floats right at its native source pixel
   width and the question plus options flow around it, so text and visual
   genuinely interleave in one image -- which is what makes this format
   harder and is the whole point of the experiment. No width cap: shrinking
   the figure would change what the model sees. */
.interleaved .figwrap{float:right;margin:0 0 12px 22px}
.interleaved .figwrap img{display:block;max-width:none;height:auto}
"""

CHROME = os.path.expanduser(
    r'~\.cache\hyperframes\chrome\chrome-headless-shell')
HIDE_ANSWER = """<div style="position:absolute;left:-9999px">সঠিক উত্তর:</div>"""


def launch(pw):
    """Prefer a Chromium already on this machine over downloading one.

    Playwright's own browser build is absent and installing it costs ~150 MB on
    a disk with 8 GB free. Three alternatives exist, in order of preference.
    """
    import glob
    cands = sorted(glob.glob(os.path.join(CHROME, '**', 'chrome-headless-shell.exe'),
                             recursive=True))
    try:
        return pw.chromium.launch(executable_path=cands[-1])
    except Exception as e:
        print(f'  bundled chromium unavailable ({type(e).__name__}), '
              f'trying Edge')
        return pw.chromium.launch(channel='msedge')


def opt(r, c):
    """master.json stores option keys lowercase: option_a .. option_d"""
    return r.get('option_' + c.lower()) or ''


def block(r):
    """Question + options, escaped. Never contains the answer."""
    q = html.escape(r['question'] or '')
    items = ''.join(
        f'<li>{BAN[c]}. {html.escape(opt(r, c))}</li>' for c in 'ABCD')
    return (f'<div class="q">{q}</div>'
            f'<ol class="opts">{items}</ol>')


def img_tag(r, width=None, content_w=CONTENT_W):
    b64 = base64.b64encode(open(r['img'], 'rb').read()).decode()
    if width is not None:
        ml = 22 if width + 22 <= content_w else 0
        return (f'<div class="figwrap" style="width:{width}px;margin-left:{ml}px">'
                f'<img style="width:{width}px;max-width:none;height:auto" '
                f'src="data:image/png;base64,{b64}"></div>')
    return (f'<div class="figwrap"><img src="data:image/png;base64,{b64}"></div>')


def page(inner, cls='', page_w=1000):
    extra = '' if page_w == 1000 else f'body{{width:{page_w}px}}'
    return (f'<!DOCTYPE html><html lang="bn"><head><meta charset="utf-8">'
            f'<style>{font_stack()}{STYLE}{extra}</style></head>'
            f'<body class="{cls}">{HIDE_ANSWER}{inner}</body></html>')


def shoot(pg, doc, out, width=1000):
    """Render and capture, cropped to the content.

    A fixed tall viewport leaves hundreds of pixels of whitespace below the
    question, which inflates the image and gives an OCR system nothing to read.
    Measure the document and resize the viewport to match instead.
    """
    pg.set_viewport_size({'width': width, 'height': 120})
    pg.set_content(doc, wait_until='load')
    pg.wait_for_function("Array.from(document.images).every(i => i.complete)")
    h = pg.evaluate(
        "Math.ceil(Math.max(document.body.scrollHeight,"
        " document.documentElement.scrollHeight))")
    pg.set_viewport_size({'width': width, 'height': max(80, min(h + 4, 4000))})
    pg.wait_for_timeout(20)
    pg.screenshot(path=out, full_page=True)
    fig_w = pg.evaluate(
        "(() => {const i=document.querySelector('img');"
        " return i ? i.getBoundingClientRect().width : null})()")
    return fig_w


def text_only(r):
    lines = [r['question'] or '', '']
    lines += [f'{BAN[c]}. {opt(r, c)}' for c in 'ABCD']
    return '\n'.join(lines) + '\n'


def _load(name, default):
    p = os.path.join(OUT, name)
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return default


man, done = [], Counter()
b_heights, d_widths, d_widened = [], [], []
d_rendered = {w['id']: w['rendered_width']
              for w in _load('D_figure_widths.json', [])}
old_b = {x['id']: x for x in _load('B_heights.json', [])}
t0 = time.time()
with sync_playwright() as p:
    browser = launch(p)
    page_ = browser.new_page(viewport={'width': 1000, 'height': 900},
                             device_scale_factor=1)

    for i, r in enumerate(records, 1):
        rid = r['id']
        row = {'id': rid, 'subject': r['subject'],
               'visual_type': r['visual_type'], 'who': r['who'],
               'sheet': ' '.join(r['sheet'].split()), 'row': r['row'],
               'ground_truth': r['ground_truth'],
               'ground_truth_bn': BAN[r['ground_truth']],
               'image_source': r['img']}

        # D — Integrated-MM: text wraps around a floated figure at native
        # source pixel width. The figure must come FIRST in the DOM; a float
        # only affects content after it, so putting it last just drops it below
        # the text. A source wider than the content column is not resized: the
        # page is widened to source_width + 64 + 260 so the figure keeps its
        # native width and a 260px text column still wraps beside it. Widened
        # ids are recorded in D_native_width_widened.json.
        src_w = Image.open(r['img']).size[0]
        f = os.path.join(OUT, 'integrated_mm', rid + '.png')
        page_w = src_w + 64 + 260 if src_w > CONTENT_W else 1000
        if page_w != 1000:
            d_widened.append({'id': rid, 'source_width': src_w,
                              'page_width': page_w})
        if not os.path.exists(f):
            rw = shoot(page_, page(img_tag(r, src_w, page_w - 64) + block(r),
                                   'interleaved', page_w), f, width=page_w)
        else:
            rw = d_rendered.get(rid)
        rw = float(rw) if rw is not None else float('nan')
        d_rendered[rid] = rw
        d_widths.append({'id': rid, 'source_width': src_w,
                         'rendered_width': rw})
        row['integrated_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['D'] += 1

        # B — Text-in-image-MM: question + options as pixels only, NO figure.
        # Text only, no img_tag, no base64, no <img>.
        f = os.path.join(OUT, 'text_in_image_mm', rid + '.png')
        if not os.path.exists(f):
            shoot(page_, page(block(r)), f)
            b_height = Image.open(f).size[1]
            ref_h = shoot(page_, page(block(r)),
                          os.path.join(OUT, '_b_ref_tmp.png'))
            ref_h = Image.open(os.path.join(OUT, '_b_ref_tmp.png')).size[1]
            try:
                os.remove(os.path.join(OUT, '_b_ref_tmp.png'))
            except OSError:
                pass
        else:
            b_height = Image.open(f).size[1]
            ref_h = old_b.get(rid, {}).get('text_only_height', b_height)
        b_heights.append({'id': rid, 'b_height': b_height,
                          'text_only_height': ref_h})
        row['text_in_image_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['B'] += 1

        # A — Text-only: no image, and no answer
        f = os.path.join(OUT, 'text_only', rid + '.txt')
        if not os.path.exists(f):
            open(f, 'w', encoding='utf-8').write(text_only(r))
        row['text_only'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['A'] += 1

        man.append(row)

        if i % 100 == 0 or i == len(records):
            el = time.time() - t0
            print(f'  {i}/{len(records)}  {el:6.0f}s  '
                  f'{el/i:.2f}s/item  eta {(len(records)-i)*el/i/60:.1f}min',
                  flush=True)
            json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w',
                                encoding='utf-8'), ensure_ascii=False, indent=1)
            json.dump(b_heights, open(os.path.join(OUT, 'B_heights.json'), 'w',
                                      encoding='utf-8'), indent=1)
            json.dump(d_widths, open(os.path.join(OUT, 'D_figure_widths.json'),
                                     'w', encoding='utf-8'), indent=1)
            json.dump(d_widened, open(os.path.join(OUT, 'D_native_width_widened.json'),
                                     'w', encoding='utf-8'), indent=1)
            json.dump({'total': len(records), 'done': i, 'done_counts': dict(done),
                       's_per_item': round(el / i, 3),
                       'eta_min': round((len(records) - i) * el / i / 60, 1),
                       'widened': len(d_widened),
                       'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')},
                      open(os.path.join(OUT, 'REBUILD_T001.json'), 'w',
                           encoding='utf-8'), indent=1)

    browser.close()

json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(b_heights, open(os.path.join(OUT, 'B_heights.json'), 'w',
                          encoding='utf-8'), indent=1)
json.dump(d_widths, open(os.path.join(OUT, 'D_figure_widths.json'), 'w',
                         encoding='utf-8'), indent=1)
json.dump(d_widened, open(os.path.join(OUT, 'D_native_width_widened.json'), 'w',
                         encoding='utf-8'), indent=1)
json.dump({'total': len(records), 'done': len(records),
           'done_counts': dict(done), 's_per_item': round((time.time()-t0)/len(records), 3),
           'eta_min': 0.0, 'widened': len(d_widened),
           'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')},
          open(os.path.join(OUT, 'REBUILD_T001.json'), 'w', encoding='utf-8'),
          indent=1)

print(f'\ncomplete in {time.time()-t0:.0f}s')
for k in 'ABD':
    print(f'  format {k}: {done[k]}')
MB = 1024 * 1024
tot = sum(os.path.getsize(os.path.join(dp, f))
          for dp, _, fs in os.walk(OUT) for f in fs)
print(f'\noutput: {OUT}  ({tot/MB:.1f} MB)')
print(f'manifest rows: {len(man)}')