import sys, io, json, os, random
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))

# one per visual_type where possible, seeded, only figures WITH reference text
have = [r for r in rows if r['reference'] and not str(r['reference']).startswith('[')]
by_t = {}
for r in have:
    by_t.setdefault(r['visual_type'], []).append(r)
rng = random.Random(4242)
pick = []
for t, lst in sorted(by_t.items()):
    pick.append(rng.choice(lst))
print(f'{len(pick)} figures to verify, one per visual type\n' + '=' * 92)
for r in pick:
    print(f"\n--- {r['image_file']}  [{r['visual_type']} / {r['who']}]  "
          f"model={r.get('reference_model','-')}")
    print(f"    path: {r['img']}")
    print('    REFERENCE:')
    for line in str(r['reference']).split('\n'):
        if line.strip():
            print(f'      | {line}')
    print(f"    TESSERACT: {str(r['tesseract'])[:90]!r}")
    print(f"    RAPIDOCR : {str(r['rapidocr'])[:90]!r}")