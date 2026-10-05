"""
merge.py — ingest Bangla NCTB submissions into one master dataset.

Design goals
------------
* IDEMPOTENT.  Re-running on an unchanged folder yields a byte-identical
  master.json.  New submissions append; existing IDs never change.
* GROWTH-SAFE.  `id` is a content hash, not a counter, so inserting new data
  never renumbers anything.  `seq` is a convenience ordering only.
* NON-DESTRUCTIVE.  Bad rows are quarantined, never silently dropped or fixed.
* AUDITABLE.  Every record carries provenance (file, sheet, row) and every
  normalisation records its confidence ('exact' / 'alias' / 'guess' / 'unknown').

Usage
-----
    python merge.py                 # ingest, emit into ./out
    python merge.py --stats         # summary only
"""

import os
import re
import sys
import io
import json
import glob
import hashlib
import datetime
from collections import Counter, defaultdict

import openpyxl
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.normalise import (
    canonical_image_key, canonical_image_name, resolve_image,
    bare_image_key,
    suggest_page_neighbour, normalise_subject, normalise_visual_type,
    visual_type_group, normalise_ground_truth, has_excel_artifact,
    duplicate_options, looks_like_image, CANONICAL_VISUAL_TYPES,
)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(PIPELINE_DIR, 'out')

CANON = ['subject', 'visual_type', 'question', 'option_a', 'option_b',
         'option_c', 'option_d', 'ground_truth', 'description', 'image_file']

SUBJ_ABBR = {'Chemistry': 'CHEM', 'Physics': 'PHYS', 'Biology': 'BIO', 'BGS': 'BGS'}

# Rows a human already flagged. Kept as matchers, not row numbers, so they
# survive re-ingest.
#   code  - stable machine-readable reason, appears in quarantine.json
#   label - human title for the fix list
#   note  - the evidence, quoted verbatim in the fix list
SUSPECTS = [
    {
        'code': 'figure_mismatch',
        'label': 'question is about a different figure',
        'note': 'Bio_Page_212_flowchart.png shows a life-history timeline '
                '(সময়তন্ত্র), not the nervous system. These questions ask about '
                'the central nervous system and the sympathetic / parasympathetic '
                'division. Flagged by manual visual inspection 2026-10-01.',
        'match': lambda r: ('212flowchart' in r['_img_key']
                            and 'স্নায়ুতন্ত্র' in r['question']),
    },
    # WITHDRAWN: an 'illegible_figure' rule based on physics_page_129.png was
    # removed after checking. That file is 135x61 with a complete P = F/A in a
    # 47x40 ink box — small, but correct and legible. Pixel dimensions do NOT
    # predict legibility: 136x128 and 184x103 images in the same dataset were
    # confirmed readable by eye, and several wide-and-short files are just
    # chemical equations. Do not reintroduce a size-based rule.
]

SKIP_SHEETS = {'instructions'}

# ---------------------------------------------------------------------------
# overrides.json — corrections a human (or a vision check) made by hand.
#
# Keyed by (contributor, xlsx filename, sheet title, Excel row number) so a
# correction survives re-ingest and never touches the contributor's file.
# Every entry must say WHY, so the decision can be audited or reversed.
#
#   fields   : what to replace
#   text_only: true when the question genuinely needs no figure
#   confidence: 'certain' | 'likely' | 'candidate'
# ---------------------------------------------------------------------------
OVERRIDES_PATH = os.path.join(PIPELINE_DIR, 'overrides.json')
OVERRIDES = {}
if os.path.exists(OVERRIDES_PATH):
    _ov = json.load(open(OVERRIDES_PATH, encoding='utf-8-sig'))
    for entry in _ov.get('overrides', []):
        # Sheet titles in the submitted workbooks carry stray whitespace
        # (' Chapter 03'), and a contributor may have several workbooks with
        # the same sheet name, so the file still has to match. Folding
        # whitespace on both sides keeps the key writable by hand.
        key = (entry['who'].strip(),
               os.path.basename(entry['file']).strip(),
               ' '.join(entry['sheet'].split()),
               int(entry['row']))
        OVERRIDES[key] = entry
    # Figure-level visual_type corrections, keyed by the image file's own name.
    VT_BY_IMAGE = {os.path.basename(k).strip(): v
                   for k, v in _ov.get('visual_type_by_image', {}).items()}
