"""Find which images cover the 4 subjects Maria's blank rows ask about."""
import json, os, sys, io, glob
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
recs = json.load(open(os.path.join(OUT, 'master.json'), encoding='utf-8'))['records']
maria = [r for r in recs if r['who'] == 'Maria']

TOPICS = {
    'row 74  pressure formula': ['চাপ নির্ণয়', 'চাপের সূত্র'],
    'row 78  P1 / P2 submerged': ['P2', 'P1', 'নিমজ্জিত', 'চাপের ক্ষেত্রে'],
    'row 129 audibility range': ['শ্রব্য', 'কর্ণ', 'শ্রবণ', 'শ্রাব্য', 'কম্পাঙ্কের সীমা'],
    'row 151 eye sensitivity': ['চোখ', 'দৃষ্টি', 'আলো', 'তরঙ্গদৈর্ঘ্য'],
}

# what image does each topic already use?
img_topics = defaultdict(set)
for r in maria:
    for name, kws in TOPICS.items():
        if any(k in r['question'] for k in kws):
            img_topics[name].add((os.path.basename(r['img']), r['question'][:66]))

for name in TOPICS:
    print('=' * 94)
    print(name)
    print('=' * 94)
    if img_topics[name]:
        for f, q in sorted(img_topics[name]):
            print(f'  {f:26} {q}')
    else:
        print('  (no other Maria row covers this topic)')
    print()

# also: dump every Maria image with a one-line hint from its most common question
print('=' * 94)
print('EVERY MARIA IMAGE, with a sample question that uses it')
print('=' * 94)
byimg = defaultdict(list)
for r in maria:
    byimg[os.path.basename(r['img'])].append(r)
for f in sorted(byimg):
    rows = byimg[f]
    print(f'\n  {f}   ({len(rows)} questions, visual_type='
          f'{rows[0]["visual_type"]})')
    seen = set()
    for r in rows:
        k = r['question'][:70]
        if k in seen:
            continue
        seen.add(k)
        print(f'      {k}')
        if len(seen) >= 2:
            break