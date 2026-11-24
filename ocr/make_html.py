"""
make_html.py - render the OCR table as a standalone HTML page for screenshotting.

Reads ocr/full_table.json, the single source of truth. Emits one page with the
two reference-set tables and nothing else: no prose, no notes, no footnotes.
The n / kind / produces columns are omitted by request; the full record stays in
full_table.json and OCR_TABLE.md.
"""
import json, os, io

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'full_table.json'), encoding='utf-8'))

COLS = [('recall', 'recall'), ('f1', 'F1'), ('cer_seq', 'CER-seq'),
        ('cer', 'bagCER'), ('wer', 'WER'), ('bleu', 'BLEU'),
        ('anls_w', 'ANLS-W'), ('anls_c', 'ANLS-C')]


def f(v):
    return ('%.1f' % v) if isinstance(v, (int, float)) else ''


def tbl(key):
    out = []
    for r in rows:
        d = r[key]
        if not d:
            continue
        out.append((r['system'], [f(d.get(k)) for k, _ in COLS]))
    return out


def html_table(rows_):
    h = ['<table><thead><tr><th class="sys">system</th>']
    for _, label in COLS:
        h.append('<th>%s</th>' % label)
    h.append('</tr></thead><tbody>')
    for name, vals in rows_:
        h.append('<tr><td class="sys">%s</td>' % name)
        for v in vals:
            h.append('<td>%s</td>' % v)
        h.append('</tr>')
    h.append('</tbody></table>')
    return '\n'.join(h)


CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
body { background:#0e1116; padding:34px 38px; font-family:'Segoe UI',system-ui,sans-serif; }
h2 { color:#e8edf4; font-size:21px; font-weight:650; letter-spacing:.2px;
     margin:0 0 14px; }
h2 .tag { color:#7f8ea3; font-weight:500; font-size:16px; margin-left:10px; }
.wrap { margin-bottom:34px; }
table { border-collapse:collapse; width:100%; background:#151a21;
        border-radius:10px; overflow:hidden; }
th { background:#1d242e; color:#9fb0c6; font-size:13.5px; font-weight:600;
     text-align:right; padding:11px 15px; letter-spacing:.3px;
     border-bottom:1px solid #2a3340; }
td { color:#dde5ef; font-size:14.5px; text-align:right; padding:10px 15px;
     border-bottom:1px solid #1f2630; font-variant-numeric:tabular-nums; }
tr:last-child td { border-bottom:none; }
th.sys, td.sys { text-align:left; }
td.sys { color:#f0f4f9; font-weight:550; }
tr:hover td { background:#1a202a; }
"""

body = []
body.append('<!DOCTYPE html><html><head><meta charset="utf-8">')
body.append('<style>%s</style></head><body>' % CSS)
body.append('<div class="wrap"><h2>A. Figure-only reference'
            '<span class="tag">can the model read a Bangla figure?</span></h2>')
body.append(html_table(tbl('A_figure')))
body.append('</div>')
body.append('<div class="wrap"><h2>B. Full-page reference'
            '<span class="tag">reproduce everything printed on the page</span></h2>')
body.append(html_table(tbl('B_page')))
body.append('</div></body></html>')

out = os.path.join(OUT, 'ocr_table.html')
io.open(out, 'w', encoding='utf-8').write('\n'.join(body))
print('wrote %s' % out)