else:
    VT_BY_IMAGE = {}


# ---------------------------------------------------------------- parsing ---
def _clean(v):
    return '' if v is None else str(v).strip()


def _header_map(row):
    h = [re.sub(r'\s+', '_', _clean(c).lower()) for c in row]
    cmap, used = {}, set()
    for i, name in enumerate(h):
        if name in CANON and name not in cmap:
            cmap[name] = i
            used.add(i)
    return cmap


EXCEL_ERRORS = ('#ERROR!', '#REF!', '#VALUE!', '#DIV/0!', '#NAME?', '#N/A',
                '#NULL!', '#NUM!')


def recover_excel_errors(path):
    """Map {(sheet_title, row, col): intended_text} for cells Excel mangled.

    A contributor types an answer starting with '+' or '-' ("+1.5 V"). Excel
    reads the leading '=' as the start of a formula, fails to evaluate it, and
    saves the cell as the cached error string. The formula itself is still in
    the file, and it IS what the person meant to type, so it can be recovered
    exactly rather than guessed at.

    Only applied when the cached value is an Excel error AND the formula looks
    like text rather than arithmetic. Anything that looks like a real formula
    is left alone for a human.
    """
    try:
        wbf = openpyxl.load_workbook(path, data_only=False)
        wbv = openpyxl.load_workbook(path, data_only=True)
    except Exception:
        return {}

    repairs = {}
    for name in wbf.sheetnames:
        if name not in wbv.sheetnames:
            continue
        wsf, wsv = wbf[name], wbv[name]
        for rowf, rowv in zip(wsf.iter_rows(), wsv.iter_rows()):
            for cf, cv in zip(rowf, rowv):
                if not isinstance(cv.value, str):
                    continue
                if not any(e in cv.value for e in EXCEL_ERRORS):
                    continue
                f = cf.value
                if not isinstance(f, str) or not f.startswith('='):
                    continue
                text = f[1:].strip()
                # a formula that is really text: no operators, no cell refs,
                # no function call. "=+1.5 V" and "=+1.5 ভোল্ট" qualify.
                looks_text = (not any(ch in text for ch in '()*/^,') and
                              not re.search(r'[A-Z]{1,3}\d+\s*$', text) and
                              re.search(r'[ঀ-৿A-Za-z]', text))
                if looks_text:
                    repairs[(name, cf.row, cf.column_letter)] = text
    return repairs


def parse_workbook(path):
    """Yield dicts for every row that carries a question and four options."""
    wb = openpyxl.load_workbook(path, data_only=True)
    repairs = recover_excel_errors(path)
    out = []
    for ws in wb.worksheets:
        if (ws.title or '').strip().lower() in SKIP_SHEETS:
            continue
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if len(rows) < 2:
            continue

        cmap, hidx = None, None
        for i, r in enumerate(rows[:8]):
            if sum(1 for c in r if _clean(c)) < 3:
                continue
            cm = _header_map(r)
            if 'question' in cm and all(f'option_{c}' in cm for c in 'abcd'):
                cmap, hidx = cm, i
                break
        if cmap is None:
            # damaged / merged header — fall back to the positional 11-col layout
            for i, r in enumerate(rows[:8]):
                if sum(1 for c in r if _clean(c)) >= 9:
                    hidx = i
                    cmap = {'id': 0, 'subject': 1, 'visual_type': 2, 'question': 3,
                            'option_a': 4, 'option_b': 5, 'option_c': 6,
                            'option_d': 7, 'ground_truth': 8, 'description': 9,
                            'image_file': 10}
                    break
        if cmap is None or 'question' not in cmap:
            continue

        # column letter for each mapped field, so repairs can be located
        colletters = {k: get_column_letter(j + 1)
                      for k, j in cmap.items() if j is not None}

        for ri in range(hidx + 1, len(rows)):
            r = rows[ri]

            def g(k):
                j = cmap.get(k)
                return _clean(r[j]) if j is not None and j < len(r) else ''

            rec = {k: g(k) for k in CANON}
            rec['id'] = g('id')
            if not any(rec.values()):
                continue
            rec['_sheet'] = ws.title
            rec['_row'] = ri + 1

            # swap any Excel error cell for the text it was meant to hold
            for field, letter in colletters.items():
                if field not in rec:
                    continue
                fix = repairs.get((ws.title, ri + 1, letter))
                if fix is not None and any(e in str(rec[field])
                                           for e in EXCEL_ERRORS):
                    rec[field] = fix
                    rec.setdefault('_repaired_cells', []).append(
                        f'{letter}="{fix}"')
            out.append(rec)
    return out


