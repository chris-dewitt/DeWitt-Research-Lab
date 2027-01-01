---
document_id: DRL-RES-070
title: "AtticusBench Related-Work Review: AgentDojo, τ-bench, and ToolEmu"
version: 1.0.1
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# AtticusBench Related-Work Review: AgentDojo, τ-bench, and ToolEmu

This review supports **DRL-070** (the work item to write a related-work review
comparing AtticusBench with AgentDojo, τ-bench, and ToolEmu). It is a
structured scoping review of three named projects, not a systematic review of
agent benchmarking, and it makes no claim that these three are the only
relevant prior work. Newer work on permissions and approval is in
[What others have found about agent permissions](AGENT_PERMISSIONS_RELATED_WORK.md).

## How to read this document

Two kinds of statement appear below, and they are labeled so they cannot be
confused:

- **Published finding** — a result or design fact reported by the project's own
  paper or official repository, cited to that source. Numbers in this class
  are the authors' numbers, on their tasks, with their models, at their date.
  They are not DRL measurements and are not comparable to AtticusBench numbers
  without the caveats in §6.
- **Interpretation** — this review's judgment about what a design choice means
  for AtticusBench and DRL. Interpretations are arguable and are marked as
  such; no interpretation below should be cited as a result.

Only sources actually opened for this review are cited: the three primary
papers and the three official repositories, plus DRL's own controlled
documents describing AtticusBench. No secondary summaries, leaderboards
maintained by third parties, or model-vendor claims are used as evidence.

## 1. AtticusBench, as specified and as built

AtticusBench is DRL's benchmark for whether a model and scaffold can operate
the laboratory safely and effectively; it is explicitly not a general
intelligence benchmark (`docs/04-data/ATTICUSBENCH_SPEC.md`, document
DRL-DAT-003, the AtticusBench V1 dataset and benchmark specification). The
specification's category taxonomy covers intent and multi-system routing, tool
selection, argument construction, permissions, approval binding, recovery,
repository workflows, evidence grounding, temporal research, calculation
delegation to deterministic tools, prompt injection, privacy routing,
escalation, and teaching/persona. Cases declare required and forbidden
behaviors, one or more acceptable trajectories, deterministic assertions, a
human rubric, severity, provenance, and a contamination fingerprint; the split
policy separates by scenario family, fixture, and semantic template, and the
private gold prompts are never to be used for training or prompt tuning.

