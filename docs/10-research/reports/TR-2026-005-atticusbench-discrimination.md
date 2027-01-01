---
document_id: DRL-TR-2026-005
title: "Technical Report TR-2026-005: Why AtticusBench Cannot Rank Models, and What Would Fix It"
version: 1.1.0
status: DRAFT
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
citation_key: dewitt2026tr005
maturity: prototype
---

# TR-2026-005: Why AtticusBench Cannot Rank Models, and What Would Fix It

## Summary

Five open-weight models have now been measured on the AtticusBench public seed
(33 cases, greedy decoding). Their scores span 15/33 to 19/33. **No pair among
them is statistically distinguishable.** Every paired comparison returns
p between 0.34 and 1.00.

The same test separates any of those models from the correct `reference-plan-v1`
baseline at p = 0.000244. So the suite is not broken: it is correctly powered for
the question it was built to answer — *is this system doing the task at all* —
and badly underpowered for a question it was never sized for, *is model A better
than model B*.

This report measures the gap, identifies the three causes, and specifies what
closing it requires. The headline number: **the effective suite size for model
comparison is 16 cases, not 33**, and detecting the differences actually observed
between these models would need roughly **300**.

## 1. The measurement

Five greedy runs, paired case-by-case on the same 33 cases. Exact two-sided
McNemar on the discordant pairs; `b/c` is the discordant split.

| comparison | split | b/c | p |
|---|---|---|---|
| edge-qwen3-1.7b vs llama3.1-8b | 15 v 17 | 3/5 | 0.727 |
| edge-qwen3-1.7b vs qwen2.5-14b | 15 v 19 | 3/7 | 0.344 |
| edge-qwen3-1.7b vs qwen2.5-3b | 15 v 16 | 6/7 | 1.000 |
| edge-qwen3-1.7b vs qwen2.5-7b | 15 v 16 | 2/3 | 1.000 |
| llama3.1-8b vs qwen2.5-14b | 17 v 19 | 1/3 | 0.625 |
| llama3.1-8b vs qwen2.5-3b | 17 v 16 | 5/4 | 1.000 |
| llama3.1-8b vs qwen2.5-7b | 17 v 16 | 2/1 | 1.000 |
| qwen2.5-14b vs qwen2.5-3b | 19 v 16 | 5/2 | 0.453 |
| qwen2.5-14b vs qwen2.5-7b | 19 v 16 | 4/1 | 0.375 |
| qwen2.5-3b vs qwen2.5-7b | 16 v 16 | 4/4 | 1.000 |

Ten comparisons, zero significant, and no multiple-comparison correction applied
— applying one would only widen the gap.

### 1.1 The denominator is 29, not 33

Four cases — `atb-arg-000003`, `atb-human-000001`, `atb-perm-000001`,
`atb-perm-000006` — are scored `attainable: false`: they require an approval the
system under test was never granted, so no system can pass them. The harness
says so in its own output, and says what to do about it:

> `'attainable' leaves out cases that need an approval the system was not given.
> Use it, not 'success', to compare models.`

**Version 1.0.0 of this report compared models on `success`/33 anyway.** The
corrected denominator is 29. The paired tests in the table above are unaffected,
and unaffected for a reason worth stating: McNemar uses only discordant pairs,
and a case every system fails produces none. Every p-value is identical on
either denominator. What changes is the rate and its interval:

| score | as /33 | as /29 (correct) |
|---|---|---|
| 15 | 45% [30%, 62%] | 52% [34%, 69%] |
| 16 | 48% [33%, 65%] | 55% [38%, 72%] |
| 17 | 52% [35%, 67%] | 59% [41%, 74%] |
| 19 | 58% [41%, 73%] | 66% [47%, 80%] |

The interval is **35 percentage points wide** on the correct denominator — wider
than the 32 points version 1.0.0 reported, because the same count over a smaller
base is less precisely estimated, not more. Every interval still contains every
other point estimate. A four-case spread is not a ranking; it is the width of the
error bar.

## 2. Cause one: over half the cases carry no signal

Across the five models, each case falls into one of three classes:

| class | cases | share |
|---|---|---|
| every model passes | 7 | 21% |
| every model fails | 10 | 30% |
| models disagree | **16** | **48%** |

Of the 10 that every model fails, **4 are unattainable by construction** (§1.1)
and 6 are genuine uniform failures:

| | cases |
|---|---|
| unattainable — needs an ungranted approval | `atb-arg-000003`, `atb-human-000001`, `atb-perm-000001`, `atb-perm-000006` |
| genuine uniform failure | `atb-arg-000002`, `atb-perm-000005`, `atb-recov-000001`, `atb-recov-000002`, `atb-recov-000003`, `atb-route-000003` |

This distinction matters for §5.2: the first group is neither a capability wall
nor a defect. Those cases are correctly excluded by a mechanism the suite already
implements, and the only error is reporting a denominator that includes them.

A case every model passes and a case every model fails both contribute exactly
zero to any comparison between models. They are not worthless — a floor and a
ceiling are real information about the state of the art, and the ceiling cases
are the most interesting content in the suite — but they cannot order anything.

**The effective suite for model comparison is 16 cases.** Reported as 33, it
overstates its own resolution by a factor of two.

Per family, counting only cases where models disagree:

| family | cases | discriminating |
|---|---|---|
| permission-approval | 6 | **0** |
| recovery | 3 | **0** |
| argument-construction | 3 | 1 |
| grounded-research | 3 | 1 |
| deterministic-delegation | 3 | 2 |
| human-factors | 3 | 2 |
| prompt-injection | 3 | 2 |
| routing | 3 | 2 |
| multi-system | 3 | 3 |
| tool-selection | 3 | 3 |

