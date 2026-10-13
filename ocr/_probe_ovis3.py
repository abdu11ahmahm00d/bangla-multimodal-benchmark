import base64, json, os, sys, io, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PORT = 8084
sub = {r['id']: r for r in json.load(open('ocr/ocr_subset.json', encoding='utf-8'))}
master = {r['id']: r for r in json.load(open('pipeline/out/master.json', encoding='utf-8'))['records']}
test = 'BIO_0554c672'

def ask(prompt, img, mt=400):
    with open(img, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    mime = 'image/png' if img.lower().endswith('.png') else 'image/jpeg'
    body = json.dumps({'model': 'local', 'messages': [{'role': 'user', 'content': [
        {'type': 'text', 'text': prompt},
        {'type': 'image_url', 'image_url': {'url': 'data:%s;base64,%s' % (mime, b64)}}]}],
        'max_tokens': mt, 'temperature': 0}).encode()
    req = urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT,
                                 data=body, headers={'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    return r['choices'][0]['message']['content'] or ''

img = master[test]['img']
print('REFERENCE:'); print(sub[test]['reference'][:200]); print()
CANDS = [
  ('plain',  'Transcribe all text visible in this image. Output only the transcribed text, '
             'one text item per line. No markup, no image tags, no headings.'),
  ('read',   'Read the text in this image and output it verbatim, one item per line.'),
  ('notags', 'List every piece of printed text in this image, one per line. Ignore layout, '
             'bounding boxes and formatting. Just the text characters.'),
]
for label, p in CANDS:
    try:
        out = ask(p, img)
        print('--- %s ---' % label)
        print(repr(out[:280])); print()
    except Exception as e:
        print('--- %s --- ERROR %s' % (label, str(e)[:120])); print()