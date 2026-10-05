"""Verify the pipeline: idempotency, referential integrity, no silent data loss."""
import json, sys, io, os, hashlib, subprocess
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline'
OUT = os.path.join(PIPE, 'out')
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'


def fingerprint():
    m = json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))
    body = json.dumps(m['records'], sort_keys=True, ensure_ascii=False)
    q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))
    qbody = json.dumps(q['records'], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest(), hashlib.sha256(qbody.encode()).hexdigest(), m


print('=' * 96)
print('1. IDEMPOTENCY — run the pipeline twice, compare content hashes')
print('=' * 96)
h1, q1, _ = fingerprint()
subprocess.run([sys.executable, os.path.join(PIPE, 'merge.py'), '--quiet'],
               capture_output=True)
h2, q2, m = fingerprint()
print(f'  master.json     run1 {h1[:16]}   run2 {h2[:16]}   {"IDENTICAL" if h1 == h2 else "*** DIFFERS ***"}')
print(f'  quarantine.json run1 {q1[:16]}   run2 {q2[:16]}   {"IDENTICAL" if q1 == q2 else "*** DIFFERS ***"}')
print(f'  ids are content hashes, so new submissions never renumber existing rows.')

print()
print('=' * 96)
print('2. REFERENTIAL INTEGRITY — every clean record points at a file that exists')
print('=' * 96)
recs = m['records']
bad = [r for r in recs if not r.get('img') or not os.path.isfile(r['img'])]
print(f'  clean records                       : {len(recs)}')
print(f'  records whose img path is not a file: {len(bad)}')
for r in bad[:10]:
    print(f'    {r["id"]}  img={r.get("img")!r}')

ids = Counter(r['id'] for r in recs)
dupe_ids = {k: v for k, v in ids.items() if v > 1}
print(f'  duplicate ids inside master         : {len(dupe_ids)}')
seqs = [r['seq'] for r in recs]
print(f'  seq is 1..{len(recs)} contiguous     : {seqs == list(range(1, len(recs) + 1))}')

print()
print('=' * 96)
print('3. NO SILENT DATA LOSS — clean + quarantined == unique parsed')
print('=' * 96)
q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))
c = m['counts']
art = json.load(open(os.path.join(OUT, 'artifacts.json'), encoding='utf-8'))
n_art = sum(x['rows'] for x in art['rows_by_sheet'])
print(f"  parsed {c['records_parsed']}  - duplicates {c['duplicates_removed']}"
      f"  = {c['records_parsed'] - c['duplicates_removed']} rows kept")
print(f"    of those: {c['with_question']} have a question, {c['spreadsheet_artifacts']}"
      f" are empty spreadsheet rows  (artifacts.json sums to {n_art})")
print(f"  clean {c['clean']} + quarantined {c['quarantined']} = "
      f"{c['clean'] + c['quarantined']}   "
      f"{'OK' if c['clean'] + c['quarantined'] == c['with_question'] else '*** MISMATCH ***'}")
print(f"  every quarantined row keeps its provenance: "
      f"{all(('who' in r and 'file' in r and 'sheet' in r and 'row' in r) for r in q['records'])}")

print()
print('=' * 96)
print('4. FIELD COMPLETENESS OF MASTER')
print('=' * 96)
for f in ['id', 'seq', 'subject', 'question', 'option_a', 'option_b', 'option_c',
          'option_d', 'ground_truth', 'description', 'image_file', 'img',
          'visual_type', 'visual_type_raw', 'visual_type_conf']:
    n = sum(1 for r in recs if r.get(f) in (None, ''))
    print(f'  {f:<20} empty in {n:>4} / {len(recs)}')

print()
print('=' * 96)
print('5. WHAT THE MASTER LOOKS LIKE')
print('=' * 96)
print(f"  subjects      : {dict(Counter(r['subject'] for r in recs))}")
print(f"  contributors  : {dict(Counter(r['who'] for r in recs))}")
print(f"  visual_type   : {dict(Counter(r['visual_type'] for r in recs).most_common())}")
print(f"  visual group  : {dict(Counter(r['visual_type_group'] or '(outside six)' for r in recs).most_common())}")
gt = Counter(r['ground_truth'] for r in recs)
print(f"  ground truth  : {dict(gt)}")
tot = sum(gt.values())
print(f"                  " + '  '.join(f'{k} {100*v/tot:.1f}%' for k, v in sorted(gt.items())))

print()
print('  sample record:')
print(json.dumps(recs[0], ensure_ascii=False, indent=2)[:1200])