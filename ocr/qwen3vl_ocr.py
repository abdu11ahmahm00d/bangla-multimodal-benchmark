"""
qwen3vl_ocr.py - the open-source VLM contender, run locally

D:\llms\Offlines holds Qwen3-VL-8B-Instruct Q4_K_M with its vision projector, and
llama-cuda-new serves it through CUDA. Qwen3-VL is the successor to Qwen2.5-VL,
which was VMMU's best open-source model at 52.13%. So this fills the open-source
column of their Table 9, and runs with no quota, no rate limit, and temperature 0
so it can be repeated.

Same 136 questions, same reference, same four metrics as the Tesseract and Gemini
runs. The comparison is now three-way.

Server: http://127.0.0.1:8082 (llama-server, --mmproj, -ngl 99, -c 8192, temp 0)
"""
import base64, io, json, os, sys, time
import urllib.request
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import words as W, cer, wer, token_f1, bleu

ROOT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
PROJECT = r'C:\Users\YourName\Documents\3rd_paper'
URL = 'http://127.0.0.1:8082/v1/chat/completions'
RUN = os.path.join(ROOT, 'qwen3vl_ocr_run.json')

PROMPT = """This is an image of a Bangladeshi textbook question. Transcribe EVERY piece of
text you can see in the image, exactly as printed.

Include: the question text, the four answer options with their ক/খ/গ/ঘ labels, and
every label inside the figure or diagram. Keep the reading order.

Do not translate, do not explain, do not add words that are not printed, and do
not answer the question. Output only the transcription."""

master = {r['id']: r for r in json.load(
    open(os.path.join(PROJECT, 'pipeline', 'out', 'master.json'),
         encoding='utf-8'))['records']}
figs = {r['id']: r['reference'] for r in json.load(
    open(os.path.join(ROOT, 'ocr_subset.json'), encoding='utf-8')) if r.get('reference')}

sample = sorted(qid for qid in figs
               if os.path.exists(os.path.join(PROJECT, 'formats', 'integrated_mm',
                                              qid + '.png')))
run = json.load(open(RUN, encoding='utf-8')) if os.path.exists(RUN) else {}
todo = [q for q in sample if not run.get(q, {}).get('hyp')]
# Windows terminates a detached child once the spawning shell exits, so a long
# background run dies partway through (observed: the run died twice, both times
# on a slow figure). Run this in bounded synchronous batches instead and let the
# checkpoint file stitch them together. MARCH figures per invocation.
MARCH = int(sys.argv[1]) if len(sys.argv) > 1 else 20
# Internal wall-clock budget. The tool that drives this is capped at 300s per
# call, so stop at 210s and finalise cleanly, leaving a checkpoint. Without this
# the run is killed mid-figure and the in-memory work is discarded.
BUDGET = float(os.environ.get('QWEN_BUDGET', '210'))
T0 = time.time()
if MARCH:
    todo = todo[:MARCH]
print(f'{len(sample)} questions, {len(run)} done, {len(todo)} to go this batch\n')


def full_reference(qid):
    r = master[qid]
    parts = [r['question']] + [r.get('option_' + c, '') or '' for c in 'abcd']
    parts.append(figs[qid])
    return '\n'.join(p for p in parts if p and p.strip())


def ask(qid):
    p = os.path.join(PROJECT, 'formats', 'integrated_mm', qid + '.png')
    with open(p, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        'model': 'qwen3-vl',
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url',
             'image_url': {'url': 'data:image/png;base64,' + b64}},
            {'type': 'text', 'text': PROMPT},
        ]}],
        'temperature': 0.0,
        'max_tokens': 2048,
    }
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())


for i, q in enumerate(todo, 1):
    t = time.time()
    try:
        out = ask(q)
        run[q] = {'hyp': out['choices'][0]['message'].get('content', '').strip(),
                  'model': 'Qwen3-VL-8B-Instruct Q4_K_M (local, llama.cpp CUDA)',
                  'secs': round(time.time() - t, 1),
                  'tokens': out.get('usage', {}).get('total_tokens')}
        print(f'  {i:>3}/{len(todo)}  {q}  {run[q]["secs"]:>5.1f}s', flush=True)
    except Exception as e:
        run[q] = {'hyp': '', 'error': f'{type(e).__name__}: {e}'[:180],
                  'secs': round(time.time() - t, 1)}
        print(f'  {i:>3}/{len(todo)}  {q}  FAILED {run[q]["error"][:70]}', flush=True)
    # Checkpoint after EVERY figure. The earlier version saved every 10, so a
    # run killed partway through the batch lost all of it - which is why 10/136
    # stayed frozen while the server kept burning CPU on work that was never
    # written to disk.
    json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if time.time() - T0 > BUDGET:
        print(f'\n-- time budget {BUDGET:.0f}s reached after {i} figures; '
              f'checkpoint saved, re-run to continue --', flush=True)
        break
json.dump(run, open(RUN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# --------------------------------------------------------------------- score
qrows = []
for q in run:
    if not run[q].get('hyp') or q not in master:
        continue
    ref, hyp = full_reference(q), run[q]['hyp']
    rw, hw = W(ref), W(hyp)
    if not rw:
        continue
    qrows.append({
        'id': q, 'model': 'Qwen3-VL-8B (local)',
        'visual_type': master[q]['visual_type'],
        'recall': sum((Counter(rw) & Counter(hw)).values()) / len(rw) if hw else 0.0,
        'f1': token_f1(ref, hyp), 'cer': cer(ref, hyp),
        'wer': wer(ref, hyp), 'bleu': bleu(ref, hyp),
    })


def mean(rs, k):
    v = [r[k] for r in rs if r[k] is not None]
    return sum(v) / len(v) if v else float('nan')


def show(label, rs, ref_f1=None):
    if not rs:
        return
    f1 = f'{mean(rs,"f1"):>8.2f}' if not ref_f1 else f'{ref_f1:>8.2f}'
    print(f'{label:<40}{len(rs):>4}{mean(rs,"recall")*100:>8.1f}%{f1}'
          f'{mean(rs,"cer"):>8.1f}{mean(rs,"wer"):>8.1f}{mean(rs,"bleu"):>8.1f}')


print(f'\n{"system":<40}{"n":>4}{"recall":>9}{"F1":>8}{"CER":>8}{"WER":>8}{"BLEU":>8}')
print('-' * 85)
show('Qwen3-VL-8B (local, llama.cpp CUDA)', qrows)
ids = {r['id'] for r in qrows}
tess = [r for r in json.load(open(os.path.join(ROOT, 'vmmu_ocr_scores.json'),
                                  encoding='utf-8')) if r['id'] in ids]
show('Tesseract ben+eng, same figures', tess)
gem = [r for r in json.load(open(os.path.join(ROOT, 'vlm_ocr_scores.json'),
                                 encoding='utf-8')) if r['id'] in ids]
show('gemini-3.1-flash-lite, same figures', gem)
print(f'{"VMMU Vietnamese, 5 proprietary VLMs":<40}{"":>4}{"":>9}'
      f'{94.30:>8.2f}{6.59:>8.2f}{9.33:>8.2f}{89.01:>8.2f}')

json.dump(qrows, open(os.path.join(ROOT, 'qwen3vl_ocr_scores.json'), 'w',
                      encoding='utf-8'), ensure_ascii=False, indent=1)
secs = [v['secs'] for v in run.values() if v.get('hyp')]
if secs:
    print(f'\nlocal latency: median {sorted(secs)[len(secs)//2]:.0f}s, '
          f'total {sum(secs)/60:.1f} min over {len(secs)} figures')