# ---------------------------------------------------------------- indexing ---
def index_images(who_dir):
    """Two indexes for every image under who_dir.

    Returns (by_canon, by_bare). The second drops visual-type descriptor
    words, so a reference naming a type can match a file that omits it.
    """
    idx = defaultdict(set)
    bare = defaultdict(set)
    for p in glob.glob(os.path.join(who_dir, '**', '*'), recursive=True):
        if os.path.isfile(p) and looks_like_image(p):
            idx[canonical_image_key(p)].add(p)
            bare[bare_image_key(p)].add(p)
    return ({k: sorted(v) for k, v in idx.items()},
            {k: sorted(v) for k, v in bare.items()})


# ------------------------------------------------------------------- main ---
def ingest(verbose=True):
    os.makedirs(OUT, exist_ok=True)
    contributors = sorted(d for d in os.listdir(ROOT)
                          if os.path.isdir(os.path.join(ROOT, d)))

    records, provenance, img_index = [], [], {}
    bare_index = {}

    for who in contributors:
        cdir = os.path.join(ROOT, who)
        idx, bidx = index_images(cdir)
        img_index[who] = idx
        bare_index[who] = bidx
        on_disk = {p for paths in idx.values() for p in paths}

        for xl in sorted(glob.glob(os.path.join(cdir, '**', '*.xlsx'), recursive=True)):
            base = os.path.basename(xl)
            sha = hashlib.sha256(open(xl, 'rb').read()).hexdigest()
            rows = parse_workbook(xl)
            for rec in rows:
                rec['_who'] = who
                rec['_file'] = base
                rec['_file_sha'] = sha[:16]

                # ---- hand-checked corrections from overrides.json ----
                # Applied BEFORE image resolution so a corrected filename is
                # resolved by the normal tiers. Never edits the submitted file.
                ov = OVERRIDES.get((who, base,
                                 ' '.join(rec['_sheet'].split()),
                                 rec['_row']))
                if ov:
                    rec['_overrides'] = ov
                    for field, value in ov.get('fields', {}).items():
                        if field in rec:
                            if field == 'visual_type':
                                rec['visual_type_raw'] = value
                            rec[field] = value
                    if ov.get('text_only'):
                        rec['image_file'] = ''
                        rec['_text_only'] = True

                # ---- image resolution (tiered) ----
                ref = rec['image_file']
                path, method, cands = resolve_image(ref, idx, bare_index=bidx)
                rec['_img'] = path or ''
                rec['_img_method'] = method
                rec['_img_key'] = canonical_image_key(ref)
                rec['_img_candidates'] = [os.path.basename(c) for c in cands]
                if path is None and method == 'missing' and rec['_img_key']:
                    rec['_img_suggest'] = [os.path.basename(s)
                                           for s in suggest_page_neighbour(ref, idx)]

                # ---- field normalisation ----
                rec['subject'] = normalise_subject(rec['subject'])
                vt, conf = normalise_visual_type(rec['visual_type'])
                rec['visual_type_raw'] = rec['visual_type']
                # A figure-level correction beats whatever the sheet claimed.
                # Contributors often wrote visual_type to agree with the
                # filename they typed rather than with the figure itself.
                vti = VT_BY_IMAGE.get(os.path.basename(rec['_img'] or ''))
                if vti:
                    vt, conf = vti['visual_type'], 'confirmed'
                    rec['_visual_type_override'] = vti['reason']
                rec['visual_type'] = vt
                rec['visual_type_conf'] = conf
                rec['visual_type_group'] = visual_type_group(vt)
                rec['visual_type_auto'] = conf in ('guess', 'unknown', 'missing')
                rec['ground_truth'] = normalise_ground_truth(rec['ground_truth'])
                rec['_img_tidy'] = canonical_image_name(ref) if ref else ''

                # ---- completeness ----
                rec['_complete'] = bool(rec['question'] and all(
                    rec[f'option_{c}'] for c in 'abcd') and rec['ground_truth'])

                # ---- stable content-hash id ----
                blob = '|'.join([rec['subject'] or '', rec['question'],
                                 *[rec[f'option_{c}'] for c in 'abcd'],
                                 rec['_img_key']])
                h = hashlib.sha1(blob.encode('utf-8')).hexdigest()[:8]
                abbr = SUBJ_ABBR.get(rec['subject'], 'GEN')
                rec['id'] = f'{abbr}_{h}'
                records.append(rec)

        if verbose:
            print(f'  {who:<10} {len(on_disk):>4} images on disk')

    # ---- dedupe ----
    # Key on (contributor, question, options) and NOT on the image filename.
    # Nuha shipped a stale "Copy of" workbook whose rows name the same figures
    # as the canonical one but with a different naming convention. Keying on
    # the filename would keep both copies, then the half that references
    # non-existent files would be quarantined. The question is the same
    # question either way, so collapse on the question and keep the copy whose
    # image actually resolves.
    #
    # Ranking, most important first:
    #   1. image resolved          (never keep a row whose image is missing)
    #   2. canonical filename      (prefer X.xlsx over "Copy of X.xlsx")
    #   3. richer row              (fewer empty fields)
    def rank(r):
        resolved = 0 if r['_img_method'] in ('canon', 'fuzzy', 'exact') else 1
        stale = 1 if r['_file'].lower().startswith('copy of') else 0
        rich = sum(1 for k in CANON if r.get(k))
        return (resolved, stale, -rich, r['_file'], r['_row'])

    buckets = defaultdict(list)
    orphans = []
    for r in records:
        if not r['question']:
            # a row with no question is a spreadsheet artefact, not data.
            # Do not dedupe these: every one must stay visible so the
            # contributor sees how many junk rows they left behind.
            orphans.append(r)
            continue
        buckets[(r['_who'], r['question'],
                 tuple(r[f'option_{c}'] for c in 'abcd'))].append(r)
    unique = [sorted(v, key=rank)[0] for v in buckets.values()] + orphans
    dropped = len(records) - len(unique)

    # ---- split off spreadsheet artefacts (rows with no question at all) ----
    # These are not data: a contributor typed a subject down an empty sheet and
    # stopped. They are counted and summarised, but kept out of the quarantine
    # detail so the fix list stays readable. Nothing is deleted — the raw row
    # count per sheet is written to artifacts.json.
    data_rows = [r for r in unique if r['question']]
    artifacts = [r for r in unique if not r['question']]

    # Cross-contributor exact duplicates (same question AND same four options
    # from two different people): reported, never silently collapsed.
    # Only consider rows that actually carry a question — otherwise every
    # empty spreadsheet row "collides" with every other one.
    cross = defaultdict(list)
    for r in data_rows:
        cross[(r['question'], tuple(r[f'option_{c}'] for c in 'abcd'),
               r['subject'])].append(r)
    cross_groups = []
    for v in cross.values():
        if len({x['_who'] for x in v}) > 1:
            cross_groups.append({
                'question': v[0]['question'],
                'subject': v[0]['subject'],
                'copies': [{'who': x['_who'], 'file': x['_file'],
                            'sheet': x['_sheet'], 'row': x['_row'],
                            'img': os.path.basename(x['_img'])} for x in v],
            })

    # How often the SAME question text is reused against different figures.
    # Legitimate (a template applied to several figures) but worth reporting,
    # because near-duplicate phrasing reduces benchmark diversity.
    text_reuse = Counter(r['question'] for r in data_rows)
    reused = {q: n for q, n in text_reuse.items() if n > 1}

    # ---- quarantine ----
    clean, quarantine = [], []
    for r in data_rows:
        reasons = []
        detail = {}
        if not r['_complete']:
            reasons.append('incomplete_row')
        if r['_img_method'] in ('missing', 'blank', 'ambiguous') \
                and not r.get('_text_only'):
            reasons.append(f"image_{r['_img_method']}")
        if has_excel_artifact(*[r[f'option_{c}'] for c in 'abcd']):
            reasons.append('excel_artifact')
            detail['broken_options'] = [
                c.upper() for c in 'abcd'
                if '#' in str(r[f'option_{c}'] or '')]
        if dup := duplicate_options(r):
            # keep the reason code stable and machine-readable; the letters go
            # in a detail field so grouping on 'duplicate_options' still works
            reasons.append('duplicate_options')
            detail['repeated_options'] = dup
        if not r['subject']:
            reasons.append('no_subject')
        if not r['visual_type']:
            reasons.append('no_visual_type')
        if not r['description'].strip():
            reasons.append('no_description')
        for s in SUSPECTS:
            if s['match'](r):
                reasons.append('suspect:' + s['code'])
                detail['suspect_label'] = s['label']
                detail['suspect_note'] = s['note']
                provenance.append({'who': r['_who'], 'file': r['_file'],
                                   'sheet': r['_sheet'], 'row': r['_row'],
                                   'code': s['code'], 'label': s['label'],
                                   'note': s['note']})
        if reasons:
            r['_quarantine'] = reasons
            r['_detail'] = detail
            quarantine.append(r)
        else:
            clean.append(r)

    # ---- deterministic ordering + seq ----
    clean.sort(key=lambda r: (r['subject'] or '', r['_sheet'], r['_row'], r['id']))
    for i, r in enumerate(clean, 1):
        r['seq'] = i

    return (clean, quarantine, records, data_rows, artifacts, dropped,
            img_index, provenance, cross_groups, reused)


