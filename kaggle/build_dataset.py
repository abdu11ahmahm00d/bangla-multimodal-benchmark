"""build_dataset.py - build the private Kaggle dataset for T-012.

Reads:
  pipeline/out/master.json               (1,551 records)
  eval/qwen3.5-4b-hauhaucs_t001.json     (200 pilot ids = test set)

Writes:
  kaggle/bangla_mcq_t012/records.jsonl
  kaggle/bangla_mcq_t012/<flat image names>   (flat root; subfolders are skipped by the CLI)
  kaggle/bangla_mcq_t012/dataset-metadata.json

Split:
  test  = the exact 200 ids in the pilot run file
  train = the other 1,351 ids, minus a 10% stratified validation carve
  val   = 135 items, stratified by (subject, visual_type, ground_truth),
          seed 20261005, largest-remainder rounding to 135

Usage:
  python kaggle/build_dataset.py            # build the folder
  python kaggle/build_dataset.py --dry-run  # validate inputs, write nothing
"""
import argparse
import hashlib
import json
import os
import random
import sys
import zipfile
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, 'pipeline', 'out', 'master.json')
TEST_IDS = os.path.join(ROOT, 'eval', 'qwen3.5-4b-hauhaucs_t001.json')
OUT_DIR = os.path.join(ROOT, 'kaggle', 'bangla_mcq_t012')
UPLOAD_DIR = os.path.join(ROOT, 'kaggle', 'ds_upload')
SEED = 20261005
VAL_FRAC = 0.10
KAGGLE_ID = 'amaggle/bangla-mcq-t012'
TITLE = 'bangla-mcq-t012'


def load_inputs():
    blob = json.load(open(MASTER, encoding='utf-8'))
    recs = blob['records']
    t001 = json.load(open(TEST_IDS, encoding='utf-8'))
    test_ids = set(t001.keys())
    by_id = {r['id']: r for r in recs}
    missing = sorted(test_ids - set(by_id))
    if missing:
        raise SystemExit('pilot ids missing from master.json: %d' % len(missing))
    return recs, test_ids


def make_splits(recs, test_ids):
    """Return {id: split}. Deterministic under SEED."""
    train_pool = sorted(r['id'] for r in recs if r['id'] not in test_ids)
    by_id = {r['id']: r for r in recs}

    # stratified validation carve: (subject, visual_type, ground_truth) cells
    cells = defaultdict(list)
    for qid in train_pool:
        r = by_id[qid]
        cells[(r['subject'], r['visual_type'], r['ground_truth'])].append(qid)

    rng = random.Random(SEED)
    val = []
    for key in sorted(cells):
        ids = sorted(cells[key])
        rng.shuffle(ids)
        cells[key] = ids

    # cells with < 5 items keep all items in train (cannot spare one and
    # keep the cell in validation). Cells with >= 5 use largest-remainder
    # rounding to hit round(10% of train_pool) exactly.
    big = {k: v for k, v in cells.items() if len(v) >= 5}
    target = round(len(train_pool) * VAL_FRAC)
    base = {k: int(len(v) * VAL_FRAC) for k, v in big.items()}
    rem = {k: (len(v) * VAL_FRAC) - base[k] for k, v in big.items()}
    need = target - sum(base.values())
    for k in sorted(big, key=lambda k: (-rem[k], k))[:need]:
        base[k] += 1
    for k in sorted(big):
        n = base[k]
        if n > 0:
            val.extend(big[k][:n])

    val_set = set(val)
    split = {}
    for qid in train_pool:
        split[qid] = 'val' if qid in val_set else 'train'
    for qid in test_ids:
        split[qid] = 'test'

    # hard checks
    assert not (set(val_set) & test_ids), 'val/test overlap'
    assert sum(1 for v in split.values() if v == 'test') == 200
    assert sum(1 for v in split.values() if v == 'val') == target
    assert sum(1 for v in split.values() if v == 'train') == len(train_pool) - target
    return split


def flat_image_name(record, cache, used):
    """Flat unique name, one per unique source image (deduped)."""
    src = record['img']
    if src in cache:
        return cache[src]
    ext = os.path.splitext(src)[1].lower()
    if ext not in ('.png', '.jpg', '.jpeg'):
        ext = '.png'  # e.g. .pngA files are really PNG bytes
    if ext == '.jpeg':
        ext = '.jpg'
    stem = hashlib.sha256(src.replace('\\', '/').encode('utf-8')).hexdigest()[:16]
    name = stem + ext
    while name in used:
        name = hashlib.sha256((src + name).encode('utf-8')).hexdigest()[:16] + ext
    used.add(name)
    cache[src] = name
    return name


