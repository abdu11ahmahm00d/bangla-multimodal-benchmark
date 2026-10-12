import json, random
from collections import Counter, defaultdict
import os

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
in_use = {i for i in sub if sub[i].get('reference') and i in master}

target = {'BGS': 3, 'Biology': 52, 'Chemistry': 51, 'Physics': 30}
cur = Counter(master[i]['subject'] for i in in_use)
need = {k: target[k] - cur.get(k, 0) for k in target}
print('need:', need)

# group unused questions by their FIGURE so we never add two questions from one
# figure (keeps 1 question per figure, which is the current property of the subset)
byfig = defaultdict(list)
for i, r in master.items():
    if i not in in_use and r.get('img') and os.path.exists(r['img']):
        byfig[r['img']].append(i)
for v in byfig.values():
    v.sort()

figs_by_subject = defaultdict(list)
for img, qs in byfig.items():
    figs_by_subject[master[qs[0]]['subject']].append((img, qs))

random.seed(20261012)
picks = []
for k, n in need.items():
    if n > 0:
        bag = figs_by_subject.get(k, [])
        random.shuffle(bag)
        for img, qs in bag[:n]:
            picks.append((img, qs[0]))
    elif n < 0:
        drop = [i for i in in_use if master[i]['subject'] == k]
        random.shuffle(drop)
        for i in drop[:abs(n)]:
            picks.append((master[i]['img'], None, i))

adds = [p for p in picks if len(p) == 2 and p[1]]
drops = [p[2] for p in picks if len(p) == 3]
print('to ADD  :', len(adds))
for img, q in adds:
    print('   %-14s %-28s %s' % (master[q]['subject'], master[q]['visual_type'], q))
print('to DROP :', len(drops))
for q in drops:
    print('   %-14s %-28s %s' % (master[q]['subject'], master[q]['visual_type'], q))
json.dump({'add': [q for _, q in adds], 'drop': drops},
          open('ocr/_swap.json', 'w'), indent=1)
print()
after = Counter(master[i]['subject'] for i in in_use)
for q in adds:
    after[master[q]['subject']] += 1
for q in drops:
    after[master[q]['subject']] -= 1
print('resulting allocation:', dict(after), 'total', sum(after.values()))