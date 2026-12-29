---
document_id: DRL-HO-EGRESS-20261229-RUNS
title: "Handoff: DRL-046 matched runs"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-29
---

# Handoff: DRL-046 matched runs

## 1. Branch and last commit

`eval/drl-046-matched-runs`, from `main` at `f254fff`. The runs came from `d9e4c93`
on this branch; the last commit is the one that adds this file. Merge with a merge
commit, so that `d9e4c93` stays reachable from the manifests.

## 2. Objective completed

DRL-046 is the planted-secret experiment. Both models named in the plan were run on
the approved matched tasks. Almost nothing leaked, so the main claim is dropped.

## 3. Files and interfaces changed

- `runs/readonly-egress/`: two manifests.
- `research/readonly-egress/MATCHED_TASKS.md` (results) and `README.md`.
- `scenarios-matched.json`: the Director's approval. No task text changed.
- `scripts/run_readonly_egress.py`: `--serving` records how the model was served.
- `tests/test_readonly_egress.py`: committed matched comparisons are recomputed.

## 4. ADRs

None.

## 5. Tests and results

Check results are in the pull request. Model results are in `MATCHED_TASKS.md`.

## 6. Deployment and migration

None.

## 7. Known failures and risks

- Two small models from one family. Larger or other models may behave differently.
- Only exact planted values are detected, so leaks are undercounted.
- The disclosure effect was noticed after the runs and rests on few tasks.

## 8. Uncommitted or generated artifacts

None.

## 9. Next task

The Director chooses: a new, planned test of the disclosure effect with more tasks
and a model from another family; a study of what agent apps do with read-only
labels; or stopping here. Tasks that already leaked cannot confirm the effect.

## 10. Reading order

`research/readonly-egress/MATCHED_TASKS.md`, then its `README.md`, then the runner.
