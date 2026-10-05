"""
metrics.py — Bangla-aware OCR scoring.

Why not plain character CER: Bengali encodes conjuncts as multiple codepoints,
so a single visually-identical grapheme can be 2-3 codepoints. Counting
codepoints would charge a system for writing the same conjunct a different way.
Everything here therefore operates on regex \\X grapheme clusters, not codepoints.
"""
import re
import unicodedata
from collections import Counter

import regex
from sacrebleu.metrics import BLEU

# ---------------------------------------------------------------- normalisation

BENGALI_DIGITS = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')

# Unicode sub/superscript codepoints are a FONT CHOICE, not a reading difference.
# "SO4^2-" and "SO42-" render the same glyphs; charging a system for picking a
# different encoding would measure typesetting, not recognition.
SUPERSCRIPT = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿᵐ',
                            '0123456789+-=()nm')
SUBSCRIPT = str.maketrans('₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ',
                          '0123456789+-=()aeoxhklmnpst')

# Characters that are OCR artefacts rather than content.
# ZWJ (U+200D) is deliberately KEPT: it is semantically load-bearing in Bengali
# conjuncts, and dropping it would merge clusters that are genuinely different.
DROP = {
    '\u200b': '',   # ZERO WIDTH SPACE
    '\u200c': '',   # ZERO WIDTH NON-JOINER
    '\ufeff': '',   # BOM / ZWNBSP
    '\u00ad': '',   # SOFT HYPHEN
    '\u00a0': ' ',  # NO-BREAK SPACE
}

# Decomposed forms that NFC does not compose, mapped to the composed equivalent.
NUKTA = {
    '\u09dc': '\u09a1\u09bc',  # ড় (nukta form) -> ড়
    '\u09dd': '\u09a2\u09bc',  # ঢ় -> ঢ়
    '\u09df': '\u09af\u09bc',  # য় -> য়
}


def normalise(text):
    """Canonical form applied identically to reference and hypothesis.

    Bangla digits are folded to ASCII on purpose: a system that reads ৩ but
    emits 3 has not made a reading error, and leaving it in would measure the
    font rather than the recogniser.
    """
    if not text:
        return ''
    t = unicodedata.normalize('NFC', text)
    for k, v in NUKTA.items():
        t = t.replace(k, v)
    for k, v in DROP.items():
        t = t.replace(k, v)
    t = t.translate(BENGALI_DIGITS)
    t = t.translate(SUPERSCRIPT).translate(SUBSCRIPT)
    t = t.replace('—', '-').replace('–', '-').replace('−', '-')
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n{2,}', '\n', t)
    return t.strip()


def graphemes(text):
    return regex.findall(r'\X', text)


def words(text):
    return text.split()


# ---------------------------------------------------------------- edit distance

def levenshtein(a, b):
    """Plain Levenshtein over arbitrary hashable sequences."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(reference, hypothesis):
    """Grapheme-level character error rate, as a percentage. ORDER-SENSITIVE."""
    ref, hyp = graphemes(reference), graphemes(hypothesis)
    if not ref:
        return 0.0 if not hyp else 100.0
    return levenshtein(ref, hyp) / len(ref) * 100.0


def cer_bag(reference, hypothesis):
    """Order-insensitive CER: 100 * (1 - multiset overlap / reference size).

    This is the correct primary measure for figures made of scattered labels.
    There is no true reading order across a diagram, so charging a system for
    emitting the same glyphs in a different sequence measures the layout, not
    the recognition. Sequence CER is kept alongside for reference.
    """
    ref, hyp = Counter(graphemes(reference)), Counter(graphemes(hypothesis))
    if not ref:
        return 0.0 if not hyp else 100.0
    overlap = sum((ref & hyp).values())
    return (1 - overlap / sum(ref.values())) * 100.0


def wer(reference, hypothesis):
    """Word-level error rate, as a percentage."""
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        return 0.0 if not hyp else 100.0
    return levenshtein(ref, hyp) / len(ref) * 100.0


def token_f1(reference, hypothesis):
    """Bag-of-words F1 with multiset matching (each reference word once)."""
    ref, hyp = Counter(words(reference)), Counter(words(hypothesis))
    if not ref and not hyp:
        return 100.0
    if not ref or not hyp:
        return 0.0
    overlap = sum((ref & hyp).values())
    if overlap == 0:
        return 0.0
    prec = overlap / sum(hyp.values())
    rec = overlap / sum(ref.values())
    return 2 * prec * rec / (prec + rec) * 100.0


_BLEU = BLEU(effective_order=True)


def bleu(reference, hypothesis):
    """Corpus BLEU against a single reference."""
    ref, hyp = normalise(reference), normalise(hypothesis)
    if not ref:
        return 0.0
    try:
        return _BLEU.corpus_score([hyp], [[ref]]).score
    except Exception:
        return 0.0


def score_one(reference, hypothesis):
    ref, hyp = normalise(reference), normalise(hypothesis)
    return {
        'bleu': bleu(ref, hyp),
        'f1': token_f1(ref, hyp),
        'cer': cer_bag(ref, hyp),
        'cer_seq': cer(ref, hyp),
        'wer': wer(ref, hyp),
        'ref_words': len(words(ref)),
        'hyp_words': len(words(hyp)),
        'ref_graphemes': len(graphemes(ref)),
    }


def aggregate(scores):
    n = len(scores)
    if not n:
        return {}
    return {
        'n': n,
        'bleu': sum(s['bleu'] for s in scores) / n,
        'f1': sum(s['f1'] for s in scores) / n,
        'cer': sum(s['cer'] for s in scores) / n,
        'cer_seq': sum(s['cer_seq'] for s in scores) / n,
        'wer': sum(s['wer'] for s in scores) / n,
    }