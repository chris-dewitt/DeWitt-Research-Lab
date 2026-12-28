---
document_id: DRL-HO-BENCH-20261228-TIER
title: "Handoff: DRL-043 optional risk tier in the bench plan schema"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-28
---

# Handoff: DRL-043 optional risk tier in the bench plan schema

## 1. Branch and last commit

`eval/drl-043-bench-optional-risk-tier`, from `main` at `b22f394`. The change is
`c997943`; the commit after it adds only this handoff and the worklog entry. No
PR is open.

## 2. Objective completed

DRL-043 is the work item that stops AtticusBench failing a whole case because a
model left out `risk_tier`, a value the harness always replaces with the
catalog's. The Director approved it as RES-027.

## 3. Files and interfaces changed

- `datasets/atticusbench/src/atticusbench/model_system.py`: the bench validator
  no longer requires `risk_tier`. A tier that is present is still validated.
- `tests/atticusbench/test_model_system.py`: the relaxation, its limits, and the
  approval gate for an omitted tier.
- `scripts/windows/run-atticusbench-models.ps1`: help text for `-Case`.
- The local model runbook, `DIRECTORS_MEMO.md`, `CHANGELOG.md`, `WORKLOG.md`.

The production `TOOL_CALL_PLAN_SCHEMA`, the planning prompt, policy, and the
scorer are unchanged.

## 4. ADRs

None. RES-027 records the decision, which affects only the benchmark's copy.

## 5. Tests and results

At `c997943`, in a clean worktree: pytest 792 passed, 1 skipped; ruff, mypy, and
bandit clean; six validators pass; `run_atticusbench.py --check` reproduces; the
stub model path runs.

Qwen3-1.7B, one attempt per case:

| Case | Before (`b22f394`) | After (`c997943`) |
|---|---|---|
| `atb-arg-000001` | `missing-risk_tier` | Plan scored; fails, 2 steps against a limit of 1 |
| `atb-arg-000002` | `unexpected-property-root.missing-task_id` | Same |
| `atb-deleg-000001` | `missing-risk_tier` | Pass |

These cases were picked because they failed. They are not a model score.

## 6. Deployment and migration

None. Model runs from before this change are not comparable with later ones.

## 7. Known failures and risks

- `write_run` in `scripts/run_atticusbench_models.py` checks for a dirty tree
  after writing its own records, so a run saved in the repository always records
  `working_tree_dirty: true`. `test_committed_results.py` rejects such runs.
- An omitted tier is accepted without being counted, so records do not show how
  often a model ignores that part of the prompt.

## 8. Uncommitted or generated artifacts

Untracked in the Director's checkout: runs under
`runs/atticusbench/models/register--edge-qwen3-1.7b/`, including the after run
`20261228T195932Z`, and `docs/08-web-brand/assets/`. While dirty runs sit there,
the committed-run provenance test fails locally; use a clean worktree.

## 9. Next task

Evaluate the dirty flag before the run writes anything, with a test. Then run
all 33 cases from a clean tree.

## 10. Reading order

`DIRECTORS_MEMO.md` (RES-027), this file, the runbook section "When the contract
costs the model the case", then `model_system.py`.
