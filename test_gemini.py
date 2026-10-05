"""Is the Gemini key still live, and which models answer today?

Reads the key out of vlm_analyze.py rather than storing a second copy.
Never prints the key.
"""
import sys, io, os, re, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = r'C:\Users\YourName\Documents\3rd_paper\vlm_analyze.py'
key = re.search(r'AIza[0-9A-Za-z_\-]{35}', open(SRC, encoding='utf-8').read()).group(0)
print(f'key found in vlm_analyze.py  (AIza...{key[-4:]}, len {len(key)})')

from google import genai
client = genai.Client(api_key=key)

print('\n--- 1. key accepted? ---')
try:
    r = client.models.list()
    names = sorted(m.name.split('/')[-1] for m in r)
    print(f'OK. {len(names)} models visible:')
    for n in names:
        print('   ', n)
except Exception as e:
    print('FAILED:', type(e).__name__, str(e)[:400])
    sys.exit(1)

print('\n--- 2. can it actually answer a Bangla MCQ with an image? ---')
from PIL import Image
import base64
img = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\28_physics_page_176.png'
data = base64.b64encode(open(img, 'rb').read()).decode()

for model in ('gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash'):
    if model not in names:
        print(f'  {model:<22} not in the model list, skipping')
        continue
    t0 = time.time()
    try:
        resp = client.models.generate_content(
            model=model,
            contents=[{
                'role': 'user',
                'parts': [
                    {'text': 'চিত্রটি দেখে উত্তর দাও। প্রদত্ত গ্রাফে y-অক্ষ কোন রাশিকে '
                             'নির্দেশ করে?\nA) সময়\nB) তাপমাত্রা\nC) তাপ\nD) চাপ\n\n'
                             'শুধুমাত্র ক, খ, গ, ঘ অথবা A, B, C, D লিখে উত্তর দাও।'},
                    {'inline_data': {'mime_type': 'image/png', 'data': data}},
                ]}],
            config={'temperature': 0, 'max_output_tokens': 32})
        txt = (resp.text or '').strip()
        print(f'  {model:<22} {time.time()-t0:5.1f}s  -> {txt[:70]!r}')
    except Exception as e:
        print(f'  {model:<22} FAILED: {type(e).__name__}: {str(e)[:200]}')