"""Which models can actually be evaluated? Real image, real Bangla question.

VMMU tested 5 proprietary (Gemini-2.5-Flash, Sonnet-4.0, GPT-4.1, o3,
Gemini-3.0-Pro) plus 10 open-source. Find the subset we can actually run.
"""
import sys, io, os, re, base64, time, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

KEYS = os.path.expanduser(r'~\.config\opencode\keys.md')
txt = open(KEYS, encoding='utf-8', errors='ignore').read()
orr = re.search(r'OpenRouter API Key:\s*`?([^\s`]+)', txt).group(1)

from openai import OpenAI
cli = OpenAI(api_key=orr, base_url='https://openrouter.ai/api/v1')

# two real dataset questions with different answer letters
CASES = [
    (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\28_physics_page_176.png',
     'চিত্রটি দেখে উত্তর দাও। প্রদত্ত গ্রাফে y-অক্ষ কোন রাশিকে নির্দেশ করে?\n'
     'ক) সময়\nখ) তাপমাত্রা\nগ) তাপ\nঘ) চাপ\n\n'
     'শুধু ক, খ, গ বা ঘ লিখে উত্তর দাও।', 'খ'),
    (r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\26_physics_page_312.png',
     'চিত্র (b) এ বিভিন্ন রোধের মান কত দেওয়া হয়েছে?\n'
     'ক) R_1 = 5 ওহম, R_2 = 10 ওহম, R_3 = 15 ওহম, R_4 = 20 ওহম\n'
     'খ) সবগুলো রোধ সমান\nগ) রোধগুলোর মান শূন্য\nঘ) কোনো রোধ নেই\n\n'
     'শুধু ক, খ, গ বা ঘ লিখে উত্তর দাও।', 'ক'),
]

ROSTER = [
    # (openrouter id, label, family)
    ('google/gemini-2.5-flash',            'Gemini-2.5-Flash',   'closed non-thinking'),
    ('google/gemini-2.5-pro',              'Gemini-2.5-Pro',     'closed thinking'),
    ('google/gemini-3-flash-preview',      'Gemini-3-Flash',     'closed'),
    ('google/gemini-3.1-pro-preview',      'Gemini-3.1-Pro',     'closed thinking'),
    ('openai/gpt-4.1',                     'GPT-4.1',            'closed non-thinking'),
    ('openai/gpt-5',                       'GPT-5',              'closed thinking'),
    ('openai/gpt-5-mini',                  'GPT-5-mini',         'closed'),
    ('anthropic/claude-sonnet-4',          'Sonnet-4',           'closed thinking'),
    ('anthropic/claude-3.5-sonnet',        'Sonnet-3.5',         'closed'),
    ('meta-llama/llama-4-maverick',        'Llama-4-Maverick',   'open'),
    ('meta-llama/llama-4-scout',           'Llama-4-Scout',      'open'),
    ('qwen/qwen2.5-vl-72b-instruct',       'Qwen2.5-VL-72B',     'open'),
    ('mistralai/mistral-small-3.2-24b-instruct', 'Mistral-Small-3.2', 'open'),
    ('google/gemini-2.5-flash-lite',       'Gemini-2.5-Flash-Lite', 'closed cheap'),
    ('google/gemini-3.5-flash',            'Gemini-3.5-Flash',   'closed'),
    ('openai/gpt-4.1-mini',                'GPT-4.1-mini',       'closed cheap'),
    ('qwen/qwen2-vl-7b-instruct',          'Qwen2-VL-7B',        'open'),
    ('qwen/qwen-2-vl-7b-instruct',         'Qwen2-VL-7B alt',    'open'),
    ('mistralai/pixtral-12b',               'Pixtral-12B',        'open'),
    ('google/gemma-3-27b-it',              'Gemma-3-27B',        'open'),
    ('meta-llama/llama-3.2-90b-vision-instruct', 'Llama-3.2-90B-Vision', 'open'),
]

LET = {'ক': 'A', 'খ': 'B', 'গ': 'C', 'ঘ': 'D',
       'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'}

# map the expected answer through the same table before comparing
CASES = [(p, q, LET[w]) for p, q, w in CASES]


def extract(txt):
    t = (txt or '').strip()
    for ch in t:
        if ch.upper() in LET:
            return LET[ch.upper()]
    m = re.search(r'\b([ABCD])\b', t.upper())
    return m.group(1) if m else None


rows = []
print(f'{"model":<24}{"family":<22}{"s":>6}  {"Q1":>4}{"Q2":>4}   note')
print('-' * 92)
for mid, label, fam in ROSTER:
    ok, notes, letters = 0, [], []
    for path, q, want in CASES:
        b64 = base64.b64encode(open(path, 'rb').read()).decode()
        t0 = time.time()
        try:
            r = cli.chat.completions.create(
                model=mid, temperature=0, max_tokens=30,
                messages=[{'role': 'user', 'content': [
                    {'type': 'text', 'text': q},
                    {'type': 'image_url',
                     'image_url': {'url': 'data:image/png;base64,' + b64}}]}])
            got = extract(r.choices[0].message.content)
            letters.append(got or '-')
            ok += (got == want)
            if len(notes) == 0:
                notes.append(f'{time.time()-t0:.1f}s')
        except Exception as e:
            s = str(e)
            if '402' in s or 'limit exceeded' in s:
                m = re.search(r'limit exceeded: \d+ > (\d+)', s)
                notes.append(f'BLOCKED (cap {m.group(1) if m else "?"} tok)' if m else 'BLOCKED 402')
            elif '404' in s or 'not found' in s.lower():
                notes.append('NOT AVAILABLE')
            else:
                notes.append(f'ERR {type(e).__name__}: {s[:60]}')
            letters.append('X')
    status = f'{ok}/2'
    print(f'{label:<24}{fam:<22}{notes[0]:>6}  {letters[0]:>4}{letters[1]:>4}   '
          f'{"; ".join(notes[1:])[:40]}')
    rows.append({'id': mid, 'label': label, 'family': fam,
                 'correct': ok, 'of': 2, 'note': '; '.join(notes)})

json.dump(rows, open(r'bangla_audit\model_roster.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

good = [r for r in rows if r['correct'] > 0 and 'BLOCKED' not in r['note']
        and 'NOT AVAIL' not in r['note']]
print('-' * 92)
print(f'{len(good)} of {len(rows)} models answered at least one correctly and are usable')
print('  ' + ', '.join(r['label'] for r in good))