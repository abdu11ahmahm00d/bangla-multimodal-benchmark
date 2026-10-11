"""
verify_reference.py - build the stratified set of figures for human checking

The reference transcriptions have been read by me on 5 of 131 figures. VMMU had
a native speaker verify and correct all 210. Closing that gap needs a person to
look at the figures; it cannot be delegated to another model, because the second
transcription attempt rate-limited out at 12 of 136 figures, and because two
models reading the same blurry label make the same mistake -- which is exactly
the error that matters.

This samples figures stratified by visual_type, so one read pass covers the
spread of formats and gives a usable error rate rather than a single-vantage
look.

    python verify_reference.py next      -> print the next batch to check
    python verify_reference.py save      -> record verdicts from check_state.json
    python verify_reference.py report    -> measured reference error rate
"""
import json, os, io, sys, random
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
STATE = os.path.join(ROOT, 'reference_check_state.json')
BATCH = 6

rows = [r for r in json.load(open(os.path.join(ROOT, 'ocr_subset.json'),
                                 encoding='utf-8')) if r.get('reference')]

random.seed(20261006)
by_type = defaultdict(list)
for r in rows:
    by_type[r['visual_type']].append(r)
for v in by_type.values():
    random.shuffle(v)

# stratified: round-robin across visual types so every type is represented
# early rather than diagram dominating the first 100
order, i = [], 0
while len(order) < len(rows):
    added = False
    for t in sorted(by_type):
        if i < len(by_type[t]):
            order.append(by_type[t][i])
            added = True
    if not added:
        break
    i += 1

state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
done = set(state.keys())
queue = [r for r in order if r['id'] not in done]


def next_batch():
    print(f'checking: {len(done)}/{len(rows)} verified, {len(queue)} remaining\n')
    show = queue[:BATCH]
    for r in show:
        print('=' * 78)
        print(f'ID    {r["id"]}   ({r["visual_type"]})')
        print(f'FILE  {os.path.basename(r["img"])}')
        print(f'REFERENCE ({len(r["reference"].split())} words):')
        for line in r['reference'].split('\n'):
            if line.strip():
                print(f'    {line.strip()}')
    print('=' * 78)
    print(f'\nread these {len(show)} images, then add verdicts to '
          f'{os.path.basename(STATE)} and run "save"')


def save():
    st = json.load(open(STATE, encoding='utf-8'))
    n = len(st)
    wrong = [k for k, v in st.items() if v['verdict'] == 'wrong']
    partial = [k for k, v in st.items() if v['verdict'] == 'partial']
    ok = [k for k, v in st.items() if v['verdict'] == 'ok']
    print(f'{n} verified   ok {len(ok)}   partial {len(partial)}   wrong {len(wrong)}')
    for k in wrong + partial:
        print(f'  {k}  {st[k]["verdict"]}: {st[k].get("note", "")[:90]}')
    print(f'\nestimated reference error rate '
          f'{(len(wrong) + 0.5 * len(partial)) / max(1, n) * 100:.1f}% '
          f'(0.5 credit to partial)')
    return n


def bytype():
    st = json.load(open(STATE, encoding='utf-8'))
    agg = defaultdict(lambda: [0, 0])
    for v in st.values():
        a = agg[v['visual_type']]
        a[1] += 1
        if v['verdict'] != 'ok':
            a[0] += 1
    print(f'{"visual_type":<12}{"checked":>8}{"imperfect":>11}{"rate":>8}')
    for t, (bad, n) in sorted(agg.items(), key=lambda x: -x[1][1]):
        print(f'{t:<12}{n:>8}{bad:>11}{bad/n*100:>7.0f}%')


cmd = (sys.argv[1] if len(sys.argv) > 1 else 'next')
if cmd == 'next':
    next_batch()
elif cmd == 'save':
    save()
elif cmd == 'report':
    bytype()