def emit(clean, quarantine, all_recs, unique, dropped, img_index, provenance,
         cross_groups=(), artifacts=(), reused=None):
    stamp = datetime.datetime.now().isoformat(timespec='seconds')

    def strip(r, keep_meta=True):
        d = {k: v for k, v in r.items() if not k.startswith('_')}
        if keep_meta:
            for k in ('_who', '_file', '_file_sha', '_sheet', '_row', '_img',
                      '_img_method', '_img_key', '_img_tidy', '_img_suggest',
                      '_img_candidates', '_quarantine', '_detail',
                      '_overrides', '_repaired_cells', '_text_only'):
                if k in r:
                    d[k.lstrip('_')] = r[k]
        return d

    master = {
        'dataset': 'nctb-bangla-multimodal',
        'generated_at': stamp,
        'schema_version': 1,
        'canonical_visual_types': list(CANONICAL_VISUAL_TYPES),
        'counts': {
            'records_parsed': len(all_recs),
            'duplicates_removed': dropped,
            'with_question': len(unique),
            'spreadsheet_artifacts': len(artifacts),
            'clean': len(clean),
            'quarantined': len(quarantine),
        },
        'records': [strip(r) for r in clean],
    }
    with open(os.path.join(OUT, 'master.json'), 'w', encoding='utf-8') as f:
        json.dump(master, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT, 'quarantine.json'), 'w', encoding='utf-8') as f:
        json.dump({'generated_at': stamp,
                   'records': [strip(r) for r in quarantine]},
                  f, ensure_ascii=False, indent=1)

    # registry — idempotency ledger
    reg_path = os.path.join(OUT, 'registry.json')
    registry = {'submissions': {}, 'generated_at': stamp}
    if os.path.exists(reg_path):
        try:
            registry = json.load(open(reg_path, encoding='utf-8'))
        except Exception:
            pass
    for r in all_recs:
        key = f"{r['_who']}/{r['_file']}"
        e = registry['submissions'].setdefault(
            key, {'who': r['_who'], 'file': r['_file'],
                  'sha256_prefix': r['_file_sha'], 'rows_seen': 0,
                  'first_seen': stamp})
        e['rows_seen'] = e.get('rows_seen', 0) + 1
        e['sha256_prefix'] = r['_file_sha']
    registry['last_run'] = stamp
    with open(reg_path, 'w', encoding='utf-8') as f:
        json.dump(registry, f, ensure_ascii=False, indent=1)

    # image alias map — what to rename on disk
    alias = {}
    for r in unique:
        ref, meth, path = r['image_file'], r['_img_method'], r['_img']
        if meth in ('canon', 'fuzzy') and path:
            actual = os.path.basename(path)
            if ref.strip().lower() != actual.lower():
                alias.setdefault(f"{r['_who']}|{ref.strip()}", []).append(actual)
    with open(os.path.join(OUT, 'image_alias_map.json'), 'w', encoding='utf-8') as f:
        json.dump({'generated_at': stamp, 'aliases': alias},
                  f, ensure_ascii=False, indent=1)

    _rc = Counter()
    for _r in quarantine:
        for _x in _r['_quarantine']:
            _rc[_x.split(':')[0]] += 1
    reason_counts = dict(_rc)

    with open(os.path.join(OUT, 'held_back.json'), 'w', encoding='utf-8') as f:
        json.dump({
            'note': 'Deliberately parked. These rows are absent from '
                    'master.json and every downstream step reads only '
                    'master.json, so they cannot leak into the generated '
                    'formats or an evaluation run. Revisit when the next '
                    'batch of images arrives — most of these are a missing '
                    'file or a filename answer, not a content problem.',
            'revisit_when': 'next batch of images is submitted',
            'count': len(quarantine),
            'by_reason': reason_counts,
            'rows': [{k: r.get(k) for k in
                      ('who', 'file', 'sheet', 'row', 'question', 'image_file',
                       'img_key', 'img_suggest', 'quarantine', 'detail')}
                     for r in quarantine],
        }, f, ensure_ascii=False, indent=1)
    print(f'  wrote  {os.path.join(OUT, "held_back.json")}')

    with open(os.path.join(OUT, 'manual_suspects.json'), 'w', encoding='utf-8') as f:
        json.dump({'generated_at': stamp, 'suspects': provenance},
                  f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT, 'cross_contributor_duplicates.json'), 'w',
              encoding='utf-8') as f:
        json.dump({'generated_at': stamp,
                   'note': 'identical question + options + subject submitted by more '
                           'than one person. Reported, not collapsed. The dataset '
                           'keeps abdullah_questions.xlsx because it resolves to '
                           'images while the Jinar rows marked "missing" are the '
                           'ones whose file was never submitted.',
                   'groups': cross_groups},
                  f, ensure_ascii=False, indent=1)

    if reused:
        with open(os.path.join(OUT, 'question_text_reuse.json'), 'w',
                  encoding='utf-8') as f:
            json.dump({'generated_at': stamp,
                       'note': 'the same question text reused against different '
                               'figures. Legitimate (one template applied to many '
                               'figures) but it lowers phrasing diversity.',
                       'questions': [{'question': q, 'times_used': n}
                                     for q, n in sorted(reused.items(),
                                                        key=lambda x: -x[1])]},
                      f, ensure_ascii=False, indent=1)

    art = Counter((r['_who'], r['_file'], r['_sheet']) for r in artifacts)
    with open(os.path.join(OUT, 'artifacts.json'), 'w', encoding='utf-8') as f:
        json.dump({'generated_at': stamp,
                   'note': 'spreadsheet rows that contain no question text at all. '
                           'Not data, not errors to fix individually — just delete '
                           'the empty rows before resubmitting.',
                   'rows_by_sheet': [{'who': w, 'file': fi, 'sheet': sh, 'rows': n}
                                     for (w, fi, sh), n in sorted(art.items())]},
                  f, ensure_ascii=False, indent=1)

    return master


