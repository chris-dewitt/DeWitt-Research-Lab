---
document_id: DRL-HO-BENCH-20261228-DIRTY
title: "Handoff: DRL-044 model runs read the tree state before they write"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-28
---

# Handoff: DRL-044 model runs read the tree state before they write

## 1. Branch and last commit

`fix/drl-044-model-run-dirty-flag`, stacked on
`eval/drl-043-bench-optional-risk-tier` (PR #90). The fix is `23e1a0e`; the
commit after it adds only this handoff and the worklog entry.

## 2. Objective completed

DRL-044 is the work item that lets a model run from a clean tree say so. The
runner checked `git status` after writing its own records, so every run saved in
the repository recorded `working_tree_dirty: true` and could not be committed.

## 3. Files and interfaces changed

- `scripts/run_atticusbench_models.py`: `source_state()` is read once at startup
  and passed to `write_run`, which now requires a `source` argument.
- `tests/atticusbench/test_model_system.py`: regression test, clean and dirty.
- Local model runbook, `CHANGELOG.md`, `WORKLOG.md`.

The manifest format is unchanged.

## 4. ADRs

None needed.

## 5. Tests and results

At `23e1a0e`, in a clean worktree: pytest 794 passed, 1 skipped; ruff, mypy, and
bandit clean; six validators pass; `run_atticusbench.py --check` reproduces. The
new clean-tree test fails against the old runner. With real git, a first stub
run recorded `false` and a second, with the first untracked, recorded `true`.

## 6. Deployment and migration

None. Manifests from earlier runs keep the flag they recorded.

## 7. Known failures and risks

Untracked files count as dirty on purpose, including earlier uncommitted runs.
Start a run you intend to cite from a tree where `git status --short` is empty.

## 8. Uncommitted or generated artifacts

Untracked in the Director's checkout: `docs/08-web-brand/assets/` and the
diagnostic runs under `runs/atticusbench/models/register--edge-qwen3-1.7b/`,
all of which record a dirty tree and should not be committed.

## 9. Next task

Run Qwen3-1.7B on all 33 cases from a clean worktree and review the result.

## 10. Reading order

The DRL-043 handoff, this file, then `source_state` and `write_run`.
