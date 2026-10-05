# Bangla dataset pipeline

Turns the raw contributor submissions into one trustworthy master dataset.
Re-runnable. New submissions drop in and get appended without disturbing
existing rows.

## Run it

```powershell
python pipeline\merge.py
```

That is the whole workflow. It prints a report and rewrites everything in
`pipeline/out/`.

## What it reads

`collected bangla data/<person>/` — one folder per contributor, each holding
an `.xlsx` of questions and an `images/` (or `image/`) folder. Nested chapter
subfolders are fine.

## What it writes

| File | What it is |
|---|---|
| `out/master.json` | **The dataset.** Only rows that pass every check. |
| `out/quarantine.json` | Rows held back, with the reason and full provenance. Nothing is deleted. |
| `out/FIXES_NEEDED.md` | What to send each contributor: exact file, sheet, row, and why. |
| `out/registry.json` | Idempotency ledger — which submissions have been seen, and their content hash. |
| `out/image_alias_map.json` | References that only matched after name folding, split into genuine spelling fixes and cosmetic ones. |
| `out/cross_contributor_duplicates.json` | Same question submitted by two people. Reported, never collapsed. |
| `out/question_text_reuse.json` | One question template applied to many figures. |
| `out/artifacts.json` | Empty spreadsheet rows (not data). Just delete them. |
| `out/manual_suspects.json` | Rows quarantined by the hand-written SUSPECTS list in `merge.py`. |

## Adding new data

Drop the new folder into `collected bangla data/` and run the command again.
IDs are content hashes, so existing rows keep their `id` forever. `seq` is a
display order only and will renumber.

## Design rules

**IDs are content hashes, not counters.** `CHEM_a3f9c1e2` is derived from
subject + question + options + image key. This is the whole growth story —
a counter would renumber everything on every ingest.

**Rows are quarantined, never silently fixed.** If a row is broken it leaves
`master.json` with a reason attached. `quarantine.json` keeps every field, so
a corrected resubmission can be diffed against it.

**Every normalisation records its confidence.** `visual_type_conf` is
`exact`, `alias`, `confirmed`, `guess` or `unknown`. Anything `guess` also sets
`visual_type_auto = true`. 334 rows are currently auto-mapped and want an
author's eye; `confirmed` means a person looked at the figure and settled it.

**Image resolution refuses to guess.** Three hard rules:

- Panel suffixes are never folded. `Chem_pg_156(a).png` and
  `Chem_pg_156(b).png` are different figures, so a reference to
  `Chem_pg_156.png` matching both is reported **ambiguous**, not resolved.
- The fuzzy tier may not change any digit. Otherwise short keys collide
  (`physics_page_46` matches `physics_page_84`) and the wrong figure gets
  silently attached to a question.
- The descriptor tier accepts only a **unique** candidate. Two files sharing
  the name once `photo` / `diagram` / `flowchart` is dropped means two real
  figures, so it stays ambiguous.

Resolution order: exact path → canonical key → descriptor-stripped key →
fuzzy → page-neighbour suggestion. The first three are safe; the last two are
reported, never applied.

Page-number differences are listed under "Page-neighbour guesses — DO NOT
auto-apply" for a human.

## Checks

```powershell
python pipeline\verify.py
```

Proves: re-running produces a byte-identical master, every `img` path exists
on disk, no duplicate ids, `seq` is contiguous, and
`clean + quarantined == rows with a question` (no silent data loss).

## Quarantine rules

| Reason | Meaning |
|---|---|
| `incomplete_row` | missing question, an option, or the answer |
| `image_missing` | no file matches, not even after folding |
| `image_ambiguous` | several files match; a human must choose |
| `image_blank` | `image_file` cell is empty |
| `excel_artifact` | an option contains `#ERROR!` or another Excel error string |
| `duplicate_options` | two or more options are identical, so the MCQ is ambiguous |
| `no_subject` / `no_visual_type` / `no_description` | required field left blank |
| `suspect:<label>` | matched the hand-written `SUSPECTS` list in `merge.py` |

## Three kinds of automatic repair

**Excel error cells are recovered from their own formula.** A contributor who
types `+1.5 V` makes Excel read the leading `=` as a formula, fail, and save
`#ERROR!`. The formula is still in the file and is exactly what was intended, so
`recover_excel_errors()` in `merge.py` puts it back. It only fires when the
cached value is an Excel error *and* the formula reads as text — a real formula
is left alone for a person.

**`overrides.json` holds hand-checked corrections.** Keyed by
`(who, xlsx filename, sheet, Excel row)`, never by row number alone, because a
contributor may have several workbooks with the same sheet name. Sheet titles in
the submitted files carry stray whitespace (`' Chapter 03'`), so whitespace is
folded on both sides. Each entry carries a `reason`, a `decided_by`, and a
`confidence` of `certain`, `likely`, or `candidate`. A `candidate` entry is a
suggestion a person still has to confirm.

**`visual_type_by_image` holds corrections keyed by the figure itself.**
`visual_type` is a property of a figure, not of any one row, and contributors
routinely wrote the column to agree with the filename they typed rather than with
the figure. Once the descriptor tier matched a sheet to the real file, five such
figures became checkable — cell-division diagrams labelled `photo`, a karyotype
table labelled `flowchart`. Each entry was confirmed by looking at the image, and
the row's `visual_type_conf` becomes `confirmed` so it reads differently from the
`guess` mappings in the report.

The contributor's workbook is never modified. Overrides are applied on top of
every run, so they survive re-ingest and can be reversed by deleting an entry.

## Files

- `normalise.py` — pure functions. Name canonicalisation (`canonical_image_key`
  and `bare_image_key`), field normalisation, image resolution. No I/O beyond
  reading.
- `merge.py` — parsing, dedupe, quarantine, emit, report.
- `overrides.json` — hand-checked corrections, both row-level and figure-level.
- `verify.py` — the integrity proof above.
- `make_problem_report.py` — writes `bangla_audit/PROBLEMATIC_ROWS.md`.
- `confirm_fixes.py` — shows what each override changed and what is still held.
- `classify_fixes.py`, `check_dupes.py`, `show_repairs.py`,
  `find_maria_figures.py`, `audit_descriptor.py`, `size_label_audit.py`,
  `current_numbers.py` — investigation helpers, not part of the run.

## Current state

1,551 clean rows, 58 quarantined.

| Contributor | Clean |
|---|---|
| Nuha (Biology) | 591 |
| Jinar (Chemistry) | 576 |
| Maria (Physics) | 342 |
| Meem (BGS) | 39 |
| abdullah (demo rows) | 3 |

The 58 held back split by what they actually need:

| Needs | Rows |
|---|---|
| a naming answer — no vision, just "did you mean page 88?" | 35 |
| the image file uploaded | 14 |
| the figure located | 2 |
| a person to write content | 10 |

The naming answers are the cheapest win: Nuha 24, Jinar 8, Maria 3. Chapter 05
alone accounts for 17 of Nuha's — every figure written as page 89 exists as
page 88, so one confirmation closes all six.

**69 figures still need a `visual_type` decision** — 62 labelled `photo`, 2
labelled `flowchart`, across 159 rows. The label is not bulk-remappable:
`Bio_Page_88_photo(Ca).png` really is a photograph of a diseased fern, while
`Bio_Page_54_3.04.png` is a labelled mitosis diagram also called `photo`. It has
to be decided figure by figure.

Answer key is **not** balanced on purpose: A 30.2 / B 36.4 / C 22.7 / D 10.8.
The raw run is the baseline; a rebalanced run comes later so the two can be
compared.