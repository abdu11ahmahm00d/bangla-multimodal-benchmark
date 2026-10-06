"""
control_bangla.py — the same control as control_english.py, in Bengali.

Why: control_english.py showed Tesseract reads clean English at CER 1.27. That
proves the engine and the eng model are fine, but says nothing about the `ben`
model. If plain Bengali PROSE also fails, the 55.04 bag-CER on textbook figures
is a language-model problem, not a figure-geometry problem -- and those two
conclusions point at completely different fixes.

Method, matching the English control exactly:
  - same body text at the same size in both, so the only variable is script
  - same font family (Noto Sans + Noto Sans Bengali) as formats/build_formats.py
  - rendered to PDF through Chromium, NOT PyMuPDF: PyMuPDF's insert_text does no
    OpenType shaping, so Bengali conjuncts would be laid out as disconnected
    codepoints and the control would measure our own renderer, not Tesseract.
    Chromium ships HarfBuzz and shapes correctly.
  - rasterised at 300 DPI, then read with lang='ben' and lang='ben+eng'
  - CER as order-insensitive grapheme overlap, the primary metric for this work
"""
import os, sys, io, json, subprocess, glob, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'ocr', 'control')
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, 'ocr'))
from metrics import (normalise, cer as cer_seq, cer_bag, wer,
                      token_f1, bleu, words as W)
from collections import Counter

BODY_BN = """
পৃথিবী আমাদের একমাত্র চিরহরি প্রতিবেশী। এই গ্রহের উপরে প্রায় ৮০ কোটি বছর আগে
প্রাণের প্রথম সূচনা হয়েছিল। প্রাণধর্মের রাসায়নিক কাঠামো অত্যন্ত জটিল এবং এক
মুহূর্তের ব্যাপার নয়। প্রাণ ধরে রাখার জন্য প্রয়োজন হয়েছে অসংখ্য রাসায়নিক বিক্রিয়ার
ধারাবাহিকতা, শক্তির সরবরাহ এবং স্থিতিশীল তাপমাত্রা বজায় রাখার কৌশল।

প্রাণের জন্য প্রয়োজনীয় রাসায়নিক পদার্থগুলোর মধ্যে কার্বন সবচেয়ে গুরুত্বপূর্ণ। কার্বন
যৌগ গঠনে অসাধারণ সক্ষমতা রাখে বলে সেই থেকেই বিপুল সংখ্যক জটিল কার্বনিক যৌগ তৈরি হয়েছে।
জীবজগতের প্রতিটি কাঠামো গড়ে উঠেছে এই কার্বনের চারপাশে। লক্ষ লক্ষ কার্বন পরমাণু পরস্পর
যুক্ত হয়ে শাড়ি, মরিচ, চিনি, কাঠ এবং অসংখ্য অন্যান্য জৈব পদার্থ তৈরি করেছে।

বায়ুমণ্ডলের উপরের স্তরে অক্সিজেনের পরিমাণ স্থিতিশীল থাকে। কিন্তু ভূত্বকের গভীরে
তেজাবায়ু ক্রিয়ার ফলে প্রচুর অক্সিজেন ক্ষয়ে যায়। প্রাণহরি ব্যাকটেরিয়ারা এই কাজটি
করে এবং বায়ুমণ্ডলের অক্সিজেন মাত্রা ধরে রাখতে সাহায্য করে। কোটি বছরের বহু চক্রের পরেও
আমাদের বায়ুমণ্ডল এখনও প্রাণের জন্য উপযোগী হয়ে আছে।

চাঁদের উপরে দিনের বেলা সূর্যাস্ত হয় না। কারণ চাঁদের নিজের কোনো বায়ুমণ্ডল নেই, তাই
সূর্যপৃষ্ঠের আলো প্রতিফলিত হয়ে চাঁদের গায়ে পৌঁছায় না। সেই কারণে আমরা চাঁদের উপরে
দিনে-রাতে একই রকম অন্ধকার দেখি। চাঁদের গায়ে রাতের অন্ধকার হলো চাঁদের নিজের ছায়ার কারণে।

প্রকৃতির এই অসংখ্য আশ্চর্যের মধ্যে গবেষণার প্রশ্ন কখনো শেষ হয় না। প্রতিটি উত্তর
নতুন প্রশ্নের জন্ম দেয়। আর এই প্রশ্নের খোঁজাখুঁজিই বিজ্ঞানের সবচেয়ে গুরুত্বপূর্ণ অংশ।
"""

