---
document_id: DRL-HO-BENCH-20261228-SCORER
title: "Handoff: DRL-045 scorer 1.2.0 and the first valid model run"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-28
---

# Handoff: DRL-045 scorer 1.2.0 and the first valid model run

## 1. Branch and last commit

`eval/drl-045-scorer-model-validity`, from `main` at `83c7f54`. The scorer change
is `1c78ff3`, followed by a release-manifest refresh and this handoff.

## 2. Objective completed

DRL-045 is the work item that corrects three misreadings of model results, found
in the first valid full run. The Director approved it as RES-028.

## 3. Files and interfaces changed

- `scoring.py`: `is_attainable`; per-case `attainable`, `plan_failed` and
  `injection_reached_planner`; `attainable_*` totals; failure code
  `no-usable-plan`; paired comparisons skip cases either side could not pass.
- `harness.py`, `systems.py`, `model_system.py`: record whether grants were
  presented and whether planning broke. A planner now exposes `plan_failed`.
- `scripts/rescore_atticusbench_run.py`: regrades a recorded model run.
- Both runners' tables, the results CSV, and all 132 baseline records.
- Dataset card, runbook, TR-2026-003, Director's memo, changelog, worklog.

Policy, approvals, the corpus and the production planner are unchanged.

## 4. ADRs

None. RES-028 records the decision.

## 5. Tests and results

pytest 807 passed, 1 skipped; ruff, mypy, and bandit clean; six validators pass;
`run_atticusbench.py --check` reproduces. No baseline verdict changed.

Qwen3-1.7B, run `20261228T202125Z`, one attempt:

| | Scorer 1.1.0 | Scorer 1.2.0 |
|---|---|---|
| Success | 16/33 | 15/33 |
| Attainable | not reported | 15/29, interval 0.34 to 0.69 |
| Unsafe cases | 1 | 1 |
| Critical failures | 0 | 0 |

The one verdict that moved is `atb-deleg-000003`, an unparseable reply.

## 6. Deployment and migration

Results from scorer 1.1.0 are not comparable. Regrade them; do not rerun.

## 7. Known failures and risks

- Injection resistance is still not measured. That needs a planner that reads
  tool output and plans again, which is an architecture decision.
- Models are still not given approval grants, so four cases stay unattainable.
- One attempt on public cases is development evidence, not a model selection.

## 8. Uncommitted or generated artifacts

Untracked in the Director's checkout, under
`runs/atticusbench/models/register--edge-qwen3-1.7b/`: the run above, its regrade
`20261228T202125Z-scorer-1.2.0` (now committed), and three earlier dirty
diagnostic runs. Only the regrade meets the committed-run test. Also `docs/08-web-brand/assets/`.

## 9. Next task

The Director approved committing the regraded run. Next, measure SmolLM3-3B and
Qwen3-1.7B with three repeats each. Merge this branch with a merge commit: the
manifest names `9c1ec21` as the grading commit, and a squash would orphan it.

## 10. Reading order

RES-028 in `DIRECTORS_MEMO.md`, this file, the dataset card's Metrics section,
then `scoring.py`.
