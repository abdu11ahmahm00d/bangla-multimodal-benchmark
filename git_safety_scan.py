"""What would a git commit actually capture? Sizes and secrets."""
import os, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper'

# --- sizes
def dirsize(p):
    t = 0
    for r, d, f in os.walk(p):
        for x in f:
            try:
                t += os.path.getsize(os.path.join(r, x))
            except OSError:
                pass
    return t

print('=' * 84)
print('TOP-LEVEL SIZE  (7 GB free on C:, so this matters)')
print('=' * 84)
rows = []
for name in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, name)
    if os.path.isdir(p):
        s = dirsize(p)
        rows.append((s, name, dirsize(os.path.join(p, '.git')) if False else ''))
    else:
        s = os.path.getsize(p)
        rows.append((s, name, ''))
rows.sort(reverse=True)
for s, name, _ in rows[:16]:
    print(f'  {s/1024/1024:>10,.1f} MB  {name}')
total = sum(s for s, _, _ in rows)
print(f'  {total/1024/1024:>10,.1f} MB  TOTAL')

# --- secrets
PATTERNS = [
    ('Google API key',    r'AIza[0-9A-Za-z_\-]{35}'),
    ('Google AQ key',     r'\bAQ\.[0-9A-Za-z_\-]{50,}'),
    ('OpenAI/Anthropic',  r'\bsk-ant-[A-Za-z0-9_\-]{20,}'),
    ('OpenRouter',        r'\bsk-or-v1-[0-9a-f]{40,}'),
    ('Groq',              r'\bgsk_[A-Za-z0-9]{40,}'),
    ('HuggingFace',       r'\bhf_[A-Za-z0-9]{30,}'),
    ('Slack/Notion/Supabase', r'\b(ntn_|sb_publishable_|xox[baprs]-|ghp_)[A-Za-z0-9_\-]{20,}'),
    ('private key block', r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    ('Google service acct', r'"private_key"\s*:\s*"MII'),
]

print('\n' + '=' * 84)
print('SECRETS IN THE TREE  (these would be committed to GitHub)')
print('=' * 84)
SKIP_DIRS = {'.opencode', '.ruff_cache', '.cortexkit', '.code-nexus', 'VMMU'}
hits = []
for r, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS
               and d not in ('node_modules', '__pycache__', '.git')]
    for fn in files:
        if not fn.lower().endswith(('.py', '.md', '.txt', '.json', '.js', '.ts',
                                    '.html', '.csv', '.xlsx', '.env', '.yml', '.yaml')):
            continue
        p = os.path.join(r, fn)
        if os.path.getsize(p) > 4_000_000:
            continue
        try:
            t = open(p, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        for label, pat in PATTERNS:
            for m in re.finditer(pat, t):
                hits.append((os.path.relpath(p, ROOT), label, m.group(0)[:14] + '...'))
                break
if not hits:
    print('  none found')
for f, label, sample in hits:
    print(f'  {f:<44} {label}  ({sample})')
print(f'\n  {len(hits)} file(s) with hardcoded credentials — EXCLUDE before any push')