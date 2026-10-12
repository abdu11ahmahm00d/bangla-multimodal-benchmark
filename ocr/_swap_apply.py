import base64, json, os, sys, time, io
sys.path.insert(0, os.getcwd())
from secrets_loader import key
from google import genai
from google.genai import types

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

cl = genai.Client(api_key=key('Google AI Studio General'))
MODELS = ['gemini-2.5-flash', 'gemini-3.1-flash-lite-preview', 'gemini-flash-latest']

PROMPT = ('Transcribe all text visible in this image, exactly as printed, one line per '
          'text region. Do not translate, do not explain, do not add anything that is '
          'not printed. If there is no text, output nothing.')

master = {r['id']: r for r in json.load(open('pipeline/out/master.json',
          encoding='utf-8'))['records']}
swap = json.load(open('ocr/_swap.json'))
rows = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}

for q in swap['drop']:
    rows.pop(q, None)

print('transcribing %d new figures' % len(swap['add']))
for q in swap['add']:
    img = master[q]['img']
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    ext = os.path.splitext(img)[1].lower()
    mime = 'image/png' if ext == '.png' else 'image/jpeg'
    done = None
    for m in MODELS:
        try:
            r = cl.models.generate_content(
                model=m,
                contents=[types.Part.from_bytes(data=base64.b64decode(b64),
                                                mime_type=mime), PROMPT])
            txt = (r.text or '').strip()
            if txt:
                done = (txt, m)
                break
        except Exception as e:
            print('   %s failed on %s: %s' % (q, m, str(e)[:60]))
            time.sleep(3)
    if done:
        rows[q] = {'id': q, 'img': img, 'img_key': os.path.basename(img),
                   'who': master[q].get('who'), 'sheet': master[q].get('sheet'),
                   'row': master[q].get('row'), 'subject': master[q]['subject'],
                   'visual_type': master[q]['visual_type'],
                   'reference': done[0], 'ref_model': done[1],
                   'verified': False, 'verified_by': None, 'errors': []}
        print('   %-14s %-22s %-22s %d lines' % (q, master[q]['subject'],
              master[q]['visual_type'], done[0].count('\n') + 1))
    else:
        print('   FAILED %s' % q)

keep = [rows[k] for k in sorted(rows)]
json.dump(keep, open('ocr/ocr_subset.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
from collections import Counter
c = Counter(r['subject'] for r in keep)
print('\nfinal subset: %d figures' % len(keep))
tot = len(keep)
for k, v in c.most_common():
    print('  %-10s %3d  %5.1f%%' % (k, v, 100 * v / tot))