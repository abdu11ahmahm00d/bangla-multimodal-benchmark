import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
m = json.load(open(r'pipeline\out\master.json', encoding='utf-8'))['records']
d = r'collected bangla data\Maria\images'
from PIL import Image

print('Maria files matching page_83/84/85:')
for f in sorted(os.listdir(d)):
    if any(k in f for k in ('page_83', 'page_84', 'page_85')):
        p = os.path.join(d, f)
        im = Image.open(p)
        print(f'   {f:<34} {im.size}')

print('\nrows referencing page_84*:')
for r in m:
    if 'page_84' in (r.get('image_file') or ''):
        print(f"   row {r['row']:>4}  {os.path.basename(r['img'])}")
        print(f"        Q: {r['question'][:82]}")
        print(f"        GT: {r['ground_truth']}  "
              f"A) {r['option_a'][:40]}")

print('\nrows with an EMPTY-LOOKING table image (near-white, mostly header):')
import numpy as np
sus = []
for r in m:
    p = r.get('img') or ''
    if not p or not os.path.exists(p):
        continue
    if r['who'] != 'Maria':
        continue
    im = Image.open(p).convert('L')
    a = np.asarray(im)
    dark = (a < 200).mean()
    if dark < 0.02:
        sus.append((r['row'], os.path.basename(p), im.size, round(float(dark), 4), r['question'][:52]))
for row, p, size, dark, q in sorted(sus):
    print(f'   row {row:>4}  {p:<32} {str(size):<14} ink={dark:.4f}  {q}')
print(f'\n   {len(sus)} Maria rows sit on an essentially blank image')