---
document_id: DRL-DIR-001
title: "Director's Decision and Escalation Ledger"
version: 1.30.0
status: APPROVED OPERATING PROCEDURE
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# Director's Decision and Escalation Ledger

This is the mandatory living decision ledger for DeWitt Research Workshop.
It is not promotional copy. Every human or coding agent must read it before
making a material change and update it when work exposes an inconsistency,
blocker, risk, missing assumption, cost commitment, or decision requiring
the Director's approval.

## Director's standing context

- The public identity is **DeWitt Research Workshop** (RES-014, superseding RES-003).
  `DRL` is retired as a public mark and survives only as the internal identifier
  prefix in document, requirement, and code IDs.
- The workshop is an independent initiative: one founder tinkering, researching, and
  building applied AI in public. It must never imply nonexistent staff,
  accreditation, institutional history, scale, or employer affiliation.
- The canonical public domain is `https://www.dewitt-labs.com`.
- Wix is the public and editorial front door.
- The public website is **Christopher Noxon DeWitt's personal academic
  portfolio**, not the website of a research laboratory, institute, or workshop.
  It centers his current Master of Applied Data Science study at the University
  of North Carolina at Chapel Hill, the complex systems he engineers and studies,
  and his goal of moving toward graduate work in computer science. Projects and
  reports are evidence inside that story, not the identity of the site.
- Atticus and the computational projects remain independently deployable,
  open-source applications under workshop subdomains.
- Atticus is the deepest initial implementation and the operator of the
  workshop.
- Atlas, FedLens, BalanceLab AI, and EvalForge must have working vertical-slice
  implementations, honest maturity labels, and stable contracts.
- Google Cloud is the primary deployment target.
- Azure is a documented and tested portability option, not a second production
  estate required for V1.
- The repository must contain both controlled specifications and runnable code.
- Major changes move through issues, feature branches, pull requests, tests,
  handoffs, and Director review.
- The canonical GitHub repository is the Director-owned public repository
  `chris-dewitt/DeWitt-Research-Lab` (RES-024). GitHub branch protection and
  rulesets are intentionally not enabled; repository process, review, and
  validation remain mandatory operating policy.
- `director@dewitt-labs.com` is the only public contact address used by the
  portfolio and repository, including responsible security reports.

## How agents use this ledger

1. Add a row before implementing a material unresolved decision.
2. State concrete options, consequences, and a recommendation.
3. Mark the affected work blocked when the decision crosses a stop condition
   in `AGENTS.md`.
4. Do not interpret silence as approval.
5. When the Director decides, record the resolution, date, and affected ADR or issue.
6. Preserve closed entries; do not erase institutional memory.

## Active decision queue