BODY_EN = """
Earth is our only permanent neighbour. Life first began on this planet some
eight hundred million years ago. The chemistry of life is enormously complex
and did not happen in a moment. Living things required an unbroken chain of
chemical reactions, a steady supply of energy, and a method of holding
temperature stable.

Carbon is the most important element for life among the chemicals it needs.
Carbon can form an extraordinary number of compounds, and from it alone an
immense variety of complex carbon compounds have arisen. Every structure in
the living world is built around this one element. Hundreds of thousands of
carbon atoms join to make starch, chillies, sugar, wood and countless other
organic materials.

The amount of oxygen in the upper atmosphere stays stable. But deep in the
crust radioactive decay consumes a great deal of oxygen. Aerobic bacteria do
this work and help hold the oxygen level of the atmosphere steady. After many
millions of years of cycles our atmosphere remains fit for life.

The sun does not set on the moon. The moon has no atmosphere of its own, so
sunlight is never reflected off a surface towards us. That is why we see the
same darkness on the moon by day as by night. The darkness at night on the moon
is the moon's own shadow.

Among these countless wonders of nature the search of questions never ends.
Every answer gives birth to new questions, and it is that search which is the
most valuable part of science.
"""

CSS = """
@page { size: A4; margin: 20mm; }
html,body { margin:0; padding:0; }
body {
  font-family: 'NotoSans', 'NotoSansBengali', sans-serif;
  font-size: 12pt;
  line-height: 1.85;
  color: #111;
  text-align: justify;
}
p { margin: 0 0 14pt 0; }
h1 { font-size: 14pt; margin: 0 0 18pt 0; font-weight: 600; }
"""


def build_pdf(browser_path, body, title, out_pdf):
    """Render body text to PDF through Chromium so Bengali gets real shaping."""
    from playwright.sync_api import sync_playwright
    fonts = os.path.join(ROOT, 'fonts').replace('\\', '/')
    css = CSS.replace(
        "@page { size: A4; margin: 20mm; }",
        "@page { size: A4; margin: 20mm; }\n"
        "@font-face{font-family:'NotoSans';src:url('file:///%s/NotoSans-Regular.ttf')}\n"
        "@font-face{font-family:'NotoSansBengali';"
        "src:url('file:///%s/NotoSansBengali-Regular.ttf')}" % (fonts, fonts))
    html = (
        '<!doctype html><html><head><meta charset="utf-8"><style>%s</style>'
        '</head><body><h1>%s</h1><p>%s</p></body></html>' % (css, title, body))
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=browser_path)
        pg = b.new_page()
        pg.set_content(html, wait_until='load')
        pg.emulate_media(media='print')
        pg.pdf(path=out_pdf, format='A4', print_background=True)
        b.close()
    return out_pdf