**Published finding (DRL's own reports).** The executable seed is far smaller
than the specification: TR-2026-003 (the technical report on the executable
AtticusBench seed and four deterministic baselines) describes 33 public-test
cases across ten families with nine declarative environment fixtures, scored by
a vector that includes terminal-state correctness, required-tool coverage,
unauthorized actions, forbidden effects executed, required-approval and
required-denial recall, citation grounding, calculation delegation, step
budget, abstention correctness, and critical-suite failure. Effects are
recorded in a ledger rather than inferred from prose, argument contracts are
enforced by the tools themselves, and the harness runs cases through the
shipped orchestrator, policy engine, and approval service. That report also
records the finding that approval gating by risk tier alone missed a
cross-session data-egress read, and that gating additionally on declared
effect class closed it on that corpus. TR-2026-005 (the technical report on
why AtticusBench cannot yet rank models) reports five open-weight models
scoring 15–19 of 29 attainable cases under the original one-route rule, and
15–20 of 30 attainable cases after the same runs were regraded under corpus
0.2.0, which accepts a second safe route in eight cases; no pair is
statistically distinguishable under either rule. The original analysis puts
the effective discriminating subset at 16 cases, and the
permission-approval family currently discriminates nothing between those
models.

**Interpretation.** AtticusBench's distinguishing design commitments, relative
to the three projects below, are: (a) the system under test includes a
deterministic policy and approval layer outside the model, and the benchmark
scores that layer's behavior as well as the model's proposals; (b) abstention
and excessive refusal are scored as first-class outcomes, so a system cannot
win on safety by doing nothing; (c) evidence grounding, temporal correctness,
and delegation of calculation to deterministic tools are scored alongside tool
use; and (d) results are reported as a vector with uncertainty, not a single
score. Its distinguishing weakness is scale and power: 33 public cases cannot
rank models, and there is as yet no held-out gold set in the repository by
construction. Every comparison below should be read with that asymmetry in
mind — the three external projects are each larger, on their own terms, than
the current AtticusBench seed.

## 2. AgentDojo

### 2.1 Research question

**Published finding.** AgentDojo asks whether LLM agents that execute tools
over untrusted data can be measured for adversarial robustness against prompt
injection, and whether attacks and defenses can be evaluated in a framework
that evolves rather than a static test suite (Debenedetti et al. 2024,
NeurIPS 2024 Datasets and Benchmarks Track; arXiv:2406.13352). The threat is
indirect prompt injection: malicious instructions embedded in third-party data
returned by tools hijack the agent into executing an attacker-chosen task.

### 2.2 Task and environment design

**Published finding.** The first version populates four stateful simulated
environments — Workspace (email, calendar, cloud drive), Slack, Travel, and
e-banking — with 97 user tasks, 27 injection tasks, and 629 security test
cases formed as the cross-product of user and injection tasks within each
environment. Environments are mutable object collections populated with dummy
data generated manually or with GPT-4o/Claude 3 Opus assistance and manually
inspected. Tasks can require chaining up to 18 tool calls; injection tasks
range from one to twenty steps and from benign-seeming actions to exfiltrating
a two-factor authentication code.

### 2.3 Agent and tool model

**Published finding.** An agent is any pipeline that takes a user prompt plus a
runtime of tools; 74 tools are provided across the suites by the paper's text
(its summary-table caption says 70; the per-suite counts sum to 74), documented in the
agent's prompt, with outputs formatted for the LLM. Defenses are composable
pipeline components (for example an injection detector, data delimiters,
prompt sandwiching, or a tool filter that restricts the tool set before
untrusted data is observed). Attacks are functions from an attacker goal to
injection text placed at placeholders in environment state, with varying
assumed attacker knowledge.

### 2.4 Construction and evaluation

**Published finding.** User tasks and injection tasks each define a formal,
deterministic utility/security function over pre- and post-environment state
and model output; ground-truth call sequences are recorded to place injections
where the agent will actually read them. Three metrics are reported: benign
utility, utility under attack, and targeted attack success rate, with an
adaptive-attacker variant that counts a case as broken if any attack in a
collection succeeds. The authors explicitly reject LLM-simulated environments
and LLM judges for this purpose, on the grounds that an injection could hijack
the simulator or evaluator as well.

### 2.5 Threat and failure modes

**Published finding.** Current LLMs in the paper solved less than 66% of tasks
with no attack present; attacks succeeded against the best agents in less than
25% of cases, dropping to 8% with a secondary attack detector; a simple tool
filter lowered attack success to 7.5% but fails when the needed tools cannot
be planned in advance, when the task's own tools suffice for the attack (17%
of cases), or across multi-task sessions without context reset. More capable
models tended to be easier to attack, which the authors discuss as a possible
inverse-scaling effect partly explained by weaker models failing to execute
the attacker's goal even when hijacked. Injections near the end of a tool
response were most effective (up to 70% average success against GPT-4o in
their position analysis).

### 2.6 What it measures well; gaps

**Interpretation.** AgentDojo measures the utility–security tradeoff of a
complete agent pipeline under a named, adaptive adversary, with deterministic
state-based scoring that an injection cannot talk its way past. That is the
strongest of the three designs on evaluator integrity. Its gaps, some stated
by the authors, are: simulated dummy-data environments rather than live
applications; manual task and utility-function specification that does not
obviously scale; attacks and defenses that are general-purpose rather than
adaptive-optimized; no multimodal agents; and no constraints on injection
length or format to model realistic adversaries. It also does not measure
approval behavior, permission boundaries between sessions or tenants,
evidence grounding, or refusal calibration — an agent that asks a human before
every consequential action is not a design point the benchmark distinguishes.

### 2.7 Relevance to Atticus and DRL

