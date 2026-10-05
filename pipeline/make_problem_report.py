"""Generate a plain-English problem report for contributors."""
import json, os, sys, io
from collections import defaultdict, Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
OUT = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
AUDIT = r'C:\Users\YourName\Documents\3rd_paper\bangla_audit'
os.makedirs(AUDIT, exist_ok=True)

# People to leave out of the report. Meem's rows are handled separately —
# add to this list rather than editing the pipeline, so the dataset itself
# still carries every row.
EXCLUDE = {'Meem'}

q = json.load(open(os.path.join(OUT, 'quarantine.json'), encoding='utf-8'))['records']
excluded_rows = [r for r in q if r['who'] in EXCLUDE]
q = [r for r in q if r['who'] not in EXCLUDE]
alias = json.load(open(os.path.join(OUT, 'image_alias_map.json'), encoding='utf-8'))['aliases']

WHY = {
    'image_missing': (
        'The image file named in this row does not exist in the folder.',
        'Either the figure was never uploaded, or the filename in the sheet does '
        'not match the filename on disk. Without it the question cannot be shown, '
        'so it is held back. Send the image (or correct the filename) and it will '
        'come straight back in.'),
    'image_ambiguous': (
        'The filename in this row matches more than one image file.',
        'Usually the figure was split into panels (a), (b), (c)... and the row '
        'names the base file without saying which panel the question is about. '
        'Tell us which panel, or send a separate row per panel.'),
    'image_blank': (
        'The "image_file" cell for this row is empty.',
        'Every question needs a figure. Either the question was meant to be '
        'text-only, or the filename was forgotten. If it is text-only, say so and '
        'we will keep it as a text-only item instead of dropping it.'),
    'excel_artifact': (
        'One of the options literally reads "#ERROR!".',
        'This is what Excel leaves behind when a cell formula failed to evaluate '
        'and the sheet was saved with the error text still in it. It is not a '
        'real answer choice. Replace it with the intended option text.'),
    'duplicate_options': (
        'Two or more options are word-for-word identical.',
        'A multiple-choice question where two choices are the same has no single '
        'correct answer, so a model cannot be scored on it. One of the duplicated '
        'options needs to be changed to a different distractor.'),
    'incomplete_row': (
        'The row is missing the question, an option, or the correct answer.',
        'Fill in every column. The answer letter must be one of A, B, C or D.'),
    'no_subject': ('The "subject" cell is blank.', 'Fill in the subject name.'),
    'no_visual_type': (
        'The "visual_type" cell is blank.',
        'Pick one of: diagram, table, graph, formula, map, circuit. If none of '
        'those fit, describe it (for example "photo" or "flowchart") — but never '
        'leave it empty, because it is what lets us group results by figure type.'),
    'no_description': (
        'The "description" cell is blank.',
        'This is the explanation of why the correct answer is correct. It is part '
        'of the deliverable, not optional.'),
    'suspect:figure_mismatch': (
        'The question is about a different figure from the one referenced.',
        'The image named in this row does not appear to be the figure the '
        'question asks about. Please point the row at the right image, or fix '
        'the question text.'),
    'suspect:manual': (
        'Flagged for manual review.',
        'A reviewer marked this row as needing a second look.'),
}

SUBJ_OF = {'Jinar': 'Chemistry', 'Nuha': 'Biology', 'Maria': 'Physics',
           'Meem': 'BGS', 'abdullah': 'demo rows'}


def short(s, n=150):
    s = ' '.join(str(s or '').split())
    return s[:n] + ('…' if len(s) > n else '')


L = []
L.append('# Problem rows — what to fix, per person\n')
L.append(f'_{len(q)} rows held back out of the submissions._\n')
L.append('Every row below is **excluded from the dataset** until fixed. Nothing is '
         'deleted — each one is stored with all its original values, so once you '
         'correct it and resend, it merges straight back in.\n')

if excluded_rows:
    counts = Counter(r['who'] for r in excluded_rows)
    L.append('> **Not listed here:** '
             + ', '.join(f'{w} ({n} rows)' for w, n in sorted(counts.items()))
             + '. Held separately, so this file only goes to the people who '
               'need to act on it.\n')

L.append('## How many, per person\n')
L.append('| Person | Subject | Rows held back | Main cause |')
L.append('|---|---|---|---|')
for w in sorted(by_who := {w: [r for r in q if r['who'] == w]
                           for w in {r['who'] for r in q}},
               key=lambda x: -len(by_who[x])):
    rows = by_who[w]
    main = Counter(t for r in rows for t in r.get('quarantine', [])).most_common(1)
    cause = main[0][0].replace('_', ' ') if main else '—'
    L.append(f'| {w} | {SUBJ_OF.get(w, "?")} | {len(rows)} | {cause} |')
L.append(f'| **total** | | **{len(q)}** | |\n')

