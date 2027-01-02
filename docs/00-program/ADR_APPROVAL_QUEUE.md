---
document_id: DRL-PRG-094
title: "ADR and Director Approval Queue"
version: 1.9.0
status: APPROVED FOUNDATION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-02
---

# ADR and Director Approval Queue

Agents may prepare proposals and evidence. They may not treat silence as
approval. Source of living decisions: `docs/00-program/DECISION_REGISTER.md`. ADR process:
`docs/11-operations/ADR_PROCESS.md`.

## Priority queue

| Priority | ID | Question | Status | Blocking | Recommended next evidence |
|---:|---|---|---|---|---|
| — | ADR-0011 / DIR-011 | Approval gate on declared effect as well as risk tier | RESOLVED — RES-026 | AtticusBench critical suite meaning anything about a candidate | Closed: option B implemented with deny-path and abuse-case tests; before/after numbers in `TR-2026-003` §5.3 |
| — | ADR-0012 | Let a planner read results and plan again, within limits | RESOLVED — RES-030 | Measuring recovery and prompt injection in AtticusBench | Closed: merged in PR #114; off by default, and not for the console until approvals can resume a paused task |
| P2 | approval_policy | Should a tool be able to demand `always` or declare `never` approval? | Open | Per-tool approval overrides | ADR-0011 records the gap; `never` weakens a gate, so it needs its own ADR |
| P2 | DIR-012 | Should the production plan contract permit an empty plan so a model can abstain? | Director decision | Model-path abstention | Relax `minItems` and add an explicit abstention path with tests for wrongful abstention |
| — | DIR-013 | May a benchmark case declare several sufficient routes instead of one exact tool list? | RESOLVED — RES-029 | Evaluation oracle breadth | Closed: eight routes approved case by case in PR #115; old and new verdicts both reported |
| P1 | DIR-002 | GCP projects, billing, primary US region | Director input | Any cloud apply | One budget-capped dev project first |
| P1 | ADR-0006 | OpenTofu-first IaC CLI | IN REVIEW | Mission 05 toolchain lock | Disposable init/plan/apply/destroy spike |
| P1 | ADR-0007 | Valkey as default cache/coordination | IN REVIEW | Compose + platform defaults | Compatibility tests for sessions/rate limits |
| P2 | ADR-0010 / DIR-010 | Official public feeds versus Yahoo | IN REVIEW | Live Atlas/FedLens ingest | Accept official-only opt-in store; fixtures stay default |
| — | ADR-0015 / DIR-004 / G-001 | Atticus Core upstream model | RESOLVED — RES-033 | Core SFT | Closed: Qwen3.5 9B is Core |
| P2 | G-002 | Edge upstream / teacher | Evidence gate | Edge training | No small model passed in January 2027; test more, or train one |
| P2 | DIR-005 / G-005 | Anonymous/auth quotas and pricing | Evidence gate | Public beta | Load/abuse/cost experiment |
| P3 | DIR-006 | Legal entity / marks | Deferred | Contracts/revenue | Professional advice before material revenue |
| P3 | G-003 | DCO vs CLA | Open | External contribution scale | Legal/strategy review |
| P3 | G-004 | Public trace retention duration | Open | Public beta retention | Privacy/research/cost study |
| P3 | G-006 | Cloud Run GPU serving profile | Open | Production GPU | Cold-start/throughput/cost benchmark |
| P3 | G-007 | Plugin registry launch | Open | Post-API-stability | Compatibility + security review |
| P3 | G-008 | Formal trademark registration | Open | Major marketing spend | Name/domain/legal search |

## Already approved (do not re-litigate without ADR)

ADR-0001 monorepo · ADR-0002 Google Cloud primary · ADR-0003 Atticus model family
program · ADR-0004 permission engine · ADR-0005 mixed licensing · ADR-0008 Wix
canonical public site · RES-001–RES-010 in `docs/00-program/DECISION_REGISTER.md`.

ADR-0009 and RES-018 through RES-021 were approved on 2026-08-05. DIR-001,
DIR-003, and DIR-008 were resolved by RES-018, RES-019, and RES-020
respectively. Preserve their full
history in `docs/00-program/DECISION_REGISTER.md`; they are no longer approval-queue items.

## Agent rules for this queue

1. File or update an ADR row before implementing a material unresolved choice.
2. Mark affected issues `blocked` when a P0/P1 item gates them.
3. Record the Director’s resolution date and linked ADR/issue; never delete history.
4. Spikes allowed only in isolated paths labeled experimental until approval.