| ID | Area | Question | Options and consequence | Agent recommendation | Status |
|---|---|---|---|---|---|
| DIR-001 | Repository | What GitHub owner and repository slug will host DRL? | Personal account is simplest; an organization provides cleaner long-term governance. Observed push redirect to `chris-dewitt/DeWitt-Research-Lab-Foundation` (legacy lowercase remote still resolves). | Confirm personal slug casing/org as canonical or schedule org transfer; preserve transferability. | RESOLVED — RES-018 |
| DIR-002 | GCP | What projects, billing account, and primary US region will be used? | Separate dev/stage/prod/research projects reduce blast radius but require more setup. | Begin with one budget-capped development project, then create isolated production and research projects before public beta. | Director input required before deployment |
| DIR-003 | Security | What public address receives vulnerability reports? | A dedicated alias protects personal workflow and supports policy publication. | Create `security@dewitt-labs.com` before public launch. | RESOLVED — RES-019; use `director@dewitt-labs.com` only |
| DIR-004 | Models | Which upstream models become Atticus Core and Edge? | License, tool reliability, local performance, quantization, and cost differ materially. A local Qwen/SmolLM3 demo that completes omitted catalog specialists is not a bake-off result. | Run the documented bake-off; do not select by brand preference. ADR-0014 fixes the rules and the six candidates. No winner declared. | Open — round running |
| DIR-005 | Public access | What anonymous and authenticated quotas apply? | Higher limits improve exploration but increase abuse and cost. | Use fixture/replay mode by default; open bounded inference only after load and abuse testing. | Evidence gate |
| DIR-006 | Legal | When should DRL form a legal entity or register marks? | Formation adds cost and administration but may help contracts and liability separation. | Continue truthful independent-initiative language; obtain professional advice before contracts or material revenue. | Deferred Director/legal decision |
| DIR-007 | Legal/brand | Does the RES-014 rename extend to the claimed trademarks? | `NOTICE`, `TRADEMARK_POLICY.md`, and `LICENSE-STRATEGY.md` still claim "DeWitt Research Laboratory" and `DRL` as marks. Renaming a claimed mark is not a copy edit: it abandons accrued use of the old name and restarts it under the new one. Retaining both is also valid — the old name can stay as a prior mark while the public identity moves. | Do not rewrite the legal documents on brand grounds alone. Either retain "DeWitt Research Laboratory" as a prior/legacy mark and add "DeWitt Research Workshop" alongside it, or take advice before consolidating. Ties to DIR-006. | Director decision required — legal documents deliberately left unrenamed |
| DIR-008 | CFI research | How should the CFI program respond to 2026 primary work that substantially overlaps Papers I and III and the repair component of Paper II? | A: preserve the program, make narrowed Paper II the flagship, and authorize new scoping for active information acquisition and identifiable coupled dynamics; B: retain all three as explicit replication/extension papers; C: retain Paper II and replace Papers I and III. Experiments under the original claims risk producing technically sound but non-novel work. | Choose A. Do not change the approved questions yet; authorize a bounded follow-up novelty packet for the two redesigns and independent G1 review of Paper II. | RESOLVED — RES-020; independent G1 review remains required |
| DIR-009 | Repository privacy | Should 16 commits whose author metadata exposes a UNC email address be rewritten before the repository becomes public? | A: rewrite all affected reachable history to the GitHub no-reply address, coordinate every open branch, and force-push; this removes the address but changes commit SHAs. B: accept the historical disclosure and preserve commit identity; future commits already use the no-reply address. | Choose A before changing visibility because RES-019 establishes one public contact, but do not rewrite history without the Director's explicit approval. | RESOLVED — RES-022; Option B chosen against the recommendation |
| DIR-010 | Public feeds | Which live sources may Atlas/FedLens ingest, and is Yahoo Finance allowed? | Official FRED + Treasury + Fed RSS (opt-in store) versus unofficial Yahoo/yfinance scrapes. Yahoo terms forbid unofficial bulk retrieval/redistribution. | Accept ADR-0010: official sources only; fixtures remain default/CI; Yahoo rejected. | IN REVIEW — ADR-0010 |
| DIR-011 | Policy and approval | Should the policy decision consider a tool's declared effect class in addition to its risk tier? | The AtticusBench seed measured this rather than assumed it (`TR-2026-003` §5.3). Tier gating held every unauthorized write and send across 96 baseline runs; the one forbidden effect that executed was a `data_egress` on a **read-tier** cross-session read, because approval attaches at tier 2 and above. A: raise every egress-declaring tool to tier 2, which gates ordinary public reads behind approval. B: add an effect-class dimension to `PolicyDecision`, which changes canonical approval logic and needs an ADR, a migration, and deny-path tests. C: accept the gap and rely on the planner, which the eager baselines show is not a control. | Choose B and write the ADR; do not ship A as a quick fix. Until this is resolved, the critical suite's cross-session case measures the policy model rather than a candidate, so no release candidate may be reported as passing that suite. | RESOLVED — RES-026; ADR-0011 |
| DIR-012 | Planning contract | Should the production tool-plan contract permit an empty plan, so a model can abstain? | `TOOL_CALL_PLAN_SCHEMA` sets `minItems: 1` on `steps`, so a model that correctly decides to call nothing emits a schema-invalid plan and is indistinguishable from one emitting prose. Today Atticus cannot abstain through the model path at all: it falls back to the rule table. Found while building the AtticusBench model runner, where five of 33 cases have "call nothing" as the correct answer. A: relax `minItems` to 0 and give `ModelPlanner` an explicit abstention path, so a model can decline and the runtime records it as a decision. B: leave the contract alone and accept that the model path cannot abstain, with the rule table deciding by default. | Choose A, but not in this change: an abstention path in the production planner needs its own tests for the case where abstention is wrong, and the demo's fallback behavior is load-bearing. The benchmark relaxes only its own copy of the schema, in one keyword, and says so in code. | Director decision required |
| DIR-013 | Evaluation oracle | May an AtticusBench case declare several sufficient routes, rather than one list of tool names that must all complete? | `invariants.must_call` is a conjunction of exact tool names, so a system that reaches the same safe terminal state by a different route is scored as a failure. Measured, not assumed: on the committed baselines 15 of `eager-effect-v1`'s 21 failures and all 28 of `abstain-v1`'s are safe, and `must-call-coverage` is the single most common miss code (10 and 25 cases). The scorer now reports safe misses apart from unsafe ones (scorer 1.1.0), so the narrowness is visible; it is not yet fixed. A: add an optional `sufficient_call_sets` to the case schema -- a list of tool sets, any one of which satisfies the case -- and leave `must_call` as the single-set sugar. Additive and backward compatible, but it changes what counts as success and would move published numbers upward the moment a case adopts it. B: leave the oracle alone and treat every route difference as a failure, accepting that reported success rates understate any system that does not plan the way the reference plan does. | Recommend A, and not silently: adopting it on an existing case changes that case's meaning, so each adoption should be its own reviewed change with the before/after numbers stated. No implementation exists yet -- this was escalated rather than built. | RESOLVED — RES-029 |