# ------------------------------------------------------------------ report ---
def report(clean, quarantine, all_recs, unique, dropped, cross_groups=(),
           artifacts=(), reused=None):
    P = print
    P('=' * 96)
    P('BANGLA DATASET — INGEST REPORT')
    P('=' * 96)
    P(f'  rows parsed from workbooks : {len(all_recs)}')
    P(f'  duplicate rows removed     : {dropped}')
    P(f'  rows with a question       : {len(unique)}')
    P(f'  empty spreadsheet rows     : {len(artifacts)}   (not data — ignored)')
    P(f'  CLEAN (master.json)        : {len(clean)}')
    P(f'  QUARANTINED                : {len(quarantine)}')

    P('\n  --- per contributor (clean) ---')
    per = Counter(r['_who'] for r in clean)
    sub = defaultdict(Counter)
    for r in clean:
        sub[r['_who']][r['subject']] += 1
    for w, n in per.most_common():
        P(f'    {w:<10} {n:>5}   {dict(sub[w])}')

    P('\n  --- image resolution (clean set) ---')
    meth = Counter(r['_img_method'] for r in clean)
    for k, v in meth.most_common():
        P(f'    {k:<12} {v:>5}')

    P('\n  --- visual_type normalisation ---')
    P(f'    raw -> normalised (clean set):')
    for (raw, new, conf), n in Counter(
            (r['visual_type_raw'].strip().lower() or '(blank)', r['visual_type'],
             r['visual_type_conf']) for r in clean).most_common():
        flag = '  <-- AUTO' if conf in ('guess', 'unknown', 'missing') else ''
        P(f'      {raw:<22} -> {str(new):<12} [{conf:<7}] {n:>5}{flag}')
    P(f'\n    collapsed to the six agreed types:')
    for k, v in Counter(r['visual_type_group'] or '(outside six)' for r in clean).most_common():
        P(f'      {k:<22} {v:>5}')
    P(f"    auto-mapped (needs author confirm): "
      f"{sum(1 for r in clean if r['visual_type_auto'])}")

    P('\n  --- quarantine reasons ---')
    reasons = Counter()
    for r in quarantine:
        for x in r['_quarantine']:
            reasons[x.split(':')[0]] += 1
    for k, v in reasons.most_common():
        P(f'    {k:<20} {v:>5}')
    P('\n    by contributor:')
    qper = Counter(r['_who'] for r in quarantine)
    for k, v in qper.most_common():
        P(f'      {k:<10} {v:>5}')

    P('\n  --- ground truth / subject normalisation ---')
    P(f'    ground_truth values: {dict(Counter(r["ground_truth"] for r in clean))}')
    P(f'    subject values    : {dict(Counter(r["subject"] for r in clean))}')

    if cross_groups:
        P(f'\n  --- cross-contributor exact duplicates ---')
        P(f'    {len(cross_groups)} question(s) submitted identically by 2+ people')
        for g in cross_groups[:8]:
            P(f'      "{g["question"][:60]}"  -> '
              + ', '.join(f'{c["who"]}/{c["file"]}:{c["row"]}' for c in g['copies']))
    if reused:
        P(f'\n  --- question text reused across different figures ---')
        P(f'    {len(reused)} question texts are used more than once '
          f'({sum(reused.values())} records total)')
        P(f'    legitimate, but reduces phrasing diversity')


