"""Report min(rendered/source) figure width for format D and gate on it.

Reads formats/D_figure_widths.json and formats/D_native_width_widened.json.
PASS when every id has rendered/source >= 1.0 (no exemption list).
Exits non-zero on FAIL.
"""
import io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.chdir(r'C:\Users\YourName\Documents\3rd_paper\formats')

widths = json.load(open('D_figure_widths.json', encoding='utf-8'))
widened = json.load(open('D_native_width_widened.json', encoding='utf-8'))

rows = widths
ratios = [w['rendered_width'] / w['source_width'] for w in rows
          if w['source_width']]
bad = [w for w in rows
       if not w['source_width'] or w['rendered_width'] / w['source_width'] < 1.0]

if ratios:
    print(f'ids checked: {len(rows)}  widened: {len(widened)}  '
          f'min(rendered/source): {min(ratios):.4f}')
else:
    print(f'ids checked: 0  widened: {len(widened)}  min(rendered/source): n/a')

for w in bad[:20]:
    print(f'  UNDER: {w["id"]} source={w["source_width"]} '
          f'rendered={w["rendered_width"]}')

ok = bool(rows) and not bad
print('PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
