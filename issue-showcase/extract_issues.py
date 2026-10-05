"""Extract the 10 showcase cases from quarantine.json, copy their images, emit issues.json."""
import json, os, sys, io, shutil, glob

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
PIPE = r'C:\Users\YourName\Documents\3rd_paper\pipeline\out'
ROOT = r'C:\Users\YourName\Documents\3rd_paper\collected bangla data'
PROJ = r'C:\Users\YourName\Documents\3rd_paper\issue-showcase'
ASSETS = os.path.join(PROJ, 'assets', 'issues')
os.makedirs(ASSETS, exist_ok=True)

q = json.load(open(os.path.join(PIPE, 'quarantine.json'), encoding='utf-8'))['records']
by = {}
for r in q:
    by[(r['who'], r['sheet'].strip(), r['row'])] = r

master = json.load(open(os.path.join(PIPE, 'master.json'), encoding='utf-8'))['records']
mrows = {}
for r in master:
    mrows[(r['who'], r['sheet'].strip(), r['row'])] = r


def find_actual(who, *candidates):
    """Copy the first candidate that exists on disk into assets/issues."""
    root = os.path.join(ROOT, who)
    for c in candidates:
        hits = glob.glob(os.path.join(root, '**', c), recursive=True)
        if hits:
            src = hits[0]
            dst = os.path.join(ASSETS, f'{who}_{c}')
            shutil.copy2(src, dst)
            return os.path.relpath(dst, PROJ).replace('\\', '/')
    return None


def cell(who, sheet, row, n=1):
    return f'{sheet} · row {row}'


# ---------------------------------------------------------------- the ten ---
CASES = [
    dict(
        n=1, kind='corrupt',
        who='Maria', sheet='Questions', row=288,
        label='The correct answer is the error string',
        reason='A cell holding "+1.5 V" was read by Excel as a formula, so it '
               'failed and saved as #ERROR!. The sheet marked that cell as the '
               'right answer. Recoverable — the formula is still in the file.',
        fix='auto',
        images=[],
    ),
    dict(
        n=2, kind='ambiguous',
        who='Jinar', sheet='chptr 07', row=62,
        label='Two panels, one filename',
        reason='The figure was split into Chem_pg_156(a) and (b). The row names '
               'the base file, so it matches both. Panel (a) is the SiCl4 '
               'hydrolysis; panel (b) is a CuSO4 hydration. Eight rows affected.',
        fix='auto',
        images=['Chem_pg_156(a).png', 'Chem_pg_156(b).png'],
        captions=['(a)  SiCl4 + H2O', '(b)  CuSO4 · 5H2O'],
    ),
    dict(
        n=3, kind='mismatch',
        who='Nuha', sheet='Chapter 10', row=7,
        label='Right topic, wrong figure',
        reason='Four nervous-system questions pointed at a life-history timeline. '
               'The nervous-system figure was in the same folder, three pages on.',
        fix='auto',
        images=['Bio_Page_212_flowchart.png', 'Bio_Page_214_diagram_10.03.png'],
        captions=['named: সময়তন্ত্র', 'actual: মস্তিষ্ক ও মেরুরজ্জু'],
    ),
    dict(
        n=4, kind='skew',
        who='all three', sheet='whole dataset', row=None,
        label='The answer key is not balanced',
        reason='Across 1,527 questions the correct letter lands on B 36.5% of '
               'the time and D only 10.8%, against 25% each if the writers '
               'were guessing blind. A model that simply learned to avoid D '
               'would score above 10% without reading a single question.',
        fix='needs-decision',
        images=[],
    ),
    dict(
        n=5, kind='offbyone',
        who='Nuha', sheet='Chapter 02', row=None,
        label='Page 89 written, 88 on disk',
        reason='Five figures in one chapter are written as page 89. The folder '
               'has page 88. Fifteen rows depend on the answer, and all five '
               'point the same way — so it is one mistake, not fifteen.',
        fix='needs-naming',
        images=['Bio_Page_88_photo(Ca).png'],
        captions=['on disk: page 88'],
        missing_name='Bio_Page_89_photo(Ca).png',
    ),
    dict(
        n=6, kind='missing',
        who='Jinar', sheet='chptr 07', row=None,
        label='Eight rows, no figure',
        reason='Chem_pg_144.png was never uploaded. There is no page 144 in the '
               'folder at all — the nearest is 145. Eight questions sit idle '
               'until it turns up.',
        fix='needs-figure',
        images=['Chem_pg_145.png'],
        captions=['nearest: page 145'],
        missing_name='Chem_pg_144.png',
    ),
    dict(
        n=7, kind='messy',
        who='Jinar', sheet='chptr 07', row=None,
        label='Four filenames in one cell',
        reason='One cell holds "Chem_pg_33(a).png Chem_pg_33(b).png '
               'Chem_pg_33(c).png Chem_pg_33(d).png" — a four-panel figure typed '
               'as four names in a single filename field. All four files exist; '
               'nothing can match the reference.',
        fix='needs-figure',
        images=['Chem_pg_33(a).png', 'Chem_pg_33(b).png',
                'Chem_pg_33(c).png', 'Chem_pg_33(d).png'],
        captions=['(a)', '(b)', '(c)', '(d)'],
    ),
    dict(
        n=8, kind='ambiguous',
        who='Nuha', sheet='Chapter 01', row=4,
        label='Both panels are valid',
        reason='Figure 1.02 is two bacteria. Both divide by binary fission, so '
               'the question does not distinguish them. Harmless here, but it '
               'shows a filename pattern that will bite on a figure where the '
               'panels differ.',
        fix='auto',
        images=['Bio_page_8_diagram_1.02(a).png', 'Bio_page_8_diagram_1.02(b).png'],
        captions=['(a)', '(b)'],
    ),
    dict(
        n=9, kind='duplicate',
        who='Maria', sheet='Questions', row=151,
        label='The image was simply forgotten',
        reason='This exact question already exists in the same workbook, '
               'pointing at the wavelength graph. The duplicate was typed again '
               'and the image cell left empty.',
        fix='auto',
        images=['physics_page_212.png'],
        captions=['already used by another row'],
    ),
    dict(
        n=10, kind='ambiguous-mcq',
        who='Maria', sheet='Questions', row=87,
        label='Two identical options',
        reason='Options C and D are the same string. A question where two '
               'choices are identical has no single right answer, so it cannot '
               'be scored. Needs a new distractor written by a person.',
        fix='needs-person',
        images=[],
    ),
]