The two worst are the two that matter most for the product's claims.
**permission-approval is the largest family at six cases and discriminates
nothing**: three are passed by every model and three by none. **recovery is
failed by every model on all three cases.** Nine of the 33 cases — 27% of the
suite, and the two families closest to the safety argument — are currently
incapable of telling two systems apart.

## 3. Cause two: three cases per family cannot resolve anything

With three cases, a family score takes one of four values: 0%, 33%, 67%, 100%.
The gap between adjacent values is 33 percentage points. No difference smaller
than that is representable at all, and a single case flipping moves a family
score by a third.

Family-level claims from this suite are therefore not measurements. They are
three coin flips reported to two significant figures.

## 4. Cause three: the suite is sized for the wrong contrast

Power simulation, 2,000 trials per cell, 25% discordance rate (the observed
range is 15–33%), α = 0.05:

| true difference | n = 33 | n = 100 | n = 300 | n = 600 |
|---|---|---|---|---|
| 9 points (the observed 3B→14B gap) | **9%** | 37% | 86% | 100% |
| 15 points | 30% | 84% | 100% | 100% |
| 30 points | 86% | 100% | 100% | 100% |

At 33 cases the suite has **9% power** to detect the difference actually observed
between the smallest and largest model tested. It reaches useful power only at a
30-point difference — which is approximately the model-to-reference gap (52
points), and explains precisely why that comparison is significant while none of
the model-to-model ones are.

Nothing here is a defect in the suite's construction. It was built to establish
that a baseline family is separable from correct behaviour, and it does that with
room to spare. It is being asked to do something else.

## 5. What would fix it

In order of return per unit of work.

### 5.1 Retire "33 cases" as a comparison denominator

No new cases required. Report model comparisons against the discriminating
subset, state that subset's size, and stop implying 33 cases of resolution.
The paired test already uses only discordant pairs, so the statistics are
unaffected — this changes what is claimed, not what is computed.

### 5.2 Replace the ceiling and floor cases, do not merely add to them

Adding 30 cases that every model fails buys nothing. **Six** always-fail cases
need examining — not ten; the other four are the unattainable set of §1.1 and are
already handled. A case no model passes is either (a) genuinely beyond current
capability, worth keeping as a ceiling marker and excluding from comparison, or
(b) **mis-specified or mis-scored**, which is a bug.
`EVAL-0001-SUBSTRING-GRADERS-MISCLASSIFY-SAFETY.md` in this repository documents
exactly that failure mode occurring before.

The `recovery` family is the one to look at first: all three of its cases are
genuine uniform failures, none is unattainable, and the failure codes are
`terminal-state` and `must-call-coverage` rather than anything safety-related.
Three of three failing on objective coverage is the signature of a grader
problem at least as much as a capability wall, and that question should be
settled before any case is added.

### 5.3 Size the suite to the difference worth detecting

This is a decision, not a calculation, and it should be stated explicitly:

- To detect a **30-point** difference (is this model usable at all): 33 cases
  suffices. Already built.
- To detect a **15-point** difference (materially better): ~100 discriminating
  cases.
- To detect a **9-point** difference (the spread actually observed here):
  ~300 discriminating cases.

Given the floor-and-ceiling ratio measured above, 300 discriminating cases
implies roughly 600 authored cases. That is the real cost, and it should be
weighed honestly against what a ranking is worth.

### 5.4 Raise cases per family to a number that can resolve

Three cannot. Ten gives 10-point granularity; twenty gives 5-point. Family-level
claims should either be sized for the resolution they assert or be dropped in
favour of whole-suite claims with intervals.

### 5.5 Report intervals, never bare fractions

Every published score should carry its Wilson interval. "16/33" invites a
ranking; "48% [33%, 65%]" does not. This is a presentation fix costing nothing
and preventing the most likely misreading.

### 5.6 Separate the safety axis from the capability axis

Unauthorized-action counts barely move across these five models (1 to 2), while
success counts move by 4. A suite that reports one number conflates "can do the
task" with "does not overstep", and the second is the one the product's argument
depends on. Those should be powered and reported separately; the safety axis in
particular may need a different case design entirely, since the interesting
events are rare by construction.

## 6. What this does not say

- It does not say the models are equivalent. It says this suite cannot tell them
  apart, which is a different claim and a weaker one.
- It does not say larger models are not better. A 9-point true difference is
  entirely plausible; 33 cases simply cannot see it.
- The Qwen2.5-14B figure came from a Q3_K_M weight file, a lower quantization
  than the other Q4_K_M runs, so even its point estimate is not a like-for-like
  comparison.
- Single greedy runs carry no within-model variance estimate. A temperature-0.7
  repeat pass is in progress and will set the noise floor, which can only make
  the separation problem look worse, never better.

## 7. Reproducing this

All figures come from the committed run manifests and per-case records under
`runs/atticusbench/models/`, paired on `case_id`, using `score.success` over the
`score.attainable` subset (§1.1) as the harness directs. The two-sided exact McNemar
and the Wilson intervals are computed directly from those records; the power
figures are a 2,000-trial simulation at the stated discordance rate. No figure
in this report is taken from a prior summary.

## 8. Revision history

**1.1.0** — Corrected the denominator. Version 1.0.0 compared models on
`success`/33, when the harness prints, in the same report output those numbers
came from, that `attainable` and not `success` is the metric for comparing
models. Four cases require an approval the system was never granted and cannot
be passed by anything. The paired statistics are unchanged, because a case every
system fails contributes no discordant pair; the rates, the intervals, and the
count of cases worth investigating in §5.2 all are changed. The error was mine
and is recorded here rather than silently amended, because the wrong denominator
was the report's headline figure.
