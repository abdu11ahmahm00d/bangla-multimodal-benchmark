"""
ocr_experiment_vmmu.py - the OCR experiment rebuilt to match VMMU's design

WHAT WAS WRONG WITH THE FIRST VERSION

VMMU (Sec 5.1): "We construct OCR ground truth via human-AI collaboration on a
210-question subset. We first ask o3 to transcribe all embedded text, INCLUDING
THE PROMPT AND ANSWER OPTIONS, then a human annotator verifies and edits."

  unit           210 questions of 2548 (8.2%)
  reference      everything printed in the question image
  verification   a human corrected all 210
  contenders     5 proprietary + 10 open-source VLMs

The first attempt here diverged in three ways:
  - the unit silently became figures (131) rather than questions
  - the reference covered the figure only, EXCLUDING the prompt and options,
    on the argument that including them would bias the reading. That is a
    defensible choice but it is not VMMU's, and it makes their central claim
    untestable, because the prompt and options are exactly the text that
    Split-MM supplies for free.
  - the contender was a classical engine, not a VLM.

WHAT THIS DOES

Re-runs the experiment on VMMU's terms, using only work already done:

  - unit is QUESTIONS, not figures
  - the reference is the FULL text of the Integrated-MM render: the Bangla
    question, the four options, and every label inside the figure
  - the contender reads formats/integrated_mm/<id>.png with Tesseract, which is
    the same image a VLM would read in the Integrated-MM setting
  - the human verdicts already recorded for 26 figures are carried over

The sample is every question that already has a verified figure transcription,
136 of 1551 = 8.8%, which is close to VMMU's own 8.2% proportion. So the sample
size was defensible all along; the unit and the reference scope were not.
"""
import json, io, os, sys, random
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W, cer, cer_bag, wer, token_f1, bleu

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
ROOT_PROJECT = r'C:\Users\YourName\Documents\3rd_paper'
PSM = '--psm 11'

os.environ['TESSDATA_PREFIX'] = os.path.expanduser(r'~\.opencode\tessdata')
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

master = {r['id']: r for r in json.load(
    open(os.path.join(ROOT_PROJECT, 'pipeline', 'out', 'master.json'),
         encoding='utf-8'))['records']}
verdicts = json.load(open(os.path.join(ROOT, 'reference_check_state.json'),
                          encoding='utf-8'))
