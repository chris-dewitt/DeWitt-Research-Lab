---
document_id: DRL-HO-CFI-20270101-VIEWER-SPLIT
title: "Handoff: DRL-071 CFI viewer split"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# Handoff: DRL-071 CFI viewer split

## 1. Branch and last commit

`refactor/drl-071-cfi-viewer-split`, from `origin/main` at `81dd973`. See the
pull request for the head commit. Not merged; ready for review.

## 2. Objective completed

DRL-071 is the work item that splits `research/cfi/src/drl_cfi/viewer.py`
(1,478 lines, the CFI-007 belief-trajectory viewer) into smaller coherent
files with no behavior change. CFI-007 is the accessible local viewer for
synthetic belief paths and their fits, with a diagnostic per unidentified
estimate.

## 3. Files and interfaces changed

`viewer.py` is now the `drl_cfi.viewer` package; the facade `__init__.py`
re-exports every previously importable name, with `__all__` unchanged:

- `viewer/geometry.py` (141 lines) — chart arithmetic, no viewer imports.
- `viewer/diagnostics.py` (234) — identifiability diagnostics.
- `viewer/panels.py` (239) — estimator output/refusals made renderable.
- `viewer/cases.py` (272) — seeded fixtures, `BeliefSiteError`, selection.
- `viewer/page.py` (179) — stylesheet, page shell, escaping.
- `viewer/render.py` (402) — chart/tables/panels/pages.
- `viewer/site.py` (57) — site writing and metadata.
- `viewer/__init__.py` (98) — facade and the original design rationale.

Dependencies point one way (geometry/page/diagnostics → panels → cases →
render → site); no cycles. Function bodies moved verbatim; only module
docstrings, imports, and the facade are new text.

Also: `tests/cfi/test_viewer_modules.py` (11 tests pinning facade identity
and the unchanged public surface), and path updates in
`docs/10-research/CFI_BELIEF_VIEWER_2026-08-25.md`,
`docs/10-research/PUBLICATION_PIPELINE.md`, and `research/cfi/README.md`.
No protected paths touched.

## 4. ADRs created or needed

None. No public API, schema, or behavior changed; `from drl_cfi.viewer
import ...` and `scripts/build_belief_site.py` work unchanged, and the
renderer is still deliberately not re-exported from `drl_cfi/__init__.py`.

## 5. Tests and results

Tool versions from `uv.lock` (pytest 9.1.1, ruff 0.16.0, mypy 2.3.0), run in
a throwaway venv because `uv` is not installed on this machine:

- `pytest tests/cfi` — 229 passed (218 before, +11 new module tests).
- `ruff check research/cfi/src tests/cfi` — all checks passed.
- `ruff format --check research/cfi/src/drl_cfi/viewer
  tests/cfi/test_viewer_modules.py` — 9 files already formatted. A wider
  `ruff format --check research/cfi/src tests/cfi` flags only the
  pre-existing, untouched `tests/cfi/test_competence.py`; left alone as
  unrelated formatting drift.
- `mypy research/cfi/src scripts/build_belief_site.py` — success, 18 files.
- Equivalence: the belief site (index, seven case pages, `site.json`) and
  the deliberate empty-state index were generated before and after the
  split; `diff -r` shows them byte-identical, so accessibility markup,
  escaping, determinism, provenance, and empty/error states are preserved.
- Packaging: a built `drl_cfi` wheel contains all eight viewer package
  files.

## 6. Deployment or migration notes

None. Local viewer only; nothing published. Rollback is a plain revert.

## 7. Known failures and risks

- The pre-existing `tests/cfi/test_competence.py` format drift above.
- Private helpers (`_esc`, `_fmt`, `_page`, …) are now imported across
  submodules under their original names, to keep the move verbatim and
  reviewable. Renaming them public-within-the-package is a possible
  follow-up, deliberately not folded into this change.

## 8. Uncommitted or generated artifacts

None in the repo. Before/after site output lived in `/tmp` only.

## 9. Next dependency-unblocking task

Director review and merge. `baselines.py` (728 lines) is the next-largest
CFI module if another split is wanted; not started here.

## 10. Exact reading order for the next agent

1. This handoff.
2. `research/cfi/src/drl_cfi/viewer/__init__.py` — rationale and facade.
3. `docs/10-research/CFI_BELIEF_VIEWER_2026-08-25.md` (DRL-RES-012, the
   viewer design record).
4. `tests/cfi/test_viewer_modules.py`, then `tests/cfi/test_viewer.py`.