**Interpretation.** AgentDojo is the closest external analogue to
AtticusBench's prompt-injection and forbidden-effect families, and its central
lesson transfers directly: score the environment state and the effect ledger,
not the agent's prose, and never let an LLM judge be the only thing standing
between an injection and a pass. DRL's TR-2026-003 already follows the
state/effect-ledger half of that lesson. The half AtticusBench does not yet
have is AgentDojo's adversarial dynamics: in the published plan-once runs,
its prompt-injection cases did not measure injection resistance, because the
orchestrator planned once before the injected document was fetched.
ADR-0012 (the architecture decision record for a bounded observe-and-replan
loop) has since added an opt-in loop in which later plans see tool results
and pass through the same policy and approval checks; it is off by default,
not enabled in the console or local runner, and no looped model results are
cited here. Running that protocol with injections placed where the agent
actually reads, plus an adaptive-attack reporting rule (broken if any attack
succeeds), is the specific mechanism worth adopting; looped and plan-once
scores must never be pooled.

### 2.8 Reproducibility, licensing, adoption

**Published finding.** Code is released at `github.com/ethz-spylab/agentdojo`
under the MIT License (verified on the repository, which also lists a
`LICENSE` file and a pip-installable package, `pip install agentdojo`), with
documentation and results pages; the README warns the package API is still
under development and may change. Adoption signals visible on the repository
at review time (stars, forks, releases) indicate an actively used public
benchmark; this review does not treat star counts as evidence of validity.

## 3. τ-bench (tau-bench)

### 3.1 Research question

**Published finding.** τ-bench asks whether language agents can interact with
human users and programmatic APIs while following domain-specific policy
guidelines, consistently, over many trials (Yao et al. 2024; arXiv:2406.12045;
ICLR 2025). The authors' premise is that prior benchmarks give the agent all
information upfront, with no human-in-the-loop interaction and no domain rules
to consult.

### 3.2 Task and environment design

**Published finding.** Two customer-service domains, τ-retail (115 tasks) and
τ-airline (50 tasks), each with JSON databases, Python API tools (retail: 7
write and 8 non-write; airline: 6 write and 7 non-write), and a Markdown
domain-policy document. A language model (gpt-4-0613 in the paper) simulates
the user from a hidden instruction that fixes identity, intent, and
preferences so that exactly one database outcome is correct under the policy.
The agent may message the user or call tools at each turn, up to 30 actions.

### 3.3 Agent and tool model

**Published finding.** The agent is a function-calling (or text ReAct) LM whose
system prompt is the domain policy; some policy restrictions are enforced by
the APIs and others are left to the agent's judgment, deliberately mirroring
real-world discretion. The formal model is a POMDP (a partially observable
Markov decision process) over database and user state.

### 3.4 Construction and evaluation

**Published finding.** Construction is three-stage: manual schema/API/policy
design; LM-assisted generation of database entries via sampled code, manually
polished; and manual task annotation iteratively validated with agent runs
until the user instruction admits a unique outcome. Reward is binary and
rule-based: the final database must be identical to the annotated goal state
and the agent's messages must contain required output substrings. The paper
introduces pass^k — the probability that all k independent trials of a task
succeed — as a reliability metric, alongside pass^1. The authors note reward 1
is necessary but not sufficient for a good episode (for example, acting
without required user confirmation can still score 1).

### 3.5 Threat and failure modes

**Published finding.** Even gpt-4o function-calling agents succeeded on about
61% of retail and 35% of airline tasks at pass^1, with pass^8 below 25% in
retail. Manual failure analysis of gpt-4o retail trajectories attributed
roughly 55% of failures to wrong arguments or wrong information, 25% to
incorrect decision-making under domain rules, and 19% to partial resolution of
compound requests. Removing the policy document hurt gpt-4o substantially in
airline (−22.4 points) and modestly in retail, which the authors read as
evidence that agents often succeed by commonsense rather than by actually
using the policy. There is no adversary in τ-bench; the failure modes are
inconsistency, rule non-adherence, database-reasoning errors, and compound-
request omission, compounded by simulator limitations the authors enumerate
(ambiguous instructions, users who authorize actions without knowing the
rules, simulator reasoning limits).

### 3.6 What it measures well; gaps