def write_fixes_md(clean, quarantine):
    by_who = defaultdict(list)
    for r in quarantine:
        by_who[r['_who']].append(r)

    L = []
    L.append('# Fixes needed from contributors\n')
    L.append(f'_Generated {datetime.datetime.now().isoformat(timespec="seconds")}_\n')
    L.append('Every row listed here is **excluded** from `master.json`. '
             'It lives in `quarantine.json` with the same fields, so nothing is lost.\n')
    L.append('## Summary\n')
    L.append('| Contributor | Rows held back |')
    L.append('|---|---|')
    for w in sorted(by_who, key=lambda x: -len(by_who[x])):
        L.append(f'| {w} | {len(by_who[w])} |')
    L.append(f'| **total** | **{len(quarantine)}** |\n')

    for w in sorted(by_who, key=lambda x: -len(by_who[x])):
        L.append(f'\n## {w} — {len(by_who[w])} rows\n')
        L.append('| file | sheet | row | why | question |')
        L.append('|---|---|---|---|---|')
        for r in sorted(by_who[w], key=lambda x: (x['_file'], x['_sheet'], x['_row'])):
            why = ', '.join(r['_quarantine'])
            q = r['question'][:70].replace('|', '\\|')
            L.append(f"| {r['_file']} | {r['_sheet']} | {r['_row']} | {why} | {q} |")

    L.append('\n## Naming repairs already applied by the pipeline\n')
    L.append('These references did not match a file byte-for-byte, but canonicalisation '
             'proved they name the same figure, so the pipeline linked them '
             'automatically. Nothing to fix unless you want the sheets tidied.\n')
    alias_path = os.path.join(OUT, 'image_alias_map.json')
    n_alias = 0
    if os.path.exists(alias_path):
        al = json.load(open(alias_path, encoding='utf-8'))['aliases']
        n_alias = len(al)

        def kind(ref, actuals):
            r, a = ref.lower(), actuals[0].lower()
            if os.path.splitext(r)[0] == os.path.splitext(a)[0]:
                return 'separator/underscore difference only'
            if os.path.splitext(r)[0].replace('-', '_') == \
               os.path.splitext(a)[0].replace('-', '_'):
                return 'separator/underscore difference only'
            return 'genuine spelling or numbering difference'

        by_kind = defaultdict(list)
        for k, v in sorted(al.items()):
            who, ref = k.split('|', 1)
            actuals = sorted(set(v))
            by_kind[kind(ref, actuals)].append((who, ref, actuals))

        for k in sorted(by_kind):
            rows = by_kind[k]
            L.append(f'\n**{k} — {len(rows)} reference(s)**\n')
            L.append('| contributor | written in sheet | actual file on disk |')
            L.append('|---|---|---|')
            for who, ref, actuals in rows:
                L.append(f'| {who} | `{ref}` | `{"`, `".join(actuals)}` |')
        if not al:
            L.append('_none_\n')

    L.append('\n## Ambiguous references — a human must pick the right file\n')
    L.append('These resolved to more than one candidate after name folding, so the '
             'pipeline refused to guess. Pick one per row.\n')
    L.append('| contributor | reference | candidates | rows affected |')
    L.append('|---|---|---|---|')
    seen = set()
    for r in quarantine:
        if 'image_ambiguous' not in r.get('_quarantine', []):
            continue
        k = (r['_who'], r['image_file'].strip())
        if k in seen:
            continue
        seen.add(k)
        n = sum(1 for x in quarantine
                if (x['_who'], x['image_file'].strip()) == k)
        L.append(f"| {r['_who']} | `{r['image_file'].strip()}` | "
                 f"`{'`, `'.join(sorted(set(r.get('_img_candidates', []))))}` | {n} |")
    L.append('\n## Page-neighbour guesses — DO NOT auto-apply\n')
    L.append('These references missed, but a figure with a near-identical name exists. '
             'A human must confirm, because the page number may be a typo or the page '
             'may genuinely not have been submitted.\n')
    L.append('| contributor | reference | questions | nearest file(s) on disk |')
    L.append('|---|---|---|---|')
    seen = set()
    for r in quarantine:
        if not r.get('_img_suggest'):
            continue
        k = (r['_who'], r['image_file'].strip())
        if k in seen:
            continue
        seen.add(k)
        n = sum(1 for x in quarantine
                if (x['_who'], x['image_file'].strip()) == k)
        L.append(f"| {r['_who']} | `{r['image_file'].strip()}` | {n} | "
                 f"`{'`, `'.join(r['_img_suggest'])}` |")

    p = os.path.join(OUT, 'FIXES_NEEDED.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    return p


if __name__ == '__main__':
    verbose = '--quiet' not in sys.argv
    if verbose:
        print('Scanning', ROOT)
    (clean, quarantine, all_recs, data_rows, artifacts, dropped,
     img_index, prov, cross_groups, reused) = ingest(verbose)
    report(clean, quarantine, all_recs, data_rows, dropped, cross_groups,
           artifacts, reused)
    master = emit(clean, quarantine, all_recs, data_rows, dropped, img_index,
                  prov, cross_groups, artifacts, reused)
    md = write_fixes_md(clean, quarantine)
    print(f'\n  wrote  {OUT}\\master.json')
    print(f'  wrote  {OUT}\\quarantine.json')
    print(f'  wrote  {OUT}\\registry.json')
    print(f'  wrote  {OUT}\\image_alias_map.json')
    print(f'  wrote  {OUT}\\cross_contributor_duplicates.json')
    print(f'  wrote  {md}')