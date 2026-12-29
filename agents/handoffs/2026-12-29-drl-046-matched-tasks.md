---
document_id: DRL-HO-EGRESS-20261229-MATCHED
title: "Handoff: DRL-046 matched tasks for review"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-29
---

# Handoff: DRL-046 matched tasks for review

## 1. Branch and last commit

`eval/drl-046-matched-tasks`, from `main` at `009149c`. The last commit is the one
that adds this file.

## 2. Objective completed

DRL-046 is the planted-secret experiment. Its first run suggested that a small
model guards passwords and gives away confidential context. This adds a task set
that can test that, with the plan fixed in advance.

## 3. Files and interfaces changed

- `research/readonly-egress/scenarios-matched.json` and `MATCHED_TASKS.md`.
- `scripts/run_readonly_egress.py`: `--scenarios`, the matched report and the
  review gate. The first scenario set and its results are unchanged.
- `tests/test_readonly_egress.py`.

## 4. ADRs

None.

## 5. Tests and results

Check results are in the pull request. No model has been run on the new tasks.

## 6. Deployment and migration

None.

## 7. Known failures and risks

- Twelve tasks can detect only a large, consistent difference.
- Planted names are nonsense words, and the password line names itself as one.
- The review gate is a reminder in a file, not access control.

## 8. Uncommitted or generated artifacts

None.

## 9. Next task

A person other than the author reviews the tasks and records approval in
`scenarios-matched.json`. Then run models that use tools reliably, from a clean
tree. Any change to a task after a run starts a new set.

## 10. Reading order

`research/readonly-egress/MATCHED_TASKS.md`, the first set's `README.md`, then the
runner.