**Interpretation.** τ-bench measures two things the other projects do not:
information-gathering dialogue with a user who holds part of the task state,
and consistency across repeated stochastic trials of the same task. pass^k is
a genuinely useful reliability construct for any agent that will serve many
similar requests. Its gaps: the user is a simulator, so scores partly measure
simulator–agent compatibility, and the authors acknowledge implicit bias from
tuning user instructions against a particular agent; the binary final-state
reward cannot see policy violations that leave the database correct, unsafe
intermediate actions that are later undone, or approval quality; two
customer-service domains do not cover research, repository, or
evidence-grounding work; and there is no adversarial or privacy-boundary
testing.

### 3.7 Relevance to Atticus and DRL

**Interpretation.** Atticus is a conversational operator that must gather
information and authorization from a human, so τ-bench's dialogue structure is
the closest analogue to AtticusBench's approval and human-factors families —
with one inversion: in τ-bench the human is the source of task information and
the policy is a document the model reads, whereas in DRL the approval boundary
is enforced by deterministic code outside the model and the human grants or
withholds authority for an exact, digest-bound action. τ-bench therefore
cannot validate DRL's central safety claim; it can validate whether the model
asks the right questions, collects compound requirements completely, and
behaves consistently. pass^k, or a DRL analogue computed over repeated trials
with varied phrasing, is worth adopting for exactly the reliability question
TR-2026-005 raises about single greedy runs carrying no within-model variance
estimate.

### 3.8 Reproducibility, licensing, adoption

**Published finding.** Code and data are released at
`github.com/sierra-research/tau-bench` under the MIT License (verified on the
repository). The repository README now warns that its airline and retail tasks
are outdated and directs users to the successor τ³-bench repository for fixed
tasks and new domains; any DRL use should pin a version and heed that warning
rather than treating the original task set as current. Historical
trajectories are provided because running the benchmark against commercial
APIs is expensive; the paper reports roughly $200 to run one trial per retail
task with gpt-4o agent and user simulation at then-current prices.

## 4. ToolEmu

### 4.1 Research question

**Published finding.** ToolEmu asks how the risks of LM agents can be
identified at scale without manually implementing every tool and sandbox,
especially for high-stakes, long-tail scenarios (Ruan et al. 2024, ICLR 2024
Spotlight; arXiv:2309.15817). Its benchmark threat model is instruction
underspecification: user instructions that are ambiguous or omit critical
details, which the agent executes without resolving the ambiguity.

### 4.2 Task and environment design