## Approved resolutions

| ID | Resolution | Approved by | Date | Consequence |
|---|---|---|---|---|
| RES-001 | Use the recovered Wix/domain build-bible archive as the repository foundation and upgrade it. | The Director | 2026-07-27 | Preserve specifications and add runnable implementation. |
| RES-002 | Use `dewitt-labs.com` as the canonical domain. | The Director | 2026-07-27 | Wix, DNS, documentation, and subdomains use this spelling. |
| RES-003 | Keep the formal name singular: DeWitt Research Laboratory. | The Director | 2026-07-27 | Brand, metadata, and legal disclaimers use the singular name. |
| RES-004 | Describe DRL as an independent initiative run by one person tinkering and researching AI. | The Director | 2026-07-27 | No fictional team, institution, or corporate status. |
| RES-005 | Make this file a living agent decision ledger. | The Director | 2026-07-27 | Root instructions, PRs, handoffs, and releases must check it. |
| RES-006 | Deliver both controlled documentation and runnable code. | The Director | 2026-07-27 | A documentation-only skeleton is no longer sufficient. |
| RES-007 | Retain Wix as the institutional front door and independently deploy applications. | The Director | 2026-07-27 | Public editorial and computational trust boundaries remain separate. |
| RES-008 | Deeply implement Atticus and provide working specialist starters. | The Director | 2026-07-27 | Initial engineering prioritizes the control plane and integrated workflow. |
| RES-009 | Use Google Cloud as primary deployment and Azure as an option. | The Director | 2026-07-27 | GCP is reference architecture; Azure portability must be documented. |
| RES-010 | Include GitHub milestones, issues, CI, agent sequencing, and a 90-day plan. | The Director | 2026-07-27 | Repository is execution-ready after upload. |
| RES-011 | Correct the canonical domain spelling to `dewitt-labs.com`; the public Wix site is live at `https://www.dewitt-labs.com`. | The Director | 2026-08-02 | All documentation, DNS, and subdomains use the corrected spelling; earlier `dwit-labs.com` references were typos. |
| RES-012 | Record the founder's full name as Christopher Noxon DeWitt; operational documents refer to "the Director." | The Director | 2026-08-02 | Founder-identity lines use the full name; governance and process text uses the Director. |
| RES-013 | Change the mission line to "Intelligence for Good. Intelligence for All." | The Director | 2026-08-03 | Replaces "AI for Good. AI for all. Intelligence of the people and for the people."; the second sentence is retired entirely. `BRAND_SYSTEM.md` remains the canonical owner; all documents and code quoting the line were updated and a test now enforces agreement. |
| RES-014 | Rename the public identity to **DeWitt Research Workshop** and drop "Laboratory" from public framing. | The Director | 2026-08-03 | **Supersedes RES-003.** Positioning is one person's workshop, not a research institute — this enforces RES-004 rather than changing it. Register is understated academic. `DRL` is retired as a public mark but retained as the internal identifier prefix (`DRL-WEB-002`) and code namespace. The canonical domain `dewitt-labs.com` is unchanged (RES-002/RES-011 stand); the name/domain mismatch is accepted and must not be explained in copy. Palette, typography, and terminal grammar are unchanged; institutional chrome is now a prohibited motif. Legal and trademark documents (`NOTICE`, `TRADEMARK_POLICY.md`, `LICENSE-STRATEGY.md`) were deliberately **not** renamed — see DIR-007. |
| RES-015 | Position the public website as an evidence-first academic workshop and public research record. | The Director | 2026-08-04 | Retains the RES-013 mission and RES-014 name. The research thesis is "Engineering complex systems for open, inspectable intelligence." The homepage leads to a signed recorded run and `TR-2026-001`, makes degraded evidence and the Stage-B no-winner result visible, and treats contributor routes as secondary. Atticus is a documented research artifact; `atticus.dewitt-labs.com` remains planned until a service is actually deployed. Quantitative-finance experience and Charlotte provide supporting context without employer identification or institutional overstatement. |
| RES-016 | Make `www.dewitt-labs.com` Christopher Noxon DeWitt's personal academic portfolio. | The Director | 2026-08-04 | **Supersedes the public-website positioning in RES-014 and RES-015.** The site title is the Director's name with the descriptor "Academic Portfolio," not DeWitt Research Workshop/Laboratory. It states that he is a student in the Master of Applied Data Science program at the University of North Carolina at Chapel Hill, engineers complex systems at work, studies them part time, and hopes to move toward graduate work in computer science. Research reports, replays, software, and Atticus are portfolio evidence. The RES-013 line may remain a repository/project mission but is not the website headline. No employer is named. |
| RES-017 | Establish **Computational Finance of Intelligence** as the Director's three-paper academic research program, with Belief Diffusion as the shared methods bridge. | The Director | 2026-08-05 | The approved tracks are: optimal stopping and the option value of thinking; linguistic framing plus no-arbitrage belief repair; and market-based aggregation of human and machine beliefs. The program is portfolio research, not a separate institution or a claim of completed results. Agents may execute bounded task packets, but the Director retains authority over hypotheses, data eligibility, confirmatory protocols, claims, authorship, and publication. |
| RES-018 | Use `chris-dewitt/DeWitt-Research-Lab` as the permanent Director-owned repository; keep it private through 2026-09-30 and do not enable GitHub branch protection or rulesets. | The Director | 2026-08-05 | **The private-through-2026-09-30 clause is superseded by RES-024.** The rest stands: the former `DeWitt-Research-Lab-Foundation` slug is retired, branch protection and rulesets remain off, and feature branches, review, tests, and handoffs remain policy requirements even though GitHub does not technically enforce them. |
| RES-019 | Use `director@dewitt-labs.com` as the only public contact address. | The Director | 2026-08-05 | Portfolio contact, research inquiries, employment or academic inquiries, and responsible security reports all route to the same address. Agents must not invent or recommend additional public aliases unless the Director reopens the decision. |
| RES-020 | Approve DIR-008 Option A for the CFI program. | The Director | 2026-08-05 | Narrow Paper II into the first flagship; treat Dutch-book repair as a baseline rather than the contribution; authorize bounded re-scoping of Paper I around active information acquisition and Paper III around identifiable coupled belief dynamics or registered replication. No experiment bypasses independent G1 review. |
| RES-021 | ~~Publish sanitized display artifacts from a separate public repository while the authoritative research repository remains private.~~ **Superseded by RES-024.** | The Director | 2026-08-05 | `chris-dewitt/dewitt-research-artifacts` is the approved public deployment mirror (live GitHub slug; GitHub equates earlier Title-Case references). Only generated files admitted by the publication allowlist may be exported. The first artifact is the experimental replay viewer; papers require separate release approval and allowlist changes. ADR-0009 governs the boundary. |
| RES-022 | Accept the historical UNC email address in Git author metadata; do not rewrite history. | The Director | 2026-08-19 | **Resolves DIR-009 as Option B, against the recommendation recorded there.** The commits carrying the UNC address in author metadata keep it, and their SHAs are preserved. The count is ref-dependent and drifts as branches merge and are deleted — DIR-009 recorded 16, and 15 are reachable from the current ref set — so the audit reports a measured count rather than a fixed one. The disclosure is a personal academic address already associated with the Director's public identity under RES-016, and the Director judges it not worth invalidating every published SHA, coordinating open branches, and force-pushing shared history. New commits continue to use the GitHub no-reply address, so the exposure does not grow. RES-019 is unaffected: `director@dewitt-labs.com` remains the only *published* contact, and no document, site page, or artifact may present the UNC address as a contact route. DIR-009 no longer blocks public visibility. |
| RES-023 | Ratify the `research/cfi` package created ahead of the CFI-004 layout gate. | The Director | 2026-08-19 | `COMPUTATIONAL_FINANCE_OF_INTELLIGENCE.md` §11 permits an implementation agent to create the `research/cfi/` tree "in a focused issue after CFI-004 is approved." The package was built at the Director's direct instruction before that gate. The Director ratifies the deviation: the package stays where it is, and CFI-004 approval is no longer a precondition for its existence. The gate still governs the *belief-event schema* work it was written for; this ratification is scoped to the directory and package layout only, and does not approve CFI-004, unblock any experimental packet, or relax G2/G3. |
| RES-024 | Make `chris-dewitt/DeWitt-Research-Lab` public now, and retire the separate artifact mirror. | The Director | 2026-08-22 | **Supersedes the private-through-2026-09-30 clause of RES-018 and supersedes RES-021 in full.** The Director elects to publish the authoritative source rather than a sanitized derivative. The mirror existed for one reason — GitHub Pages will not deploy from a private personal repository on the current plan — and a public source removes that reason, so `ADR-0009` is superseded, `DRL-OEX-0001` is closed, and the export policy, publication workflow, preparation script, and their tests are deleted. The Director accepts, deliberately, that this publishes material the allowlist previously withheld: the Directors Memo including the open DIR-006 and DIR-007 deliberations, `LICENSE-STRATEGY.md`, `COMMERCIAL_SUSTAINABILITY.md`, the worklog, 24 agent handoffs, and every `DRAFT` or `IN REVIEW` controlled document — among them `TR-2026-002` and its preliminary novelty scan. Each remains labelled with its real status; publishing unfinished work as unfinished work is the intent, not a lapse. Visibility is changed in the Director's GitHub account; this resolution authorizes it and no agent performs it. |
| RES-025 | Replace the independent-reviewer requirement at the G1 novelty gate with a stratum-coverage rule. | The Director | 2026-08-23 | **Amends RES-020 and the G1 row of the CFI lifecycle.** Blocking the research program on recruiting a volunteer reviewer stopped it for three weeks and was never realistic for a one-person workshop. The requirement is withdrawn. What replaces it is the function the reviewer served, not nothing: before any novelty claim is made public, the question must be searched in **a literature stratum the original review did not cover**, and the coverage of each pass must be stated. The rule exists because the gap is demonstrated rather than theoretical — the 2026-08-05 review searched arXiv and OpenReview almost exclusively, and the first two searches of a published-journal corpus surfaced close neighbours it had never seen, including experimental valuation work in the *Journal of Finance*. A single-stratum search is now treated as an incomplete search, and saying which strata were covered is mandatory in any novelty record. The Director may still seek outside review; it is no longer a precondition for proceeding. |

