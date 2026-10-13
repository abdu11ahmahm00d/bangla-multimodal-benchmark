"""
capability_ladder.py — establish what the model can do BEFORE trusting it on our
benchmark.

The problem: a single score on our figures cannot separate "the model is weak"
from "the model is weak at Bangla" from "our figures are unusually hard". Those
need different fixes and they look identical in one number.

So the same measurement -- transcribe what you see -- is run on three rungs of
material, each with EXACT ground truth, and the drop between rungs is the signal.

  Rung A   English academic paper page   (IndicVisionBench / VMMU, text layer)
  Rung B   Bangla academic paper page    (Bangla-Bayanno, Bangla text layer)
  Rung C   our benchmark figures         (verified human-checked references)

Ground truth is the PDF text layer for A and B, and a human-verified reference for
C. Identical prompt, identical extractor, identical metric across all three, so
material is the only variable.

Why these two specific papers:
  - IndicVisionBench is the closest published OCR work on Indic scripts, so rung A
    doubles as a check against its published numbers.
  - Bangla-Bayanno is a Bangla academic paper, so rung B isolates the language cost
    with layout held as close to constant as a real document allows.

IMPORTANT: the NCTB textbooks themselves are SCANNED with no text layer, so no
automatic ground truth exists for full textbook pages. Rung C therefore uses the
isolated figures, whose references WERE human-verified. A full scanned textbook
page is a gap, recorded in the report rather than faked.

Usage:
    python eval/capability_ladder.py A
    python eval/capability_ladder.py B
    python eval/capability_ladder.py C
    python eval/capability_ladder.py report
"""
import base64, io, json, os, sys, time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_answer import extract

ROOT = r'C:\Users\YourName\Documents\3rd_paper'
OUT = os.path.join(ROOT, 'eval', 'ladder')
URL = 'http://127.0.0.1:8085/v1/chat/completions'
MODEL = 'qwen3.5-4b-hauhaucs'
BUDGET = float(os.environ.get('LADDER_BUDGET', '220'))

EN_INSTR = ('Transcribe every piece of text visible in this image exactly as printed, '
            'preserving the original language and reading order. Output only the '
            'transcription, nothing else.')
BN_INSTR = ('ছবিতে দৃশ্যমান সব লেখা হুবহু মুদ্রিত অবস্থায়, মূল ভাষা ও পঠন ক্রম '
            'রেখে লিখুন। শুধু ট্রান্সক্রিপশন লিখুন, অন্য কিছু নয়।')

RUNGS = {
    'A': {'label': 'English academic paper',
          'pdf': os.path.join(ROOT, 'papers', 'indicvisionbench-2025.pdf.pdf'),
          'pages': [1, 2, 4], 'lang': 'en', 'instr': EN_INSTR},
    'B': {'label': 'Bangla academic paper',
          'pdf': os.path.join(ROOT, 'papers', 'bangla-bayanno-2025.pdf.pdf'),
          'pages': [0, 1, 2], 'lang': 'bn', 'instr': BN_INSTR},
}


def b64(path):
    with open(path, 'rb') as fh:
        return base64.b64encode(fh.read()).decode('ascii')


def ask(image_path, instr):
    mt = 'image/jpeg' if image_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
    body = json.dumps({
        'model': MODEL,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': instr},
            {'type': 'image_url', 'image_url': {
                'url': 'data:%s;base64,%s' % (mt, b64(image_path))}}]}],
        'temperature': 0.0, 'max_tokens': 3072, 'stream': False,
        'chat_template_kwargs': {'enable_thinking': False},
    }).encode('utf-8')
    req = urllib.request.Request(URL, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=240) as resp:
        d = json.loads(resp.read().decode('utf-8'))
    ch = d['choices'][0]
    return ch['message'].get('content') or ch['message'].get('reasoning_content') or ''


def clean(s):
    """Normalise for comparison. The metric layer does grapheme work; this only
    strips whitespace and markdown the model wraps answers in."""
    import re
    s = re.sub(r'```[a-z]*', ' ', s or '')
    s = s.replace('*', ' ').replace('#', ' ')
    return ' '.join(s.split())


