"""Direct Google AI Studio path via the AQ. key — does it bypass OpenRouter's
per-model prompt-token cap that blocked every image prompt?

Targets the models OpenRouter refused: the thinking closed models.
"""
import sys, io, os, re, time, json, base64
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

KEYS = os.path.expanduser(r'~\.config\opencode\keys.md')
txt = open(KEYS, encoding='utf-8', errors='ignore').read()
KEY = re.search(r'Google AI Studio General:\s*`?([^\s`]+)', txt).group(1)

from google import genai
client = genai.Client(api_key=KEY)

print('=' * 96)
print('1. FULL MODEL LIST  (direct, no OpenRouter in the path)')
print('=' * 96)
models = {}
for m in client.models.list():
    name = m.name.split('/')[-1]
    methods = sorted((getattr(m, 'supported_generation_methods', None) or []))
    models[name] = methods

vis = [n for n, mth in models.items() if 'generateContent' in mth]
print(f'{len(models)} models total, {len(vis)} accept generateContent\n')
for n in sorted(models):
    flag = 'V' if n in vis else ' '
    print(f'  {flag} {n}')

print('\n' + '=' * 96)
print('2. IMAGE PROMPT ON THE MODELS OPENROUTER BLOCKED')
print('=' * 96)

CASES = [
    (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\28_physics_page_176.png',
     'চিত্রটি দেখে উত্তর দাও। প্রদত্ত গ্রাফে y-অক্ষ কোন রাশিকে নির্দেশ করে?\n'
     'ক) সময়\nখ) তাপমাত্রা\nগ) তাপ\nঘ) চাপ\n\nশুধু ক, খ, গ বা ঘ লিখে উত্তর দাও।',
     'B'),
    (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\26_physics_page_312.png',
     'চিত্র (b) এ বিভিন্ন রোধের মান কত দেওয়া হয়েছে?\n'
     'ক) R_1 = 5 ওহম, R_2 = 10 ওহম, R_3 = 15 ওহম, R_4 = 20 ওহম\n'
     'খ) সবগুলো রোধ সমান\nগ) রোধগুলোর মান শূন্য\nঘ) কোনো রোধ নেই\n\n'
     'শুধু ক, খ, গ বা ঘ লিখে উত্তর দাও।',
     'A'),
]

# thinking closed models first, then the rest that accept images
TARGETS = [
    'gemini-3.1-pro-preview', 'gemini-3-pro-preview', 'gemini-3-flash-preview',
    'gemini-3.1-flash-lite-preview', 'gemini-3.5-flash', 'gemini-3.8-flash',
    'gemini-2.5-pro', 'gemini-2.5-flash',
]
TARGETS = [t for t in TARGETS if t in models]
# plus anything else with a 3.x or pro/thinking flavour
extra = [n for n in sorted(models)
         if n not in TARGETS and n in vis
         and ('3.' in n or 'thinking' in n.lower()) and 'image' not in n]
TARGETS += extra[:6]

LET = {'ক': 'A', 'খ': 'B', 'গ': 'C', 'ঘ': 'D'}


def extract(t):
    t = (t or '').strip()
    for ch in t:
        if ch.upper() in LET:
            return LET[ch.upper()]
    m = re.search(r'\b([ABCD])\b', t.upper())
    return m.group(1) if m else None


print(f'{"model":<32}{"ok":>4}   {"t(s)":>5}  detail')
print('-' * 96)
rows = []
for mid in TARGETS:
    letters, detail, times = [], [], []
    for path, q, want in CASES:
        data = base64.b64encode(open(path, 'rb').read()).decode()
        t0 = time.time()
        try:
            r = client.models.generate_content(
                model=mid,
                contents=[{'role': 'user', 'parts': [
                    {'text': q},
                    {'inline_data': {'mime_type': 'image/png', 'data': data}}]}],
                config={'temperature': 0, 'max_output_tokens': 2048})
            got = extract(r.text)
            letters.append(got or '-')
            times.append(f'{time.time()-t0:.1f}')
        except Exception as e:
            s = str(e)
            if '429' in s or 'RESOURCE_EXHAUSTED' in s:
                detail.append('QUOTA/rate limited')
            elif '400' in s:
                detail.append('400 ' + (re.search(r"'message': '([^']{0,90})", s)
                                       or re.match(r'', '')).group(1)
                               if re.search(r"'message': '([^']{0,90})", s) else '400')
            elif 'NOT_FOUND' in s:
                detail.append('NOT FOUND')
            else:
                detail.append(f'ERR {type(e).__name__}: {s[:70]}')
            letters.append('X')
    ok = sum(1 for l, (_, _, w) in zip(letters, CASES) if l == w)
    print(f'{mid:<32}{ok}/2{"":<2}{",".join(times)[:8]:>5}  '
          f'{" ".join(letters)}  {"; ".join(detail)[:44]}')
    rows.append({'model': mid, 'correct': ok, 'letters': letters,
                 'detail': '; '.join(detail), 'times': times})

print('-' * 96)
work = [r for r in rows if r['correct'] > 0]
print(f'{len(work)} models answered at least one correctly on the direct Google route:')
for r in work:
    print(f"   {r['model']:<30} {r['correct']}/2")
json.dump(rows, open(r'bangla_audit\google_direct_roster.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)