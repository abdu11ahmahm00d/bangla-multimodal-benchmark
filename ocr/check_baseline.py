"""check_baseline.py - print the evaluation baseline and verify it is self-consistent.

Read-only. Answers, from the artefacts rather than from prose:
  * how many questions / figures / renders exist
  * what the OCR sample is, and its allocation by visual_type and subject
  * how many images each system was actually scored on
  * WHICH INPUT each run used (source figure crop vs Integrated-MM page)

Run: py -X utf8 ocr/check_baseline.py
See BASELINE.md for the narrative and the decision tree.
"""
import io, json, os, sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OCR = os.path.join(ROOT, 'ocr')


def load(*p):
    f = os.path.join(ROOT, *p)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None


def main():
    master = load('pipeline', 'out', 'master.json')['records']
    manifest = load('formats', 'manifest.json')
    manifest = manifest['records'] if isinstance(manifest, dict) else manifest
    sub = load('ocr', 'ocr_subset.json')

    print('=' * 78)
    print('THE BASELINE')
    print('=' * 78)
    figs = {r['img'] for r in master}
    print('questions            %d' % len(master))
    print('distinct figures     %d' % len(figs))
    print('renders per format   %d  (manifest rows: %d)' % (len(master), len(manifest)))
    for name, pat in (('A text_only', 'text_only/*.txt'),
                      ('B text_in_image_mm', 'text_in_image_mm/*.png'),
                      ('D integrated_mm', 'integrated_mm/*.png')):
        import glob
        print('  on disk %-18s %d' % (name, len(glob.glob(os.path.join(ROOT, 'formats', pat)))))

    print()
    print('collection visual types:', dict(Counter(r['visual_type'] for r in master)))
    print('collection subjects:    ', dict(Counter(r['subject'] for r in master)))

    withref = [r for r in sub if r.get('reference')] if sub else []
    clean = [r for r in withref if r.get('verdict') not in
             ('unreadable', 'missing-ref', 'exclude')]
    print()
    print('OCR sample file rows %d' % len(sub or []))
    print('  with reference     %d   <- PRIMARY BASIS' % len(withref))
    print('  verified clean     %d   <- ROBUSTNESS ONLY' % len(clean))
    print('  distinct figures   %d / %d  (must be equal: one question per figure)'
          % (len({r['img'] for r in withref}), len(withref)))
    if sub:
        print('  visual types       ', dict(Counter(r['visual_type'] for r in withref)))
        print('  subjects           ', dict(Counter(r['subject'] for r in withref)))
        print('  verdicts           ', dict(Counter(r.get('verdict') for r in withref)))

    print()
    print('=' * 78)
    print('ENGLISH ARM  (VMMU 4.4: text translated, figure crops unchanged)')
    print('=' * 78)
    import glob
    en = load('ocr', 'english_136.json') or {}
    enref = load('ocr', 'ocr_page_reference_en.json') or {}
    enman = load('formats_en', 'manifest_en.json') or []
    print('translated items      %d / %d referenced rows' % (len(en), len(withref)))
    for name, pat in (('A text_only', 'text_only/*.txt'),
                      ('B text_in_image_mm', 'text_in_image_mm/*.png'),
                      ('D integrated_mm', 'integrated_mm/*.png')):
        print('  on disk %-18s %d'
              % (name, len(glob.glob(os.path.join(ROOT, 'formats_en', pat)))))
    print('page references       %d' % len(enref))
    print('manifest rows         %d' % len(enman))
    print('run it with           OCR_INPUT=page_en  OCR_REF=page_en')

    print()
    print('=' * 78)
    print('RUNS  (input condition is part of the result -- do not compare across it)')
    print('=' * 78)
    print('%-28s %5s %-9s %-10s %s' % ('run file', 'n', 'input', 'reference', 'recorded?'))

    runs = []
    for f in sorted(os.listdir(OCR)):
        if not (f.endswith('_ocr.json') or f.endswith('_run.json')):
            continue
        if f.startswith('_archived'):
            continue
        d = load('ocr', f)
        if not isinstance(d, dict):
            continue
        n = sum(1 for v in d.values()
                if isinstance(v, dict) and str(v.get('hyp') or v.get('hyp_clean') or '').strip())
        meta = load('ocr', f.replace('_ocr.json', '_runmeta.json').replace(
            '_run.json', '_runmeta.json'))
        runs.append((f, n, meta))
    for f, n, meta in runs:
        if meta:
            print('%-28s %5d %-9s %-10s %s' % (f, n, meta.get('input', '?'),
                                               meta.get('scorer_reference', '?'),
                                               meta.get('started', 'yes')))
        else:
            print('%-28s %5d %-9s %-10s %s' % (f, n, 'legacy', 'unrecorded',
                                               'no runmeta - see BASELINE.md section 4'))

    print()
    print('Legacy runs: the audited input mapping is in BASELINE.md section 4.')
    print('The four local VLM rows (qwen3vl-8b, qwen3.5-4b, gemma-4-e4b,')
    print('nanonets-ocr2-3b) and the Tesseract figure row read the SOURCE CROP;')
    print('dots.ocr, the Tesseract page row and Gemini read the INTEGRATED-MM PAGE.')

    ok = True
    if sub and len({r['img'] for r in withref}) != len(withref):
        print('\nFAIL: the sample has fewer distinct figures than referenced rows.')
        ok = False
    if en and len(en) != len(withref):
        print('\nFAIL: English arm has %d items, the baseline has %d.'
              % (len(en), len(withref)))
        ok = False
    if manifest and len(manifest) != len(master):
        print('\nFAIL: manifest rows (%d) != master records (%d).' % (len(manifest), len(master)))
        ok = False
    print('\n%s' % ('BASELINE OK' if ok else 'BASELINE INCONSISTENT'))


if __name__ == '__main__':
    main()
