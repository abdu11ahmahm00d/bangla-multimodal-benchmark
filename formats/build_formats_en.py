"""build_formats_en.py - the English arm's renders.

The same 136 items, the same figure crops, English question and options.

  A  text_only        English question + options as text, no image
  B  text_in_image_mm English text as pixels, figure below
  D  integrated_mm    English text wrapping around the figure, one page
  C  split-MM         English text + the original figure file (no render)

VMMU's own English experiment (§4.4) translated only the Split-MM text and kept
the visual crop unchanged. This builds A/B/D as well so the same English arm can
be run through the four-format machinery; the figures are byte-identical to the
Bangla arm, so any diagram-internal text stays Bangla.

Options print as A./B./C./D. in English (the Bangla arm prints ক/খ/গ/ঘ). That is
part of the translation, and the English page reference is written to match.

    python formats/build_formats_en.py
    FORMATS_LIMIT=5 python formats/build_formats_en.py
"""
import base64, html, io, json, os, sys, time
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
MASTER = os.path.join(ROOT, r'pipeline\out\master.json')
TRANS = os.path.join(ROOT, 'ocr', 'english_136.json')
OUT = os.path.join(ROOT, 'formats_en')
FONT_LATIN = os.path.join(ROOT, r'fonts\NotoSans-Regular.ttf')
FONT_BN = os.path.join(ROOT, r'fonts\NotoSansBengali-Regular.ttf')
LABELS = 'ABCD'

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
.interleaved .figwrap{float:right;width:42%;margin:0 0 12px 22px}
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


def img_tag(qid):
    p = master[qid]['img']
    b64 = base64.b64encode(open(p, 'rb').read()).decode()
    return '<div class="figwrap"><img src="data:image/png;base64,%s"></div>' % b64


def page(inner, cls=''):
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<style>%s%s</style></head><body class="%s">%s</body></html>'
            % (font_stack(), STYLE, cls, inner))


def shoot(pg, doc, out, width=1000):
    pg.set_viewport_size({'width': width, 'height': 120})
    pg.set_content(doc, wait_until='load')
    pg.wait_for_function("Array.from(document.images).every(i => i.complete)")
    h = pg.evaluate("Math.ceil(Math.max(document.body.scrollHeight,"
                    " document.documentElement.scrollHeight))")
    pg.set_viewport_size({'width': width, 'height': max(80, min(h + 4, 4000))})
    pg.wait_for_timeout(20)
    pg.screenshot(path=out, full_page=True)


def text_only(qid):
    e = tr[qid]
    lines = [e['question_en'], '']
    lines += ['%s. %s' % (c, e['options_en'][c]) for c in LABELS]
    return '\n'.join(lines) + '\n'


man, done = [], Counter()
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

        f = os.path.join(OUT, 'integrated_mm', qid + '.png')
        if not os.path.exists(f):
            shoot(pg, page(img_tag(qid) + block(qid), 'interleaved'), f)
        row['integrated_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['D'] += 1

        f = os.path.join(OUT, 'text_in_image_mm', qid + '.png')
        if not os.path.exists(f):
            shoot(pg, page(block(qid) + img_tag(qid)), f)
        row['text_in_image_mm'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['B'] += 1

        f = os.path.join(OUT, 'text_only', qid + '.txt')
        if not os.path.exists(f):
            open(f, 'w', encoding='utf-8').write(text_only(qid))
        row['text_only'] = os.path.relpath(f, ROOT).replace('\\', '/')
        done['A'] += 1

        man.append(row)
        if i % 20 == 0 or i == len(ids):
            print('  %d/%d  %.0fs' % (i, len(ids), time.time() - t0), flush=True)
            json.dump(man, open(os.path.join(OUT, 'manifest_en.json'), 'w',
                                encoding='utf-8'), ensure_ascii=False, indent=1)
    browser.close()

json.dump(man, open(os.path.join(OUT, 'manifest_en.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\ncomplete in %.0fs' % (time.time() - t0))
for k in 'ABD':
    print('  format %s: %d' % (k, done[k]))
print('manifest rows: %d' % len(man))
