"""show_ref.py - print references for specific IDs"""
import json, io, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = {r['id']: r for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))}
for rid in sys.argv[1:]:
    r = rows[rid]
    print(f'--- {rid}  ({r["visual_type"]})  {os.path.basename(r["img"])}')
    for line in r['reference'].split('\n'):
        if line.strip():
            print(f'  {line.strip()}')
print('')