# resolve records + copy images
out = []
for c in CASES:
    rec = None
    if c['row'] is not None:
        rec = by.get((c['who'], c['sheet'], c['row'])) \
              or mrows.get((c['who'], c['sheet'], c['row']))
    paths = [find_actual(c['who'], n) for n in c.get('images', [])]
    paths = [p for p in paths if p]
    item = {
        'n': c['n'], 'kind': c['kind'], 'label': c['label'],
        'reason': c['reason'], 'fix': c['fix'],
        'who': c['who'], 'cell': cell(c['who'], c['sheet'], c['row'])
                           if c['row'] else f"{c['sheet']} · multiple rows",
        'question': (rec or {}).get('question', ''),
        'options': {c2: (rec or {}).get(f'option_{c2.lower()}', '')
                    for c2 in 'ABCD'} if rec else {},
        'gt': (rec or {}).get('ground_truth', ''),
        'written_name': c.get('missing_name', ''),
        'images': paths,
        'captions': c.get('captions', []),
        'rows_affected': c.get('rows_affected', ''),
    }
    out.append(item)

counts = {
    'clean': len(master),
    'quarantined': len(q),
    'contributors': sorted({r['who'] for r in q if r['who'] != 'Meem'}),
    'auto_fixed': 23,
}
json.dump({'counts': counts, 'issues': out},
          open(os.path.join(ASSETS, 'issues.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print(f'counts: {counts}\n')
for i in out:
    miss = 'MISSING-IMG' if i['images'] and any(p is None for p in i['images']) else ''
    print(f"{i['n']:>2}. [{i['fix']:>13}] {i['who']:6} {i['cell']:26} "
          f"img={len(i['images'])} {miss}")
    print(f"      {i['label']}")
    if i['question']:
        print(f"      Q: {i['question'][:62]}")
print(f'\nwrote {os.path.join(ASSETS, "issues.json")}')
missing = [n for i in out for n, p in
           zip(i.get('images', []), i['images']) if p is None]
print('images not found:', missing or 'none')