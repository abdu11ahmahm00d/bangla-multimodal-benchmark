import json, os
from collections import defaultdict
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
           encoding='utf-8'))['records']}
scored = [i for i in sub if sub[i].get('reference') and i in master]
byfig = defaultdict(list)
for i in scored:
    byfig[master[i]['img']].append(i)
for img, qs in byfig.items():
    if len(qs) > 1:
        print('SHARED:', os.path.basename(img))
        for q in qs:
            print('   ', q, master[q]['subject'], master[q]['visual_type'])