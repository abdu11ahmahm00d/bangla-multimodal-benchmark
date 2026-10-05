"""
normalise.py — canonicalisation for the Bangla NCTB multimodal dataset.

Pure functions, no I/O beyond reading files. Two jobs:

  1. Image-name canonicalisation.
     Contributors spell the same figure many ways:
        'physics-page-131'          'physics_page_131.png'
        'Bio_Page_20_photo 2.01.png' 'Bio_Page_20_photo_2.01.png'
        'Bio_page_10_flowcart.png'   'Bio_page_10_flowchart.png'
        'Bio_Page_309_...pngA'       'Bio_Page_309_...png'
        'BGS_Page_4৪.jpg'             'BGS_Page_44.jpg'
     canonical_image_key() folds all of that into one comparable key.

  2. Field normalisation.
     Subject casing, ground-truth case, and the visual_type taxonomy.

IMPORTANT — panel suffixes are NEVER folded.
    'Chem_pg_156(a).png' and 'Chem_pg_156(b).png' are different images.
    A reference to 'Chem_pg_156.png' matches neither, and must be reported
    as ambiguous rather than guessed.
"""

import os
import re
import difflib

# --------------------------------------------------------------------------
# 1. IMAGE NAME CANONICALISATION
# --------------------------------------------------------------------------

BENGALI_DIGITS = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')

# typos folded before separator-stripping
TYPO_FOLDS = [
    (re.compile(r'flowcart(?![a-z])'), 'flowchart'),
    (re.compile(r'photo_?graph'), 'photo'),
    (re.compile(r'diagram_?me'), 'diagram'),
    (re.compile(r'photograpp?h'), 'photo'),
]

# an extension accidentally glued to the stem: 'page_198png' -> 'page_198'
GLUED_EXT = re.compile(r'(png|jpe?g|webp)$')


def _strip_glued_extension(stem):
    """'page_198png' -> 'page_198'. Only when something remains in front."""
    m = GLUED_EXT.search(stem)
    if m and m.start() > 0:
        return stem[: m.start()]
    return stem


def looks_like_image(path):
    """True for real images AND for files with a mangled extension.

    Contributors produced 'page_14.01.pngA' (stray trailing character) and
    'page_198png' (missing dot). Requiring a correct final extension silently
    drops those from the index, so accept any name that CONTAINS a known
    extension token.
    """
    return any(tok in os.path.basename(path).lower()
               for tok in ('.png', '.jpg', '.jpeg', '.webp'))


# Visual-type descriptor words. Contributors disagree about whether a filename
# needs one: the sheet says 'Bio_Page_53_photo_3.03(01).png' while the folder
# holds 'Bio_Page_53_3.03 (01).png'. Everything else about those two names is
# identical, so the descriptor is the one token safe to ignore.
DESCRIPTOR_TOKENS = (
    'photo', 'photograph', 'picture', 'diagram', 'flowchart', 'flow chart',
    'formula', 'equation', 'table', 'graph', 'chart', 'circuit', 'map',
    'reaction', 'image', 'figure', 'drawing', 'structure',
)


def _strip_descriptors(stem):
    """Remove whole descriptor words, never a fragment inside one."""
    s = stem
    for tok in DESCRIPTOR_TOKENS:
        s = re.sub(r'(?<![a-z])' + re.escape(tok) + r'(?![a-z])', ' ', s)
    return s


def canonical_image_key(name):
    """Separator-, typo- and digit-insensitive key used ONLY for matching.

    Returns '' for empty input. Never used as a filename.
    """
    raw = str(name or '').strip()
    if not raw:
        return ''
    base = os.path.basename(raw.replace('\\', '/'))
    stem, _ext = os.path.splitext(base)
    # a trailing '.pngA' extension hides the real extension — re-split
    if stem.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
        stem = _strip_glued_extension(stem)
    stem = _strip_glued_extension(stem)
    stem = stem.translate(BENGALI_DIGITS).lower()
    for pat, rep in TYPO_FOLDS:
        stem = pat.sub(rep, stem)
    return re.sub(r'[^a-z0-9]+', '', stem)


