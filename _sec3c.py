import io
p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()
i = t.find('## 3. Re-anchoring')
j = t.find('## 4. RIBES')
assert i > 0 and j > i, 'section 3 bounds not found'
new3 = """## 3. Re-anchoring the OCR discussion \u2014 DONE

- [x] Headline table now leads with IndicVisionBench-OCR Bengali (Gemma-3 42.15/24.41,
  LLaMA-4 31.52/13.21, GPT-4o 55.51/32.68, 876 images). VMMU's Vietnamese 6.59 retained
  for orientation, marked not-comparable-in-kind.
- [x] Content-difficulty caveat stated in the Headline and abstract-level summary: clean
  document scans vs scattered diagram labels; cross-study CER comparison cannot separate
  content from script without a Vietnamese figure control, which does not exist.
- [x] BanglaVerse's Gemma-3 Bengali weakness cited as independent corroboration of
  cross-script degradation.
- [x] VLM contender table re-anchored: Gemini 27.2 sits between IndicVisionBench Bengali
  and our classical systems, consistent with partial bridging on harder content.
- [ ] Micro-fix outstanding: the Tesseract `same figures` row in the VLM table still
  reflects the n=28 subset; Gemini is now n=29. Re-score on the identical 29 before quoting.

"""
t = t[:i] + new3 + t[j:]
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 3 marked done')