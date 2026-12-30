# FORMAT_AUDIT_EN — T-001 parity

Date: 2026-12-30. Deterministic renders only, no model calls. English arm
(136 items), same figure crops as the Bangla arm.

## Gate results

From `py -X utf8 formats_en/verify_formats_en.py` (exit 0, OVERALL PASS):

| Check | Result | Detail |
|---|---|---|
| (a) B has no figure | PASS | 136 ids, 0 with B height != text-only height |
| (b) D native figure width | PASS | 136 ids checked, 136 D files, min(rendered/source) = 1.0000, 0 under, no exemption list |
| (c) no answer key in format files | PASS | 0 files contain answer-key string |
| (d) Latin A/B/C/D labels only | PASS | A Bengali labels = 0, A missing Latin labels = 0, EN prompt bad = 0 |

## Render counts

From `formats_en/REBUILD_T001_EN.json`:

- total: 136
- done: 136
- done_counts: A = 136, B = 136, D = 136
- widened: 15
- manifest rows: 136

## Median PNG size per format

| Format | Files | Median size | Total |
|---|---|---|---|
| `integrated_mm/` (D) | 136 | 73.3 KB (73301 bytes) | 12.0 MB |
| `text_in_image_mm/` (B) | 136 | 9.5 KB (9538 bytes) | 1.3 MB |
| `text_only/` (A, `.txt`) | 136 | 0.2 KB (182 bytes) | 0.03 MB |

## Widened D figures

Count: **15** ids with source width > 936px (content column). Recorded in
`formats_en/D_native_width_widened_en.json` as `{id, source_width, page_width}`.

| id | source_width | page_width |
|---|---|---|
| CHEM_0bda6403 | 959 | 1283 |
| CHEM_11e9ec41 | 1130 | 1454 |
| CHEM_14c46ff5 | 1056 | 1380 |
| CHEM_33f182f5 | 956 | 1280 |
| CHEM_356a178a | 1002 | 1326 |
| CHEM_483a4d8c | 1134 | 1458 |
| CHEM_62cc9bc6 | 1220 | 1544 |
| CHEM_6a5d6bb9 | 970 | 1294 |
| CHEM_86e0e8cb | 1170 | 1494 |
| CHEM_8afa4e56 | 1053 | 1377 |
| CHEM_ad691ad1 | 1051 | 1375 |
| CHEM_bfec3331 | 1134 | 1458 |
| CHEM_ce1f3d94 | 942 | 1266 |
| CHEM_df74a6c0 | 958 | 1282 |
| CHEM_ea3a9b72 | 1006 | 1330 |

## Exact commands used

```
rm -f formats_en/text_in_image_mm/*.png formats_en/integrated_mm/*.png
py -X utf8 formats_en/build_formats_en.py
py -X utf8 formats_en/verify_formats_en.py
```