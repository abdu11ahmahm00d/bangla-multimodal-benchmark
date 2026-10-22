"""Merge sharded run files into one canonical run file.

The four shard files each contain the full set of previously-completed entries
plus the entries that shard processed. The union is the run.
"""
import glob, json, os, sys

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')
BASE = sys.argv[1] if len(sys.argv) > 1 else 'nanonets-ocr2-3b'

merged = {}
conflicts = 0
for p in sorted(glob.glob(os.path.join(OUT, BASE + '*_ocr.json'))):
    with open(p, encoding='utf-8') as f:
        for k, v in json.load(f).items():
            hyp = str(v.get('hyp') or '')
            if k in merged and merged[k].get('hyp') != v.get('hyp'):
                conflicts += 1
            merged[k] = v

keep = {k: v for k, v in merged.items() if str(v.get('hyp') or '').strip()}
empty = len(merged) - len(keep)

canon = os.path.join(OUT, BASE + '_ocr.json')
with open(canon, 'w', encoding='utf-8') as f:
    json.dump(keep, f, ensure_ascii=False, indent=1)

print('merged %d entries  (empty %d dropped, %d shard conflicts)' % (len(keep), empty, conflicts))
print('wrote %s' % canon)

# clean up the shard files
for p in glob.glob(os.path.join(OUT, BASE + '_s*_ocr.json')):
    os.remove(p)
    print('  removed %s' % os.path.basename(p))
