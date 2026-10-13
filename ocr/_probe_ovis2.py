import base64, json, os, sys, io, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PORT = 8084
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
master = {r['id']: r for r in json.load(open('pipeline/out/master.json', encoding='utf-8'))['records']}

def ask(prompt, img, max_tokens=800):
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    mime = 'image/png' if img.lower().endswith('.png') else 'image/jpeg'
    body = json.dumps({'model': 'local', 'messages': [{'role': 'user', 'content': [
        {'type': 'text', 'text': prompt},
        {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}}]}],
        'max_tokens': max_tokens, 'temperature': 0}).encode()
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=body, headers={'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    return r['choices'][0]['message']['content'] or '', r['usage']['completion_tokens']

tests = ['CHEM_6ccf5827', 'CHEM_a20c4414']
CANDS = [
 ('plaintext', 'Transcribe the text in this image exactly as printed. Output only the raw '
               'characters as plain text. Do not use LaTeX or dollar signs. Do not repeat '
               'yourself. Transcribe each piece of text only once.'),
 ('nolatex',   'What does this image say? Give only the printed characters, no formatting, '
               'no LaTeX, no repetition.'),
]
for label, p in CANDS:
    print('### %s' % label)
    for t in tests:
        img = master[t]['img']
        try:
            out, tok = ask(p, img)
            print('  %s tok=%d' % (t, tok))
            print('    ref  : %r' % sub[t]['reference'][:110])
            print('    out  : %r' % out[:200])
        except Exception as e:
            print('  %s ERROR %s' % (t, str(e)[:100]))
    print()