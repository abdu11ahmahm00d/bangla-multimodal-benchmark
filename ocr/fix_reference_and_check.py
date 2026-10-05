import sys, io, json, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, r'C:\Users\YourName\Documents\3rd_paper\ocr')
from metrics import normalise, graphemes

# 1. the reference spelling error found by eye
OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr\ocr_subset.json'
rows = json.load(open(OUT, encoding='utf-8'))
fixed = 0
for r in rows:
    if r['reference'] and 'অ্যাড্রেনাল' in r['reference']:
        r['reference'] = r['reference'].replace('অ্যাদ্রেনাল', 'অ্যাডরেনাল')
        r['reference_corrected'] = 'Gemini wrote অ্যাদ্রেনাল; the figure reads অ্যাডরেনাল'
        fixed += 1
json.dump(rows, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'reference spelling corrected on {fixed} figure(s)')

# 2. prove the sub/superscript folding does what it should
print('\nnormalisation checks:')
for a, b in [('SO₄²⁻', 'SO42-'), ('H₂O', 'H2O'), ('৭.০১', '7.01'),
             ('অ্যাডরেনাল', 'অ্যাডরেনাল')]:
    na, nb = normalise(a), normalise(b)
    print(f'  {a!r:<14} -> {na!r:<12} | {b!r:<12} -> {nb!r:<12} '
          f'{"MATCH" if na == nb else "DIFFER"}')

print('\ngrapheme clustering (this is why CER is not counted in codepoints):')
for s in ['ক্ষ', 'বাংলা', 'ড়', 'ক্ষ্ণ', 'স্নায়ু']:
    g = graphemes(s)
    print(f'  {s!r:<12} -> {len(g)} cluster(s): {g}')