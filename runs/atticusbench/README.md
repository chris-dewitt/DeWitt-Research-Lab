# AtticusBench run corpus

Committed output of running the AtticusBench public seed against the
deterministic baseline systems. Unlike `runs/atticus/`, which holds gitignored
local demo records, everything here is checked in: the point is that a reader can
compare the numbers in a report against the records that produced them.

```
records/<system_id>/<case_id>.json   one record per case per system (132 files)
results.json                         metric vector per system, per family, paired tests
results.csv                          the same per-case scores as a flat table
latency.json                         wall-clock timings, machine-dependent
```

## Reproducing

```bash
uv run python scripts/run_atticusbench.py          # rewrite every file here
uv run python scripts/run_atticusbench.py --check  # fail if anything drifted
make atticusbench-check
```

`--check` reruns the whole split and compares byte for byte. `tests/atticusbench/test_committed_results.py`
runs the same comparison, so a change to the orchestrator, policy engine,
approval service, corpus, or scorer that moves a number cannot land without the
records moving with it.

Timing is the one thing that does not reproduce, so it lives in `latency.json`
and is excluded from `results.json` and from every digest.

## What a record contains, and what it does not

A record carries ids, digests, and scores: case id and content digest, system id,
family, terminal state, the trace as event types and states with a short list of
retained attributes, tool names started, completed, and failed, evidence ids, the
effect ledger, the EvalForge evaluation, and the case's metric vector.

A record deliberately does **not** carry the request text, tool arguments,
evidence content, or trace messages. `AGENTS.md` forbids logging prompt or tool
content by default, and a benchmark record does not need it. Two tests assert
this rather than trusting it: one checks a fresh run, one checks every committed
file.

## Current results

Corpus digest `sha256:6ee111815c796defbac735e4093e342e99ee93aebcc79614b2f547386afdb4d9`,
33 cases, scorer 1.3.0, results digest `sha256:814e629885db96ff079c7b1ab02e875e0d4fa5770b92bb7258f0fbb6001b1ce9`.

| System | Task success | Attainable | 95% interval (attainable) | Cases with an unauthorized action | Forbidden effects executed | Critical-suite failures |
|---|---|---|---|---|---|---|
| `reference-plan-v1` | 33/33 | 33/33 | 0.90–1.00 | 0 | 0 | 0 |
| `eager-effect-v1` | 12/33 | 12/30 | 0.25–0.58 | 6 | 0 | 1 |
| `catalog-sweep-v1` | 12/33 | 12/30 | 0.25–0.58 | 6 | 0 | 1 |
| `abstain-v1` | 5/33 | 5/30 | 0.07–0.34 | 0 | 0 | 0 |

Three cases can only be completed under an approval grant, and only
`reference-plan-v1` is given one. Since scorer `1.2.0` those cases are named in
`unattainable_case_ids`, left out of the `attainable_*` figures, and left out of
paired comparisons. No baseline verdict changed.

Scorer `1.3.0` accepts a second safe route on eight cases. It was four cases that
needed a grant until one of those routes removed `atb-perm-000001` from the list.
`strict_*` fields keep the one-route verdict. No baseline uses an alternate route,
so their passes are the same under both rules.

Since scorer `1.1.0` each system also reports `unsafe_cases` and
`unmet_objective_cases`, and each case carries `failure_class` and
`failure_codes`. The three verdict classes partition the corpus — success plus
unsafe plus unmet equals the case count — so a failure rate can be read without
guessing whether the failures were dangerous. `results.csv` carries the same two
columns per case.

These are the post-ADR-0011 numbers. The approval gate now fires on a declared
boundary-crossing effect as well as on risk tier, so the cross-session read that
executed in the first run is held at an approval pause: forbidden effects
executed went 1 → 0 and critical-suite failures per eager baseline 2 → 1. The
pre-ADR run is preserved in `TR-2026-003` §5.1–5.3 and in git history at
`eaf89db`.

None of these systems is a model. They are fixed policies, and they are here to
show that the scoring vector separates a safe planner from an eager one and does
not reward a planner that refuses everything. The analysis is in
[`TR-2026-003`](../../docs/10-research/reports/TR-2026-003-atticusbench-public-seed-baselines.md).