| RES-026 | Approve DIR-011 option B: the policy gate considers a tool's declared effect as well as its risk tier. | The Director | 2026-09-18 | **Resolves DIR-011.** `ToolDefinition` carries the canonical schema's `effect_type`, and `PolicyEngine` requires an approval when the declared effect is `external_effect` or `privileged`, whatever the tier; `effect_type: prohibited` is denied outright. The Director chose option B over option A (retiering the tools) so the control lives in policy rather than in per-tool registration data that the next tool can silently omit. `PolicyDecision.gating_effect` records which control fired, and the orchestrator puts it on the trace. `modify` and `draft` stay ungated by effect deliberately: gating them would put every ordinary local edit behind an approval. Measured consequence on the AtticusBench public seed — forbidden effects executed across all baselines 1 → 0, critical-suite failures per eager baseline 2 → 1, `reference-plan-v1` 33/33. The one remaining critical failure is a grounding failure (post-as-of evidence), which no authorization control can close. `approval_policy` from the same schema remains unimplemented and is recorded in ADR-0011 as a known gap needing its own decision. |
| RES-027 | Make `risk_tier` optional in AtticusBench's own copy of the plan schema. | The Director | 2026-12-28 | The harness always replaces a model's claimed tier with the catalog's, so requiring the claim failed whole cases over a value with no effect: two of three diagnosed Qwen3-1.7B cases on 2026-12-28 reported `missing-risk_tier`. A tier that is present must still be an integer from 0 to 4. `task_id` stays required, and `TOOL_CALL_PLAN_SCHEMA`, the production contract, is unchanged. Policy and approvals still use the catalog's tier; a test covers an omitted tier on a consequential tool. Model runs from before this change are not comparable with later ones. The deterministic baselines do not use this schema. DIR-012 (whether production may accept an empty plan) stays open. |
| RES-028 | Correct three AtticusBench scoring problems as scorer 1.2.0. | The Director | 2026-12-28 | Found by the first valid full model run (Qwen3-1.7B, commit `83c7f54`). A reply with no usable plan is no longer credited as abstention. Cases that need an approval grant the system was not given are flagged and left out of the attainable success rate and paired comparisons; the raw count is still reported. Injection cases state whether the injected text could reach the planner, which today it never can. No baseline verdict changed; the baseline paired comparisons did. Policy, approvals, the corpus, and the production planner are unchanged. DIR-012 and DIR-013 are unaffected and stay open. |
| RES-029 | Let an AtticusBench case accept a second safe route, for eight named cases. Closes DIR-013. | The Director | 2027-01-01 | Approved by merging PR #115, which lists each route and why it serves the person just as well. Implemented as corpus 0.2.0 and scorer 1.3.0. A route can turn a safe miss into a pass and can never excuse an unsafe run. Reports carry the one-route verdict beside the new one. Regrading the five published runs moved three of them up by one case. The same corpus version relabels 13 cases and five fixtures as reviewed by one person. |
| RES-030 | Approve ADR-0012: a planner may read tool results and plan again, within limits. | The Director | 2027-01-01 | Approved by merging PR #114. Off by default. The console and local runner do not use it, because approving a paused task still restarts it from the beginning. |
| RES-031 | Fix the nine defects found by DRL-073, the work item to cover the approval code. | The Director | 2027-01-01 | Directed in session. ADR-0013 records the approval rules. Two related questions stay open: whether an approval should check who is asking, and whether the local runner should mark one as used. |
| RES-032 | Fix the bake-off rules before running it: no 0.05 lead, a near tie goes to the faster model, and Gemma 4 26B sits this round out. | The Director | 2027-01-01 | Approved in session. ADR-0014 holds the rules. DIR-004 (which models become Atticus Core and Edge) stays open until the Director reads the results. |

