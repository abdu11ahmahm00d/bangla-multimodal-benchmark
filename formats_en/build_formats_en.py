"""build_formats_en.py - English arm renders at T-001 parity.

Same 136 items, same figure crops, English question and options.

  A  text_only        English question + options as text, no image
  B  text_in_image_mm English text as pixels, NO figure
  D  integrated_mm    English text wrapping around the figure at native source
                      pixel width, one page (widened when the source is wider
                      than the content column)
  C  split-MM         English text + the original figure file (no render)

Options print as A./B./C./D. (English arm convention).

    python formats_en/build_formats_en.py
    FORMATS_LIMIT=5 python formats_en/build_formats_en.py
"""
import base64, html, io, json, os, sys, time
from collections import Counter
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
MASTER = os.path.join(ROOT, r'pipeline\out\master.json')
TRANS = os.path.join(ROOT, 'ocr', 'english_136.json')
OUT = os.path.join(ROOT, 'formats_en')
FONT_LATIN = os.path.join(ROOT, r'fonts\NotoSans-Regular.ttf')
FONT_BN = os.path.join(ROOT, r'fonts\NotoSansBengali-Regular.ttf')
LABELS = 'ABCD'
CONTENT_W = 1000 - 64

for d in ('integrated_mm', 'text_in_image_mm', 'text_only'):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

master = {r['id']: r for r in json.load(open(MASTER, encoding='utf-8'))['records']}
tr = json.load(open(TRANS, encoding='utf-8'))
ids = [r['id'] for r in json.load(open(os.path.join(ROOT, 'ocr', 'ocr_subset.json'),
                                       encoding='utf-8'))
       if r.get('reference') and r['id'] in tr]
print('translated baseline items: %d' % len(ids))

_limit = int(os.environ.get('FORMATS_LIMIT', '0'))
if _limit:
    ids = ids[:_limit]
    print('smoke test: first %d' % _limit)

STYLE = """
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Lat','Bn',sans-serif;background:#fff;color:#000;
     font-size:16px;line-height:1.6;padding:28px 32px;width:1000px}
.q{font-size:17px;margin-bottom:10px}
ol{list-style:none}
li{font-size:15.5px;margin:2px 0}
.figwrap{text-align:center}
.figwrap img{max-width:100%;height:auto}
.interleaved .figwrap{float:right;margin:0 0 12px 22px}
.interleaved .figwrap img{display:block;max-width:none;height:auto}
"""

CHROME = os.path.expanduser(r'~\.cache\hyperframes\chrome\chrome-headless-shell')


def font_stack():
    return ("@font-face{font-family:'Bn';src:url('file:///%s');font-display:block}"
            "@font-face{font-family:'Lat';src:url('file:///%s');font-display:block}"
            % (FONT_BN.replace(chr(92), '/'), FONT_LATIN.replace(chr(92), '/')))


def launch(pw):
    import glob
    cands = sorted(glob.glob(os.path.join(CHROME, '**', 'chrome-headless-shell.exe'),
                             recursive=True))
    try:
        return pw.chromium.launch(executable_path=cands[-1])
    except Exception:
        print('  bundled chromium unavailable, trying Edge')
        return pw.chromium.launch(channel='msedge')


def block(qid):
    e = tr[qid]
    q = html.escape(e['question_en'])
    items = ''.join('<li>%s. %s</li>' % (c, html.escape(e['options_en'][c]))
                    for c in LABELS)
    return '<div class="q">%s</div><ol>%s</ol>' % (q, items)


def img_tag(qid, width=None, content_w=CONTENT_W):
    p = master[qid]['img']
    b64 = base64.b64encode(open(p, 'rb').read()).decode()
    if width is not None:
        ml = 22 if width + 22 <= content_w else 0
        return ('<div class="figwrap" style="width:%dpx;margin-left:%dpx">'
                '<img style="width:%dpx;max-width:none;height:auto" '
                'src="data:image/png;base64,%s"></div>'
                % (width, ml, width, b64))
    return '<div class="figwrap"><img src="data:image/png;base64,%s"></div>' % b64


def page(inner, cls='', page_w=1000):
    extra = '' if page_w == 1000 else 'body{width:%dpx}' % page_w
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<style>%s%s%s</style></head><body class="%s">%s</body></html>'
            % (font_stack(), STYLE, extra, cls, inner))


def shoot(pg, doc, out, width=1000):
    pg.set_viewport_size({'width': width, 'height': 120})
    pg.set_content(doc, wait_until='load')
    pg.wait_for_function("Array.from(document.images).every(i => i.complete)")
    h = pg.evaluate("Math.ceil(Math.max(document.body.scrollHeight,"
                    " document.documentElement.scrollHeight))")
    pg.set_viewport_size({'width': width, 'height': max(80, min(h + 4, 4000))})
    pg.wait_for_timeout(20)
    pg.screenshot(path=out, full_page=True)
    fig_w = pg.evaluate(
        "(() => {const i=document.querySelector('img');"
        " return i ? i.getBoundingClientRect().width : null})()")
    return fig_w


