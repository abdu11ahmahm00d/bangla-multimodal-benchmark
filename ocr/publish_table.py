"""publish_table.py - write the canonical OCR table into OCR_TABLE.md."""
import io, json, os, sys

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
rows = json.load(open(os.path.join(OUT, 'full_table.json'), encoding='utf-8'))

ORDER = ['gemini-3.1-flash-lite', 'qwen3vl-8b',
         'qwen3.5-4b-hauhaucs', 'gemma-4-e4b',
         'nanonets-ocr2-3b', 'ovisocr2', 'dots.ocr', 'RapidOCR',
         'Tesseract ben+eng']
NOTE = {
    'gemini-3.1-flash-lite': 'quota-capped, partial run',
    'ovisocr2': 'partial run, 62% runaway output',
    'RapidOCR': 'dropped: 0 of 1478 Bangla words recovered',
    'Tesseract ben+eng': 'two rows: figure-only and page-render runs',
}


def INPUT_OF(r):
    """Which image this row's model was actually fed. Part of the result."""
    if r['system'] in ('dots.ocr', 'gemini-3.1-flash-lite'):
        return '**page** (format D)'
    if str(r.get('kind', '')).endswith('(page render)'):
        return '**page** (format D)'
    return 'figure crop'


def table(key, title, note):
    L = []
    L.append('### %s' % title)
    L.append('')
    L.append(note)
    L.append('')
    L.append('| system | recall | F1 | CER-seq | bagCER | WER | BLEU | ANLS-W | ANLS-C |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        d = r[key]
        if not d:
            continue
        def f(v):
            return ('%.1f' % v) if isinstance(v, (int, float)) else 'n/a'
        L.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            r['system'],
            f(d.get('recall')), f(d.get('f1')), f(d.get('cer_seq')),
            f(d.get('cer')), f(d.get('wer')), f(d.get('bleu')),
            f(d.get('anls_w')), f(d.get('anls_c'))))
    L.append('')
    return '\n'.join(L)


body = []
body.append('# OCR results — the full table')
body.append('')
body.append('**Primary basis: n=136** — every figure carrying a human-verified reference. '
            'The n=126 verified-clean subset is a robustness check. '
            'Baseline, sample and input conditions: `BASELINE.md`.')
body.append('')
body.append('> **READ THIS BEFORE QUOTING A ROW: the table mixes two input conditions.** '
            'The four local VLM rows and the Tesseract `figure` row read the **source '
            'figure crop** (~250 px); dots.ocr, the Tesseract `page render` row and Gemini '
            'read the **Integrated-MM page** (1000 px). Reference matching was fixed; '
            'input matching was not. Rows on different inputs are not comparable, and the '
            'per-region split is confounded with input rather than demonstrated as a '
            'behavioural difference. Full audit: `BASELINE.md` §4.')
body.append('')
body.append('**Two reference sets, because the two tasks are different.** Scored per '
            'region, dots.ocr and page-Tesseract transcribe the *whole page* '
            '(90.1% question-token recall, 3.8 of 4 option labels found); the local VLMs '
            'read the *figure* (5.5-6.1% question-token recall, 52-59% figure-token '
            'recall). Part of that gap is what they were shown: on page input, qwen3vl-8b '
            'reaches 92.7% question-token recall (n=7). A single metric scores two '
            'different tasks, and the ranking flips with the reference.')
body.append('')
body.append(table('A_figure', 'A. Figure-only reference — VMMU-aligned',
                  'The benchmark\'s real question: **can the model read a Bangla figure?** '
                  'A page-producing system is structurally penalised here, because ~60% of '
                  'its tokens are question and option text this reference does not contain.'))
body.append(table('B_page', 'B. Full-page reference — document transcription',
                  'A **different task**: reproduce everything printed on the page. '
                  'A figure-producing system is structurally penalised here.'))
body.append('### Reading the two tables')
body.append('')
body.append('- **No system leads both**, because they are doing different work. The '
            'OCR-specialist rows are not competitors to the VLMs in table A — they are a '
            'control showing what the task looks like when the whole page is transcribed.')
body.append('- **Within the VLMs the ordering is stable and meaningful**: qwen3vl-8b '
            'leads on every metric, then qwen3.5-4b, then gemma-4-e4b. Scaling from 4B '
            'to 8B helps, which is the one clean capacity signal in the project.')
body.append('- **Nanonets-OCR2-3B, a dedicated OCR specialist, sits below all three '
            'local VLMs** in table A (F1 40.9 against 59.4 for qwen3vl-8b). It emits '
            'document markup and its Bangla is orthographically corrupted '
            '(`শ্বাস গ্রহণ` → `শুশুস গ্রহণ`). This **falsified** the pre-registered '
            'prediction that a Qwen2.5-VL-derived specialist would beat dots.ocr on Bangla.')
body.append('- **RapidOCR is the script-coverage control**: 70.2% of Latin words, '
            '**0 of 1478 Bangla words**. It is not a weak OCR engine, it is an engine '
            'with no Bengali capability.')
body.append('')
body.append('### Systems and how far each was run')
body.append('')
body.append('| system | n | input fed | note |')
body.append('|---|---|---|---|')
for r in rows:
    body.append('| %s | %d of 136 | %s | %s |' % (
        r['system'], r['n'], INPUT_OF(r), NOTE.get(r['system'], 'complete')))
body.append('')
body.append('`n` in the tables is what was actually run. Nothing was extrapolated, and '
            'partial runs are marked rather than padded.')
body.append('')
body.append('---')
body.append('')
body.append('Generated by `ocr/full_table.py` from the stored hypotheses and the score '
            'files. Reproduce with:')
body.append('')
body.append('```powershell')
body.append('python ocr\\full_table.py')
body.append('```')
body.append('')
body.append('Per-region scope diagnostic: `ocr/diagnose_page_ref.py`. '
            'Page reference builder: `ocr/build_page_reference.py`. '
            'The baseline — sample, input condition per run, and both reference sets — '
            'is `BASELINE.md`.')

p = os.path.join(OUT, 'OCR_TABLE.md')
io.open(p, 'w', encoding='utf-8').write('\n'.join(body))
print('wrote %s (%d lines)' % (p, len(body)))
