# WBS — remaining work

**Owner:** TPM · **Created:** 2026-10-25 · **Board:** https://github.com/users/abdu11ahmahm00d/projects/5
**Source of truth:** `tasks/scheduled/T-*.md`; GitHub issues #1–#10 mirror them.

A **slice** here is one verifiable artefact plus the number it produces — a
conformant render set, a scores file, a labelled subset, a results table. Not a
layer ("fix formats"), not a run of work with no finish line.

---

## Scope

In: format conformance, the one-model MCQ re-run, the four VMMU secondary
analyses, and the results tables.

Out (explicitly): OCR arm (complete at n=136, n=126 robustness subset), extra
models beyond the roster decision, human accuracy baseline, packaging/README for
release, manuscript prose beyond the results section.

---

## Phases and goals

| Phase | Goal | Tasks |
|---|---|---|
| 7 — Formats | A/B/C/D differ only by the variable they isolate | T-001 |
| 8 — Runs | Clean four-way MCQ evidence at 200, optionally 1,551 | T-004, T-009 |
| 9 — Analyses | VMMU's four secondary analyses answered with paired CIs | T-002, T-003, T-005, T-006, T-007, T-008 |
| 10 — Reporting | Every claim traceable to an artefact | T-010 |

---

## Tasks

| ID | Title | Phase | Deps | GPU |
|---|---|---|---|---|
| T-001 | Formats conform to VMMU (B text-only, D native width, Bangla labels) | 7 | — | no |
| T-002 | Label 200 questions image-required vs text-sufficient | 9 | — | no |
| T-003 | Build audited English translation of the 200 Split-MM texts | 9 | — | no |
| T-004 | Re-run A/B/C/D on the fixed 200-item set | 8 | T-001 | yes |
| T-005 | Option shuffle with content-consistency and position bias | 9 | T-004 | yes |
| T-006 | Verbalized confidence and ECE on D | 9 | T-004 | yes |
| T-007 | Run C_EN and A_EN, contrast against Bangla baseline | 9 | T-003, T-004 | yes |
| T-008 | Re-slice format accuracy by image-required label | 9 | T-002, T-004 | no |
| T-009 | Full-set ablation, 1,551 × 4 | 8 | T-004 | yes |
| T-010 | Results tables, transfer verdicts, figures | 10 | T-005…T-009 | no |

## Dependency graph

```
T-001 ──> T-004 ──> T-005 ─┐
            │  └──> T-006 ─┤
T-003 ──────┼──> T-007 ────┤
T-002 ──────┼──> T-008 ────┼──> T-010
T-004 ──────┴──> T-009 ────┘
```

Three roots, max depth 4 (`T-001 → T-004 → T-007 → T-010`), no cycles. T-001 is
the only blocker on the critical path: nothing on GPU starts until the format
set is conformant.

---

## Phase-gate auto-review

Run before dispatch, per `stack/01-wbs-and-dependencies.md`:

| Check | Result |
|---|---|
| All acceptance criteria verifiable | PASS — each names a countable artefact (κ, distinct-option count, extraction rate, ECE, CI) |
| No hidden dependencies | PASS — every dependency maps to a task ID; T-003's sample and T-002's master records already exist |
| Vertical slice integrity | PASS — each task ships an artefact consumed downstream, not a layer |
| No infrastructure-only tasks | PASS — lab-GPU bring-up is bundled inside T-004, not its own task |
| Sprint scope | PASS — each phase has one goal; no task serves two phases |
| Inter-phase dependencies explicit | PASS — T-004 gates on T-001; T-010 gates on all analyses |
| Task count ≤ 20 | PASS — 10 |
| Depth ≤ 4 | PASS |
| ≥ 3 roots (Tier 3+) | PASS — T-001, T-002, T-003 |

## LEGO check

**LEGO:** "paired condition run on the same fixed items, emitted as a scores
file plus a results note." T-005, T-006, T-007 and T-008 are four instances of
the same shape; T-004 is the baseline instance.

**Replication order:** build and sign off T-004 first (it establishes the harness
and the config), then replicate T-005 → T-006 → T-007. T-008 is a re-slice, not a
run, and needs no harness work.

---

## External dependencies (flagged on every downstream task)

1. **Lab GPU ≥ 24 GB** — required by T-004, T-005, T-006, T-007, T-009. If it is
   absent or smaller, stop; do not silently change context size.
2. **Translator choice (T-003)** — Gemini if quota allows, else offline
   IndicTrans2/NLLB. The choice is recorded per item and stated as a limitation.
3. **Judge model (T-002)** — text-only; local is acceptable, but κ against
   human labels is the gate, not the judge's identity.

## Deferred, not dropped

- Packaging/README/requirements for external release (owner declined for now).
- Multi-model replication. One model answers every remaining contrast; three
  models would upgrade "a result" to "holds across models".

## Optional ticket (outside the 10)

| ID | Title | Phase | Deps | GPU |
|---|---|---|---|---|
| T-011 | ROC/AUC and metric-convergence curve | 9 | T-004, T-006 | no |

Requested by the supervisor. Do it only after T-006 lands: ROC/AUC needs the
per-item confidence as its score, and correctness as its label. It adds no GPU
run of its own and no row to the main tables - it is an appendix figure.