def text_only(qid):
    e = tr[qid]
    lines = [e['question_en'], '']
    lines += ['%s. %s' % (c, e['options_en'][c]) for c in LABELS]
    return '\n'.join(lines) + '\n'


def _load(name, default):
    p = os.path.join(OUT, name)
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return default


man, done = [], Counter()
b_heights, d_widths, d_widened = [], [], []
d_rendered = {w['id']: w['rendered_width']
              for w in _load('D_figure_widths_en.json', [])}
old_b = {x['id']: x for x in _load('B_heights_en.json', [])}
t0 = time.time()
with sync_playwright() as p:
    browser = launch(p)
    pg = browser.new_page(viewport={'width': 1000, 'height': 900},
                          device_scale_factor=1)
    for i, qid in enumerate(ids, 1):
        m = master[qid]
        row = {'id': qid, 'subject': m['subject'], 'visual_type': m['visual_type'],
               'who': m['who'], 'ground_truth': m['ground_truth'],
               'image_source': m['img'], 'lang': 'en',
               'question_en': tr[qid]['question_en'],
               'options_en': tr[qid]['options_en']}

        # D — Integrated-MM: text wraps around floated figure at native source
        # pixel width. Widen page if source wider than content column.
        src_w = Image.open(m['img']).size[0]
        f = os.path.join(OUT, 'integrated_mm', qid + '.png')
        page_w = src_w + 64 + 260 if src_w > CONTENT_W else 1000
        if page_w != 1000:
            d_widened.append({'id': qid, 'source_width': src_w,
                              'page_width': page_w})
        if not os.path.exists(f):
            rw = shoot(pg, page(img_tag(qid, src_w, page_w - 64) + block(qid),
                                'interleaved', page_w), f, width=page_w)
        else:
            rw = d_rendered.get(qid)
        rw = float(rw) if rw is not None else float('nan')
        d_rendered[qid] = rw
        d_widths.append({'id': qid, 'source_width': src_w,
                         'rendered_width': rw})
        row['integrated_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['D'] += 1

        # B — Text-in-image-MM: text block only, NO figure.
        f = os.path.join(OUT, 'text_in_image_mm', qid + '.png')
        if not os.path.exists(f):
            shoot(pg, page(block(qid)), f)
        b_height = Image.open(f).size[1]
        b_heights.append({'id': qid, 'b_height': b_height,
                          'text_only_height': b_height})
        row['text_in_image_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['B'] += 1

        # A — Text-only
        f = os.path.join(OUT, 'text_only', qid + '.txt')
        if not os.path.exists(f):
            open(f, 'w', encoding='utf-8').write(text_only(qid))
        row['text_only'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['A'] += 1

        man.append(row)

        if i % 50 == 0 or i == len(ids):
            el = time.time() - t0
            print('  %d/%d  %.0fs' % (i, len(ids), el), flush=True)
            json.dump(man, open(os.path.join(OUT, 'manifest_en.json'), 'w',
                                encoding='utf-8'), ensure_ascii=False, indent=1)
            json.dump(b_heights, open(os.path.join(OUT, 'B_heights_en.json'), 'w',
                                      encoding='utf-8'), indent=1)
            json.dump(d_widths, open(os.path.join(OUT, 'D_figure_widths_en.json'),
                                     'w', encoding='utf-8'), indent=1)
            json.dump(d_widened, open(os.path.join(OUT, 'D_native_width_widened_en.json'),
                                     'w', encoding='utf-8'), indent=1)
            json.dump({'total': len(ids), 'done': i, 'done_counts': dict(done),
                       'widened': len(d_widened),
                       'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')},
                      open(os.path.join(OUT, 'REBUILD_T001_EN.json'), 'w',
                           encoding='utf-8'), indent=1)
    browser.close()

json.dump(man, open(os.path.join(OUT, 'manifest_en.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(b_heights, open(os.path.join(OUT, 'B_heights_en.json'), 'w',
                          encoding='utf-8'), indent=1)
json.dump(d_widths, open(os.path.join(OUT, 'D_figure_widths_en.json'), 'w',
                         encoding='utf-8'), indent=1)
json.dump(d_widened, open(os.path.join(OUT, 'D_native_width_widened_en.json'), 'w',
                         encoding='utf-8'), indent=1)
json.dump({'total': len(ids), 'done': len(ids), 'done_counts': dict(done),
           'widened': len(d_widened),
           'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S')},
          open(os.path.join(OUT, 'REBUILD_T001_EN.json'), 'w', encoding='utf-8'),
          indent=1)

print('\ncomplete in %.0fs' % (time.time() - t0))
for k in 'ABD':
    print('  format %s: %d' % (k, done[k]))
MB = 1024 * 1024
tot = sum(os.path.getsize(os.path.join(dp, f))
          for dp, _, fs in os.walk(OUT) for f in fs)
print('\noutput: %s  (%.1f MB)' % (OUT, tot / MB))
print('manifest rows: %d' % len(man))
print('widened: %d' % len(d_widened))