"""extract_answer.py - parse a model's answer to a Bangla 4-option MCQ.

The accuracy number is meaningless without the extraction rate beside it. A
model that emits prose, or wraps its letter in LaTeX, or answers in English
when asked in Bangla, scores the same as one that guesses wrong -- but for a
completely different reason, and only one of those is a reasoning failure.
VMMU reports BLEU/F1/CER/WER for OCR and accuracy for VQA; it never reports
what fraction of its responses could be parsed at all.

We report both, always.

Accepted answer forms
  Bengali letters   ক খ গ ঘ        (the convention in the source textbooks)
  Latin letters     A B C D
  Bangla-script Latin letters  ব (B) and ড (D), as the model wrote them
                    in the T-004 pilot (e.g. "{ব}" for the letter B)
  Bengali digits    ১ ২ ৩ ৪
  Latin digits      1 2 3 4
Optionally wrapped in brackets, LaTeX, or a trailing period.

Deliberately NOT accepted: a bare letter appearing anywhere in prose, or a
number that is part of a quantity. Those are guesses dressed as extractions.
"""
import re

BN_LETTER = {'ক': 'A', 'খ': 'B', 'গ': 'C', 'ঘ': 'D',
             'কা': 'A', 'খা': 'B', 'গা': 'C', 'ঘা': 'D',
             'ব': 'B', 'ড': 'D'}
DIGIT = {'১': '1', '২': '2', '৩': '3', '৪': '4',
         '১ম': '1', '২য়': '2', '৩য়': '3', '৪র্থ': '4'}
OPT = 'ABCD'

# Highest-trust patterns first. A labelled answer ("উত্তর: গ") beats a bare
# letter, because a bare letter in a long explanation is usually incidental.
_PATTERNS = [
    # double curly braces: the format the Split-MM prompt asks for ({{C}})
    (r'\{\{\s*([ক-হ1-4ABCD])\s*\}\}', 100),
    # explicit label, then the answer
    (r'(?:উত্তর|উত্তরঃ|উত্তর\s*:|উত্তর\s*[-:]\s*|উত্তর\s*হলো|উত্তর\s*হল)\s*[ঃ:\-]?\s*'
     r'[\(\[\{{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}}>]?\s*[\.\,\:\s]?$', 100),
    (r'(?:answer|ans|option|choice|correct)\s*(?:is)?\s*[:\-]?\s*'
     r'[\(\[\{{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}}>]?\s*[\.\,\:\s]?$', 100),
    # labelled answer with a little prose before the letter:
    # "উত্তর অবশ্যই ঘ কারণ ..." -- the label makes it safe to look a short way
    # ahead, but the window is bounded so prose containing letters is not scraped
    (r'(?:উত্তর|answer|ans)\s*(?:ঃ|:)?\s*(?:অবশ্যই|অবশ্যইই|স্পষ্টত|স্পষ্টভাবে|'
     r'definitely|certainly|clearly|is|হবে)?\s*([ক-হ১-৪ABCD1-4])', 85),
    # "Option B", "Choice (C)"
    (r'(?:option|choice|ans)\s*[:\-]?\s*[\(\[\{{<]?\s*([ক-হ1-4ABCD])\s*[\)\]\}}>]?\b', 90),
    # leading answer then explanation: "D, কারণ ..." / "B - because ..."
    (r'^\s*[\(\[\{<?]?\s*([\u0995-\u09ea১-৪ABCD1-4])\s*[\)\]\}>]?'
     r'(?:\s*[,،\-–—:]\s+|\s+(?:কারণ|কারন|কেন|বলে|যেহেতু|because|since|as)\s)\S', 75),
    # an answer declared mid-explanation: "উত্তর হল\u09cb (C)", "answer is C"
    (r'(?:\u0989\u09a4\u09cd\u09a4\u09b0\s*(?:\u09b9\u09b2\u09cb|\u09b9\u09af\u09bc\u09c7|\u09b0\u09c7|\u09ac\u09c2\u09a4\u09cd\u09a4\u09bf\u09a4\u09be\u0981)|'
     r'answer\s*(?:is|would\s+be|:))\s*[\*\s]*[\(\[]?\s*([\u0995-\u09ea\u09f1-\u09f4ABCD1-4])', 80),
    # a line that is only the answer
    (r'^\s*[\(\[\{{<]?\s*([ক-হ1-4ABCD১-৪])\s*[\)\]\}}>]?\s*[\.\,\:\*।…]*\s*$', 80),
    # bracketed anywhere near the end
    (r'[\(\[\{{<]\s*([ক-হ1-4ABCD])\s*[\)\]\}}>]\s*[\.\,\:\*]*\s*$', 70),
    # LaTeX \textbf{B} / \boxed{B}
    (r'\\(?:text(?:bf|bf|it|rm)?|boxed|mathrm)\s*\{\s*([ABCDক-হ1-4])\s*\}', 70),
    # bare Latin letter at the very end of a short reply
    (r'(?:^|\s)([ABCD])\s*[\.\,\:\*।…]*\s*$', 55),
    # bare Bengali letter at the very end
    (r'(?:^|\s)([কখগঘ])\s*[\.\,\:\*।…\s]*$', 55),
    # trailing Latin digit (option indices 1-4)
    (r'(?:^|\s)([১-৪1-4])\s*[\.\,\:\*।…]*\s*$', 45),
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
    """A response made only of digits and separators is a quantity, not an answer."""
    stripped = re.sub(r'[\s\.,:\-–—।]', '', s)
    return bool(stripped) and stripped.isdigit()


def _digit_bonded(s, m):
    """True when the matched option token sits inside a multi-digit number.

    Guards the whole pattern table rather than each pattern individually: the
    same rule applies everywhere, so it belongs in one place where the
    surrounding text is visible. Without it, "The answer is 42" extracts D.
    """
    if m.re.groups < 1:
        return False
    i, j = m.span(1)
    before = s[i - 1] if i > 0 else ''
    after = s[j] if j < len(s) else ''
    return (before.isdigit() or after.isdigit())


def extract(text):
    """Return (answer|None, method|None). Never guesses from prose."""
    if text is None:
        return None, None
    s = str(text).strip()
    if not s:
        return None, None

    # Prefer the LAST labelled answer: models often restate then commit.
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

    # Conservative fallback: a response that is a single token.
    toks = re.findall(r'[ক-হABCD1-4১-৪]', s)
    if len(re.sub(r'[^ক-হABCD1-4১-৪a-zA-Z]', '', s)) <= 2 and toks and not _all_digits(s):
        a = _canon(toks[-1])
        if a:
            return a, 'single-token'
    return None, None


def score(records):
    """records: list of (pred_text, gold). Returns a dict of metrics.

    Accuracy is over ALL items. Extraction rate is separate, so an
    unparseable answer is visible as a failure of the format, not silently
    folded into a wrong guess.
    """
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