def write_zip_dataset(rows):
    """Package the dataset as one archive for a fast Kaggle upload.

    `datasets create` uploads one blob per file: 403 PNGs cost ~40 min of HTTP
    round trips (and any DNS blip restarts the whole list). A single ~34 MB
    archive goes up in well under a minute; the kernel extracts it on attach.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    zip_path = os.path.join(UPLOAD_DIR, 'bangla_mcq_t012.zip')
    names = ['records.jsonl'] + sorted({r['image_path'] for r in rows})
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_STORED) as zf:
        for name in names:
            zf.write(os.path.join(OUT_DIR, name), arcname=name)
    meta = {
        'title': TITLE,
        'id': KAGGLE_ID,
        'licenses': [{'name': 'CC0-1.0'}],
    }
    with open(os.path.join(UPLOAD_DIR, 'dataset-metadata.json'), 'w',
              encoding='utf-8') as fh:
        json.dump(meta, fh, indent=2)
    print('upload bundle: %s  entries=%d  %.1f MB'
          % (zip_path, len(names), os.path.getsize(zip_path) / 1e6))
    return zip_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true',
                    help='validate inputs and print counts; write nothing')
    ap.add_argument('--zip', action='store_true',
                    help='also write kaggle/ds_upload/ (single-archive dataset)')
    args = ap.parse_args()

    recs, test_ids = load_inputs()
    split = make_splits(recs, test_ids)
    by_id = {r['id']: r for r in recs}

    used = set()
    cache = {}
    rows = []
    for qid in sorted(split, key=lambda q: (split[q], q)):
        r = by_id[qid]
        if not r.get('img') or not os.path.exists(r['img']):
            raise SystemExit('missing image for %s: %s' % (qid, r.get('img')))
        name = flat_image_name(r, cache, used)
        rows.append({
            'id': r['id'],
            'question': r['question'],
            'option_a': r.get('option_a', ''),
            'option_b': r.get('option_b', ''),
            'option_c': r.get('option_c', ''),
            'option_d': r.get('option_d', ''),
            'ground_truth': r['ground_truth'],
            'subject': r['subject'],
            'visual_type': r['visual_type'],
            'image_path': name,
            'split': split[qid],
        })


    counts = defaultdict(int)
    for row in rows:
        counts[row['split']] += 1
    img_count = len(used)
    print('records: %d  train=%d val=%d test=%d'
          % (len(rows), counts['train'], counts['val'], counts['test']))
    print('unique images: %d' % img_count)
    for sp in ('train', 'val', 'test'):
        from collections import Counter
        c = Counter(r['ground_truth'] for r in rows if r['split'] == sp)
        v = Counter(r['visual_type'] for r in rows if r['split'] == sp)
        s = Counter(r['subject'] for r in rows if r['split'] == sp)
        print('  %-5s key=%s subject=%s visual=%s'
              % (sp, dict(sorted(c.items())), dict(sorted(s.items())),
                 dict(sorted(v.items()))))

    if args.dry_run:
        print('dry run: wrote nothing')
        return

    # Images are written FLAT into the dataset root, not an images/ subfolder:
    # `kaggle datasets create` (dir-mode skip) silently drops subfolders.
    os.makedirs(OUT_DIR, exist_ok=True)
    for row in rows:
        src = by_id[row['id']]['img']
        dst = os.path.join(OUT_DIR, row['image_path'])
        if not os.path.exists(dst):
            with open(src, 'rb') as fh_in, open(dst, 'wb') as fh_out:
                fh_out.write(fh_in.read())

    with open(os.path.join(OUT_DIR, 'records.jsonl'), 'w', encoding='utf-8') as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')

    meta = {
        'title': TITLE,
        'id': KAGGLE_ID,
        'licenses': [{'name': 'CC0-1.0'}],
    }
    with open(os.path.join(OUT_DIR, 'dataset-metadata.json'), 'w',
              encoding='utf-8') as fh:
        json.dump(meta, fh, indent=2)
    print('wrote %s' % OUT_DIR)
    if args.zip:
        write_zip_dataset(rows)
    print('note: dataset id is %s (account amaggle); to use another Kaggle '
          'account change KAGGLE_ID and TITLE here.' % KAGGLE_ID)


if __name__ == '__main__':
    main()
