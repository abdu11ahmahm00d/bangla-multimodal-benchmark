import json, os, sys, io
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'

allrows = (json.load(open(os.path.join(PIPE, 'master.json'),
                         encoding='utf-8'))['records']
           + json.load(open(os.path.join(PIPE, 'quarantine.json'),
                            encoding='utf-8'))['records'])
maria = [r for r in allrows if r['who'] == 'Maria']

print('ANY Maria row referencing page 129?')
hits = [r for r in maria if '129' in (r.get('image_file') or '')]
if hits:
    for r in hits:
        print(f"   {r['sheet']} row {r['row']}  img={r['image_file']!r}  "
              f"method={r.get('img_method')}  -> {os.path.basename(r.get('img') or '')}")
        print(f"      Q: {r['question'][:70]}")
else:
    print('   (none — physics_page_129.png is used by NO row)')

print()
print('So physics_page_129.png is an ORPHAN. Who references page 128/130?')
for r in maria:
    f = r.get('image_file') or ''
    if any(k in f for k in ('128', '130')):
        print(f"   {r['sheet']} row {r['row']}  img={f!r}  Q: {r['question'][:56]}")

print()
print('What DOES the blank-image row 129 sit next to? (sheet, rows 125-133)')
for r in sorted(maria, key=lambda x: x['row']):
    if 125 <= r['row'] <= 133:
        print(f"   row {r['row']}  img={(r.get('image_file') or '(blank)')!r:28} "
              f"Q: {r['question'][:56]}")

print()
print('Is physics_page_129.png one of the 65 never-referenced images?')
m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))
used = {os.path.basename(r['img']).lower() for r in m['records'] if r.get('img')}
print('   physics_page_129.png referenced by a clean row:',
      'physics_page_129.png' in used)