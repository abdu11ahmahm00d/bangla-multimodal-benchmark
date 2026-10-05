"""
transcribe_reference.py — build the ground-truth transcriptions with direct Gemini.

Deliberate design choice: the model sees the IMAGE ONLY. It is never shown the
question or the options. If it were, it could reconstruct labels from context and
"read" text that is genuinely illegible, which would inflate the reference and
make Tesseract look worse than it is for the wrong reason.

VMMU used o3 plus a native-speaker annotator to produce their reference. We use
Gemini plus agent verification. That is a real deviation and gets reported.
"""
import json, os, sys, io, re, time, base64
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import normalise

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr')

KEYS = os.path.expanduser(r'~\.config\opencode\keys.md')
_txt = open(KEYS, encoding='utf-8', errors='ignore').read()
KEY = re.search(r'Google AI Studio General:\s*`?([^\s`]+)', _txt).group(1)

from google import genai
client = genai.Client(api_key=KEY)

# primary confirmed working, then fallbacks in order
MODELS = ['gemini-2.5-flash', 'gemini-flash-latest', 'gemini-3.1-flash-lite-preview']

PROMPT = """ছবির ভিতরের লেখা যতটা পড়া যায় ততটা হুবহু লিখে দাও।
শুধু ছবির ভিতরের লেখাই লিখবে — ছবির বাইরের কোনো কিছু নয়, কোনো ব্যাখ্যা নয়, কোনো অনুবাদ নয়।

যদি ছবিতে কোনো লেখা না থাকে, তাহলে শুধু লেখো: [NO TEXT]

প্রতিটি লেখা আলাদা লাইনে, যেমন ছবিতে আছে।"""

rows = json.load(open(os.path.join(OUT, 'ocr_subset.json'), encoding='utf-8'))
todo = [r for r in rows if not r['reference']]
print(f'{len(todo)} of {len(rows)} still need a reference transcription')

done = failed = 0
for i, r in enumerate(todo, 1):
    if not os.path.exists(r['img']):
        r['reference'] = '[MISSING IMAGE]'
        failed += 1
        continue
    data = base64.b64encode(open(r['img'], 'rb').read()).decode()
    got = None
    for attempt in range(4):
        mid = MODELS[min(attempt, len(MODELS) - 1)] if attempt < 2 else MODELS[2]
        try:
            resp = client.models.generate_content(
                model=mid,
                contents=[{'role': 'user', 'parts': [
                    {'text': PROMPT},
                    {'inline_data': {'mime_type': 'image/png', 'data': data}}]}],
                config={'temperature': 0, 'max_output_tokens': 2048})
            got = (resp.text or '').strip()
            r['reference_model'] = mid
            break
        except Exception as e:
            s = str(e)
            if '404' in s or 'NOT_FOUND' in s:
                pass
            time.sleep(3 + attempt * 3)
            got = None
    if not got:
        r['reference'] = '[TRANSCRIPTION FAILED]'
        failed += 1
    else:
        r['reference'] = normalise(got)
        done += 1
        if got.strip().upper().startswith('[NO TEXT]'):
            r['reference'] = ''
    if i % 20 == 0 or i == len(todo):
        print(f'  {i}/{len(todo)}  ok={done} failed={failed}', flush=True)
    if i % 25 == 0:
        json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)

json.dump(rows, open(os.path.join(OUT, 'ocr_subset.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

nonempty = [r for r in rows if r['reference'] and r['reference'] != '[TRANSCRIPTION FAILED]'
            and r['reference'] != '[MISSING IMAGE]']
withtext = [r for r in nonempty if r['reference'].strip()]
print(f'\ntranscribed: {len(nonempty)}/{len(rows)}')
print(f'  figures that genuinely contain text : {len(withtext)}')
print(f'  figures with no embedded text       : {len(nonempty) - len(withtext)}')
print(f'  failed                             : {failed}')
tot = sum(len(r['reference']) for r in withtext)
print(f'  total reference characters          : {tot:,}')
print(f'  mean per figure                    : {tot/max(1,len(withtext)):.0f}')