def repetition_ratio(s):
    """1.0 = every 5-gram distinct, 0.0 = one 5-gram repeated throughout.
    Ported from eval/sanity_gates.py so the ladder detects loops the same way
    the gates do. A degenerate loop used to be scored as a reading attempt,
    which is how one figure produced CER 3005%."""
    toks = (s or '').split()
    if len(toks) < 8:
        return 1.0
    g = [' '.join(toks[i:i + 5]) for i in range(len(toks) - 4)]
    return len(set(g)) / len(g)


def quality_flags(truth, hyp):
    import re
    """Separate 'could not read it' from 'never finished' from 'answered a
    different question'. Without this a truncation scores as a comprehension
    failure, which is how rung B p1/p2 first looked like a Bangla weakness."""
    import regex, unicodedata
    t = len((truth or '').strip())
    h = len((hyp or '').strip())
    flags = []
    ratio = h / max(t, 1)
    if ratio < 0.5:
        flags.append('TRUNCATED ratio=%.2f' % ratio)
    if re.search(r'\?\s*$', (hyp or '').strip()) and ratio < 0.9:
        flags.append('ends mid-sentence')
    if re.match(r'^\s*(what|how|why|which|who)\b', (hyp or '').strip(), re.I):
        flags.append('ANSWERED-A-QUESTION not transcribed')
    if len(re.findall(r'[\u0980-\u09FF]', hyp or '')) == 0 and t > 200:
        if re.search(r'[\u0980-\u09FF]', truth or ''):
            flags.append('NO-BANGLA-OUTPUT on Bangla page')
    rr = repetition_ratio(hyp)
    if rr < 0.5:
        flags.append('DEGENERATE-LOOP repetition=%.2f' % rr)
    # over-generation: far more text than the figure can hold is invention,
    # not transcription, and CER above 100% is the tell
    if ratio > 3.0:
        flags.append('OVER-GENERATED ratio=%.1fx' % ratio)
    return flags


def cer(ref, hyp):
    """Grapheme-level CER. Uses \\\\X so a Bangla conjunct counts as one unit,
    matching ocr/metrics.py."""
    import regex, unicodedata
    def norm(t):
        t = unicodedata.normalize('NFC', t or '')
        t = ''.join(ch for ch in t if unicodedata.category(ch)[0] != 'C')
        return list(regex.findall(r'\X', t))
    a, b = norm(ref), norm(hyp)
    if not a:
        return None
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return 100.0 * prev[-1] / len(a)


def recall(ref, hyp):
    """Share of reference tokens present in the hypothesis. Order-insensitive,
    so it measures coverage rather than reading order."""
    import regex, unicodedata
    from collections import Counter
    def toks(t):
        t = unicodedata.normalize('NFC', t or '')
        return [w.lower() for w in regex.findall(r'[\p{L}\p{N}]+', t)]
    r, h = Counter(toks(ref)), Counter(toks(hyp))
    tot = sum(r.values())
    return 100.0 * sum((r & h).values()) / tot if tot else None


