"""Which of the keys in keys.md are live, and which vision models do they expose?

Never prints a key. Only status.
"""
import sys, io, os, re, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

KEYS = os.path.expanduser(r'~\.config\opencode\keys.md')
txt = open(KEYS, encoding='utf-8', errors='ignore').read()


def grab(label):
    m = re.search(re.escape(label) + r':\s*`?([^\s`]+)', txt)
    return m.group(1) if m else None


goog = grab('Google AI Studio General')
goog2 = grab('Google AI Studio OpenClaude/Zero/Harnesses')
orr = grab('OpenRouter API Key')
groq = grab('Groq API Key 1')

for name, v in [('Google AI Studio General', goog),
                ('Google AI Studio Zero', goog2),
                ('OpenRouter', orr), ('Groq 1', groq)]:
    print(f'{name:<26} {"present, " + v[:6] + "..." if v else "ABSENT"}')

# ---------- OpenRouter ----------
print('\n' + '=' * 90)
print('OPENROUTER  — the important one, 200+ models incl. vision behind one key')
print('=' * 90)
if orr:
    from openai import OpenAI
    cli = OpenAI(api_key=orr, base_url='https://openrouter.ai/api/v1')
    try:
        r = cli.models.list()
        allm = [m.id for m in r.data]
        vis = [m for m in allm if 'vision' in m or '/vl' in m or 'vl-' in m
               or any(k in m for k in ('gpt-4o', 'gpt-4.1', 'gpt-5', 'gemini',
                                       'claude-3', 'claude-4', 'llama-3.2', 'llama-4',
                                       'qwen2.5-vl', 'qwen2-vl', 'pixtral', 'mistral'))]
        print(f'total models: {len(allm)}')
        print(f'vision-capable candidates: {len(vis)}\n')
        # keep only ones that look current
        interesting = [m for m in vis if any(k in m.lower() for k in (
            'gemini-2.5', 'gemini-3', 'gpt-4.1', 'gpt-5', 'claude-sonnet-4',
            'claude-opus-4', 'llama-3.2-90b', 'llama-4', 'qwen2.5-vl-72b',
            'qwen2-vl', 'pixtral', 'mistral-small'))]
        for m in sorted(set(interesting)):
            print('  ', m)
    except Exception as e:
        print('  FAILED:', type(e).__name__, str(e)[:300])

# ---------- Google AQ. keys ----------
print('\n' + '=' * 90)
print('GOOGLE  — note the AQ. prefix, not the AIza prefix the dead key used')
print('=' * 90)
for label, k in [('General', goog), ('Zero', goog2)]:
    if not k:
        continue
    try:
        from google import genai
        c = genai.Client(api_key=k)
        r = c.models.list()
        names = sorted(m.name.split('/')[-1] for m in r)
        print(f'  {label:<10} OK, {len(names)} models')
        for n in names[:25]:
            print('       ', n)
        break
    except Exception as e:
        msg = str(e)
        code = re.search(r"'code': (\d+)", msg)
        reason = re.search(r"'reason': '([^']+)'", msg)
        print(f'  {label:<10} FAILED code={code.group(1) if code else "?"} '
              f'reason={reason.group(1) if reason else type(e).__name__}')

# ---------- live vision call via OpenRouter ----------
print('\n' + '=' * 90)
print('LIVE VISION CALL  (does it actually read a Bangla figure?)')
print('=' * 90)
img = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit\audit\28_physics_page_176.png'
import base64
b64 = base64.b64encode(open(img, 'rb').read()).decode()
if orr:
    from openai import OpenAI
    cli = OpenAI(api_key=orr, base_url='https://openrouter.ai/api/v1')
    q = ('চিত্রটি দেখে উত্তর দাও। প্রদত্ত গ্রাফে y-অক্ষ কোন রাশিকে নির্দেশ করে?\n'
         'A) সময়\nB) তাপমাত্রা\nC) তাপ\nD) চাপ\n\n'
         'উত্তর ক, খ, গ, ঘ অথবা A, B, C, D লিখে দাও।')
    for model in ('google/gemini-2.5-flash', 'openai/gpt-4.1', 'anthropic/claude-sonnet-4'):
        t0 = time.time()
        try:
            resp = cli.chat.completions.create(
                model=model, temperature=0, max_tokens=40,
                messages=[{'role': 'user', 'content': [
                    {'type': 'text', 'text': q},
                    {'type': 'image_url', 'image_url': {
                        'url': 'data:image/png;base64,' + b64}}]}])
            print(f'  {model:<28} {time.time()-t0:5.1f}s -> '
                  f'{(resp.choices[0].message.content or "").strip()[:50]!r}')
        except Exception as e:
            print(f'  {model:<28} FAILED {type(e).__name__}: {str(e)[:160]}')