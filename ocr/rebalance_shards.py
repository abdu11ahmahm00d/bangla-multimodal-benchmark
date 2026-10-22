"""Rebalance parallel-shard output files.

Each shard worker keeps its own <name>_s<k>_ocr.json and computes its todo
list as "everything in the subset minus what is in MY file". So completed work
sitting in a different file (or in an earlier single-worker file) would be
redone. This merges every completed entry into every shard file, which makes
each worker's todo correct without any of them racing on the same file.
"""
import json, os, sys, glob

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
BASE = 'nanonets-ocr2-3b'

# every completed entry from every file that exists
done = {}
for p in glob.glob(os.path.join(OUT, BASE + '*_ocr.json')):
    with open(p, encoding='utf-8') as f:
        for k, v in json.load(f).items():
            if str(v.get('hyp') or '').strip():
                done[k] = v
print('completed entries collected: %d' % len(done))

for k in range(N):
    path = os.path.join(OUT, '%s_s%d_ocr.json' % (BASE, k))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(done, f, ensure_ascii=False, indent=1)
    print('  seeded %s (%d entries)' % (os.path.basename(path), len(done)))
