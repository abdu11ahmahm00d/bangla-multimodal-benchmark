"""Confirm the overrides landed as intended."""
import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
m = json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))['records']
q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))['records']

print('OVERRIDDEN ROWS — final state')
print('=' * 96)
for r in m:
    ov = r.get('overrides')
    if not ov:
        continue
    print(f"  {r['who']:6} {r['sheet']:>12} row {r['row']:>4}  "
          f"[{ov.get('confidence','?'):>9}]  "
          f"{os.path.basename(r['img']):32} {r['visual_type']}")
print()
print('OVERRIDES THAT DID NOT LAND (row still quarantined)')
print('=' * 96)
landed = {(r['who'], ' '.join(r['sheet'].split()), r['row'])
          for r in m if r.get('overrides')}
ov_src = json.load(open(os.path.join(
    r'C:\Users\YourName\Documents\3rd_paper\pipeline', 'overrides.json'),
    encoding='utf-8-sig'))['overrides']
for e in ov_src:
    key = (e['who'], ' '.join(e['sheet'].split()), int(e['row']))
    if key in landed:
        continue
    qrow = [r for r in q
            if (r['who'], ' '.join(r['sheet'].split()), r['row']) == key]
    why = qrow[0]['quarantine'] if qrow else 'ROW NOT FOUND'
    print(f"  {e['who']:6} {e['sheet']:>12} row {e['row']:>4}  still held: {why}")

print()
print('STILL QUARANTINED, grouped by what each one now needs')
print('=' * 96)
buckets = {
    'needs the image file uploaded': [],
    'needs a naming answer (no vision)': [],
    'needs a person to write content': [],
    'needs the figure located': [],
}
for r in q:
    rs = r['quarantine']
    if 'image_missing' in rs:
        if r.get('img_suggest'):
            buckets['needs a naming answer (no vision)'].append(r)
        else:
            buckets['needs the image file uploaded'].append(r)
    elif 'duplicate_options' in rs or 'incomplete_row' in rs \
            or 'no_description' in rs:
        buckets['needs a person to write content'].append(r)
    elif 'image_blank' in rs or 'no_visual_type' in rs:
        buckets['needs the figure located'].append(r)
    else:
        buckets['needs the image file uploaded'].append(r)
for k, v in buckets.items():
    print(f'\n  {k}  —  {len(v)} rows')
    seen = set()
    for r in sorted(v, key=lambda x: (x['who'], x['sheet'], x['row'])):
        ref = (r.get('image_file') or '').strip() or '(blank)'
        k2 = (r['who'], ref)
        if k2 in seen:
            continue
        seen.add(k2)
        sug = ', '.join(r.get('img_suggest') or [])
        print(f"    {r['who']:6} {ref:34} {len([1 for x in v if (x['who'], (x.get('image_file') or '').strip()) == k2])} rows"
              + (f"   -> nearest: {sug}" if sug else ''))