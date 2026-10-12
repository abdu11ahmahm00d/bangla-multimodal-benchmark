import io
p = 'SPEC.md'
t = io.open(p, encoding='utf-8').read()
i = t.find('## 5. Restate')
j = t.find('## 6. Reference')
assert i > 0 and j > i, 'section 5 bounds not found'
new5 = """## 5. Restate the subset as a question-level sample \u2014 DONE

- [x] Method section in `OCR_RESULTS.md` rewritten: question-level sample (seed 20261005),
  136 questions on 136 distinct figures (verified, one per figure), subject allocation
  mirroring the collection (52/51/30/3), full-dataset sharing rate stated (1,551 over 401,
  mean 3.87, max 20).
- [x] Stratification deviation declared: by `visual_type` with floor of 8; VMMU did not
  stratify. Rare-type oversampling justified by where the finding lives.
- [x] By-visual-type table recomputed on the final subset over Integrated-MM renders, with
  the caption stating it measures whole-page reading, not figure-text alone. Cross-pointer
  to `FORMAT_OCR_COST.md` for the figure-only numbers.
- [x] Verification line updated: 26 of 136, ~23% defects, error as upper bound.
- [x] Mid-execution correction recorded: the proportional re-sample initially collided on
  two figures (picker excluded used questions but not used figures); both re-picked to
  distinct figures of the same type, preserving 136/136. Picker fixed, not just the data.

"""
t = t[:i] + new5 + t[j:]
io.open(p, 'w', encoding='utf-8').write(t)
print('SPEC.md Section 5 marked done')