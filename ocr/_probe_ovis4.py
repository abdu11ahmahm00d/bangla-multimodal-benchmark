import base64, json, os, sys, io, time, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PORT = 8084
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
master = {r['id']: r for r in json.load(open('pipeline/out/master.json', encoding='utf-8'))['records']}

def ask(prompt, img, mt, fp=None, rp=None):
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    mime = 'image/png' if img.lower().endswith('.png') else 'image/jpeg'
    msg = {'role': 'user', 'content': [
        {'type': 'text', 'text': prompt},
        {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}}]}
    body = {'model': 'local', 'messages': [msg], 'max_tokens': mt, 'temperature': 0}
    if fp is not None:
        body['frequency_penalty'] = fp
    if rp is not None:
        body['repeat_penalty'] = rp
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json'})
    t = time.time()
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    return r['choices'][0]['message']['content'] or '', r['usage']['completion_tokens'], time.time() - t

P = ('Transcribe all text visible in this image. Output only the transcribed text, '
     'one text item per line. No markup, no image tags, no headings.')
for test in ('BIO_0554c672', 'BIO_09eaa46d'):
    img = master[test]['img']
    print('=' * 68)
    print(test, '| ref head:', repr(sub[test]['reference'][:70]))
    for label, fp, rp, mt in (('baseline', None, None, 400),
                              ('freq1.5', 1.5, None, 400),
                              ('freq2.0+rp1.2', 2.0, 1.2, 400)):
        try:
            out, tok, s = ask(P, img, mt, fp, rp)
            print('  %-14s tok=%3d %5.1fs  %r' % (label, tok, s, out[:130]))
        except Exception as e:
            print('  %-14s ERROR %s' % (label, str(e)[:80]))
    print()