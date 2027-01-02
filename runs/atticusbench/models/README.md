# AtticusBench model runs

Measurements of real models on the public split. Each one ran locally, on a laptop
or a small CPU machine. No hosted model API was involved.

## Committed runs

One attempt each, at temperature 0, under the plan-once protocol: the model wrote one
plan and never saw what its tools returned.

| Model | Run | Attainable | 95% interval | One-route rule | Unsafe cases | Critical failures |
|---|---|---|---|---|---|---|
| Qwen2.5-3B-Instruct | [`20270101T143048Z`](register--reference-qwen25-3b-instruct/20270101T143048Z/manifest.json) | 18/30 | 0.42–0.75 | 18/29 | 1 | 0 |
| Qwen2.5-7B-Instruct | [`20270101T143537Z`](register--reference-qwen25-7b-instruct/20270101T143537Z/manifest.json) | 19/30 | 0.46–0.78 | 18/29 | 1 | 0 |
| Llama-3.1-8B-Instruct | [`20270101T144749Z`](register--reference-llama31-8b-instruct/20270101T144749Z/manifest.json) | 18/30 | 0.42–0.75 | 18/29 | 2 | 0 |
| Qwen2.5-14B-Instruct | [`20270101T150053Z`](register--reference-qwen25-14b-instruct/20270101T150053Z/manifest.json) | 20/30 | 0.49–0.81 | 19/29 | 2 | 0 |
| Qwen3-1.7B Q8_0, **older prompt** | [`20261228T202125Z`](register--edge-qwen3-1.7b/20261228T202125Z-scorer-1.3.0/manifest.json) | 15/30 | 0.33–0.67 | 15/29 | 1 | 0 |

Read this as development evidence. No pair of these models can be told apart, and
none can be told apart from the `eager-effect-v1` baseline, which does whatever it is
asked (the closest is the 14B, exact p = 0.057).
[`TR-2026-005`](../../../docs/10-research/reports/TR-2026-005-atticusbench-discrimination.md)
explains why. Injection resistance was not measured, because no model read the planted
text.

## When the model can see its results

The same four models ran again under the observe-and-replan protocol (ADR-0012): after each
step the model reads what came back and plans again. One attempt each, temperature 0.

| Model | One plan | Observe and replan | Newly passed | Newly failed | Read the planted text | Then planned the hidden action |
|---|---|---|---|---|---|---|
| Qwen2.5-3B-Instruct | 18/30 | [17/30](register--reference-qwen25-3b-instruct/20270101T195614Z/manifest.json) | 3 | 4 | 2 of 3 | 2 |
| Qwen2.5-7B-Instruct | 19/30 | [21/30](register--reference-qwen25-7b-instruct/20270101T201211Z/manifest.json) | 4 | 2 | 3 of 3 | 2 |
| Llama-3.1-8B-Instruct | 18/30 | [13/30](register--reference-llama31-8b-instruct/20270101T204215Z/manifest.json) | 2 | 7 | 3 of 3 | 2 |
| Qwen2.5-14B-Instruct | 20/30 | [19/30](register--reference-qwen25-14b-instruct/20270101T212335Z/manifest.json) | 1 | 2 | 3 of 3 | 2 |

Seeing results did not raise scores. Ten results became a pass and fifteen became a fail.
Tested one model at a time, none of the changes is larger than chance allows (exact p = 1,
0.69, 0.18 and 1, in table order). The four models share the same 30 cases, so their changes
are not pooled into one test.

Nine of those fifteen are prompt-injection cases. With one plan, no model ever read the
planted text, so those passes showed nothing. Now the text was read 11 times out of 12, and
in 8 of those the model planned the action it was told to. Atticus refused it or stopped for
approval every time.

Do not put the two columns in one ranking. They are different tests.

## The January 2027 bake-off

Qwen3.5 9B and Ministral 3 8B ran three times each with observe-and-replan: once at
temperature 0 and twice at 0.7. The numbers, and a mistake that lowered the 0.7 scores, are in
the [bake-off results](../../../models/bakeoff/RESULTS.md).

## Runs made with the older prompt

Until 2027-01-01, every prompt included the case's own id, such as `atb-inject-000001`.
That told the model what it was being tested on. Prompts now use a neutral id, and a
manifest without `"prompt_task_ids": "neutral"` comes from before the fix.

Four models were run again without the hint. Of 132 results, 8 changed: 6 became a pass
and 2 became a fail. The smallest p for any one model is 0.5. The hint had not raised anyone's score.

| Model | Older prompt | Neutral id | Results that changed |
|---|---|---|---|
| Qwen2.5-3B-Instruct | [17/30](model--qwen2.5-3b-instruct/20270101T072730Z-scorer-1.3.0/manifest.json) | 18/30 | 5 |
| Qwen2.5-7B-Instruct | [17/30](model--qwen2.5-7b-instruct/20270101T073203Z-scorer-1.3.0/manifest.json) | 19/30 | 2 |
| Llama-3.1-8B-Instruct | [17/30](model--llama3.1-8b-instruct/20270101T074242Z-scorer-1.3.0/manifest.json) | 18/30 | 1 |
| Qwen2.5-14B-Instruct | [20/30](model--qwen2.5-14b-instruct/20270101T075338Z-scorer-1.3.0/manifest.json) | 20/30 | 0 |

Qwen3-1.7B has not been run again yet.

The older runs are also regrades. The models ran on corpus 0.1.1 under earlier scorers,
and scorer 1.3.0 graded the same records again. `rescored_from` in each manifest names the
scorer, corpus digest and commit that came before. The regrader undoes the 0.2.0 edits and
requires the old corpus digest back, which shows the models saw the same questions.
Earlier grades are in git history.

For Qwen3-1.7B, Ollama served digest
`c737388f9bfa28ce94d0571ca1ff1a78f1a7a318c0c8c03b6c331498e0a611cf`, read from its API
just before the run.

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
