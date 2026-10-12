import io

p = 'ocr/metrics.py'
t = io.open(p, encoding='utf-8').read()

addition = '''

# ---------------------------------------------------------------- ANLS

ANLS_THRESHOLD = 0.5


def _nls(ref_seq, hyp_seq):
    """Normalised Levenshtein similarity in [0, 1] over any sequence."""
    n = max(len(ref_seq), len(hyp_seq))
    if n == 0:
        return 1.0
    return 1.0 - levenshtein(list(ref_seq), list(hyp_seq)) / n


def anls(reference, hypothesis, level='word'):
    """Average Normalised Levenshtein Similarity (Biten et al. 2019), as a
    percentage. Scores below threshold count as zero, which is what makes ANLS
    harsher than CER on total misses and kinder on near-misses.

    level='word' splits on whitespace and scores word sequences (ANLS-W);
    level='char' scores grapheme clusters (ANLS-C), reusing the same \\X splitter
    as CER so conjuncts count once. Both operate on normalised text.
    """
    ref, hyp = normalise(reference), normalise(hypothesis)
    seq = words if level == 'word' else graphemes
    s = _nls(seq(ref), seq(hyp))
    return (s if s >= ANLS_THRESHOLD else 0.0) * 100.0


# ---------------------------------------------------------------- degeneracy

def classify_hypothesis(hypothesis, max_tokens_hit=False):
    """ok / empty / runaway. A degenerate output is a different outcome from a
    poor reading and must be counted, not averaged in silently.

    empty: nothing emitted (dots.ocr returned completion_tokens=2 on 21/136 with
    a free-form prompt -- a decline, not a failure).
    runaway: repetition to the length cap (IndicVisionBench reports this for
    LLaMA-4; it inflates means if left inside).
    """
    h = (hypothesis or '').strip()
    if not h:
        return 'empty'
    w = h.split()
    if max_tokens_hit and len(w) > 50:
        # cheap repetition test: any 5-gram occurring 6+ times
        seen = {}
        for i in range(len(w) - 4):
            g = ' '.join(w[i:i + 5])
            seen[g] = seen.get(g, 0) + 1
            if seen[g] >= 6:
                return 'runaway'
    return 'ok'

'''

anchor = '\n\ndef score_one(reference, hypothesis):'
assert anchor in t, 'score_one anchor not found'
t = t.replace(anchor, addition + '\ndef score_one(reference, hypothesis):')

old_score = """    return {
        'bleu': bleu(ref, hyp),
        'f1': token_f1(ref, hyp),
        'cer': cer_bag(ref, hyp),
        'cer_seq': cer(ref, hyp),
        'wer': wer(ref, hyp),
        'ref_words': len(words(ref)),
        'hyp_words': len(words(hyp)),
        'ref_graphemes': len(graphemes(ref)),
    }"""
new_score = """    return {
        'bleu': bleu(ref, hyp),
        'f1': token_f1(ref, hyp),
        'cer': cer_bag(ref, hyp),
        'cer_seq': cer(ref, hyp),
        'wer': wer(ref, hyp),
        'anls_w': anls(ref, hyp, 'word'),
        'anls_c': anls(ref, hyp, 'char'),
        'degen': classify_hypothesis(hyp),
        'ref_words': len(words(ref)),
        'hyp_words': len(words(hyp)),
        'ref_graphemes': len(graphemes(ref)),
    }"""
assert old_score in t, 'score_one body not found'
t = t.replace(old_score, new_score)

old_agg = """    return {
        'n': n,
        'bleu': sum(s['bleu'] for s in scores) / n,
        'f1': sum(s['f1'] for s in scores) / n,
        'cer': sum(s['cer'] for s in scores) / n,
        'cer_seq': sum(s['cer_seq'] for s in scores) / n,
        'wer': sum(s['wer'] for s in scores) / n,
    }"""
new_agg = """    from collections import Counter as _C
    dg = _C(s.get('degen', 'ok') for s in scores)
    ok = [s for s in scores if s.get('degen', 'ok') == 'ok'] or scores
    return {
        'n': n,
        'n_ok': len(ok),
        'n_empty': dg.get('empty', 0),
        'n_runaway': dg.get('runaway', 0),
        'bleu': sum(s['bleu'] for s in scores) / n,
        'f1': sum(s['f1'] for s in scores) / n,
        'cer': sum(s['cer'] for s in scores) / n,
        'cer_seq': sum(s['cer_seq'] for s in scores) / n,
        'wer': sum(s['wer'] for s in scores) / n,
        'anls_w': sum(s['anls_w'] for s in scores) / n,
        'anls_c': sum(s['anls_c'] for s in scores) / n,
        'anls_w_ok': sum(s['anls_w'] for s in ok) / len(ok),
        'anls_c_ok': sum(s['anls_c'] for s in ok) / len(ok),
    }"""
assert old_agg in t, 'aggregate body not found'
t = t.replace(old_agg, new_agg)
io.open(p, 'w', encoding='utf-8').write(t)
print('metrics.py extended')