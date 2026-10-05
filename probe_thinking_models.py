"""The one gap: no WORKING THINKING model yet.

VMMU's sharpest contrast is thinking (73-86%) vs non-thinking (50-71%) closed
models. OpenRouter blocks them by token cap; direct Google quota-blocks
gemini-3.1-pro-preview. Probe the aliases and the extended-thinking variant,
with retries, since quota errors are often transient.
"""
import sys, io, os, re, time, json, base64
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

KEYS = os.path.expanduser(r'~\.config\opencode\keys.md')
txt = open(KEYS, encoding='utf-8', errors='ignore').read()
GKEY = re.search(r'Google AI Studio General:\s*`?([^\s`]+)', txt).group(1)
GKEY2 = re.search(r'Google AI Studio OpenClaude/Zero/Harnesses:\s*`?([^\s`]+)', txt).group(1)
ORR = re.search(r'OpenRouter API Key:\s*`?([^\s`]+)', txt).group(1)

from google import genai
from google.genai import types

IMG = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\28_physics_page_176.png'
B64 = base64.b64encode(open(IMG, 'rb').read()).decode()
Q = ('চিত্রটি দেখে উত্তর দাও। প্রদত্ত গ্রাফে y-অক্ষ কোন রাশিকে নির্দেশ করে?\n'
     'ক) সময়\nখ) তাপমাত্রা\nগ) তাপ\nঘ) চাপ\n\nশুধু ক, খ, গ বা ঘ লিখে উত্তর দাও।')
LET = {'ক': 'A', 'খ': 'B', 'গ': 'C', 'ঘ': 'D'}


def extract(t):
    t = (t or '').strip()
    for ch in t:
        if ch.upper() in LET:
            return LET[ch.upper()]
    m = re.search(r'\b([ABCD])\b', t.upper())
    return m.group(1) if m else None


def part(c, text_only=False):
    if text_only:
        return [{'text': Q}]
    return [{'text': Q}, {'inline_data': {'mime_type': 'image/png', 'data': B64}}]


print('=' * 94)
print('A. DIRECT GOOGLE — thinking variants and aliases, 3 attempts each')
print('=' * 94)
print(f'{"model":<40}{"ans":>4}{"want":>6}  {"t(s)":>6}  outcome')
print('-' * 94)

CANDIDATES = [
    ('gemini-3.1-pro-preview',           True,  True),
    ('gemini-3.1-flash-live-extended-thinking', True, True),
    ('gemini-pro-latest',                True,  True),
    ('gemini-flash-latest',              False, True),
    ('gemini-2.5-flash',                 False, True),
    ('gemini-2.5-pro',                   True,  True),
]

results = {}
for keyname, key in (('General', GKEY), ('Zero', GKEY2)):
    client = genai.Client(api_key=key)
    for mid, thinking, vision in CANDIDATES:
        label = mid if keyname == 'General' else f'{mid} [{keyname}]'
        got, last, tused = None, '', 0.0
        for attempt in range(3):
            t0 = time.time()
            try:
                cfg = {'temperature': 0, 'max_output_tokens': 4096}
                if thinking:
                    cfg['thinking_config'] = types.ThinkingConfig(
                        thinking_budget=2048, include_thoughts=False)
                r = client.models.generate_content(
                    model=mid, contents=[{'role': 'user',
                                          'parts': part(None, not vision)}],
                    config=cfg)
                got = extract(r.text)
                tused = time.time() - t0
                last = 'ok' if got else f'answered but no letter: {r.text[:40]!r}'
                break
            except Exception as e:
                s = str(e)
                tused = time.time() - t0
                if '429' in s or 'RESOURCE_EXHAUSTED' in s:
                    last = 'QUOTA'
                elif '503' in s:
                    last = '503 UNAVAILABLE'
                elif 'NOT_FOUND' in s:
                    last = 'NOT FOUND'
                elif '400' in s:
                    m = re.search(r"'message': '([^']{0,70})", s)
                    last = '400 ' + (m.group(1) if m else '')
                else:
                    last = f'{type(e).__name__}: {s[:60]}'
                time.sleep(4)
        ok = 'YES' if got == 'B' else 'no'
        print(f'{label:<40}{ok:>4}{"B":>6}  {tused:6.1f}  {last[:40]}')
        results[label] = {'answer': got, 'times': tused, 'outcome': last}

print()
print('=' * 94)
print('B. OPENROUTER — is there ANY thinking-capable id that clears the cap?')
print('=' * 94)
from openai import OpenAI
cli = OpenAI(api_key=ORR, base_url='https://openrouter.ai/api/v1')
for mid in ('google/gemini-3.1-pro-preview', 'google/gemini-3-pro-preview',
            'google/gemini-3-pro-image', 'google/gemini-3-flash-preview',
            'google/gemini-3.1-flash-lite-preview', 'google/gemini-3.1-flash-image-preview',
            'openai/o3', 'openai/o4-mini'):
    t0 = time.time()
    try:
        r = cli.chat.completions.create(
            model=mid, temperature=0, max_tokens=40,
            messages=[{'role': 'user', 'content': [
                {'type': 'text', 'text': Q},
                {'type': 'image_url',
                 'image_url': {'url': 'data:image/png;base64,' + B64}}]}])
        got = extract(r.choices[0].message.content)
        print(f'  {mid:<42}{"YES" if got == "B" else "no ":>4}  '
              f'{time.time()-t0:5.1f}s  {(r.choices[0].message.content or "")[:40]!r}')
    except Exception as e:
        s = str(e)
        if '402' in s:
            m = re.search(r'limit exceeded: \d+ > (\d+)', s)
            print(f'  {mid:<42}CAP  blocked, ceiling {m.group(1) if m else "?"} tok')
        elif '404' in s:
            print(f'  {mid:<42}--  not on this key')
        else:
            print(f'  {mid:<42}ERR {type(e).__name__}: {s[:50]}')

json.dump(results, open(r'bangla_audit\thinking_probe.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)