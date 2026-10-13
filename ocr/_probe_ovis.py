import base64, json, os, sys, io, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PORT = 8084

sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
master = {r['id']: r for r in json.load(open('pipeline/out/master.json', encoding='utf-8'))['records']}
test = 'CHEM_6ccf5827'          # Mg + H2SO4 equation, short and unambiguous

def ask(prompt, img, max_tokens=1200):
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    mime = 'image/png' if img.lower().endswith('.png') else 'image/jpeg'
    body = json.dumps({
        'model': 'local',
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': prompt},
            {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}}]}],
        'max_tokens': max_tokens, 'temperature': 0,
    }).encode()
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=body, headers={'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    return r['choices'][0]['message']['content'] or '', r['usage']['completion_tokens']

img = master[test]['img']
print('REFERENCE :', repr(sub[test]['reference']))
print()
CANDS = [
    'Use OCR mode to extract the text from the image.',
    'OCR the image and output only the transcribed text.',
    'Transcribe all text visible in this image, exactly as printed. Do not translate, do not explain.',
]
for p in CANDS:
    try:
        out, tok = ask(p, img)
        print('PROMPT: %s' % p[:70])
        print('  tokens=%d  out=%r' % (tok, out[:160]))
    except Exception as e:
        print('PROMPT: %s -> ERROR %s' % (p[:50], str(e)[:120]))
    print()