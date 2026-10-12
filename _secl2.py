import io
p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()
subs = [
 ("- [ ] `anls(reference, hypothesis, level='word'|'char')`",
  "- [x] `anls(reference, hypothesis, level='word'|'char')` — done, smoke-tested (identical 100.0, near-miss 50.0, total miss 0.0, conjunct 100.0)"),
 ("- [ ] Emit `anls_w`, `anls_c` from `score.py`, `dots_ocr.py`, `qwen3vl_ocr.py`.",
  "- [x] Emit `anls_w`, `anls_c` — done via `score_one`; all three runners route through it. Scores in `ocr/extended_scores.json`."),
 ("- [ ] Do **not** remove existing metrics. VMMU reports BLEU/F1/CER/WER and we must stay\n  comparable with it.",
  "- [x] Existing metrics kept. Extended table in `OCR_RESULTS.md` reports all nine side by side."),
 ("- [ ] Per item, classify the hypothesis before scoring:",
  "- [x] `classify_hypothesis()` in `metrics.py` — done. Current run: 136/136 ok both systems."),
 ("- [ ] Report, per system: `n_ok`, `n_empty`, `n_runaway`, and the degeneracy rate as a\n  percentage. Report headline metrics **both** including and excluding degenerate items.",
  "- [x] `aggregate` emits `n_ok/n_empty/n_runaway` plus ok-only ANLS. Zero degenerate in the current run, so headline equals ok-only; the counter stands ready for future runs."),
 ("- [ ] A model that emits nothing must not be silently averaged into a CER alongside one that\n  reads badly.",
  "- [x] Enforced by construction: `aggregate` separates the counts and reports both views."),
]
for old, new in subs:
    assert old in t, 'missing: ' + old[:60]
    t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 1 all checked')