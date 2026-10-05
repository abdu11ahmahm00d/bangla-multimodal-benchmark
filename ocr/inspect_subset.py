import sys, io, json
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
r = json.load(open(r'C:\Users\YourName\Documents\3rd_paper\ocr\ocr_subset.json',
                   encoding='utf-8'))
print('rows:', len(r))
c = Counter()
for x in r:
    ref = x['reference']
    if ref is None:
        c['None (never attempted)'] += 1
    elif ref == '':
        c['empty string'] += 1
    elif ref == '[TRANSCRIPTION FAILED]':
        c['TRANSCRIPTION FAILED'] += 1
    elif ref == '[MISSING IMAGE]':
        c['MISSING IMAGE'] += 1
    else:
        c['real transcription'] += 1
for k, v in c.most_common():
    print(f'  {k:<28} {v}')

print('\nmodels used:', Counter(x.get('reference_model', '-') for x in r))

print('\nfailed / unattempted:')
for x in r:
    if x['reference'] in ('[TRANSCRIPTION FAILED]', '[MISSING IMAGE]', None):
        print(f"  {x['image_file'][:46]:<48} {str(x['reference'])[:24]}")