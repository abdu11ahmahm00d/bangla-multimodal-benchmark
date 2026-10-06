# Format-level OCR cost: measuring VMMU's mechanism without a VLM

**Date:** 2026-10-06
**Corpus:** 136 figures from the OCR subset, Tesseract 5.5, `ben+eng`, PSM 11
**Scripts:** `format_ocr_cost.py`, `check_scale_confound.py`, `controlled_b_vs_d.py`

---

## Why this experiment exists

VMMU attributes its ~6-point gap between Split-MM and Integrated-MM to layout
interference: when the question text and the figure live in the same image, the
model must OCR its own question and the reading gets worse. That claim is
normally tested with a VLM.

It does not need one. We know exactly what text we rendered, so we can ask a
deterministic OCR engine how much of it survives the round trip through pixels.
No model, no sampling noise, no confound from model capability.

---

## 1. The structural advantage of Split-MM

| Format | question text | recovered by Tesseract |
|---|---|---|
| **C** Split-MM | passed as **text** | **100% by construction** |
| **B** Text-in-image-MM | rendered as pixels | **79.4%** |
| **D** Integrated-MM | rendered as pixels | **78.5%** |

Split-MM hands the model a perfect copy of the question. B and D make it read
one, and a classical engine recovers roughly four fifths of it.

**About a fifth of the question is lost before any reasoning begins** — in Bangla,
which is the harder script, closer to a quarter. Figure text fares much worse
either way (~34%), consistent with the main OCR experiment.

---

## 2. Layout interference, controlled

The first pass at this was confounded and I nearly reported it.

Formats B and D embedded the figure at **different widths** — 760px container in
B, 920px in D. **107 of 136 figures were upscaled**, median 1.68x in B and 2.03x
in D. So the raw B-vs-D gap of +3.77 points mixed layout with resolution, and
"B beats C on figure recall" was purely a resolution artefact.

`controlled_b_vs_d.py` re-renders both arms with the figure pinned to **760px**.
Same source pixels, same rendered size, same font. Only the layout differs:

- **B** — text block at full width, figure centred below
- **D** — figure floated right at identical size, text wrapping around it

### Result

| metric | B | D | B − D |
|---|---|---|---|
| question + option words | 61.35% | 59.03% | **+2.32** |
| figure words only | 34.96% | 33.60% | **+1.36** |
| question + options, **Bangla only** | 73.12% | 69.55% | **+3.57** |

B better on **76** items, D better on **31**, identical on **29**.

### The finding

Interleaving costs **2.3 points of total text recovery**, and the cost is
**largest on Bangla (+3.57)**. That is the mechanism VMMU proposes, observed
directly: layout interference hurts most exactly where reading was already
hardest, so the penalty compounds rather than cancels.

Note the direction of the earlier confound. D had *more* pixels and still read
worse; pinning both to equal size *reduced* the measured gap from +3.77 to
+2.32. The resolution advantage D held was masking part of the effect, not
creating it.

By visual type: `flowchart` +6.11, `photo` +4.45, `formula` +2.78,
`diagram` +2.48, `table` +1.24, `circuit` +1.54. `graph` is the lone reversal
at −2.22, on 6 items — not a signal.

---

## 3. What this does and does not establish

**Establishes.** The OCR-burden mechanism behind the format gap is real,
measurable without a VLM, and worse in Bangla than in Latin. Any model
evaluated on B or D starts ~20–25% down on reading its own question, and ~2.3
further points down for the interleaved layout specifically.

**Does not establish.** How much of that a VLM actually suffers. VLMs differ
enormously in OCR ability, and VMMU's central finding is that good ones lose
almost nothing to this burden. A model could recover the whole 2.3 points, or
all 20%. **The VLM run is still required**, and this experiment predicts its
*direction*, not its magnitude.

**Also not established.** That 760px is a neutral choice. B and D are internally
consistent now, but a wider page would give both more room and probably narrow
the gap. The result is a property of the layout at a fixed width, not a constant.

---

## Reproducing

```
python ocr/format_ocr_cost.py        # per-format recovery, 227s
python ocr/check_scale_confound.py   # the scale audit that caught the confound
python ocr/controlled_b_vs_d.py      # controlled B vs D, 93s render + OCR
```

Outputs: `format_ocr_cost.json`, `format_ocr_cost_summary.json`,
`controlled_b_vs_d.json`, `controlled/`.

**If you change the figure width in `build_formats.py`, re-run all three.** The
container width is a confound, not a cosmetic setting.