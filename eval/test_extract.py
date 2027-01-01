"""test_extract.py - the extractor is the one piece of the harness that silently
corrupts results if it is wrong, so it gets a real test suite rather than being
eyeballed.

Every case below is a shape a model actually produced or plausibly could. The
negative cases matter most: an extractor that is too generous scores unparseable
prose as a guess, which silently inflates accuracy.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_answer import extract, score

CASES = [
    # --- labelled, Bengali
    ('উত্তর: ক', 'A'), ('উত্তর: খ', 'B'), ('উত্তর: গ', 'C'), ('উত্তর: ঘ', 'D'),
    ('উত্তরঃ ঘ', 'D'),
    ('উত্তর অবশ্যই ঘ কারণ ...', 'D'),
    ('অপশন ক', 'A'),
    # --- labelled, Latin
    ('Answer: B', 'B'), ('answer is (C)', 'C'), ('Ans. C', 'C'),
    ('correct option is (D)', 'D'),
    # --- bare / delimited
    ('ক', 'A'), ('গ', 'C'), ('  খ  ', 'B'), ('(গ)', 'C'), ('D.', 'D'),
    ('B', 'B'),
    # --- indices, both numeral systems
    ('1', 'A'), ('2', 'B'), ('১', 'A'), ('২', 'B'), ('৩', 'C'), ('৪', 'D'),
    # --- Bangla-script Latin letters (T-004 pilot C_BN replies)
    ('{ড}', 'D'), ('{ব}', 'B'),
    # --- markup
    ('\\boxed{B}', 'B'), ('\\textbf{খ}', 'B'),
    # --- double curly braces (the Split-MM prompt's requested format)
    ('{{C}}', 'C'), ('সঠিক উত্তর: {{A}}', 'A'),
    ('প্রশ্নের উত্তর হলো: {{খ}}', 'B'), ('answer is {{ D }}', 'D'),
    ('Pick {{B}}; {{Z}} is only an example', 'B'),
    # --- leading answer then explanation
    ('D, কারণ বক্ষপিঞ্জর সংকুচিত হয়।', 'D'),
    ('B - because the ribcage expands', 'B'),
    ('গ কারণ ফুসফুসে প্রসারণ হয়', 'C'),
    # --- answer declared mid-explanation (model rambles before answering)
    ('\u0989\u09a4\u09cd\u09a4\u09b0 \u09b9\u09b2\u09cb **(C) i, ii \u0993 iii**', 'C'),
    ('\u0986\u09a8\u09c7\u0995 \u0995\u09cd\u09b7\u09c7\u09a4\u09c7\u09b0 \u0989\u09a4\u09cd\u09a4\u09b0 \u09b9\u09b2\u09cb **(C)**', 'C'),
    ('The answer would be D', 'D'),
    # --- MUST NOT extract: prose, quantities, empty
    ('চিত্রটিতে বক্ষপিঞ্জরের সংকোচন দেখানো হয়েছে।', None),
    ('আমি মনে করি উত্তর হবে।', None),
    ('এই চিত্রে ক, খ, গ এবং ঘ চিহ্ন দেখা যাচ্ছে।', None),
    ('৫, ৭ এবং ৯ সংখ্যাগুলো চিত্রে দেখা যাচ্ছে।', None),
    ('চিত্রে ডান পাশে বাম দিক দেখানো হয়েছে।', None),
    ('The answer is 42 because there are 42 protons and 24 electrons', None),
    ('', None), (None, None),
]

def main():
    bad = []
    for text, exp in CASES:
        got, method = extract(text)
        if got != exp:
            bad.append((text, got, exp, method))
    print('extractor: %d/%d cases pass' % (len(CASES) - len(bad), len(CASES)))
    for text, got, exp, method in bad:
        print('  FAIL %-50r got=%-5s exp=%-5s (%s)' % (text[:48], got, exp, method))

    # scoring behaviour: accuracy and extraction rate must stay separable
    r = score([('উত্তর: ক', 'A'), ('উত্তর: গ', 'B'),
               ('চিত্রটিতে কিছু লেখা আছে।', 'C'), ('D', 'D')])
    exp = {'accuracy_all': 50.0, 'extraction_rate': 75.0, 'accuracy_of_extracted': 66.7}
    ok = all(abs(r[k] - v) < 0.1 for k, v in exp.items())
    print('scoring:  %s  acc_all=%.1f extraction=%.1f acc_of_extracted=%.1f (n=%d)'
          % ('ok' if ok else 'FAIL', r['accuracy_all'], r['extraction_rate'],
             r['accuracy_of_extracted'], r['n']))
    if not ok:
        print('  expected %s' % exp)
        bad.append(('scoring', r, exp, ''))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())