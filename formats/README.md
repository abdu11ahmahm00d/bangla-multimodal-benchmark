# The four question representations

VMMU tests one question four ways. The experiment is diagnostic: it separates
reading the text, understanding the figure, and handling the two interleaved
in a single image.

| | Format | What the model receives | Files |
|---|---|---|---|
| **A** | Text-only | question + options as plain text, no image | `text_only/{id}.txt` |
| **B** | Text-in-image-MM | question + options as pixels only, **no figure** | `text_in_image_mm/{id}.png` |
| **C** | Split-MM | question as text, figure as a **separate file** | `pipeline/out/master.json` + the source image |
| **D** | Integrated-MM | question text **wrapping around** the figure in one image, figure at **native source pixel width** | `integrated_mm/{id}.png` |

All four cover the same **1,551** records. Split-MM is what we store; this
directory holds A, B and D.

## The difference between B and D is layout alone

Same question, same figure, same font, same pixels — only the arrangement
changes. B is strictly sequential. D floats the figure right and lets the
question flow around it. That is the entire variable, and it is what VMMU
attributes its ~6-point gap to.

Verified on `BIO_2ef4bf6b`, longest question in the set:

- **B** — question spans the full width, options below, figure centred beneath
- **D** — figure at top-right, question wrapping around its left edge line by line

## Three things the earlier prototype got wrong

1. **B and D were near-identical.** The prototype rendered text above the
   figure for both, so the format contrast measured nothing. D now genuinely
   interleaves.
2. **The answer key was printed into the text-only file** as
   `সঠিক উত্তর: B`. A benchmark that hands the model its own label is not a
   benchmark. No format contains the answer; `verify_formats.py` asserts it.
3. **Options were coloured by letter** (A red, B green, C blue). Meaningless to
   a reader, a gift to a vision model. Everything is black.

## Options render as ক/খ/গ/ঘ

That is what the source textbook uses, and the evaluation prompt asks for
ক/খ/গ/ঘ or A/B/C/D. `ground_truth` stays A–D internally; `manifest.json`
carries both (`ground_truth`, `ground_truth_bn`) so the extractor has an
unambiguous anchor either way.

## Rendering

Chromium via Playwright. **Do not port this to PIL.** Bengali needs real
OpenType shaping — `ক্ষ` is one grapheme spanning three codepoints — and PIL
and matplotlib emit codepoints, so conjuncts render as separate boxes. The
first attempt produced exactly that. Chromium has HarfBuzz built in.

The bundled HyperFrames Chromium is used in preference to downloading
Playwright's own build (~150 MB on a disk with 7 GB free). `launch()` falls
back to Edge.

Fonts: `NotoSans-Regular.ttf` first, then `NotoSansBengali-Regular.ttf`. The
Bengali face carries no Latin and the Latin face no Bengali, so the browser
resolves per glyph and the order matters.

## Running it

```
python formats/build_formats.py            # all 1,551, ~5.5 min
FORMATS_LIMIT=8 python formats/build_formats.py   # smoke test
python formats/verify_formats.py           # leak check + interleave geometry
```

Resumable: existing files are skipped, and the manifest checkpoints every 100.

## Output

| Path | Files | Size | Tracked |
|---|---|---|---|
| `integrated_mm/` | 1,551 | 133.1 MB | no — reproducible |
| `text_in_image_mm/` | 1,551 | 16.5 MB | no — reproducible |
| `text_only/` | 1,551 | 0.6 MB | yes |
| `manifest.json` | — | 0.8 MB | yes |

`manifest.json` is the join key. One row per record:

```json
{
  "id": "BIO_2ef4bf6b",
  "subject": "Biology", "visual_type": "diagram", "who": "Nuha",
  "sheet": "Chapter 09", "row": 7,
  "ground_truth": "B", "ground_truth_bn": "খ",
  "image_source": "C:\\...\\Bio_Page_193_diagram_9.02.png",
  "integrated_mm": "formats/integrated_mm/BIO_2ef4bf6b.png",
  "text_in_image_mm": "formats/text_in_image_mm/BIO_2ef4bf6b.png",
  "text_only": "formats/text_only/BIO_2ef4bf6b.txt"
}
```

## T-001 rebuild

All 1,551 records rebuilt after the T-001 format fixes (B has no figure; D uses
native figure width).

| Format | Files | Median PNG size |
|---|---|---|
| A `text_only/` | 1,551 `.txt` (kept, labels were already ক/খ/গ/ঘ) | 0.3 KB (text file) |
| B `text_in_image_mm/` | 1,551 PNG | 10.2 KB |
| D `integrated_mm/` | 1,551 PNG | 73.1 KB |

D widened list: **175** figures are wider than the 936px content column. They
are not resized: the page width is widened to `source_width + 64 + 260` so the
figure keeps its native width and a 260px text column still wraps beside it.
The ids and page widths are recorded in `D_native_width_widened.json`. All four
gate checks in `verify_formats.py` pass, and `check_native_width.py` reports
min(rendered/source) = 1.0000 over all 1,551 ids.

## Before evaluating

The answer-key distribution is skewed and this is the obvious thing a model
will exploit: **A 30.2 / B 36.4 / C 22.6 / D 10.8** against 25% each if even.
Run raw first, then rebalanced, and report both — the delta is itself a
finding.