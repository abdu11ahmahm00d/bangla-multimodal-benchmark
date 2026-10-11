"""list_queue.py - the stratified work queue, with paths, for human verification"""
import json, io, os, sys, random
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
ROWS = json.load(open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8'))
STATE = os.path.join(ROOT, 'reference_check_state.json')

rows = [r for r in ROWS if r.get('reference')]
random.seed(20261006)
by = defaultdict(list)
for r in rows:
    by[r['visual_type']].append(r)
for v in by.values():
    random.shuffle(v)
order, i = [], 0
while len(order) < len(rows):
    added = False
    for t in sorted(by):
        if i < len(by[t]):
            order.append(by[t][i])
            added = True
    if not added:
        break
    i += 1

done = set()
if os.path.exists(STATE):
    done = set(json.load(open(STATE, encoding='utf-8')))
q = [r for r in order if r['id'] not in done]

n = int(sys.argv[1]) if len(sys.argv) > 1 else 24
start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for k, r in enumerate(q[start:start + n], start + 1):
    print(f'{k}|{r["id"]}|{r["visual_type"]}|{r["img"]}')
print(f'\nqueue: {len(q)} remaining of {len(rows)}', file=sys.stderr)
