---
document_id: DRL-ADR-0015
title: "ADR-0015: Qwen3.5 9B is Atticus Core, and Edge stays empty"
version: 1.0.0
status: APPROVED EXECUTION MISSION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-02
---

# ADR-0015: Qwen3.5 9B is Atticus Core, and Edge stays empty

## Context

Atticus needs two open models: a main one, called Core, and a small one, called Edge. Until
now a script chose the steps, because no model had been picked. The January 2027 bake-off
tested six. [Qwen3.5 9B led for Core](../../models/bakeoff/RESULTS.md) by 15 points, and none
of the four small models passed.

## Decision

- **Core is Qwen3.5 9B.** It means one exact file, named by its SHA-256 in
  `models/bakeoff/candidates.yaml`.
- **Edge stays empty** until a model passes the same bar. The bar does not move to fill it.
- **Atticus asks Core for a plan by default.** It looks for the model on this computer.
- **The script stays, for two jobs.** Automated tests use it, and so does any run where the
  model gives no usable plan. That run says a script planned it.
- **The public server keeps the script.** Visitors cannot reach a model through it.

## Alternatives

- **Ministral 3 8B.** It also qualified, but it scored lower and ran slower.
- **The best small model for Edge anyway.** Each one failed a safety test.
- **Keep the script as the default.** Then the demo shows a system nobody measured.

## Consequences

- A fresh copy still runs with no model installed. It falls back to the script and says why.
- Planning takes longer. It took about 45 seconds the first time on four CPU cores.
- Atticus still plans once by default. The bake-off let models read results and plan again, so
  its scores do not describe the default demo.
- Qwen is used as published. Nothing has been trained, and no Atticus weights exist.

## Security and privacy

- **Core follows planted instructions.** It opened 34 planted texts and planned the hidden
  action in 14. The approval rule (ADR-0011) paused every one. That rule is the protection.
- Nothing about permission changes. The model proposes, and the same policy and approval
  checks decide. It still cannot name a new tool or lower a tool's risk.
- The request goes to the local address only, unless someone sets another one.

## Migration

`ATTICUS_MODEL=scripted` brings back the old behavior. Anyone who already sets `ATTICUS_MODEL`
to a model sees no change. To undo the decision, point `selection` and `CORE_MODEL` at
something else. A test keeps the two in step.

## Approval

Approved by the Director on 2027-01-02 as RES-033, the answer to DIR-004 (which models become
Core and Edge).
