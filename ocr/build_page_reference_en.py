"""build_page_reference_en.py - the page reference for the English arm.

What a reader is expected to transcribe off one English Integrated-MM page:

  the English question
  the four English options, printed as A./B./C./D.
  the figure's own text  <- still Bangla, because the figure crops are unchanged

The third component is not a bug. VMMU §4.4 translates the text and keeps the
visual evidence crop as-is, so an "English" page still contains Vietnamese (here
Bangla) lettering inside the diagram. That asymmetry is stated in BASELINE.md.

Output: ocr/ocr_page_reference_en.json   {id: "question\nA. ...\n...\nfigure"}
"""
import io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper'
SUB = os.path.join(ROOT, 'ocr', 'ocr_subset.json')
TRANS = os.path.join(ROOT, 'ocr', 'english_136.json')
OUT = os.path.join(ROOT, 'ocr', 'ocr_page_reference_en.json')


def main():
    sub = {r['id']: r for r in json.load(open(SUB, encoding='utf-8'))}
    tr = json.load(open(TRANS, encoding='utf-8'))
    out = {}
    for qid, e in tr.items():
        ref = (sub.get(qid) or {}).get('reference') or ''
        parts = [e['question_en']]
        parts += ['%s. %s' % (c, e['options_en'][c]) for c in 'ABCD']
        parts.append(ref)
        out[qid] = '\n'.join(p for p in parts if p and p.strip())
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote %s (%d items)' % (OUT, len(out)))


if __name__ == '__main__':
    main()
