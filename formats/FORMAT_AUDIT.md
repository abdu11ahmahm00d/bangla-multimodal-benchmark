# FORMAT_AUDIT — T-001

Date: 2026-12-29. Deterministic renders only, no model calls.

## Gate results (item 3)

From `py -X utf8 formats/verify_formats.py` (exit 0, OVERALL PASS):

| Check | Result | Detail |
|---|---|---|
| (a) B has no figure | PASS | 1551 ids, 0 with B height != text-only height |
| (b) D native figure width | PASS | 1551 ids checked, 1551 D files, min(rendered/source) = 1.0000, 0 under, no exemption list |
| (c) Bengali option labels only | PASS | A Latin labels = 0, A missing ক/খ/গ/ঘ = 0, C prompt Latin labels = 0 |
| (d) no answer key in format files | PASS | 0 files contain the answer-key string |

From `py -X utf8 formats/check_native_width.py` (exit 0):

```
ids checked: 1551  widened: 175  min(rendered/source): 1.0000
PASS
```

## Render counts (item 4 + widened re-render)

From `formats/REBUILD_T001.json`:

- total: 1551
- done: 1551
- done_counts: A = 1551, B = 1551, D = 1551
- widened: 175
- s_per_item: 0.036 (this run only re-rendered the 175 widened D images)
- eta_min: 0.0

Manifest rows: 1551 (all 1551 rows have a non-null `integrated_mm` path).

## Median PNG size per format

| Format | Files | Median size | Total |
|---|---|---|---|
| `integrated_mm/` (D) | 1551 | 73.1 KB | 133.1 MB |
| `text_in_image_mm/` (B) | 1551 | 10.2 KB (10438 bytes) | 16.5 MB |
| `text_only/` (A, `.txt`) | 1551 | 0.3 KB (341 bytes) | 0.6 MB |

## Widened D figures

Count: **175** ids with source width > 936px (content column). They are not
resized and not blocked: the page is widened to `source_width + 64 + 260`
(64 = 32px body padding both sides, 260 = minimum text column). Recorded in
`formats/D_native_width_widened.json` as `{id, source_width, page_width}`.
Only these 175 ids were re-rendered; the other 1,376 D images were left
unchanged.

Page widths used (27 source widths, 27 page widths):

| source_width | page_width | count |
|---|---|---|
| 942 | 1266 | 7 |
| 946 | 1270 | 6 |
| 949 | 1273 | 3 |
| 956 | 1280 | 5 |
| 958 | 1282 | 10 |
| 959 | 1283 | 3 |
| 970 | 1294 | 3 |
| 985 | 1309 | 6 |
| 994 | 1318 | 5 |
| 1002 | 1326 | 5 |
| 1006 | 1330 | 10 |
| 1032 | 1356 | 3 |
| 1051 | 1375 | 5 |
| 1053 | 1377 | 5 |
| 1056 | 1380 | 10 |
| 1060 | 1384 | 4 |
| 1074 | 1398 | 5 |
| 1088 | 1412 | 5 |
| 1104 | 1428 | 2 |
| 1130 | 1454 | 5 |
| 1134 | 1458 | 15 |
| 1155 | 1479 | 5 |
| 1170 | 1494 | 10 |
| 1216 | 1540 | 7 |
| 1220 | 1544 | 20 |
| 1284 | 1608 | 7 |
| 1770 | 2094 | 4 |

Ids are in `formats/D_native_width_widened.json`.

## Exact commands used

```
# item 1/2 smoke test in a scratch dir (inside the repo)
FORMATS_LIMIT=3 FORMATS_OUT='C:\Users\YourName\Documents\3rd_paper\formats\_scratch_check' py -X utf8 formats/build_formats.py

# item 4: delete old PNGs, keep text_only, rebuild all 1,551
rm -f formats/text_in_image_mm/*.png formats/integrated_mm/*.png
py -X utf8 formats/build_formats.py

# widened D re-render: existing files are skipped, so only the 175 widened ids render
py -X utf8 formats/build_formats.py

# item 3 / item 2 verification
py -X utf8 formats/verify_formats.py
py -X utf8 formats/check_native_width.py
```
