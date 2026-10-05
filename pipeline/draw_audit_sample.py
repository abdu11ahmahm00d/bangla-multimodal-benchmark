"""Draw a stratified random audit sample and print a review sheet.

Fixed seed so the draw is reproducible. Proportional to each contributor's
share of the clean set, which keeps the overall error-rate estimate unbiased.
"""
import json, os, random, sys, io
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
SEED = 20261005
TOTAL = 66

m = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']

by_who = defaultdict(list)
for r in m:
    by_who[r['who']].append(r)

# proportional allocation, min 4 per contributor so nobody is invisible
quotas = {}
for w, rows in by_who.items():
    quotas[w] = max(4, round(TOTAL * len(rows) / len(m)))
# trim to TOTAL
while sum(quotas.values()) > TOTAL:
    quotas[max(quotas, key=lambda k: quotas[k])] -= 1

rng = random.Random(SEED)
picked = []
for w, k in quotas.items():
    pool = sorted(by_who[w], key=lambda r: r['id'])
    picked.extend(rng.sample(pool, min(k, len(pool))))

picked.sort(key=lambda r: (r['who'], r['id']))

os.makedirs(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit', exist_ok=True)
manifest = []
for i, r in enumerate(picked, 1):
    img = r['img']
    copy = None
    if img and os.path.exists(img):
        copy = os.path.join(r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit',
                            f'{i:02d}_{os.path.basename(img)}')
        if os.path.abspath(copy) != os.path.abspath(img):
            import shutil
            shutil.copy2(img, copy)
    manifest.append({'n': i, 'who': r['who'], 'sheet': ' '.join(r['sheet'].split()),
                     'row': r['row'], 'subject': r['subject'],
                     'visual_type': r['visual_type'], 'vt_conf': r['visual_type_conf'],
                     'id': r['id'], 'question': r['question'],
                     'options': {c: r['option_' + c] for c in 'abcd'},
                     'ground_truth': r['ground_truth'],
                     'image_file': r['image_file'], 'img': img, 'copy': copy,
                     'img_method': r['img_method']})

json.dump(manifest, open(os.path.join(PIPE, 'audit_sample.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print(f'seed {SEED}   quotas: '
      + ', '.join(f'{w} {k}' for w, k in sorted(quotas.items())))
print(f'{len(picked)} sampled\n' + '=' * 100)
for a in manifest:
    print(f'\n#{a["n"]:02d}  {a["who"]} / {a["sheet"]} row {a["row"]}  '
          f'[{a["subject"]} · {a["visual_type"]} · {a["img_method"]}]')
    print(f'     Q: {a["question"]}')
    for c in 'abcd':
        mark = ' <== ANSWER' if a['ground_truth'].upper() == c.upper() else ''
        print(f'       {c.upper()}) {a["options"][c]}{mark}')
    print(f'     img: {os.path.basename(a["copy"] or "MISSING")}')