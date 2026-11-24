"""Check that a clone carries the complete, intact OCR-136 bundle."""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ocr'))

from paths import ROOT as OCR_ROOT, BUNDLE, resolve_image

MANIFEST = os.path.join(BUNDLE, 'manifest.json')
SUB = os.path.join(OCR_ROOT, 'ocr', 'ocr_subset.json')
PAGE = os.path.join(OCR_ROOT, 'ocr', 'ocr_page_reference.json')

manifest = json.load(open(MANIFEST, encoding='utf-8'))
rows = [r for r in json.load(open(SUB, encoding='utf-8')) if r.get('reference')]
page = json.load(open(PAGE, encoding='utf-8'))
errors = []

if len(rows) != 136:
    errors.append('subset has %d referenced rows, expected 136' % len(rows))
if len(page) != 136:
    errors.append('page reference has %d keys, expected 136' % len(page))
if set(manifest) != {r['id'] for r in rows}:
    errors.append('manifest ids do not match the 136 referenced rows')

for qid, rec in manifest.items():
    p = os.path.join(BUNDLE, rec['file'])
    if not os.path.exists(p):
        errors.append('missing bundled image: %s' % rec['file'])
        continue
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if h != rec['sha256']:
        errors.append('hash mismatch: %s' % rec['file'])

missing = [r['id'] for r in rows if not os.path.exists(resolve_image(r))]
if missing:
    errors.append('unresolvable images: %s' % missing[:5])

if errors:
    print('FAIL')
    for e in errors:
        print(' ', e)
    raise SystemExit(1)

print('OK: %d images, %d page references, %d hashes verified' %
      (len(manifest), len(page), len(manifest)))
