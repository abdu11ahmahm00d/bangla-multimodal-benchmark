"""train_proposed.py - QLoRA fine-tune Qwen2.5-VL-3B-Instruct on T-012 data.

Runs on Kaggle (T4 GPU). Reads /kaggle/input/bangla-mcq-t012/records.jsonl
and /kaggle/input/bangla-mcq-t012/images/, writes adapter/checkpoints/metrics/
predictions to /kaggle/working/.

Self-contained: no local imports. Bootstraps missing Python packages on first run.
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import zipfile

# ---------------------------------------------------------------------------
# bootstrap (Kaggle script kernels may not have these preinstalled)
# ---------------------------------------------------------------------------
def _pip(args):
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', *args])


# transformers FIRST and via metadata only (importing the old one first would
# leave a stale module in sys.modules and hide the upgrade). Qwen2.5-VL needs
# transformers >= 4.49.
try:
    from importlib.metadata import version as _dist_version, PackageNotFoundError
    _tv = _dist_version('transformers')
except Exception:
    _tv = None
try:
    _tv_ok = _tv is not None and tuple(int(x) for x in _tv.split('.')[:2]) >= (4, 49)
except Exception:
    _tv_ok = False
if not _tv_ok:
    _pip(['-U', 'transformers>=4.49.0'])

for _imp, _pkg in (('peft', 'peft'), ('bitsandbytes', 'bitsandbytes'),
                   ('qwen_vl_utils', 'qwen-vl-utils'), ('accelerate', 'accelerate')):
    try:
        __import__(_imp)
    except ImportError:
        _pip([_pkg])

import numpy as np
import torch
from PIL import Image
from collections import Counter, defaultdict
from torch.utils.data import WeightedRandomSampler

import transformers
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

try:
    from qwen_vl_utils import smart_resize
except Exception:  # pragma: no cover
    smart_resize = None

from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel

# ---------------------------------------------------------------------------
# embedded answer extraction (copy of eval/extract_answer.py core)
# ---------------------------------------------------------------------------
BN_LETTER = {'ক': 'A', 'খ': 'B', 'গ': 'C', 'ঘ': 'D',
             'কা': 'A', 'খা': 'B', 'গা': 'C', 'ঘা': 'D'}
DIGIT = {'১': '1', '২': '2', '৩': '3', '৪': '4',
         '১ম': '1', '২য়': '2', '৩য়': '3', '৪র্থ': '4'}
OPT = 'ABCD'
_PATTERNS = [
    (r'\{\{\s*([ক-হ1-4ABCD])\s*\}\}', 100),
    (r'(?:উত্তর|উত্তরঃ|উত্তর\s*:|উত্তর\s*[-:]\s*|উত্তর\s*হলো|উত্তর\s*হল)\s*[ঃ:\-]?\s*'
     r'[\(\[\{\{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}<>]?\s*[\.،\:\s]?$', 100),
    (r'(?:answer|ans|option|choice|correct)\s*(?:is)?\s*[:\-]?\s*'
     r'[\(\[\{\{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}<>]?\s*[\.،\:\s]?$', 100),
    (r'(?:উত্তর|answer|ans)\s*(?:ঃ|:)?\s*(?:অবশ্যই|অবশ্যইই|স্পষ্টত|স্পষ্টভাবে|'
     r'definitely|certainly|clearly|is|হবে)?\s*([ক-হ১-৪ABCD1-4])', 85),
    (r'(?:option|choice|ans)\s*[:\-]?\s*[\(\[\{\{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}<>]?\b', 90),
    (r'^\s*[\(\[\{\<?]?\s*([\u0995-\u09ea১-৪ABCD1-4])\s*[\)\]\}<>]?'
     r'(?:\s*[,،\-–—:]\s+|\s+(?:কারণ|কারন|কেন|বলে|যেহেতু|because|since|as)\s)\S', 75),
    (r'(?:\u0989\u09a4\u09cd\u09a4\u09b0\s*(?:\u09b9\u09b2\u09cb|\u09b9\u09af\u09bc\u09c7|\u09b0\u09c7|\u09ac\u09c2\u09a4\u09cd\u09a4\u09bf\u09a4\u09be\u0981)|'
     r'answer\s*(?:is|would\s+be|:))\s*[\*\s]*[\(\[]?\s*([\u0995-\u09ea\u09f1-\u09f4ABCD1-4])', 80),
    (r'^\s*[\(\[\{\{<]?\s*([ক-হ1-4ABCD১-৪])\s*[\)\]\}<>]?\s*[\.،\:\*\।…]*\s*$', 80),
    (r'[\(\[\{\{<]\s*([ক-হ1-4ABCD])\s*[\)\]\}<>]\s*[\.،\:\*]*\s*$', 70),
    (r'\\(?:text(?:bf|bf|it|rm)?|boxed|mathrm)\s*\{\s*([ABCDক-হ1-4])\s*\}', 70),
    (r'(?:^|\s)([ABCD])\s*[\.،\:\*।…]*\s*$', 55),
    (r'(?:^|\s)([কখগঘ])\s*[\.،\:\*।…\s]*$', 55),
    (r'(?:^|\s)([১-৪1-4])\s*[\.،\:\*।…]*\s*$', 45),
]


def _canon(ch):
    if ch in OPT:
        return ch
    if ch in BN_LETTER:
        return BN_LETTER[ch]
    if ch in DIGIT:
        d = DIGIT[ch]
        return OPT[int(d) - 1]
    if ch in '1234':
        return OPT[int(ch) - 1]
    return None


def _all_digits(s):
    stripped = re.sub(r'[\s\.,:\-–—।]', '', s)
    return bool(stripped) and stripped.isdigit()


def _digit_bonded(s, m):
    if m.re.groups < 1:
        return False
    i, j = m.span(1)
    before = s[i - 1] if i > 0 else ''
    after = s[j] if j < len(s) else ''
    return (before.isdigit() or after.isdigit())


def extract(text):
    if text is None:
        return None, None
    s = str(text).strip()
    if not s:
        return None, None
    best = None
    for pat, weight in _PATTERNS:
        hits = list(re.finditer(pat, s, re.IGNORECASE | re.MULTILINE))
        for m in hits:
            a = _canon(m.group(1))
            if _digit_bonded(s, m):
                continue
            if a:
                cand = (weight, m.end(), a)
                if best is None or (cand[0], cand[1]) > (best[0], best[1]):
                    best = cand
        if best is not None and weight >= 80:
            break
    if best:
        return best[2], 'pattern(%d)' % best[0]
    toks = re.findall(r'[ক-হABCD1-4১-৪]', s)
    if len(re.sub(r'[^ক-হABCD1-4১-৪a-zA-Z]', '', s)) <= 2 and toks and not _all_digits(s):
        a = _canon(toks[-1])
        if a:
            return a, 'single-token'
    return None, None


def score(records):
    n = len(records)
    if not n:
        return {}
    got, n_ext, methods = 0, 0, {}
    wrong_but_extracted = 0
    for pred, gold in records:
        a, method = extract(pred)
        if a:
            n_ext += 1
            methods[method] = methods.get(method, 0) + 1
            if a == gold:
                got += 1
            else:
                wrong_but_extracted += 1
    return {
        'n': n,
        'accuracy_all': 100.0 * got / n,
        'extraction_rate': 100.0 * n_ext / n,
        'accuracy_of_extracted': (100.0 * got / n_ext) if n_ext else 0.0,
        'n_extracted': n_ext,
        'n_correct': got,
        'n_wrong_but_extracted': wrong_but_extracted,
        'methods': methods,
    }

# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------
MODEL_NAME = 'Qwen/Qwen2.5-VL-3B-Instruct'
SEED = 20261005
# runbook §0.4: wall-clock guard below the ~9h platform cap. If it fires we stop
# training, keep the best adapter so far, and still run the held-out test eval.
TRAIN_MAX_SECONDS = int(os.environ.get('TRAIN_MAX_SECONDS', 9000))
PROMPT = ('চিত্রসহ বহুনির্বাচনি প্রশ্ন। শুধু উত্তরের অক্ষরটি লিখুন, কোনো ব্যাখ্যা '
          'নয়। আপনার উত্তর কোঁকড়া বন্ধনীতে লিখুন, যেমন: {A}')
MAX_PIXELS = 448 * 448
MIN_PIXELS = 28 * 28 * 4


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _find(name, data_dir=None, depth=3):
    """Locate a filename under the dataset mount (or anywhere in /kaggle/input).

    Kaggle's mount path is derived from the dataset title/slug and has changed
    shape before, so search rather than assume it.
    """
    roots = []
    for r in (data_dir, '/kaggle/input'):
        if r and os.path.isdir(r) and r not in roots:
            roots.append(r)
    for root in roots:
        base = root.rstrip(os.sep).count(os.sep)
        for cur, dirs, files in os.walk(root):
            if name in files:
                return cur
            if cur.count(os.sep) - base >= depth:
                dirs[:] = []
    return None


def _dump_input_tree(limit=40):
    root = '/kaggle/input'
    if not os.path.isdir(root):
        print('INPUT_TREE: %s does not exist' % root, flush=True)
        return
    n = 0
    for cur, dirs, files in os.walk(root):
        rel = os.path.relpath(cur, root)
        print('INPUT_TREE dir=%s files=%d sample=%s'
              % (rel, len(files), files[:3]), flush=True)
        n += 1
        if n >= limit:
            print('INPUT_TREE truncated', flush=True)
            break


def ensure_data_dir(data_dir, out_dir):
    """Return a dir holding records.jsonl + images.

    Accepts the flat folder layout or the single-archive bundle (the archive
    uploads ~100x faster than 403 separate blobs).
    """
    hit = _find('records.jsonl', data_dir)
    if hit:
        return hit
    zdir = _find('bangla_mcq_t012.zip', data_dir)
    if zdir:
        dest = os.path.join(out_dir, '_data')
        if not os.path.exists(os.path.join(dest, 'records.jsonl')):
            os.makedirs(dest, exist_ok=True)
            with zipfile.ZipFile(os.path.join(zdir, 'bangla_mcq_t012.zip')) as zf:
                zf.extractall(dest)
            print('extracted archive from %s -> %s' % (zdir, dest), flush=True)
        return dest
    print('no records.jsonl and no bangla_mcq_t012.zip found', flush=True)
    _dump_input_tree()
    raise SystemExit('dataset not mounted: expected %s' % data_dir)


def load_records(data_dir):
    path = os.path.join(data_dir, 'records.jsonl')
    rows = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def img_path(data_dir, row):
    return os.path.join(data_dir, row['image_path'].replace('/', os.sep))


def load_image(data_dir, row):
    p = img_path(data_dir, row)
    img = Image.open(p).convert('RGB')
    if smart_resize is not None:
        h, w = img.size[1], img.size[0]
        rh, rw = smart_resize(h, w, factor=28, min_pixels=MIN_PIXELS,
                              max_pixels=MAX_PIXELS)
        if (rh, rw) != (h, w):
            img = img.resize((rw, rh), Image.BICUBIC)
    return img


def build_text(row, prompt):
    body = (row['question'] + '\n' +
            '\n'.join('(%s) %s' % (k, row['option_' + k.lower()]) for k in 'ABCD') +
            '\n')
    return body + prompt


def load_model_and_processor(model_name, resume_dir=None, with_lora=True):
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type='nf4',
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    kwargs = dict(quantization_config=bnb, device_map={'': 0},
                  torch_dtype=torch.float16)
    try:
        model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_name, attn_implementation='sdpa', **kwargs)
    except Exception:
        model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_name, attn_implementation='eager', **kwargs)
    try:
        processor = AutoProcessor.from_pretrained(model_name)
    except Exception:
        processor = AutoProcessor.from_pretrained(model_name, trust_remote_code=True)
    processor.tokenizer.padding_side = 'right'
    if processor.tokenizer.pad_token is None:
        processor.tokenizer.pad_token = processor.tokenizer.eos_token

    model = prepare_model_for_kbit_training(
        model, use_gradient_checkpointing=True,
        gradient_checkpointing_kwargs={'use_reentrant': False})

    # freeze the vision tower
    for name, param in model.named_parameters():
        if 'visual' in name:
            param.requires_grad_(False)

    if resume_dir and os.path.exists(os.path.join(resume_dir, 'adapter_config.json')):
        model = PeftModel.from_pretrained(model, resume_dir, is_trainable=True)
    elif with_lora:
        lora_cfg = LoraConfig(
            r=16, lora_alpha=32, lora_dropout=0.05, bias='none',
            task_type='CAUSAL_LM',
            target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj',
                            'gate_proj', 'up_proj', 'down_proj'],
            exclude_modules=r'.*visual.*',
        )
        model = get_peft_model(model, lora_cfg)

    model.train()
    return model, processor


def make_labels(processor, text, img, gt):
    inputs = processor(text=[text], images=[img], return_tensors='pt',
                       padding=True, max_pixels=MAX_PIXELS)
    input_ids = inputs['input_ids']
    labels = input_ids.clone()
    answer_str = '{%s}' % gt
    answer_ids = processor.tokenizer(answer_str, add_special_tokens=False)['input_ids']
    seq = input_ids[0].tolist()
    start = None
    for i in range(len(seq) - len(answer_ids), -1, -1):
        if seq[i:i + len(answer_ids)] == answer_ids:
            start = i
            break
    if start is None:
        start = max(0, len(seq) - len(answer_ids) - 2)
    labels[0, :start] = -100
    pad_id = processor.tokenizer.pad_token_id
    if pad_id is not None:
        labels[labels == pad_id] = -100
    inputs['labels'] = labels
    return inputs


def forward_one(model, processor, data_dir, row, prompt):
    img = load_image(data_dir, row)
    text_full = build_text(row, prompt) + '\n' + '{%s}' % row['ground_truth']
    # build chat-formatted full text via processor template
    messages = [
        {'role': 'user', 'content': [{'type': 'image', 'image': img},
                                     {'type': 'text', 'text': build_text(row, prompt)}]},
        {'role': 'assistant', 'content': [{'type': 'text', 'text': '{%s}' % row['ground_truth']}]}
    ]
    text = processor.apply_chat_template(messages, tokenize=False,
                                        add_generation_prompt=False)
    inputs = processor(text=[text], images=[img], return_tensors='pt',
                       padding=True, max_pixels=MAX_PIXELS)
    labels = inputs['input_ids'].clone()
    answer_str = '{%s}' % row['ground_truth']
    answer_ids = processor.tokenizer(answer_str, add_special_tokens=False)['input_ids']
    seq = inputs['input_ids'][0].tolist()
    start = None
    for i in range(len(seq) - len(answer_ids), -1, -1):
        if seq[i:i + len(answer_ids)] == answer_ids:
            start = i
            break
    if start is None:
        start = max(0, len(seq) - len(answer_ids) - 2)
    labels[0, :start] = -100
    pad_id = processor.tokenizer.pad_token_id
    if pad_id is not None:
        labels[labels == pad_id] = -100
    inputs = {k: v.to('cuda') for k, v in inputs.items()}
    inputs['labels'] = labels.to('cuda')
    out = model(**inputs)
    return out.loss


def evaluate(model, processor, data_dir, rows):
    model.eval()
    results = []
    for row in rows:
        img = load_image(data_dir, row)
        messages = [
            {'role': 'user', 'content': [{'type': 'image', 'image': img},
                                         {'type': 'text', 'text': build_text(row, PROMPT)}]}
        ]
        text = processor.apply_chat_template(messages, tokenize=False,
                                            add_generation_prompt=True)
        inputs = processor(text=[text], images=[img], return_tensors='pt',
                           padding=True, max_pixels=MAX_PIXELS)
        inputs = {k: v.to('cuda') for k, v in inputs.items()}
        in_len = inputs['input_ids'].shape[1]
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=8, do_sample=False,
                                 use_cache=True)
        gen = out[0][in_len:]
        raw = processor.tokenizer.decode(gen, skip_special_tokens=True)
        pred, method = extract(raw)
        results.append({
            'row': row, 'raw': raw, 'pred': pred, 'method': method,
            'ct': int(gen.shape[0]), 'finish': 'stop',
        })
    model.train()
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='/kaggle/input/bangla-mcq-t012')
    ap.add_argument('--out-dir', default='/kaggle/working')
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--accum', type=int, default=8)
    ap.add_argument('--patience', type=int, default=1)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()

    set_seed(SEED)
    os.makedirs(args.out_dir, exist_ok=True)
    args.data_dir = ensure_data_dir(args.data_dir, args.out_dir)
    rows = load_records(args.data_dir)
    train_rows = [r for r in rows if r['split'] == 'train']
    val_rows = [r for r in rows if r['split'] == 'val']
    test_rows = [r for r in rows if r['split'] == 'test']
    print('sizes: train=%d val=%d test=%d' % (len(train_rows), len(val_rows),
          len(test_rows)), flush=True)

    resume_dir = os.path.join(args.out_dir, 'checkpoint') if args.resume else None
    if args.resume and not os.path.exists(resume_dir):
        resume_dir = None
    model, processor = load_model_and_processor(MODEL_NAME, resume_dir=resume_dir)

    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print('params: trainable=%d total=%d' % (trainable, total), flush=True)

    # class weights via sampler
    counts = Counter(r['ground_truth'] for r in train_rows)
    weights = [1.0 / counts[r['ground_truth']] for r in train_rows]

    ckpt_dir = os.path.join(args.out_dir, 'checkpoint')
    best_dir = os.path.join(args.out_dir, 'adapter_best')
    os.makedirs(ckpt_dir, exist_ok=True)

    state_path = os.path.join(ckpt_dir, 'state.json')
    start_epoch = 0
    best_val = -1.0
    history = []
    if args.resume and os.path.exists(state_path):
        st = json.load(open(state_path, encoding='utf-8'))
        start_epoch = st.get('epoch', 0)
        best_val = st.get('best_val', -1.0)
        history = st.get('history', [])
        print('resume from epoch %d best_val=%.4f' % (start_epoch, best_val),
              flush=True)

    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad], lr=1e-4,
        weight_decay=0.01)
    from transformers import get_cosine_schedule_with_warmup
    steps_per_epoch = max(1, len(train_rows) // args.accum)
    total_steps = steps_per_epoch * args.epochs
    warmup = int(0.1 * total_steps)
    scheduler = get_cosine_schedule_with_warmup(optimizer, warmup, total_steps)

    t0 = time.time()
    peak_vram = 0.0

    # ---- smoke ----
    if args.smoke:
        torch.cuda.reset_peak_memory_stats()
        optimizer.zero_grad()
        loss_val = None
        for row in train_rows[:2]:
            loss = forward_one(model, processor, args.data_dir, row, PROMPT)
            (loss / 2).backward()
            loss_val = loss
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad()
        peak = torch.cuda.max_memory_allocated() / 1024**3
        print('SMOKE OK  loss=%.4f  peak_vram=%.2f GB' % (loss_val.item(), peak),
              flush=True)
        return

    # ---- training ----
    bad_epochs = 0
    wall_stop = False
    for epoch in range(start_epoch, args.epochs):
        sampler = WeightedRandomSampler(
            weights, num_samples=len(train_rows), replacement=True,
            generator=torch.Generator().manual_seed(SEED + epoch))
        indices = list(sampler)
        model.train()
        optimizer.zero_grad()
        running = 0.0
        n_steps = 0
        torch.cuda.reset_peak_memory_stats()
        for step, idx in enumerate(indices):
            row = train_rows[idx]
            loss = forward_one(model, processor, args.data_dir, row, PROMPT)
            (loss / args.accum).backward()
            running += float(loss.item())
            if (step + 1) % args.accum == 0 or step == len(indices) - 1:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad()
                n_steps += 1
            if step % 50 == 0:
                print('epoch %d step %d/%d loss=%.4f' % (
                    epoch, step, len(indices), loss.item()), flush=True)
            if time.time() - t0 > TRAIN_MAX_SECONDS:
                print('WALL_CLOCK_GUARD hit (%.0fs > %ds) - stopping training'
                      % (time.time() - t0, TRAIN_MAX_SECONDS), flush=True)
                wall_stop = True
                break
        if wall_stop:
            break
        peak = torch.cuda.max_memory_allocated() / 1024**3
        peak_vram = max(peak_vram, peak)
        avg_loss = running / max(len(indices), 1)

        # validation
        val_res = evaluate(model, processor, args.data_dir, val_rows)
        val_pairs = [(r['pred'], r['row']['ground_truth']) for r in val_res]
        val_acc = 100.0 * sum(1 for p, g in val_pairs if p == g) / max(len(val_pairs), 1)
        val_ext = 100.0 * sum(1 for p, g in val_pairs if p is not None) / max(len(val_pairs), 1)
        print('epoch %d done  train_loss=%.4f  val_acc=%.2f%%  val_ext=%.2f%%  '
              'peak=%.2fGB' % (epoch, avg_loss, val_acc, val_ext, peak), flush=True)

        history.append({'epoch': epoch, 'train_loss': avg_loss,
                        'val_acc': val_acc, 'val_ext': val_ext, 'peak_gb': peak})

        if val_acc > best_val + 1e-9:
            best_val = val_acc
            bad_epochs = 0
            model.save_pretrained(best_dir)
            processor.save_pretrained(best_dir)
            print('  saved best adapter -> %s' % best_dir, flush=True)
        else:
            bad_epochs += 1
            print('  no improvement (bad_epochs=%d/%d)' % (bad_epochs, args.patience),
                  flush=True)

        # checkpoint state
        json.dump({'epoch': epoch + 1, 'best_val': best_val, 'history': history},
                  open(state_path, 'w', encoding='utf-8'), indent=1)
        model.save_pretrained(ckpt_dir)
        processor.save_pretrained(ckpt_dir)

        if bad_epochs >= args.patience:
            print('early stopping', flush=True)
            break

    wall = time.time() - t0

    # ---- reload best adapter for test eval ----
    if os.path.exists(os.path.join(best_dir, 'adapter_config.json')):
        base, processor2 = load_model_and_processor(MODEL_NAME, resume_dir=None,
                                                   with_lora=False)
        model = PeftModel.from_pretrained(base, best_dir, is_trainable=False)
        processor = processor2
        model.eval()
    else:
        model.eval()

    # ---- test eval ----
    test_res = evaluate(model, processor, args.data_dir, test_rows)
    out_pred = os.path.join(args.out_dir, 'qwen25vl3b_mcran_lora.json')
    run = {}
    for r in test_res:
        row = r['row']
        run[row['id']] = {
            'gt': row['ground_truth'],
            'subject': row['subject'],
            'visual_type': row['visual_type'],
            'raw': (r['raw'] or '')[:4000],
            'pred': r['pred'],
            'method': r['method'],
            'ct': r['ct'],
            'finish': r['finish'],
        }
    with open(out_pred, 'w', encoding='utf-8') as fh:
        json.dump(run, fh, ensure_ascii=False, indent=1)

    pairs = [(run[qid]['pred'], run[qid]['gt']) for qid in run]
    sc = score(pairs)
    out_scores = os.path.join(args.out_dir, 'qwen25vl3b_mcran_lora_scores.json')
    with open(out_scores, 'w', encoding='utf-8') as fh:
        json.dump(sc, fh, indent=1)

    metrics = {
        'model': MODEL_NAME,
        'train_size': len(train_rows),
        'val_size': len(val_rows),
        'test_size': len(test_rows),
        'best_val_acc': best_val,
        'test_accuracy_all': sc.get('accuracy_all'),
        'test_extraction_rate': sc.get('extraction_rate'),
        'trainable_params': trainable,
        'total_params': total,
        'epochs_run': len(history),
        'history': history,
        'wall_clock_sec': wall,
        'wall_clock_guard_hit': wall_stop,
        'peak_vram_gb': peak_vram,
        'seed': SEED,
        'lora': {'r': 16, 'alpha': 32, 'dropout': 0.05,
                 'targets': ['q_proj', 'k_proj', 'v_proj', 'o_proj',
                             'gate_proj', 'up_proj', 'down_proj']},
    }
    with open(os.path.join(args.out_dir, 'metrics.json'), 'w',
              encoding='utf-8') as fh:
        json.dump(metrics, fh, indent=1)

    print('TEST  acc=%.2f%%  ext=%.2f%%  n=%d' % (
        sc['accuracy_all'], sc['extraction_rate'], sc['n']), flush=True)
    print('wall_clock=%.1fs  peak_vram=%.2fGB' % (wall, peak_vram), flush=True)
    print('wrote %s and %s' % (out_pred, out_scores), flush=True)


if __name__ == '__main__':
    main()
