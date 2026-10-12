"""finish_downloads.py - download remaining GGUF weights, plain and synchronous."""
import io, os, sys, urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper')
from secrets_loader import key as _k

H = {'Authorization': 'Bearer ' + _k('Hugging Face Token')}
DEST = r'D:\llms\Offlines'
JOBS = [
    ('mradermacher/dots.ocr-GGUF', 'dots.ocr.Q4_K_M.gguf'),
    ('mradermacher/dots.ocr-GGUF', 'dots.ocr.mmproj-Q8_0.gguf'),
    ('mradermacher/OvisOCR2-GGUF', 'OvisOCR2.Q4_K_M.gguf'),
    ('mradermacher/OvisOCR2-GGUF', 'OvisOCR2.mmproj-Q8_0.gguf'),
]

for repo, fn in JOBS:
    out = os.path.join(DEST, fn)
    if os.path.exists(out) and os.path.getsize(out) > 10_000_000:
        print(f'[skip] {fn} ({os.path.getsize(out)/1e6:.0f} MB present)', flush=True)
        continue
    tmp = out + '.part'
    if os.path.exists(tmp):
        os.remove(tmp)
    url = f'https://huggingface.co/{repo}/resolve/main/{fn}'
    print(f'[get ] {fn}  <-  {repo}', flush=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=H),
                                     timeout=180) as r, open(tmp, 'wb') as f:
            total = int(r.headers.get('Content-Length', 0))
            got = 0
            last = 0
            while True:
                c = r.read(1 << 20)
                if not c:
                    break
                f.write(c)
                got += len(c)
                if got - last > 100_000_000:
                    pct = f'  {got/total*100:.0f}%' if total else ''
                    print(f'       {got/1e6:>7.0f} MB{pct}', flush=True)
                    last = got
        os.replace(tmp, out)
        print(f'[done] {fn}  {os.path.getsize(out)/1e6:.0f} MB', flush=True)
    except Exception as e:
        print(f'[FAIL] {fn}: {type(e).__name__}: {e}'[:200], flush=True)

print('\nall jobs attempted', flush=True)
