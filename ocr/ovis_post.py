import re

SUB = {'0':'\u2080','1':'\u2081','2':'\u2082','3':'\u2083','4':'\u2084',
       '5':'\u2085','6':'\u2086','7':'\u2087','8':'\u2088','9':'\u2089',
       '+':'\u208a','-':'\u208b','n':'\u2099','i':'\u1d62',
       '(':'\u208d',')':'\u208e'}
SUP = {'0':'\u2070','1':'\u00b9','2':'\u00b2','3':'\u00b3','4':'\u2074',
       '5':'\u2075','6':'\u2076','7':'\u2077','8':'\u2078','9':'\u2079',
       '+':'\u207a','-':'\u207b','n':'\u207f'}

MACROS = [
    (r'\\rightarrow', '->'), (r'\\to', '->'), (r'\\uparrow', '^'), (r'\\downarrow', 'v'),
    (r'\\times', 'x'), (r'\\cdot', '*'), (r'\\pm', '+/-'), (r'\\approx', '~'),
    (r'\\degree', 'deg'), (r'\\alpha', 'alpha'), (r'\\beta', 'beta'), (r'\\gamma', 'gamma'),
    (r'\\delta', 'delta'), (r'\\theta', 'theta'), (r'\\lambda', 'lambda'),
    (r'\\mu', 'mu'), (r'\\sigma', 'sigma'), (r'\\pi', 'pi'), (r'\\omega', 'omega'),
    (r'\\Delta', 'Delta'), (r'\\sum', 'sum'), (r'\\log', 'log'), (r'\\ln', 'ln'),
    (r'\\sin', 'sin'), (r'\\cos', 'cos'), (r'\\tan', 'tan'),
    (r'\\displaystyle', ''), (r'\\,', ' '), (r'\\;', ' '), (r'\\!', ''), (r'\\\\', ' '),
]

def _unwrap(t, cmd):
    while True:
        m = re.search(r'\\%s\s*\{' % cmd, t)
        if not m:
            return t
        i = m.end()
        depth = 1
        out = []
        while i < len(t) and depth:
            if t[i] == '{':
                depth += 1
            elif t[i] == '}':
                depth -= 1
                if not depth:
                    break
            out.append(t[i])
            i += 1
        t = t[:m.start()] + ''.join(out) + t[i + 1:]

def delatex(t):
    """OvisOCR2 emits LaTeX for everything and no prompt suppresses it.
    Convert to the plain characters the figure prints."""
    if not t:
        return ''
    t = t.replace('$', '')
    for cmd in ('text', 'mathrm', 'mathbf', 'mathit', 'textbf', 'operatorname'):
        t = _unwrap(t, cmd)
    for pat, rep in MACROS:
        t = re.sub(pat + r'(?![A-Za-z])', rep, t)
    t = re.sub(r'_\{([^{}]*)\}', lambda m: ''.join(SUB.get(c, c) for c in m.group(1)), t)
    t = re.sub(r'\^\{([^{}]*)\}', lambda m: ''.join(SUP.get(c, c) for c in m.group(1)), t)
    t = re.sub(r'_\{([^{}]*)\}', lambda m: ''.join(SUB.get(c, c) for c in m.group(1)), t)
    t = re.sub(r'\^([A-Za-z0-9])', lambda m: SUP.get(m.group(1), m.group(1)), t)
    t = re.sub(r'_([A-Za-z0-9])', lambda m: SUB.get(m.group(1), m.group(1)), t)
    t = t.replace('{', '').replace('}', '').replace('\\', '')
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n{2,}', '\n', t)
    return t.strip()


def strihtml(t):
    """OvisOCR2 is a document-layout model: on tables it emits
    <table><tr><td>...</td></tr></table>, on figures markdown headings and
    bbox <img src=...> tags, on formulas LaTeX. Strip all three containers so
    the comparison scores the TEXT the model read, not the markup it wrapped
    it in."""
    if not t:
        return ''
    # cell/row separators -> newlines, then drop every tag
    t = re.sub(r'</\s*(td|th|tr|p|div|li|h[1-6])\s*>', '\n', t, flags=re.I)
    t = re.sub(r'<\s*br\s*/?>', '\n', t, flags=re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = t.replace('&nbsp;', ' ').replace('&amp;', '&')
    t = re.sub(r'^\s*#+\s*', '', t, flags=re.M)      # markdown headings
    return t

def dedupe(t):
    """OvisOCR2 repeats its answer to the token cap. Keep one copy."""
    if not t:
        return ''
    out = []
    for l in (x.strip() for x in t.split('\n')):
        if not l:
            if out and out[-1] != '':
                out.append('')
            continue
        if out and l == out[-1]:
            continue
        out.append(l)
    counts = {}
    for l in out:
        if l:
            counts[l] = counts.get(l, 0) + 1
    if counts and max(counts.values()) >= 3:
        seen = set()
        keep = []
        for l in out:
            if l and counts.get(l, 0) >= 3:
                if l in seen:
                    continue
                seen.add(l)
            keep.append(l)
        out = keep
    # a truncated repeat is a prefix of an EARLIER line: keep the first, drop later
    kept = []
    for l in out:
        if l and any(k and (l.startswith(k) or k.startswith(l)) for k in kept):
            continue
        kept.append(l)
    out = kept
    return re.sub(r'\n{2,}', '\n', '\n'.join(out)).strip()

def clean(t):
    return dedupe(delatex(strihtml(t)))

if __name__ == '__main__':
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    raw = ('$\\text{Mg} + \\text{H}_2\\text{SO}_4 \\rightarrow \\text{MgSO}_4 + \\text{H}_2\\uparrow$\n\n'
           '$\\text{Mg} + \\text{H}_2\\text{SO}_4 \\rightarrow \\text{MgSO}_4 + \\text{H}_2\\uparrow$\n\n'
           '$\\text{Mg} + \\text{H}_2\\text{SO}')
    print('repeat ->', repr(clean(raw)))
    print('ph     ->', repr(clean(r'$\text{pH} = -\log[\text{H}^+]$')))
    from metrics import normalise
    print('norm   ->', repr(normalise(clean(raw))))
    print('ref    ->', repr(normalise('Mg + H2SO4 -> MgSO4 + H2^')))