L.append('## The issue types, explained once\n')
for t in sorted({t for r in q for t in r.get('quarantine', [])}):
    head, body = WHY.get(t, (t, ''))
    L.append(f'**{t}** — {head}  \n{body}\n')

L.append('---\n')

for w in sorted(by_who, key=lambda x: -len(by_who[x])):
    rows = by_who[w]
    L.append(f'\n## {w} — {len(rows)} rows ({SUBJ_OF.get(w, "?")})\n')

    # Group by the PRIMARY reason only. A row with two problems would
    # otherwise create a second copy of the same section.
    groups = defaultdict(list)
    for r in rows:
        rs = r.get('quarantine', [])
        groups[rs[0] if rs else 'unknown'].append(r)

    for primary in sorted(groups, key=lambda k: -len(groups[k])):
        block = groups[primary]
        head, body = WHY.get(primary, (primary, ''))
        n = len(block)
        L.append(f'\n### {head}\n')
        L.append(body + '\n')

        # a suspect carries its own evidence, straight from the matcher
        notes = {r['detail'].get('suspect_note') for r in block
                 if r.get('detail', {}).get('suspect_note')}
        for n_ in sorted(x for x in notes if x):
            L.append(f'> {n_}\n')

        L.append(f'**{n} row{"s" if n != 1 else ""}.** `Row` is the line number in '
                 f'Excel, counting the header as row 1.\n')
        L.append('| Sheet (table) | Row | Also has | Question (trimmed) |')
        L.append('|---|---|---|---|')
        for r in sorted(block, key=lambda x: (x['sheet'], x['row'])):
            also = [t for t in r.get('quarantine', [])[1:]]
            L.append(f'| {r["sheet"]} | {r["row"]} | '
                     f'{", ".join(also) if also else "—"} | '
                     f'{short(r["question"], 80)} |')
        L.append('')

        if primary in ('image_ambiguous', 'image_missing'):
            L.append('<details><summary>Filenames — candidates and nearest '
                     'matches</summary>\n')
            L.append('| Sheet | Row | Filename written in the sheet | '
                     'Candidates on disk / nearest match |')
            L.append('|---|---|---|---|')
            for r in sorted(block, key=lambda x: (x['sheet'], x['row'])):
                ref = (r.get('image_file') or '').strip()
                cands = r.get('img_candidates') or []
                sug = alias.get(f"{r['who']}|{ref}") or []
                if cands:
                    note = 'matches: ' + ', '.join(f'`{c}`' for c in sorted(set(cands)))
                elif sug:
                    note = ('closest: `' + '`, `'.join(sorted(set(sug)))
                            + '` — confirm before using')
                else:
                    note = '_no similar filename found_'
                L.append(f'| {r["sheet"]} | {r["row"]} | '
                         f'`{ref or "(empty)"}` | {note} |')
            L.append('\n</details>\n')

        if primary == 'excel_artifact':
            L.append('<details><summary>Which option is broken</summary>\n')
            L.append('| Sheet | Row | Broken option | The answer given | '
                     'What it should say |')
            L.append('|---|---|---|---|---|')
            for r in sorted(block, key=lambda x: (x['sheet'], x['row'])):
                bad = r.get('detail', {}).get('broken_options') or [
                    c.upper() for c in 'abcd'
                    if '#' in str(r.get('option_' + c) or '')]
                gt = (r.get('ground_truth') or '').strip().upper()
                mark = ' **(this is the marked answer)**' if gt in bad else ''
                L.append(f'| {r["sheet"]} | {r["row"]} | '
                         f'{", ".join(bad) or "?"}{mark} | {gt or "—"} | |')
            L.append('\n</details>\n')

        if primary == 'duplicate_options':
            L.append('<details><summary>Which options repeat</summary>\n')
            L.append('| Sheet | Row | Repeated option |')
            L.append('|---|---|---|')
            for r in sorted(block, key=lambda x: (x['sheet'], x['row'])):
                vals = [str(r.get('option_' + c) or '').strip()
                        for c in 'abcd']
                cnt = Counter(v for v in vals if v)
                rep = [v for v, k in cnt.items() if k > 1]
                L.append(f'| {r["sheet"]} | {r["row"]} | '
                         + ('; '.join(f'`{v}`' for v in rep) or '—') + ' |')
            L.append('\n</details>\n')

path = os.path.join(AUDIT, 'PROBLEMATIC_ROWS.md')
with open(path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(L))

print(f'wrote {path}')
print(f'  {len(q)} problematic rows across {len(by_who)} contributors')
if excluded_rows:
    print('  excluded from this report: '
          + ', '.join(f'{w} ({n})' for w, n in
                      sorted(Counter(r['who'] for r in excluded_rows).items())))
print(f'  {os.path.getsize(path):,} bytes\n')
for t, n in sorted(Counter(x for r in q for x in r['quarantine']).items(),
                   key=lambda kv: -kv[1]):
    print(f'  {n:>4}  {t}')