def bare_image_key(name):
    """canonical_image_key, then with descriptor words removed.

    'Bio_Page_53_photo_3.03(01).png' and 'Bio_Page_53_3.03 (01).png' both
    yield 'biopage5330301', so a reference that names a visual type can still
    find a file that omits it (and vice versa).
    """
    raw = str(name or '').strip()
    if not raw:
        return ''
    base = os.path.basename(raw.replace('\\', '/'))
    stem, _ext = os.path.splitext(base)
    if stem.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
        stem = _strip_glued_extension(stem)
    stem = _strip_glued_extension(stem)
    stem = stem.translate(BENGALI_DIGITS).lower()
    for pat, rep in TYPO_FOLDS:
        stem = pat.sub(rep, stem)
    stem = _strip_descriptors(stem)
    return re.sub(r'[^a-z0-9]+', '', stem)


def canonical_image_name(name):
    """A tidy, deterministic filename for storing an image.

    Keeps panel letters, lowercases, collapses separators to '_',
    transliterates Bengali digits, strips accidental glued extensions.
    """
    raw = str(name or '').strip()
    if not raw:
        return ''
    base = os.path.basename(raw.replace('\\', '/'))
    stem, ext = os.path.splitext(base)
    if stem.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
        stem = _strip_glued_extension(stem)
        ext = '.' + _strip_glued_extension(stem.lower().rsplit('.', 1)[-1]) \
            if '.' in stem else ext
    stem = stem.translate(BENGALI_DIGITS)
    stem = re.sub(r'\s+', '_', stem.strip())
    stem = re.sub(r'[^A-Za-z0-9_.\-()]+', '', stem)
    stem = re.sub(r'_+', '_', stem).strip('_')
    ext = (ext or '.png').lower()
    if ext not in ('.png', '.jpg', '.jpeg', '.webp'):
        ext = '.png'
    return stem + ext


def resolve_image(ref_name, disk_index, fuzzy_cutoff=0.92, bare_index=None):
    """Find the real file for a reference.

    disk_index:  {canon_key: [abs_path, ...]} for ONE contributor's folder.
    bare_index:  optional {bare_key: [abs_path, ...]}, same folder, built with
                 bare_image_key(). Enables recovery when the reference and the
                 file differ only by a visual-type descriptor word.

    Resolution is deliberately conservative. Three rules matter:

      * PANEL SUFFIXES ARE NEVER FOLDED. 'x_156(a)' and 'x_156(b)' are
        different figures, so a reference to 'x_156' that matches both is
        reported ambiguous rather than guessed.

      * FUZZY TIER MAY NOT CHANGE ANY DIGIT. Otherwise short keys collide
        ('physics_page_46' would match 'physics_page_84' at high similarity)
        and we would silently attach the wrong figure to a question.
        Page-number differences are a human decision, reported via
        suggest_page_neighbour() instead.

      * THE DESCRIPTOR TIER MATCHES ONLY ONE FILE. Two candidates means two
        real figures share that name, so it is a human decision.

    Returns (path_or_None, method, candidates).
      method: 'exact' | 'canon' | 'descriptor' | 'fuzzy' | 'ambiguous'
              | 'missing' | 'blank'
    """
    raw = str(ref_name or '').strip()
    if not raw:
        return None, 'blank', []

    key = canonical_image_key(raw)
    if key in disk_index:
        cands = sorted(disk_index[key])
        return (cands[0], 'canon', cands) if len(cands) == 1 else (None, 'ambiguous', cands)

    # descriptor tier: names identical once 'photo' / 'diagram' / ... is dropped
    if bare_index:
        bkey = bare_image_key(raw)
        if bkey and bkey != key and bkey in bare_index:
            cands = sorted(bare_index[bkey])
            if len(cands) == 1:
                return cands[0], 'descriptor', cands
            return None, 'ambiguous', cands

    # fuzzy tier: single-character typos only — digit sequence must be identical
    digits = re.findall(r'\d+', key)
    if key and len(key) >= 6 and digits:
        close = [k for k in disk_index
                 if re.findall(r'\d+', k) == digits
                 and difflib.SequenceMatcher(None, key, k).ratio() >= fuzzy_cutoff]
        if len(close) == 1:
            cands = sorted(disk_index[close[0]])
            return (cands[0], 'fuzzy', cands) if len(cands) == 1 else (None, 'ambiguous', cands)
        if len(close) > 1:
            allc = sorted({p for k in close for p in disk_index[k]})
            return None, 'ambiguous', allc

    return None, 'missing', []


def suggest_page_neighbour(ref_name, disk_index, window=1):
    """If a ref misses, look for keys identical except one page number
    differing by <= `window`. Returns candidate paths (may be empty)."""
    key = canonical_image_key(ref_name)
    if not key:
        return []
    letters = re.sub(r'\d', '', key)
    nums = re.findall(r'\d+', key)
    if not nums:
        return []
    out = []
    for k, paths in disk_index.items():
        if k == key:
            continue
        kn = re.findall(r'\d+', k)
        if len(kn) != len(nums):
            continue
        if re.sub(r'\d', '', k) != letters:
            continue
        if all(abs(int(a) - int(b)) <= window for a, b in zip(nums, kn)):
            out.extend(paths)
    return sorted(set(out))


