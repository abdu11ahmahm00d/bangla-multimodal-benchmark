"""Resolve an OCR sample row's image on this machine or from the bundled copy."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = os.path.join(ROOT, 'data', 'ocr136')
EXTS = ('.png', '.jpg', '.jpeg', '.webp')


def resolve_image(row):
    """Prefer the row's original path; fall back to data/ocr136/<id>.<ext>."""
    p = row.get('img') or ''
    if p and os.path.exists(p):
        return p
    qid = row.get('id') or ''
    for ext in EXTS:
        f = os.path.join(BUNDLE, qid + ext)
        if os.path.exists(f):
            return f
    return p


def bundle_image(qid):
    """Return the bundled path for an id, or None. Used by integrity checks."""
    for ext in EXTS:
        f = os.path.join(BUNDLE, qid + ext)
        if os.path.exists(f):
            return f
    return None
