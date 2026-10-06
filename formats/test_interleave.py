"""Render the LONGEST questions, which is the real test of interleave."""
import json, os, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper\formats')
os.chdir(r'C:\Users\YourName\Documents\3rd_paper\formats')

import importlib.util
spec = importlib.util.spec_from_file_location('bf', 'build_formats.py')

# build_formats runs at import, so instead just reuse its pieces
from playwright.sync_api import sync_playwright
import base64, html

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
recs = json.load(open(os.path.join(ROOT, r'pipeline\out\master.json'),
                      encoding='utf-8'))['records']
BAN = {'A': 'ক', 'B': 'খ', 'C': 'গ', 'D': 'ঘ'}
FONT_BN = os.path.join(ROOT, r'fonts\NotoSansBengali-Regular.ttf')
FONT_LAT = os.path.join(ROOT, r'fonts\NotoSans-Regular.ttf')

recs.sort(key=lambda r: -(len(r['question'] or '')))
picks = [r for r in recs if os.path.exists(r['img'])][:4]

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


def opt(r, c):
    return r.get('option_' + c.lower()) or ''


with sync_playwright() as pw:
    import glob
    cands = sorted(glob.glob(os.path.expanduser(
        r'~\.cache\hyperframes\chrome\chrome-headless-shell\**\*.exe'),
        recursive=True))
    b = pw.chromium.launch(executable_path=cands[-1])
    pg = b.new_page(viewport={'width': 1000, 'height': 900})
    for r in picks:
        b64 = base64.b64encode(open(r['img'], 'rb').read()).decode()
        items = ''.join(f'<li>{BAN[c]}. {html.escape(opt(r,c))}</li>'
                        for c in 'ABCD')
        doc = (f'<!DOCTYPE html><html lang="bn"><head><meta charset="utf-8">'
               f'<style>@font-face{{font-family:\'Bn\';src:url(\'file:///'
               f'{FONT_BN.replace(chr(92),"/")}\')}}'
               f'@font-face{{font-family:\'Lat\';src:url(\'file:///'
               f'{FONT_LAT.replace(chr(92),"/")}\')}}{STYLE}</style></head>'
               f'<body class="interleaved">'
               f'<div class="figwrap"><img src="data:image/png;base64,'
               f'{b64}"></div>'
               f'<div class="q">{html.escape(r["question"])}</div>'
               f'<ol class="opts">{items}</ol></body></html>')
        pg.set_content(doc, wait_until='load')
        pg.wait_for_function(
            "Array.from(document.images).every(i=>i.complete)")
        out = f'_longtest_{r["id"]}.png'
        pg.screenshot(path=out, full_page=True)
        print(f'  {out}  q={len(r["question"])} chars  {r["visual_type"]}')
    b.close()