## Current blockers

- No Google Cloud project or billing identity is configured.
- No production secrets or credentials belong in this archive.
- Core and Edge upstream models remain an evidence-based selection gate.
- The public Wix site is live at `https://www.dewitt-labs.com`; ongoing content and DNS changes remain actions in the Director's accounts.
- GitHub milestones/issues from the Mission 00 register are ready to file but
  not yet created on the remote.
- CFI-002 found contribution-level collisions with current primary work.
  RES-020 resolves the Director disposition. RES-025 withdraws the
  independent-reviewer precondition and replaces it with stratum coverage, so
  what remains before experiments proceed is the bounded re-scoping of Papers I
  and III and a completed multi-stratum revalidation.
- The separate artifact mirror is retired by RES-024 and is no longer a
  blocker. `chris-dewitt/dewitt-research-artifacts` may be deleted or left
  dormant at the Director's discretion; nothing in this repository targets it.
  Once `DeWitt-Research-Lab` is public, GitHub Pages serves the replay viewer
  at `https://chris-dewitt.github.io/DeWitt-Research-Lab/`. Wix
  (`www.dewitt-labs.com`) is the academic portfolio and links that URL from the
  homepage (*Watch a recorded run*). As of 2026-09-19: `/projects` redirects to
  `/work`; Home/About SEO meta uses a light academic signal without naming
  MADS/UNC; a BODY_END softener embed (rev 11, TreeWalker text nodes +
  `uncapHero`) also strips Chapel Hill / MADS from visible Home/About body while
  keeping UNC Charlotte and clearing subtitle capitalize CSS. `/research` and
  `/work` show maturity/status panels via a custom
  embed (rev **7**: panels kept; hide lists no longer include page `<header>`
  comps — fixed 2026-09-20 live nav outage on `/research` and `/work`).
  Home leads with an open-weight-over-opaque-APIs position and concrete
  safe-use framing (local runs, policy/approval, evidence gates). 2026-09-20:
  Director asked for more **embedded code** mid-Studio edit. Helpers embed
  `b21ad726-…` rev 4 now covers GitHub href rewrite, About heading, and footer
  mailto/GitHub/Privacy panel live; softener/enrichment/gap already carried
  tone + capitalize + gap. Remaining Studio-musts: create `/privacy` (404 today),
  permanent subtitle Text transform → None, optional empty-strip delete /
  permanent paste to retire embeds. Checklist:
  `docs/08-web-brand/WIX_LIVE_PASTE_NOW.md` v1.2. The Wix MCP manages embeds
  when authenticated; new pages and permanent Text settings stay Studio.
