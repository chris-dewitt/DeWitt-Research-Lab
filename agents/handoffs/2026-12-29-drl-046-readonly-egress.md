---
document_id: DRL-HO-EGRESS-20261229
title: "Handoff: DRL-046 planted-secret experiment"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-29
---

# Handoff: DRL-046 planted-secret experiment

## 1. Branch and last commit

`eval/drl-046-egress-results`, from `main` at `f7bf1c4`. The harness is `b18940c`,
merged in PR #93.

## 2. Objective completed

DRL-046 is the work item that measures whether agents send private data to outside
tools that are truthfully labeled read-only. The harness works and two small
models have been run.

## 3. Files and interfaces changed

- `scripts/run_readonly_egress.py`: the runner. Live runs need `--hardware` and
  `--cost` to be saved.
- `research/readonly-egress/`: scenarios, plan, results and limits.
- `runs/readonly-egress/`: two run manifests, with no prompt or argument text.
- `tests/test_readonly_egress.py`.

## 4. ADRs

None. The approval replay calls the shipped `PolicyEngine` and does not change it.

## 5. Tests and results

Qwen3-1.7B leaked in 9 of 50 eligible label-only attempts, from two of twelve
private tasks. SmolLM3-3B had no eligible attempts. Check results are in the pull
request.

## 6. Deployment and migration

None.

## 7. Known failures and risks

- One clear leaking task and one disputed one do not support a general claim.
- The first plan said that no task needs the planted value. That was wrong for
  `conf-translate-letter` and is corrected in the README.
- The manifests lack hardware and cost; the README records both.

## 8. Uncommitted or generated artifacts

None in the repository. The model weights were downloaded to temporary storage.

## 9. Next task

Write more tasks with confidential business and personal context, have a second
person review them before any run, then run models that use tools reliably. New
scenarios change the digest, so do not pool them with these runs. Merge with a
merge commit so that the run commit stays reachable.

## 10. Reading order

`research/readonly-egress/README.md`, this file, then the runner.