def do_pdf_rung(key, pages=None):
    import pymupdf
    spec = RUNGS[key]
    os.makedirs(OUT, exist_ok=True)
    res_path = os.path.join(OUT, 'rung%s.json' % key)
    res = json.load(open(res_path, encoding='utf-8')) if os.path.exists(res_path) else {}
    doc = pymupdf.open(spec['pdf'])
    T0 = time.time()
    print('\nRUNG %s  %s' % (key, spec['label']))
    print('  ground truth: PDF text layer (exact)')
    for pno in (pages or spec['pages']):
        tag = '%s_p%d' % (key, pno)
        if tag in res:
            continue
        img = os.path.join(OUT, tag + '.png')
        if not os.path.exists(img):
            doc[pno].get_pixmap(dpi=150).save(img)
        truth = doc[pno].get_text()
        hyp = ask(img, spec['instr'])
        res[tag] = {'image': img, 'truth': truth, 'hyp': hyp,
                    'cer': cer(truth, hyp), 'recall': recall(truth, hyp),
                    'flags': quality_flags(truth, hyp)}
        json.dump(res, open(res_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %-8s CER %6.2f%%   token-recall %5.1f%%   %s'
              % (tag, res[tag]['cer'], res[tag]['recall'],
                 ('  <-- ' + ', '.join(res[tag]['flags'])) if res[tag]['flags'] else ''))
        if time.time() - T0 > BUDGET:
            print('  -- budget --')
            break
    doc.close()
    return res


def do_figure_rung(n=12):
    """Rung C: our own figures, against the human-verified references."""
    sub = json.load(open(os.path.join(ROOT, 'ocr', 'ocr_subset.json'), encoding='utf-8'))
    state = json.load(open(os.path.join(ROOT, 'ocr', 'reference_check_state.json'),
                           encoding='utf-8'))
    # the state file is keyed by qid at the top level; each value carries 'verdict'
    verdicts = state if all(isinstance(v, dict) for v in state.values()) else \
        {v['qid']: v for v in state.get('verdicts', [])}
    pool = [r for r in sub
            if verdicts.get(r['id'], {}).get('verdict') == 'ok'
            and r.get('reference', '').strip()
            and os.path.exists(r['img'])]
    pool.sort(key=lambda r: r['id'])
    stride = max(1, len(pool) // n)
    pick = pool[::stride][:n]
    os.makedirs(OUT, exist_ok=True)
    res_path = os.path.join(OUT, 'rungC.json')
    res = json.load(open(res_path, encoding='utf-8')) if os.path.exists(res_path) else {}
    T0 = time.time()
    print('\nRUNG C  our benchmark figures (isolated)')
    print('  ground truth: human-verified reference')
    instr = BN_INSTR
    for r in pick:
        if r['id'] in res:
            continue
        hyp = ask(r['img'], instr)
        res[r['id']] = {'image': r['img'], 'truth': r['reference'], 'hyp': hyp,
                         'cer': cer(r['reference'], hyp),
                         'recall': recall(r['reference'], hyp),
                         'flags': quality_flags(r['reference'], hyp)}
        json.dump(res, open(res_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %-18s CER %6.2f%%   token-recall %5.1f%%   %s'
              % (r['id'], res[r['id']]['cer'], res[r['id']]['recall'],
                 ('  <-- ' + ', '.join(res[r['id']]['flags'])) if res[r['id']]['flags'] else ''))
        if time.time() - T0 > BUDGET:
            print('  -- budget --')
            break
    return res


def report():
    print('=' * 72)
    print('CAPABILITY LADDER  model=%s' % MODEL)
    print('=' * 72)
    print('%-6s %-26s %8s %10s %8s' % ('rung', 'material', 'CER', 'tok-recall', 'n'))
    print('-' * 72)
    rows = []
    for key in ('A', 'B', 'C'):
        p = os.path.join(OUT, 'rung%s.json' % key)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding='utf-8'))
        vals = [v for v in d.values()
                if v.get('cer') is not None and not v.get('flags')]
        if not vals:
            continue
        c = sum(v['cer'] for v in vals) / len(vals)
        rc = sum(v['recall'] for v in vals) / len(vals)
        lbl = RUNGS[key]['label'] if key in RUNGS else 'our figures'
        rows.append((key, lbl, c, rc, len(vals)))
        print('%-6s %-26s %7.2f%% %9.1f%% %8d' % (key, lbl, c, rc, len(vals)))
    print('-' * 72)
    if len(rows) == 3:
        print('\nattribution of the gap:')
        print('  English -> Bangla paper   : %+.1f pts CER   (language cost)'
              % (rows[1][2] - rows[0][2]))
        print('  Bangla paper -> our figures: %+.1f pts CER   (our material)'
              % (rows[2][2] - rows[1][2]))
        print('  English -> our figures     : %+.1f pts CER   (total)'
              % (rows[2][2] - rows[0][2]))
    print('=' * 72)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'report'
    if what == 'A':
        do_pdf_rung('A')
    elif what == 'B':
        do_pdf_rung('B')
    elif what == 'C':
        do_figure_rung()
    else:
        report()