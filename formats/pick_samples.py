import json, io, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.chdir(r'C:\Users\YourName\Documents\3rd_paper\formats')

m = json.load(open('manifest.json', encoding='utf-8'))
q = {r['id']: (r['question'] or '') for r in
     json.load(open(r'..\pipeline\out\master.json', encoding='utf-8'))['records']}

print('pick the longest question per contributor, for eyeballing:')
best = {}
for r in m:
    L = len(q.get(r['id'], ''))
    if r['who'] not in best or L > best[r['who']][0]:
        best[r['who']] = (L, r)
for who, (L, r) in sorted(best.items()):
    print(f"  {who:<8} {r['id']:<18} {r['visual_type']:<9} "
          f"q={L:>4} chars  gt={r['ground_truth']}")
    print(f"           {r['integrated_mm']}")

print('\ntext-only sample (Jinar, numeric options):')
j = next(r for r in m if r['who'] == 'Jinar' and r['visual_type'] == 'formula')
print(f"  {j['text_only']}   gt={j['ground_truth']}")
for line in open(j['text_only'], encoding='utf-8').read().split('\n'):
    print(f'    | {line}')