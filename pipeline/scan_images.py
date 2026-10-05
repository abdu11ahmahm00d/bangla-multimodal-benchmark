"""Scan every image for degenerate / unusable files — the check the pipeline does not do."""
import json, os, sys, io, glob
from collections import defaultdict
from PIL import Image

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'

files = []
for who in sorted(os.listdir(ROOT)):
    for p in glob.glob(os.path.join(ROOT, who, '**', '*'), recursive=True):
        if os.path.isfile(p) and any(t in os.path.basename(p).lower()
                                     for t in ('.png', '.jpg', '.jpeg', '.webp')):
            files.append((who, p))
print(f'scanning {len(files)} images\n')

master = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']
used_by = defaultdict(list)
for r in master:
    if r.get('img'):
        used_by[os.path.normcase(os.path.abspath(r['img']))].append(r)

rows = []
for who, p in files:
    rec = {}
    try:
        with Image.open(p) as im:
            w, h = im.size
            mode = im.mode
        rec['ok'] = True
    except Exception as e:
        rows.append(dict(who=who, path=p, w=0, h=0, mode='UNREADABLE',
                         err=str(e)[:60],
                         q=len(used_by.get(os.path.normcase(os.path.abspath(p)), []))))
        continue
    rows.append(dict(who=who, path=p, w=w, h=h, mode=mode, err=None,
                     q=len(used_by.get(os.path.normcase(os.path.abspath(p)), []))))

DEGENERATE = []
for r in rows:
    if not r['ok'] if 'ok' in r else r['mode'] == 'UNREADABLE':
        DEGENERATE.append(('unreadable', r)); continue
    w, h = r['w'], r['h']
    name = os.path.basename(r['path'])
    long_side, short_side = max(w, h), min(w, h)
    if long_side < 200:
        DEGENERATE.append(('tiny', r))
    elif short_side / long_side < 0.12:
        DEGENERATE.append(('sliver', r))
    elif w * h < 12000:
        DEGENERATE.append(('few-pixels', r))

print('=' * 100)
print('DEGENERATE / UNUSABLE IMAGES')
print('=' * 100)
if not DEGENERATE:
    print('  none')
for kind, r in DEGENERATE:
    tag = f'**{r["q"]} question(s) in the dataset**' if r['q'] else 'unused'
    print(f'  [{kind:12}] {r["who"]:6} {r["w"]}x{r["h"]:>5}  {tag:38} '
          f'{os.path.basename(r["path"])}')

print()
print('=' * 100)
print('SUMMARY')
print('=' * 100)
print(f'  total images scanned : {len(rows)}')
print(f'  degenerate           : {len(DEGENERATE)}')
bad_with_q = [r for _, r in DEGENERATE if r['q'] > 0]
print(f'  ...and USED by a clean question: {len(bad_with_q)}')
print(f'  questions silently attached to an unusable image: {sum(r["q"] for r in bad_with_q)}')

# median aspect for comparison
import statistics
ar = [min(r['w'], r['h']) / max(r['w'], r['h']) for r in rows
      if r.get('w') and r.get('h') and max(r['w'], r['h']) > 0]
print(f'\n  aspect ratio (short/long) across all images:')
print(f'    median {statistics.median(ar):.2f}   10th pct '
      f'{sorted(ar)[len(ar)//10]:.2f}   min {min(ar):.2f}')

json.dump([{k: v for k, v in r.items()} for _, r in DEGENERATE],
          open(os.path.join(PIPE, 'degenerate_images.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)