# --------------------------------------------------------------------------
# 2. FIELD NORMALISATION
# --------------------------------------------------------------------------

SUBJECT_MAP = {
    'chemistry': 'Chemistry',
    'chem': 'Chemistry',
    'রসায়ন': 'Chemistry',
    'physics': 'Physics',
    'phys': 'Physics',
    'পদার্থবিজ্ঞান': 'Physics',
    'biology': 'Biology',
    'bio': 'Biology',
    'জীববিজ্ঞান': 'Biology',
    'bgs': 'BGS',
    'bangladesh studies': 'BGS',
    'বাংলাদেশ': 'BGS',
}

# The six agreed types.
CANONICAL_VISUAL_TYPES = ('diagram', 'table', 'graph', 'formula', 'map', 'circuit')
# Escape hatches the contributor guide explicitly permits.
ESCAPE_HATCH_TYPES = ('photo', 'flowchart', 'timeline')

# value -> (normalised value, confidence)
#   'exact'  = the raw value was already canonical
#   'alias'  = unambiguous synonym, no judgement needed
#   'guess'  = we chose; recorded in visual_type_auto so it stays auditable
VISUAL_TYPE_MAP = {
    '': (None, 'missing'),

    'diagram': ('diagram', 'exact'),
    'table': ('table', 'exact'),
    'graph': ('graph', 'exact'),
    'formula': ('formula', 'exact'),
    'map': ('map', 'exact'),
    'circuit': ('circuit', 'exact'),

    'photo': ('photo', 'exact'),
    'flowchart': ('flowchart', 'exact'),
    'timeline': ('timeline', 'exact'),

    # aliases
    'ডায়াগ্রাম': ('diagram', 'alias'),
    'ছবি': ('photo', 'alias'),
    'ছক': ('table', 'alias'),
    'সারণি': ('table', 'alias'),
    'গ্রাফ': ('graph', 'exact'),
    'সূত্র': ('formula', 'alias'),
    'মানচিত্র': ('map', 'alias'),
    'সার্কিট': ('circuit', 'alias'),
    'photograph': ('photo', 'alias'),
    'equation': ('formula', 'alias'),
    'plot': ('graph', 'alias'),
    'chart': ('graph', 'alias'),
    'structural formula': ('formula', 'alias'),
    'structuralformula': ('formula', 'alias'),

    # legacy values that are NOT visual types — we guess and flag
    'image': ('diagram', 'guess'),
    'reaction': ('diagram', 'guess'),
    'experiment': ('diagram', 'guess'),
}

GT_LETTERS = ('A', 'B', 'C', 'D')


def normalise_subject(raw):
    s = str(raw or '').strip().lower()
    return SUBJECT_MAP.get(s, str(raw or '').strip() or None)


def normalise_visual_type(raw):
    """-> (value_or_None, confidence)"""
    s = str(raw or '').strip().lower()
    s = re.sub(r'\s+', ' ', s)
    if s in VISUAL_TYPE_MAP:
        return VISUAL_TYPE_MAP[s]
    compact = s.replace(' ', '')
    if compact in VISUAL_TYPE_MAP:
        return VISUAL_TYPE_MAP[compact]
    return None, 'unknown'


def visual_type_group(value):
    """Collapse to the six for analysis; None if unclassified."""
    return value if value in CANONICAL_VISUAL_TYPES else None


def normalise_ground_truth(raw):
    s = str(raw or '').strip().upper()
    return s if s in GT_LETTERS else None


EXCEL_ERRORS = ('#ERROR!', '#REF!', '#VALUE!', '#DIV/0!', '#NAME?', '#N/A',
                '#NULL!', '#NUM!')


def has_excel_artifact(*values):
    for v in values:
        s = str(v or '')
        if any(e in s for e in EXCEL_ERRORS):
            return True
    return False


def duplicate_options(rec):
    """-> list of letters that repeat (case/space-insensitive)."""
    seen, dup = set(), []
    for c in GT_LETTERS:
        k = re.sub(r'\s+', ' ', str(rec.get('option_' + c.lower()) or '')).strip().lower()
        if not k:
            continue
        if k in seen:
            dup.append(c)
        seen.add(k)
    return dup