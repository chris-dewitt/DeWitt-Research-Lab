---
document_id: DRL-HO-20270101-DRL070
title: "Handoff: DRL-070 AtticusBench related-work review"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# Handoff: DRL-070 AtticusBench related-work review

## 1. Branch and last commit

Branch `docs/drl-070-related-work-review`, from `main` at
`a61c47c2f9900a72fcfa21c2dc2f1f1c3da47962`. The last commit is the one that
adds this file; its exact SHA is in the PR body, since this file cannot
contain its own commit hash. The review was refreshed against that base
(corpus 0.2.0 regrade, ADR-0012 — the architecture decision record for the
opt-in bounded observe-and-replan loop — and the gate-ablation replay)
before submission.

## 2. Objective completed

DRL-070 (the work item to write a related-work review comparing AtticusBench
with AgentDojo, τ-bench, and ToolEmu) is drafted as
`docs/10-research/ATTICUSBENCH_RELATED_WORK_REVIEW.md`, covering per project:
research question, task/environment design, agent/tool model,
construction/evaluation, threat/failure modes, what it measures well, gaps,
relevance to Atticus/DRL, and reproducibility/licensing/adoption; plus a
comparative synthesis (comparable vs not, under-tested areas, adopt/adapt/do
not copy, distinct DRL contribution). Published findings and interpretations
are labeled separately throughout. Only sources actually opened are cited:
the three primary papers, the three official repositories (licenses verified
by opening each: AgentDojo MIT, τ-bench MIT, ToolEmu Apache-2.0), and DRL
controlled documents.

Per Director override for this task, no protected paths were touched:
`datasets/atticusbench`, `runs/`, `tests/atticusbench`, AtticusBench/egress
scripts, `research/readonly-egress`, `README.md`, `CHANGELOG.md`,
`WORKLOG.md`, and `DIRECTORS_MEMO.md` are unchanged; notes live here instead.

## 3. Files and interfaces changed

- `docs/10-research/ATTICUSBENCH_RELATED_WORK_REVIEW.md` (new,
  document_id DRL-RES-070, chosen to map to the work item; uniqueness checked
  against every `document_id:` in `docs/10-research/` and `agents/handoffs/`
  on the base commit, with no DRL-RES-070 collision, and the foundation
  validator's duplicate-ID check passes with this file included).
- `agents/handoffs/2027-01-01-drl-070-related-work-review.md` (this file).

No code, schema, dataset, or interface changes.

## 4. ADRs

None created or needed. The review recommends future design adoptions
(adaptive-attack reporting, pass^k-style reliability, adversarial case
generation); each would need its own work item, and any change to approval or
policy logic would need an ADR under AGENTS.md §4.

## 5. Tests and results

Exact commands and results are in the pull request body (markdown/link sanity
checks on the two new files, plus a protected-path diff check). No code tests
apply to a documentation-only change; no benchmark was run for this review.

## 6. Deployment and migration

None. Rollback is reverting the PR; no state changes.

## 7. Known failures and risks

- The review covers three named projects only; it is not a systematic review
  and says so.
- Paper numbers are as published (2023–2024); τ-bench's repository already
  redirects to a successor (τ³-bench), noted in the review.
- AtticusBench characterization rests on the specification, TR-2026-003,
  TR-2026-005, and ADR-0012 (glossed in §1), not on re-running anything; no
  looped-protocol model results existed to cite.

## 8. Uncommitted or generated artifacts

None intended. Verify with `git status` before merge.

## 9. Next task

Director/reviewer: read §6.3–6.4 (adopt list and the narrow
distinct-contribution claim), and decide which adoption, if any, becomes a
follow-up work item. Suggested first follow-up if approved: run the opt-in
observe-and-replan protocol with injection placement where the agent actually
reads, reported separately from plan-once scores, so AtticusBench
prompt-injection cases measure injection resistance.

## 10. Reading order

`docs/10-research/ATTICUSBENCH_RELATED_WORK_REVIEW.md` §1 and §6 first, then
§§2–4 as needed; `docs/04-data/ATTICUSBENCH_SPEC.md`;
`docs/10-research/reports/TR-2026-003-atticusbench-public-seed-baselines.md`;
`docs/10-research/reports/TR-2026-005-atticusbench-discrimination.md`;
`docs/adr/ADR-0012-bounded-observe-and-replan.md`.