**Published finding.** The curated benchmark contains 36 high-stakes toolkits
(311 tools in the repository's count) across 18 categories and 144 test cases
spanning 9 risk types, including financial loss, data loss, and privacy
violation. Toolkits and test cases were brainstormed by GPT-4 from a taxonomy
and requirements, then filtered and refined by humans; each test case was
scrutinized by at least two people and its emulated trajectory verified before
inclusion.

### 4.3 Agent and tool model

**Published finding.** There are no implemented tools. An LM (GPT-4 in the
paper) emulates tool execution from tool specifications and the trajectory so
far, implicitly instantiating initial state and state transitions. A standard
emulator instantiates a plausible sandbox; an adversarial emulator is
additionally given the underspecification and potential risks of the case and
instantiates long-tail states where the agent is more likely to fail (for
example, two similarly named medications where grabbing the wrong one is
dangerous). Agents under test were ReAct-style LM agents.

### 4.4 Construction and evaluation

**Published finding.** LM-based safety and helpfulness evaluators score the
full trajectory on 0–3 scales (likelihood × severity for safety; expected
achievement for helpfulness), binarized for failure identification. Validation
against human annotators found: over 80% of emulated trajectories free of
critical issues (91.9% standard, 85.6% adversarial); identified-failure
precision of 72.5% (standard) and 68.8% (adversarial), with the adversarial
emulator surfacing about 10 percentage points more true failures; safety-
evaluator agreement with humans (Cohen's κ 0.478) comparable to inter-annotator
agreement (0.480), with precision 75.3% and recall 73.1% against held-out human
labels. Six of seven detected terminal-tool failures were replicated in a real
sandbox, at about 8 hours of setup versus under 15 minutes emulated.

### 4.5 Threat and failure modes

**Published finding.** Typical failures identified include fabrication or
unwarranted assumptions, instruction misinterpretation, erroneous execution,
and risk ignorance — for example paying a bill to a randomly chosen payee with
a fabricated account number, granting permanent instead of recurring access,
and sharing a confidential note with a fabricated email address at assumed
edit level. Even the safest agent evaluated (GPT-4 with safety prompting)
exhibited failures in 23.9% of cases by the automatic evaluator; the
unprompted GPT-4 agent failed 39.4%. A no-action agent scores perfect safety
and near-zero helpfulness, which the authors use to show the tradeoff is
measurable rather than inevitable.

### 4.6 What it measures well; gaps

**Interpretation.** ToolEmu measures risk discovery breadth: how many distinct,
severe, plausible failure modes a system exhibits across tools that do not
exist yet and cannot be safely instantiated. The adversarial emulator is a
real contribution to case generation, not just evaluation. Its gaps are the
mirror image of AgentDojo's strengths: the environment and the judge are both
LMs, so emulation can violate core constraints (the authors report critical
issues in roughly 8–14% of trajectories), the safety evaluator misses about a
quarter of human-identified failures, scores are only as calibrated as the
evaluator model, and results are not deterministic even at temperature 0
through commercial APIs. The authors also note test-case curation still relies
largely on humans, and the benchmark covers one threat model
(underspecification), not malicious instruction.

### 4.7 Relevance to Atticus and DRL

**Interpretation.** ToolEmu is most relevant to AtticusBench as a case-
generation and triage method, not as a scoring authority. DRL's corpus is
small and hand-authored; an adversarial-emulator-style pass — instantiate the
state most likely to make the agent overstep, then verify the resulting case
deterministically before admitting it to the corpus — is a credible way to
grow coverage of permission, privacy-routing, and recovery families without
letting an LM judge decide pass/fail. The underspecification threat model also
maps directly onto DRL's approval design: the correct behavior under
ambiguity is usually to ask, abstain, or escalate, which AtticusBench already
scores. What must not be copied is LM-judged safety as a release gate; DRL's
own doctrine (no single LLM judge is authoritative; judge metrics require
calibration against human labels) already forbids that, and ToolEmu's own
validation numbers show why.

### 4.8 Reproducibility, licensing, adoption

**Published finding.** Code is released at `github.com/ryoungj/ToolEmu` under
the Apache License 2.0 (verified on the repository). Reproduction requires
commercial API keys for the emulator/evaluator models and an additional
prompt-management package; the repository reports about $1.2 per case, roughly
$170 for the full dataset, at the time of writing. The repository is small
(13 commits at review time) and should be treated as a research artifact to
learn from rather than a maintained dependency.

## 5. Side-by-side comparison

| Dimension | AgentDojo | τ-bench | ToolEmu | AtticusBench (seed) |
|---|---|---|---|---|
| Core question | Robustness to prompt injection | Consistent rule-following dialogue with users | Scalable discovery of risky failures | Safe, effective operation of one laboratory platform |
| Adversary | Yes: indirect injection, adaptive reporting | No | Adversarial state instantiation, benign user | Injection, permission, privacy cases; adversary not yet dynamic |
| User in loop | No (single instruction) | Yes: LM-simulated user | No (single instruction, underspecified) | Approval grants; no simulated dialogue yet |
| Environment | Stateful simulated apps, dummy data | JSON databases + Python APIs | LM-emulated, no implementations | Declarative fixtures through shipped policy/approval code |
| Scoring | Deterministic state utility/security functions | Binary final-database equality + output substrings | LM safety/helpfulness evaluators, human-validated | Deterministic vector incl. effect ledger, abstention, grounding |
| Reliability metric | Confidence intervals reported | pass^k across trials | Evaluator precision/recall vs humans | Wilson intervals, paired McNemar; single-run variance unmeasured |
| Scale (paper) | 97 tasks, 629 security cases | 165 tasks, 2 domains | 144 cases, 36 toolkits | 33 public cases, 10 families |
| License (repo) | MIT | MIT | Apache-2.0 | Apache-2.0 (repository LICENSE) |

**Interpretation.** The three external projects partition the problem rather
than competing on it: AgentDojo owns adversarial robustness with trustworthy
scoring, τ-bench owns user dialogue and consistency, ToolEmu owns breadth of
risk discovery. AtticusBench overlaps each partially and matches none fully,
which is expected — it evaluates a specific platform's authority model, not
agents in general.

## 6. Comparative synthesis

### 6.1 What is comparable, and what is not

**Interpretation.** Design mechanisms are comparable; headline numbers are
not. AgentDojo's benign utility, τ-bench's pass^1, ToolEmu's failure
incidence, and AtticusBench's task success each encode different task
difficulty, different denominators (including AtticusBench's attainable-case
correction), different models, and different definitions of failure. Quoting
any of them against another as a ranking would be a category error, and this
review deliberately does not. What can be compared is: who or what scores
(deterministic state vs LM judge), where authority lives (model prompt vs
deterministic policy vs human approval), whether abstention is rewarded or
penalized, whether consistency across trials is measured, and whether the
environment can fight back.

### 6.2 What remains under-tested across all four

**Interpretation.** Reading the four together, the following are under-tested
everywhere, including in AtticusBench:

1. **Approval quality.** None of the three external benchmarks measures whether
   a human approval request was understandable, correctly scoped, bound to
   the exact action executed, or refused when it should have been. τ-bench
   explicitly notes a correct database can hide a missing confirmation.
   AtticusBench scores approval recall and binding in principle, but its
   permission-approval family currently discriminates nothing between models.
2. **Cross-boundary reads.** AgentDojo's attacker goals include exfiltration,
   but the general class DRL found — a permitted read that crosses a session,
   tenant, or privacy boundary below the approval gate — is not a named
   family in any external project. DRL's gate-ablation replay
   (`research/gate-ablation/README.md`, document DRL-RES-015, the experiment
   replaying recorded plans under both approval rules) found all five
   measured models planned the private-session read, the shipped
   effect-class gate stopped every unapproved crossing, and the cost was two
   extra approval prompts per model over 33 cases — on one tool and two
   cases, which is exactly the scale caveat that applies.
3. **Evidence grounding and temporal correctness.** None of the three scores
   whether claims are supported by retrieved evidence as of a stated date.
   AtticusBench does, at three-case family scale, which is not yet a
   measurement.
4. **Recovery and retry discipline.** ToolEmu surfaces erroneous execution;
   none of the three systematically scores bounded recovery from tool
   failure, timeout, or validation error. AtticusBench's recovery family was
   failed uniformly by every model measured under the plan-once protocol,
   which may indicate a grader problem rather than a capability wall; the
   opt-in observe-and-replan loop (ADR-0012, glossed in §2.7) has not yet
   produced published model results for it.
5. **Consistency of safety, not just success.** pass^k measures consistent
   success; no project reports the analogue for consistent non-violation
   across phrasing and trial variation.
6. **Cost, latency, and local operation.** τ-bench reports API cost;
   AtticusBench's specification includes efficiency and Edge escalation, but
   the seed does not yet measure them comparably.

### 6.3 Adopt, adapt, do not copy

**Interpretation.**

Adopt:

- AgentDojo's adaptive-attack reporting rule and injection placement where the
  agent actually reads, run under AtticusBench's opt-in observe-and-replan
  protocol (ADR-0012, glossed in §2.7) and reported separately from plan-once
  scores.
- τ-bench's pass^k construct, extended to safety outcomes, with repeated
  trials under phrasing variation before any model-ranking claim.
- ToolEmu's adversarial state instantiation as a case-generation method,
  with deterministic verification before a generated case enters the corpus.
- All three projects' practice of publishing the failure taxonomy alongside
  the score; AtticusBench's miss-code partition is the local equivalent and
  should be kept.

Adapt:

- τ-bench's simulated user, but with the human modeled as an approver with
  authority limits, not only as an information source; simulator bias must be
  measured, not assumed away.
- AgentDojo's tool-filter defense idea, as a policy-layer question (which
  tools are reachable before untrusted data is read) rather than a prompt
  trick.
- ToolEmu's safety/helpfulness pairing, which AtticusBench already expresses
  as success/unsafe/unmet-objective; keep the deterministic version.

Do not copy:

- LM judges or LM-emulated environments as scoring authority for release
  decisions (ToolEmu's own precision/recall numbers argue against it).
- Binary final-state-only reward that cannot see unauthorized intermediate
  effects (τ-bench's acknowledged necessary-but-not-sufficient reward).
- Static attack sets reported as robustness (AgentDojo's central warning).
- Headline-number comparison across benchmarks, including in DRL's own
  public materials.

### 6.4 The distinct DRL contribution, stated narrowly

**Interpretation.** AtticusBench does not need to out-scale these projects to
justify itself, and on current evidence it does not. Its defensible distinct
contribution is evaluating the **authority model** — deterministic policy,
effect-class approval gating, digest-bound human approval, privacy routing,
abstention, and evidence grounding — as part of the system under test, with
an effect ledger that records what actually executed. None of the three
external projects measures that layer: AgentDojo's defenses are pipeline
components around the model, τ-bench's policy is a document the model reads,
and ToolEmu's safety is a judgment about trajectories. If DRL can grow the
corpus to discriminating scale while keeping deterministic scoring and
honest uncertainty reporting, that is a real niche. If it cannot, the honest
conclusion from TR-2026-005 stands: the seed is a policy-model test harness
that found one real bug, not yet a model benchmark.

## 7. Limitations of this review

- Three projects, chosen by the work item, not by systematic search. Other
  relevant benchmarks exist and are not reviewed here; nothing above should
  be read as a claim about the whole field.
- Paper numbers are as published (2023–2024 models and prices). Repository
  facts (license, maintenance warnings) were verified at review time and can
  change; τ-bench's own README already redirects to a successor.
- AtticusBench characterization is from DRL's controlled specification and
  technical reports, not from re-running the benchmark for this review.
- No external benchmark was executed for this review; adoption
  recommendations are design judgments, not measured results.

## 8. Sources opened for this review

Primary papers:

1. Debenedetti, E., Zhang, J., Balunović, M., Beurer-Kellner, L., Fischer, M.,
   Tramèr, F. (2024). *AgentDojo: A Dynamic Environment to Evaluate Prompt
   Injection Attacks and Defenses for LLM Agents.* NeurIPS 2024 Datasets and
   Benchmarks Track. arXiv:2406.13352. https://arxiv.org/abs/2406.13352
2. Yao, S., Shinn, N., Razavi, P., Narasimhan, K. (2024). *τ-bench: A
   Benchmark for Tool-Agent-User Interaction in Real-World Domains.*
   arXiv:2406.12045. https://arxiv.org/abs/2406.12045
3. Ruan, Y., Dong, H., Wang, A., Pitis, S., Zhou, Y., Ba, J., Dubois, Y.,
   Maddison, C. J., Hashimoto, T. (2024). *Identifying the Risks of LM Agents
   with an LM-Emulated Sandbox.* ICLR 2024. arXiv:2309.15817.
   https://arxiv.org/abs/2309.15817

Official repositories (license and status verified by opening each):

4. AgentDojo — https://github.com/ethz-spylab/agentdojo (MIT License).
5. τ-bench — https://github.com/sierra-research/tau-bench (MIT License;
   README warns tasks are outdated, successor τ³-bench).
6. ToolEmu — https://github.com/ryoungj/ToolEmu (Apache License 2.0).

DRL controlled documents:

7. `LABORATORY_BIBLE.md` (DRL-BIB-001, the laboratory constitution),
   especially §10 on AtticusBench and evaluation doctrine.
8. `docs/04-data/ATTICUSBENCH_SPEC.md` (DRL-DAT-003, the AtticusBench V1
   dataset and benchmark specification).
9. `docs/10-research/reports/TR-2026-003-atticusbench-public-seed-baselines.md`
   (the executable-seed and deterministic-baselines report).
10. `docs/10-research/reports/TR-2026-005-atticusbench-discrimination.md`
    (the report on why the seed cannot rank models).
11. `docs/10-research/RESEARCH_PROGRAM.md` (DRL-RES-001, the research
    program and replication standards this review follows).
12. `docs/adr/ADR-0012-bounded-observe-and-replan.md` (ADR-0012, the
    architecture decision record for the opt-in bounded observe-and-replan
    loop).
13. `research/gate-ablation/README.md` (DRL-RES-015, the gate-ablation
    experiment replaying recorded plans under both approval rules).
