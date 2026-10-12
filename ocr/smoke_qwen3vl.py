"""smoke_qwen3vl.py - can the local VLM actually read a Bangla figure?"""
import base64, io, json, os, sys, time
import urllib.request

URL = 'http://127.0.0.1:8082/v1/chat/completions'
FIG = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data\Jinar\images\Chem_pg_172.png'

PROMPT = """This is an image of a Bangladeshi textbook figure. Transcribe EVERY piece of
text you can see, exactly as printed. Include Bangla text and any chemical
symbols. Do not translate, do not explain, do not add words that are not
printed. Output only the transcription."""

with open(FIG, 'rb') as f:
    b64 = base64.b64encode(f.read()).decode()

body = {
    'model': 'qwen3-vl',
    'messages': [{'role': 'user', 'content': [
        {'type': 'image_url',
         'image_url': {'url': 'data:image/png;base64,' + b64}},
        {'type': 'text', 'text': PROMPT},
    ]}],
    'temperature': 0.0,
    'max_tokens': 2048,
}

t = time.time()
req = urllib.request.Request(
    URL, data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json'})
try:
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(r.read())
except Exception as e:
    print(f'REQUEST FAILED: {type(e).__name__}: {e}')
    sys.exit(1)

secs = time.time() - t
txt = out.get('choices', [{}])[0].get('message', {}).get('content', '')
print(f'{os.path.basename(FIG)}  {secs:.1f}s  '
      f'({out.get("usage", {}).get("total_tokens", "?")} tokens)')
print('-' * 70)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
print(txt if txt else '(empty reply)')
print('-' * 70)
print('expected reference:')
print('ΔH = উৎপাদসমূহের মোট অভ্যন্তরীণ শক্তি (H₂) - বিক্রিয়কসমূহের মোট অভ্যন্তরীণ শক্তি (H₁)')
