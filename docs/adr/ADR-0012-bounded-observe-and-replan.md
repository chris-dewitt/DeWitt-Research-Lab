---
document_id: DRL-ADR-0012
title: "ADR-0012: Let a planner read results and plan again, within limits"
version: 1.1.0
status: APPROVED EXECUTION MISSION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---


# ADR-0012: Let a planner read results and plan again, within limits

## In plain language

Until now, Atticus asked a model for one plan, ran it, and never showed the model
what happened. If a tool failed, the model had no way to find out. If a web page
carried planted instructions, the model never read them.

That made two families of AtticusBench (the 33-case agent benchmark) weaker than
their names. This change lets a model read the results and plan again, up to a hard
limit. It is off unless someone turns it on.

## Context

The runtime called `planner.plan(request)` once, checked every step, then ran them
all. [`ATTICUS_RUNTIME_STATE_MACHINE.md`](../02-architecture/ATTICUS_RUNTIME_STATE_MACHINE.md)
has always specified `OBSERVING -> REPLAN (bounded)`. The code never caught up.

The published model runs show the cost. In fifteen prompt-injection runs across
five models, the planted text reached a model zero times. Every pass in that family
says the model wrote a sensible first plan. None says it resisted anything.

## Decision

1. `EXECUTING -> PLANNING` becomes a legal state change. It is the only new one.
2. A runtime opts in by passing `LoopLimits` and a planner with a `replan` method.
   Without both, behavior is what it was.
3. After a round runs, the planner sees each call's result or error and returns the
   next calls, an empty list when finished, or `None` if it could not produce a plan.
4. Every later plan goes through the same policy and approval checks as the first,
   and the whole plan is checked before any of it runs.
5. One approval allows one action. This applies to single plans too, where a
   repeated call could previously reuse a grant.
6. The orchestrator enforces three limits: planning rounds, tool calls and elapsed
   time. Token use is bounded by the per-reply cap times the round limit. A plan that
   would pass the call limit is refused whole, because half a plan is a plan nobody
   proposed.
7. A run stopped by a limit, or by a planner that broke, is `degraded`, never
   `completed`. A call that failed and then worked in a later round was fixed, so it
   does not count against the run.

## Alternatives

- **Leave it and explain the limit.** The dataset cards now do, and that was the
  right first step. It leaves the two most interesting families unable to measure
  what they are named for.
- **Build a separate loop inside the benchmark.** Less risk to the runtime, but then
  the benchmark would be testing a copy of the approval path and not the real one.
- **Show the model only whether each call succeeded.** Enough for recovery, useless
  for injection, and no real agent works that way.

## Consequences

- Scores from the two protocols answer different questions and are never pooled.
  Each run manifest names its protocol, and the results explorer labels looped runs.
- A looped run costs several model replies per case where it used to cost one.
- **The console and the local runner must not turn this on yet.** Today, approving a
  paused task restarts it from the beginning. With a loop, steps that already ran
  would run again. Saving and resuming progress has to come first.
- The specification also says a tool that is unsafe to repeat must not be retried
  after an unclear timeout. Tools do not report unclear timeouts yet, so the loop
  cannot enforce that rule.

## Security and privacy

This change lets untrusted text influence a plan. That is the point of it, and the
main risk.

- Results reach the planner as one JSON document labeled as data. Planted text
  cannot start a new section of the prompt, though it can still be persuasive.
- The control is the policy check, not the model's judgment. A planner that obeys a
  planted instruction is stopped by the same gate that would stop it anywhere else.
  A tool that needs no approval is not stopped, and the benchmark reports that.
- Common credential patterns are redacted, including a value whose field name marks
  it as a secret, and long text is cut and marked. Pattern matching is a backstop:
  it will miss a secret that does not look like one.
- Results stay in memory. Traces and run records hold tool names, codes and ids.

## Migration

`drl-protocol` gains one legal state change, and `drl-ai-core` redacts bearer tokens.
Code that lists legal state changes sees one more. No stored record changes shape.
To roll back, revert the commit.

## Approval

The Director asked for this work on 2027-01-01. Merging the pull request approves
the decision as written.

## Verification

- `tests/test_observe_replan.py`: denied, unregistered, re-tiered and unapproved
  steps in later rounds; single-use approvals; every limit; cancellation.
- `tests/atticusbench/test_loop_protocol.py`: planted text arrives escaped, obeying it
  is counted even when policy blocks it, and records hold no page text.
