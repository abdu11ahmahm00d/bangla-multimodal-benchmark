"""
control_english.py — sanity check: can Tesseract read clean English at all?

If it scores badly here, the fault is in my figure pipeline, not in Tesseract.
Builds a 5-page English essay, renders it at 300 DPI, and scores the output
against the exact text that was written.
"""
import sys, io, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import score_one, aggregate, normalise

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr\control'

# ---------------------------------------------------------------- the essay
ESSAY = [
 ("The Measurement of Rainfall",
  "Rainfall is measured by an instrument called a rain gauge. A rain gauge is "
  "a simple container with a flat opening. It collects rain over a known area "
  "and a known period of time. The depth of water collected in the gauge is "
  "measured in millimetres. One millimetre of rainfall means that one litre of "
  "water has fallen on every square metre of ground. Farmers use this number to "
  "decide when to plant crops and when to irrigate fields. Meteorologists use it "
  "to describe the climate of a region. A region that receives less than 250 "
  "millimetres of rain in a year is described as dry. A region that receives "
  "more than 2,000 millimetres is described as wet. The measurement must be "
  "taken at the same time every day, usually at nine in the morning."),

 ("Soil Structure and Water",
  "Soil is not a solid material. It is a mixture of mineral particles, water, "
  "air, and organic matter. The mineral particles come from the slow breakdown "
  "of rock. The organic matter comes from dead plants and animals. The spaces "
  "between the particles hold water and air. Clay has very small particles and "
  "holds a great deal of water. Sand has large particles and holds very little. "
  "Silt lies between the two. A plant can only absorb water and minerals from "
  "the soil if its roots can reach them. Roots cannot move through compacted "
  "soil. Farmers therefore loosen the soil before planting so that water and "
  "air can reach the roots."),
]

PARAS = []
for title, body in ESSAY:
    # split into sentences and re-chunk so we get comfortably past five pages
    sents = re.split(r'(?<=\.) ', body)
    buf = ''
    for s in sents:
        if len(buf) + len(s) > 900:
            PARAS.append((title, buf.strip()))
            buf = s
        else:
            buf += ' ' + s
    if buf.strip():
        PARAS.append((title, buf.strip()))

# ---------------------------------------------------------------- build PDF
# Written with PyMuPDF rather than a headless browser: no 300 MB Chromium
# download on a 7 GB disk, and it gives exact control over the layout so the
# ground truth is unambiguous.
import fitz

os.makedirs(OUT, exist_ok=True)
pdf_path = os.path.join(OUT, 'essay.pdf')

FONT = 'helv'          # base-14, core 14 fonts, no embedding
HELV = 'helvetica'
HELVB = 'helvetica-bold'
PAGE_W, PAGE_H = 595, 842        # A4 points
MARGIN = 72
BODY_SIZE, LEAD = 12, 18

doc = fitz.open()
rendered = []          # exact strings placed on the page, in order
placed = []            # (page_no, text)

cur = None
y = MARGIN
pages_rendered = 0


def new_page():
    global cur, y, pages_rendered
    cur = doc.new_page(width=PAGE_W, height=PAGE_H)
    rendered.append('')
    pages_rendered += 1
    y = MARGIN


def wrap(text, font, size, width):
    words, line, lines = text.split(), '', []
    for w in words:
        trial = (line + ' ' + w).strip()
        if fitz.get_text_length(trial, fontname=font, fontsize=size) <= width:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


new_page()          # first page must exist before any insert_text

for title, body in PARAS:
    if y + 90 > PAGE_H - MARGIN:
        new_page()
    for ln in wrap(title, HELVB, 16, PAGE_W - 2 * MARGIN):
        cur.insert_text((MARGIN, y + 16), ln, fontname=HELVB, fontsize=16)
        y += LEAD + 4
    y += 8
    width = PAGE_W - 2 * MARGIN
    for ln in wrap(body, HELV, BODY_SIZE, width):
        if y > PAGE_H - MARGIN:
            new_page()
        cur.insert_text((MARGIN, y + BODY_SIZE), ln, fontname=HELV, fontsize=BODY_SIZE)
        y += LEAD
    y += 16

new_page()          # final page exists even if the last block ended exactly
doc.save(pdf_path)
doc.close()

truth = ' '.join(f'{t} {b}' for t, b in PARAS)
print(f'built {pdf_path}  pages={pages_rendered}  '
      f'truth words={len(truth.split())}')

# ---------------------------------------------------------------- render 300 DPI
doc = fitz.open(pdf_path)
assert doc.page_count == pages_rendered, (doc.page_count, pages_rendered)
print(f'pages in file: {doc.page_count}')

import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')

psms = [3, 4, 6, 11]
all_scores = {p: [] for p in psms}
hypothesis = {}

for pno in range(doc.page_count):
    pix = doc[pno].get_pixmap(dpi=300)
    png = os.path.join(OUT, f'page{pno+1}.png')
    pix.save(png)
    for psm in psms:
        t = pytesseract.image_to_string(png, lang='eng', config=f'--psm {psm}')
        hypothesis.setdefault(psm, []).append(t)
    if (pno + 1) % 2 == 0:
        print(f'  rendered+OCRed {pno+1}/{doc.page_count} pages')

doc.close()

print('\n' + '=' * 88)
print('CONTROL: Tesseract 5.5.0 on clean English prose, 300 DPI, no figures')
print('=' * 88)
print(f'{"pager":>6}{"BLEU":>9}{"token-F1":>11}{"CER":>9}{"WER":>9}')
print('-' * 88)
for psm in psms:
    hyp = normalise('\n'.join(hypothesis[psm]))
    # score the whole document at once, plus the per-page mean
    whole = score_one(truth, hyp)
    per = [score_one(truth, ' '.join(hypothesis[psm])) for psm in [psm]]
    print(f'{psm:>6}{whole["bleu"]:>9.2f}{whole["f1"]:>11.2f}'
          f'{whole["cer"]:>9.2f}{whole["wer"]:>9.2f}')
print('-' * 88)
print(f'reference words: {len(truth.split())}')

# save the best hypothesis for eyeball diffing
best = max(psms, key=lambda p: score_one(truth, normalise('\n'.join(hypothesis[p])))['f1'])
open(os.path.join(OUT, 'hypothesis.txt'), 'w', encoding='utf-8').write(
    normalise('\n'.join(hypothesis[best])))
open(os.path.join(OUT, 'truth.txt'), 'w', encoding='utf-8').write(normalise(truth))
print(f'\nbest psm = {best}; hypothesis saved for diffing against truth.txt')