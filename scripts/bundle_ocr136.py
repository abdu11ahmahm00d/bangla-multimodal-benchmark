"""Copy the 136 OCR sample figures into the repository and record their hashes.

Run from anywhere:  python scripts/bundle_ocr136.py
Source paths come from ocr/ocr_subset.json. The bundle is the portable copy used
when the original (absolute, gitignored) textbook-image paths are unavailable.
"""
import hashlib
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUB = os.path.join(ROOT, 'ocr', 'ocr_subset.json')
BUNDLE = os.path.join(ROOT, 'data', 'ocr136')
MANIFEST = os.path.join(BUNDLE, 'manifest.json')

os.makedirs(BUNDLE, exist_ok=True)
rows = [r for r in json.load(open(SUB, encoding='utf-8')) if r.get('reference')]
manifest = {}

for r in rows:
    src = r['img']
    if not os.path.exists(src):
        raise SystemExit('missing source image: %s' % src)
    ext = os.path.splitext(src)[1].lower()
    if ext not in ('.png', '.jpg', '.jpeg', '.webp'):
        ext = '.png'
    name = r['id'] + ext
    dst = os.path.join(BUNDLE, name)
    shutil.copyfile(src, dst)
    raw = open(dst, 'rb').read()
    manifest[r['id']] = {
        'file': name,
        'source': src,
        'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest(),
    }

json.dump(manifest, open(MANIFEST, 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1, sort_keys=True)
print('bundled %d images, %.1f MB -> %s' % (
    len(manifest),
    sum(v['bytes'] for v in manifest.values()) / 1048576,
    BUNDLE))