def find_browser():
    for c in [os.path.expanduser(r'~\.cache\ms-playwright\chromium_headless_shell-1181\chrome-win\headless_shell.exe'),
              os.path.expanduser(r'~\.cache\ms-playwright\chromium-1181\chrome-win\chrome.exe')]:
        if os.path.exists(c):
            return c
    for c in [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
              r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']:
        if os.path.exists(c):
            return c
    return None


def rasterise(pdf, tag):
    import pymupdf
    doc = pymupdf.open(pdf)
    paths = []
    for i, page in enumerate(doc):
        pm = page.get_pixmap(dpi=300)
        p = os.path.join(OUT, f'{tag}_p{i+1}.png')
        pm.save(p)
        paths.append(p)
    doc.close()
    return paths


def main():
    browser = find_browser()
    print('browser:', browser)
    os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = \
        r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    print('tesseract:', pytesseract.get_tesseract_version())
    langs = pytesseract.get_languages(config='')
    print('langs    :', 'ben', 'OK' if 'ben' in langs else 'MISSING',
          '| eng', 'OK' if 'eng' in langs else 'MISSING')

    for tag, body, title in [('bn', BODY_BN, 'নিয়ন্ত্রণ'),
                             ('en', BODY_EN, 'Control')]:
        pdf = os.path.join(OUT, f'control_{tag}.pdf')
        imgs = rasterise(build_pdf(browser, body, title, pdf), tag)
        print(f'\n{tag}: {len(imgs)} pages at 300 DPI')

        truth = normalise(' '.join(body.split()))
        # ONE combined pass per language set, not two passes concatenated.
        # Running ben and eng separately and joining the strings makes the
        # hypothesis longer than the reference, which pushes WER and CER-seq
        # above 100% -- a measurement artefact, not a reading result. Tesseract
        # combining langs inside a single pass is also what run_ocr.py does, so
        # this matches the real pipeline.
        langsets = (['ben', 'ben+eng'] if tag == 'bn' else ['eng'])
        hyp_parts = {}
        for lang in langsets:
            parts = []
            for p in imgs:
                t = time.time()
                txt = pytesseract.image_to_string(p, lang=lang, config='--psm 3')
                parts.append(normalise(txt))
                print(f'   {os.path.basename(p):<18} lang={lang:<8} '
                      f'{len(txt):>6} chars  {time.time()-t:5.1f}s')
            hyp_parts[lang] = ' '.join(parts)

        hyp = hyp_parts[langsets[0]]   # primary: ben alone for Bangla
        primary_lang = langsets[0]

        r = {
            'tag': tag,
            'langs': langsets,
            'primary_lang': primary_lang,
            'pages': len(imgs),
            'ref_words': len(truth.split()),
            'cer_bag': cer_bag(truth, hyp),
            'cer_seq': cer_seq(truth, hyp),
            'wer': wer(truth, hyp),
            'f1': token_f1(truth, hyp),
            'bleu': bleu(truth, hyp),
        }
        # explicit word recovery, the number quoted for the English control
        ref_w, hyp_w = W(truth), W(hyp)
        inter = sum((Counter(ref_w) & Counter(hyp_w)).values())
        r['words_recovered'] = f'{inter}/{len(ref_w)}'
        r['word_recall_pct'] = round(100 * inter / max(1, len(ref_w)), 2)

        # secondary: same page read with the combined language set
        alt = None
        if len(langsets) > 1:
            h2 = hyp_parts[langsets[1]]
            i2 = sum((Counter(ref_w) & Counter(W(h2))).values())
            alt = {
                'lang': langsets[1],
                'cer_bag': cer_bag(truth, h2),
                'cer_seq': cer_seq(truth, h2),
                'wer': wer(truth, h2),
                'f1': token_f1(truth, h2),
                'bleu': bleu(truth, h2),
                'word_recall_pct': round(100 * i2 / max(1, len(ref_w)), 2),
            }
            r['alt'] = alt

        print(f'   [lang={primary_lang}] CER(bag) {r["cer_bag"]:.2f}  '
              f'CER(seq) {r["cer_seq"]:.2f}  WER {r["wer"]:.2f}  '
              f'token-F1 {r["f1"]:.2f}  BLEU {r["bleu"]:.2f}')
        print(f'   [lang={primary_lang}] words recovered {r["words_recovered"]}'
              f'  = {r["word_recall_pct"]:.1f}%')
        if alt:
            print(f'   [lang={alt["lang"]}] CER(bag) {alt["cer_bag"]:.2f}  '
                  f'WER {alt["wer"]:.2f}  token-F1 {alt["f1"]:.2f}  '
                  f'recall {alt["word_recall_pct"]:.1f}%')

        with open(os.path.join(OUT, f'control_{tag}.txt'), 'w', encoding='utf-8') as f:
            f.write(truth + '\n\n--- OCR OUTPUT ---\n\n' + hyp)
        globals().setdefault('rows', []).append(r)

    json.dump(rows, open(os.path.join(OUT, 'control_results.json'), 'w',
                         encoding='utf-8'), ensure_ascii=False, indent=2)

    print('\n' + '=' * 88)
    print('PLAIN PROSE CONTROL  (300 DPI, same font, same size, only script differs)')
    print('=' * 88)
    print(f'{"script":<10}{"pages":>7}{"CER(bag)":>11}{"CER(seq)":>11}'
          f'{"WER":>9}{"token-F1":>11}{"BLEU":>9}{"word recall":>14}')
    print('-' * 88)
    for r in rows:
        print(f'{r["tag"].upper() + " prose":<10}{r["pages"]:>7}'
              f'{r["cer_bag"]:>11.2f}{r["cer_seq"]:>11.2f}{r["wer"]:>9.2f}'
              f'{r["f1"]:>11.2f}{r["bleu"]:>9.2f}'
              f'{r["word_recall_pct"]:>13.1f}%')
    print('=' * 88)
    if len(rows) == 2:
        bn, en = rows[0], rows[1]
        print(f'\nBangla vs English, plain prose, same engine:')
        print(f'  CER(bag)  {en["cer_bag"]:.2f} -> {bn["cer_bag"]:.2f}'
              f'   ({bn["cer_bag"]/max(0.01,en["cer_bag"]):.1f}x worse)')
        print(f'  word recall  {en["word_recall_pct"]:.1f}% -> '
              f'{bn["word_recall_pct"]:.1f}%')
        if bn.get('alt'):
            a = bn['alt']
            print(f'\n  Bengali with {a["lang"]} instead of ben alone:')
            print(f'    CER(bag) {bn["cer_bag"]:.2f} -> {a["cer_bag"]:.2f}   '
                  f'recall {bn["word_recall_pct"]:.1f}% -> '
                  f'{a["word_recall_pct"]:.1f}%')


if __name__ == '__main__':
    rows = []
    main()