figs = {r['id']: r for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8')) if r.get('reference')}

# Every question whose figure already has a Gemini transcription, and whose
# Integrated-MM render exists. That is the sample.
sample = [qid for qid in figs
          if os.path.exists(os.path.join(ROOT_PROJECT, 'formats', 'integrated_mm',
                                         qid + '.png'))]
print(f'questions with a figure transcription and an Integrated-MM render: {len(sample)}')
print(f'  = {len(sample)/len(master)*100:.1f}% of the {len(master)}-question dataset '
      f'(VMMU sampled 210 of 2548 = 8.2%)')

from collections import Counter
vt = Counter(master[q]['visual_type'] for q in sample)
print('  by visual_type:', dict(vt))


def option_texts(r):
    # master.json stores options lowercase (option_a..option_d). Getting this
    # wrong silently drops every option from the reference, which is the single
    # component the redesign exists to include. Assert loudly instead.
    out = [r.get('option_' + c, '') or '' for c in 'abcd']
    if not any(out):
        raise ValueError(f'no options found for {r["id"]} - keys are '
                         f'lowercase option_a..option_d')
    return out


def full_reference(qid):
    """The complete text a reader is expected to get off the Integrated-MM page."""
    r = master[qid]
    parts = [r['question']] + option_texts(r) + [figs[qid]['reference']]
    return '\n'.join(p for p in parts if p and p.strip())


# split out the parts, so we can report OCR burden per component
def component_words(qid):
    r = master[qid]
    return {
        'question': len(W(r['question'])),
        'options': sum(len(W(x)) for x in option_texts(r)),
        'figure': len(W(figs[qid]['reference'])),
    }


# ---------------------------------------------------------------- run Tesseract
OUT = os.path.join(ROOT, 'vmmu_ocr_run.json')
run = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
todo = [q for q in sample if q not in run]
print(f'\n{len(todo)} questions need Tesseract on the Integrated-MM render')
if todo:
    for i, q in enumerate(todo, 1):
        p = os.path.join(ROOT_PROJECT, 'formats', 'integrated_mm', q + '.png')
        try:
            run[q] = pytesseract.image_to_string(p, lang='ben+eng', config=PSM)
        except Exception as e:
            run[q] = f'[FAILED {type(e).__name__}]'
        if i % 20 == 0 or i == len(todo):
            print(f'  {i}/{len(todo)}', flush=True)
            json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(run, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)

# ---------------------------------------------------------------------- scoring
rows = []
for q in sample:
    ref = full_reference(q)
    hyp = run.get(q, '')
    if not hyp or hyp.startswith('['):
        continue
    cw = component_words(q)
    rows.append({
        'id': q,
        'visual_type': master[q]['visual_type'],
        'contributor': master[q].get('contributor', ''),
        'human_verdict': verdicts.get(q, {}).get('verdict', 'unverified'),
        'ref_words': len(W(ref)),
        'recall': None, 'cer': None, 'wer': None, 'f1': None, 'bleu': None,
        'q_words': cw['question'], 'o_words': cw['options'],
        'f_words': cw['figure'],
    })

from metrics import words as W
for r in rows:
    q = r['id']
    ref, hyp = full_reference(q), run[q]
    rw, hw = W(ref), W(hyp)
    if rw and hw:
        r['recall'] = sum((Counter(rw) & Counter(hw)).values()) / len(rw)
        r['cer'] = cer(ref, hyp)
        r['wer'] = wer(ref, hyp)
        r['f1'] = token_f1(ref, hyp)
        r['bleu'] = bleu(ref, hyp)


def mean(rs, k):
    v = [r[k] for r in rs if r[k] is not None]
    return sum(v) / len(v) if v else float('nan')


print(f'\n{"":<20}{"n":>4}{"recall":>9}{"F1":>8}{"CER":>8}{"WER":>8}{"BLEU":>8}')
print('-' * 65)
print(f'{"all questions":<20}{len(rows):>4}{mean(rows,"recall")*100:>8.1f}%'
      f'{mean(rows,"f1"):>8.1f}{mean(rows,"cer"):>8.1f}{mean(rows,"wer"):>8.1f}'
      f'{mean(rows,"bleu"):>8.1f}')
for v in sorted({r['human_verdict'] for r in rows}):
    sub = [r for r in rows if r['human_verdict'] == v]
    if sub:
        print(f'{"  verdict " + v:<20}{len(sub):>4}{mean(sub,"recall")*100:>8.1f}%'
              f'{mean(sub,"f1"):>8.1f}{mean(sub,"cer"):>8.1f}'
              f'{mean(sub,"wer"):>8.1f}{mean(sub,"bleu"):>8.1f}')

print(f'\nOCR burden by component, mean words per question:')
tot_q = mean(rows, 'q_words'); tot_o = mean(rows, 'o_words'); tot_f = mean(rows, 'f_words')
for label, v in (('question (prompt)', tot_q), ('options A-D', tot_o),
                 ('figure labels', tot_f)):
    print(f'  {label:<20}{v:>8.1f}   {v/(tot_q+tot_o+tot_f)*100:>5.1f}% of the text')

print(f'\nIn Split-MM the question and options arrive as text, not pixels:')
print(f'  B/D must OCR  {tot_q+tot_o+tot_f:.1f} words per question')
print(f'  Split-MM must OCR {tot_f:.1f} words per question '
      f'({tot_f/(tot_q+tot_o+tot_f)*100:.0f}% of the burden)')

print(f'\nby visual_type:')
by = defaultdict(list)
for r in rows:
    by[r['visual_type']].append(r)
print(f'{"type":<12}{"n":>4}{"recall":>9}{"CER":>8}')
for t, rs in sorted(by.items()):
    print(f'{t:<12}{len(rs):>4}{mean(rs,"recall")*100:>8.1f}%{mean(rs,"cer"):>8.1f}')

json.dump(rows, open(os.path.join(ROOT, 'vmmu_ocr_scores.json'), 'w',
                     encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\nwrote vmmu_ocr_run.json, vmmu_ocr_scores.json')
