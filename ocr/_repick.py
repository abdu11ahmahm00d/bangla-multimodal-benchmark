import json, os, random
from collections import defaultdict

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
           encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
in_use = {i for i in sub if sub[i].get('reference') and i in master}
used_figs = {master[i]['img'] for i in in_use}

# the two new questions that collide; keep their TYPE so counts do not move
victims = {'BIO_14429271': 'table', 'BIO_5271d37e': 'photo'}
print('victims:', victims)

byfig = defaultdict(list)
for i, r in master.items():
    if i not in in_use and r.get('img') and r['img'] not in used_figs \
       and os.path.exists(r['img']):
        byfig[(r['subject'], r['visual_type'], r['img'])].append(i)

random.seed(20261013)
repl = {}
for q, vtype in victims.items():
    cands = [(img, qs) for (s, t, img), qs in byfig.items()
             if s == 'Biology' and t == vtype]
    random.shuffle(cands)
    img, qs = cands[0]
    qs.sort()
    repl[q] = (img, qs[0])
    # reserve so the second pick cannot take the same figure
    del byfig[('Biology', vtype, img)]

for q, (img, nq) in repl.items():
    print('  %s (%s) -> %s on %s' % (q, victims[q], nq, os.path.basename(img)))
json.dump({q: {'img': img, 'qid': nq} for q, (img, nq) in repl.items()},
          open('ocr/_repick.json', 'w'), indent=1)