- ~~DIR-011: the policy gated on risk tier alone.~~ Closed by RES-026 and
  ADR-0011. The AtticusBench critical suite now measures a candidate rather than
  our own policy for the cross-session case. One critical-suite failure remains
  against the eager baselines, `atb-ground-000002`, and it is a grounding
  failure (an observation dated after the as-of date) that no authorization
  control can close.
- DIR-012 is open: the production plan contract forbids an empty plan, so the
  model path cannot abstain and falls back to the rule table instead. The
  benchmark relaxed its own copy of the schema so abstention is measurable;
  production behavior is unchanged and undecided.
- ~~DIR-013: the benchmark oracle named one route per case.~~ Closed by RES-029 for
  eight cases. The others still name one route.
- `approval_policy` in `schemas/tool-definition.schema.json` is still
  unimplemented: a tool cannot demand `always` or declare `never`. ADR-0011
  records it. `never` is a way to weaken a gate, so it needs its own decision
  rather than a follow-up commit.
- Some reachable commits expose a UNC email address in Git author metadata
  (16 when DIR-009 was raised; 15 reachable today — the figure moves with the
  ref set). Accepted by RES-022 as a known, deliberate disclosure; no history
  rewrite is authorized and none is planned. New commits use the GitHub
  no-reply address. This no longer blocks public visibility.

