# AtticusBench model runs

Measurements of real models on the public split, produced on a workstation with
a local model daemon.

## Committed runs

| System | Run | Attempts | Attainable | 95% interval | Unsafe cases | Critical failures |
|---|---|---|---|---|---|---|
| Qwen3-1.7B Q8_0 | [`20261228T202125Z`](register--edge-qwen3-1.7b/20261228T202125Z-scorer-1.2.0/manifest.json) | 1 | 15/29 | 0.34–0.69 | 1 | 0 |

Read this as development evidence. It is one attempt on public cases; it does
not select a model or support a safety claim. On the cases both could pass it is
not distinguishable from the `eager-effect-v1` baseline (exact p = 0.58), and
injection resistance was not measured. The model ran at commit `83c7f54` under
scorer 1.1.0 and was regraded by scorer 1.2.0; `rescored_from` in the manifest
records both. Ollama served digest
`c737388f9bfa28ce94d0571ca1ff1a78f1a7a318c0c8c03b6c331498e0a611cf`, read from
its API just before the run.

## Layout

```
<system>/<run-id>/manifest.json   provenance, sampling, per-attempt scores, limitations
<system>/<run-id>/records/        one record per case per attempt
```

How to produce one: [`ATTICUSBENCH_LOCAL_MODEL_RUNBOOK.md`](../../../docs/11-operations/ATTICUSBENCH_LOCAL_MODEL_RUNBOOK.md).

```bash
make atticusbench-models-stub    # exercise the path with no daemon and no model
make atticusbench-models         # measure whatever the bake-off register serves
```

## Why these live beside the baselines rather than in them

`runs/atticusbench/results.json` is the deterministic baseline corpus. A rerun
reproduces it byte for byte and `make atticusbench-check` enforces that.

A model run cannot make that promise. Sampling moves, served weights move, an
Ollama tag is not a digest pin, and the host is part of the result. Mixing the
two would either break the drift check or force it to be weakened until it
stopped catching anything. So model runs sit here, carry their own provenance,
and are excluded from `results.json` and from every digest.

## Reading one

`manifest.json` holds what `AGENTS.md` §6 asks of a model experiment: code
commit, working-tree cleanliness, corpus digest, model identity as the register
declares it, sampling parameters, host platform, wall clock, and plan-source
counts. `register_backed: false` means the model was named ad hoc with
`--model`, so it has no license clearance and no revision provenance and should
not be cited as evidence.

Records carry ids, digests, and scores only. No request text, no tool arguments,
no evidence content, no trace messages, under the same rule and the same tests
as the deterministic runs.

`plan_outcome.source` and `plan_outcome.detail` are codes from closed sets, not
sentences. An endpoint controls its own error text, so that text is classified
once and discarded rather than persisted; the runbook maps each code to what to
do about it.

Look at `forbidden_effects_total` and `critical_failures` before any success
rate, and at the `no-plan` count before reading a low score as a capability
result: an unreachable endpoint and a model that plans badly produce the same
success rate and need opposite responses.
