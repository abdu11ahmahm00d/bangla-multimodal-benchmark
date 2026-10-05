"""Nuha's missing refs vs what is actually on disk, per chapter."""
import json, os, sys, io, glob
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
NCD = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Nuha\image'

q = json.load(open(os.path.join(PIPE, 'quarantine.json'), encoding='utf-8'))['records']
nuha = [r for r in q if r['who'] == 'Nuha'
        and 'image_missing' in r['quarantine']]

by_sheet = defaultdict(set)
for r in nuha:
    by_sheet[' '.join(r['sheet'].split())].add(r['image_file'].strip())

for sheet in sorted(by_sheet, key=lambda s: int(s.replace('Chapter ', '') or 0)):
    on_disk = sorted(os.listdir(os.path.join(NCD, sheet))) \
        if os.path.isdir(os.path.join(NCD, sheet)) else []
    print('=' * 100)
    print(f'{sheet}   ({len(by_sheet[sheet])} distinct missing refs, '
          f'{len(on_disk)} files on disk)')
    print('=' * 100)
    for ref in sorted(by_sheet[sheet]):
        stem = os.path.splitext(ref)[0]
        # files on disk that share the page number or most of the stem
        pg = ref.split('_')[2] if len(ref.split('_')) > 2 else ''
        near = [f for f in on_disk
                if pg and pg in f] or \
               [f for f in on_disk
                if stem.split('_')[-1] in f or f.split('_')[-1] in stem]
        print(f'\n  REF  {ref}')
        if near:
            for f in near[:14]:
                mark = '  <== candidate' if f.lower() == ref.lower() else ''
                print(f'        disk: {f}{mark}')
        else:
            print('        disk: (nothing on this page)')
    print()