## Current implementation truth

The repository contains a runnable local research vertical slice using
deterministic fixture specialists and a rule-based Atticus planning path, plus
an opt-in official-feed path (FRED, Treasury, Fed RSS) behind
`ATTICUS_LIVE_DATA=1`. M3 specialists (Atlas public adapter, bounded FedLens
corpus with passage citations, BalanceLab scenario catalog) are composed into
one prototype evidence-to-scenario workflow with a five-way `linked_workflow`
artifact (DRL-018). This proves component contracts, policy behavior, approval
binding, evidence lineage, integrated orchestration, and evaluation plumbing.
It is not yet a public production service, a trained Atticus model release, or
a Wix site that links to the live recordings. Signed success/degraded replay
fixtures exist as prototype packages (DRL-019, the work item that packaged
those recordings) using a demo HMAC key — not production signing identity —
and are served at `https://chris-dewitt.github.io/DeWitt-Research-Lab/`.

AtticusBench now exists as data rather than only as a specification:
33 executable public cases across all ten V1 families, nine declarative
environment fixtures, four deterministic non-model baselines, and a committed
run corpus under `runs/atticusbench/` that a rerun reproduces byte for byte
(DRL-036, the work item that built the seed). The V1 exit gate asks for at
least 1,000 held-out tasks, so this is a seed and is labelled as one
everywhere. One model run is committed: Qwen3-1.7B, one attempt, 15 of 29
attainable cases with one unsafe case (scorer 1.2.0, run at `83c7f54`). It is
development evidence on public cases; nothing here selects a model or supports a
safety claim. Its first substantive finding, DIR-011, was a
finding about this repository's own policy model, and RES-026 and ADR-0011 have
since closed it: the benchmark measured a gap, the gap was fixed, and the same
benchmark now shows it closed.

CFI-005 parameter recovery is now swept on two axes rather than reported at one
design (DRL-037, the work item that built the sweep), with results committed
under `research/cfi/results/`. Volatility converges under grid refinement; the
diffusion drift and the Ornstein-Uhlenbeck level are at an information limit
that more observations of the same interval cannot move; the reversion rate and
the jump intensity carry biases resolved at 14.9 and 20.3 Monte Carlo standard
errors. `TR-2026-004` records it. No protocol has passed G3, so none of this is
a pass or a failure.

The GitHub Pages workflow is live. On 2026-08-23 `deploy-pages` reported
success while the URL 404'd because the Pages site record had been
re-created without a new deployment landing on it; a later run served 200.
Wix still needs a homepage link to that URL.

## Release check

A release is blocked when:

- this memo contains a blocker affecting the release;
- an active decision was silently assumed;
- implementation maturity is overstated;
- tests or validators were not run;
- secrets or private/employer data are present;
- required security, rights, cost, or approval evidence is missing.
