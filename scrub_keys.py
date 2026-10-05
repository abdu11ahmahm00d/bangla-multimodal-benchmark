"""Strip hardcoded credentials, repoint them at secrets_loader."""
import io, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
PAT = re.compile(r'(AIza[0-9A-Za-z_\-]{35}|AQ\.[0-9A-Za-z_\-]{50,}|'
                 r'sk-or-v1-[0-9a-f]{40,})')

IMPORT = ('from secrets_loader import key\n'
          'GEMINI_KEY = key(\'Google AI Studio General\')')

targets = ['check_ocr_accuracy.py', 'create_samples.py', 'scan_pages.py',
           'vlm_analyze.py', 'vlm_analyze_v3.py', 'vlm_batch.py',
           'vlm_expand.py', 'vlm_full.py']

for fn in targets:
    p = os.path.join(ROOT, fn)
    if not os.path.exists(p):
        print(f'  skip (absent) {fn}')
        continue
    t = open(p, encoding='utf-8', errors='ignore').read()
    n = len(PAT.findall(t))
    if not n:
        print(f'  skip (clean)   {fn}')
        continue
    # replace the assignment line wholesale
    t2 = re.sub(r'^\s*(GEMINI_KEY|OPENROUTER_KEY|OPENROUTER_API_KEY)\s*=\s*'
                r'["\'][^"\']+["\'].*$',
                IMPORT, t, flags=re.M)
    # anything left is an inline mention, e.g. inside a dict or a call
    t2 = PAT.sub('REDACTED', t2)
    open(p, 'w', encoding='utf-8').write(t2)
    left = len(PAT.findall(t2))
    print(f'  scrubbed {fn:<26} {n} key(s), {left} remaining')

# the two markdown mentions
md = os.path.join(ROOT, 'pipeline_reference.md')
if os.path.exists(md):
    t = open(md, encoding='utf-8', errors='ignore').read()
    n = len(PAT.findall(t))
    t = PAT.sub('`REDACTED — see ~/.config/opencode/keys.md`', t)
    open(md, 'w', encoding='utf-8').write(t)
    print(f'  scrubbed pipeline_reference.md       {n} key(s), '
          f'{len(PAT.findall(t))} remaining')

# vlm_analyze_v2.py used a different variable shape; inspect it
v2 = os.path.join(ROOT, 'vlm_analyze_v2.py')
if os.path.exists(v2):
    t = open(v2, encoding='utf-8', errors='ignore').read()
    for i, line in enumerate(t.split('\n'), 1):
        if 'REDACTED' in line or PAT.search(line):
            print(f'\n  vlm_analyze_v2.py:{i}  {line.strip()[:100]}')

print('\n--- verify loader works ---')
sys.path.insert(0, ROOT)
from secrets_loader import key, has
for label in ('Google AI Studio General', 'OpenRouter API Key'):
    print(f'  {label:<32} {"present" if has(label) else "ABSENT"}')
print(f'  key() returns a {len(key("Google AI Studio General"))}-char string')