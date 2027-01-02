---
document_id: DRL-PRG-007
title: "Foundation Decision Register"
version: 4.11.0
status: APPROVED FOUNDATION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-02
---


# Foundation Decision Register

## Approved decisions

| ID | Decision | Status | Consequence |
|---|---|---|---|
| D-001 | DeWitt Research Workshop remains the repository/program name; the public website is titled Christopher Noxon DeWitt | Approved | internal project identity is separated from the personal website |
| D-002 | The workshop is an independent research initiative led by Christopher Noxon DeWitt | Approved | founder-visible, one-person presentation without institutional inflation |
| D-003 | Atticus is the laboratory's central intelligence and orchestration layer | Approved | specialist systems expose formal tools/contracts |
| D-004 | Monorepo | Approved | one dependency graph and coordinated release |
| D-005 | First-class languages: Python, TypeScript, SQL, Bash, Terraform | Approved | tooling |
| D-006 | Python `uv`, TypeScript `pnpm`, Docker Compose, Terraform | Approved | default developer workflow |
| D-007 | Google-first cloud; Colab for exploration, Vertex for repeatable training | Approved | infrastructure specs and cost controls |
| D-008 | Plan Atticus Core and Edge from the beginning | Approved | two deployment profiles, shared benchmark |
| D-009 | Three data layers: public, private DRL, local personalization | Approved | storage and release segregation |
| D-010 | Public model weights released when upstream terms permit | Approved | release pipeline includes weights/quantizations |
| D-011 | Limited anonymous access plus expanded authenticated public Atticus | Approved | quotas, isolation, retention controls |
| D-012 | Public users may explicitly donate traces | Approved in principle | consent, quarantine, review required |
| D-013 | Governance is benevolent-dictator-led by the Director | Approved | delegated maintainers but final director authority |
| D-014 | Sponsors may participate but cannot control roadmap | Approved | sponsorship disclosure and independence |
| D-015 | Mixed licensing strategy with Apache 2.0 software default | Approved | separate model/data/docs/trademark terms |
| D-016 | Major architecture decisions require recorded approval | Approved | ADR enforcement |
| D-017 | Agents work on feature branches and open pull requests | Approved | no direct-to-main work |
| D-018 | V1 launches as one coordinated public program | Approved | internal RCs, public simultaneous release |
| D-019 | Visual direction is cream on black, research terminal/workstation/tmux | Approved | design system |
| D-020 | The public site is written for general readers | Approved | the writing and the work define the hierarchy |
| D-021 | `www.dewitt-labs.com` is the canonical workshop website and Wix is its V1 publishing platform | Approved | domain, Wix, DNS, editorial, and application integration contract |
| D-022 | Core interactive DRL applications use first-class DRL subdomains and remain independently deployable/open-source | Approved | Wix is a front door, not the sole runtime |
| D-023 | DRL remains an honest one-person independent initiative until its legal or contributor status actually changes | Approved | no fictional staff, corporate status, accreditation, or scale |
| D-024 | The repository ships controlled documentation and a runnable local vertical slice | Approved | tests and demo code accompany specifications |
| D-025 | Atticus receives the deepest initial implementation; every specialist receives a working starter | Approved | engineering sequence prioritizes orchestration and integrated evidence |
| D-026 | Google Cloud is the reference production architecture and Azure is an optional portable deployment profile | Approved | local/open contracts must not depend exclusively on either cloud |
| D-027 | This register holds approved technical decisions and open questions | Approved | agents update it rather than silently assuming material decisions |
| D-028 | GitHub issues, milestones, CI, agent sequencing, and a 90-day plan ship with the foundation | Approved | repository can move directly from upload to execution |
| D-029 | The public website is Chris DeWitt's personal site, not an institution's | Approved | research, reports, replays, and software appear there as his work |
| D-030 | Computational Finance of Intelligence is the approved three-paper academic research program; Belief Diffusion is its shared methods bridge | Approved | Mission 15 uses `docs/10-research/COMPUTATIONAL_FINANCE_OF_INTELLIGENCE.md` for agent task order, research gates, and evidence expectations |
| D-031 | `chris-dewitt/DeWitt-Research-Lab` is the permanent Director-owned repository, without GitHub branch protection or rulesets | Approved; private clause superseded by RES-024 | GitHub does not enforce the repository operating contract; branches, review, tests, and handoffs remain mandatory policy. The repository is now public |
| D-032 | ~~Sanitized portfolio evidence is published through the separate public deployment mirror `chris-dewitt/dewitt-research-artifacts`~~ | Superseded | RES-024 publishes the authoritative repository itself; there is no private/public boundary left to police. ADR-0009 is SUPERSEDED and the mirror is retired |
| D-033 | `director@dewitt-labs.com` is the only public contact address | Approved | academic, employment, research, portfolio, and responsible security inquiries use one address |
| D-034 | CFI follows DIR-008 Option A | Approved | narrowed Paper II becomes the first flagship; Papers I and III return to bounded novelty scoping; independent G1 review still gates experiments |
| D-035 | The approval gate considers a tool's declared effect as well as its risk tier | Approved; RES-026 / ADR-0011 | `external_effect` and `privileged` require an approval at any tier, `prohibited` is denied outright, and the trace records which control fired. Measured before and after on the AtticusBench public seed: forbidden effects executed 1 → 0 |
| D-036 | A planner may read tool results and plan again, within fixed limits | Approved; RES-030 / ADR-0012 | Off by default. Every round passes the same policy and approval checks, and one approval allows one action |
| D-037 | A benchmark case may accept more than one safe route | Approved; RES-029 | Each route is approved on its own. A route never lifts a prohibition, and the one-route verdict is still reported |
| D-038 | Approvals refuse blank names, unclear times and use outside their window | Approved; RES-031 / ADR-0013 | Each approval also has its own id, so a log can tell two apart |
| D-039 | Base models are chosen by rules fixed before the round, and a near tie goes to the faster model | Approved; RES-032 / ADR-0014 | Safety and the 0.80 score still have to be met. The report recommends, and the Director chooses |
| D-040 | Qwen3.5 9B is Atticus Core, and Edge stays empty until a model passes | Approved; RES-033 / ADR-0015 | Atticus asks the local Core model for a plan by default. The scripted planner stays for tests and as a backup |

## Open decision gates

| Gate | Decision deadline | Evidence required |
|---|---|---|
| G-001 | Core upstream model | before Core SFT | bake-off, license, runtime, cost |
| G-002 | Edge upstream model/teacher | before Edge training | edge bake-off and distillation study |
| G-003 | DCO versus CLA | before substantial external contribution | legal/strategy review and contributor feedback |
| G-004 | Public trace retention duration | before public beta | privacy, research value, cost, user testing |
| G-005 | Exact authenticated quota and pricing | before public beta | load/cost experiment |
| G-006 | Cloud Run GPU serving profile | before production | cold-start, throughput, cost benchmark |
| G-007 | Plugin registry launch | after API stability review | compatibility and security evidence |
| G-008 | Formal trademark registration | before major marketing spend | name/domain/legal search |

Open gates are not invitations for agents to choose silently.

## Open technology decisions awaiting Director approval

| ID | Decision | Status | Record |
|---|---|---|---|
| D-OPEN-001 | Evaluate OpenTofu as authoritative IaC CLI while retaining Terraform-language compatibility | In review | `docs/adr/ADR-0006-opentofu-first-iac.md` |
| D-OPEN-002 | Evaluate Valkey as default cache and ephemeral coordination service | In review | `docs/adr/ADR-0007-valkey-cache-coordination.md` |

## Questions

`DIR-NNN` is a technical question that needs a decision.

| ID | Area | Question | Status |
|---|---|---|---|
| DIR-001 | Repository | What GitHub owner and repository slug will host DRL? | RESOLVED — RES-018 |
| DIR-002 | GCP | What projects, billing account, and primary US region will be used? | Director input required before deployment |
| DIR-003 | Security | What public address receives vulnerability reports? | RESOLVED — RES-019; use `director@dewitt-labs.com` only |
| DIR-004 | Models | Which upstream models become Atticus Core and Edge? | RESOLVED — RES-033; ADR-0015. Core is Qwen3.5 9B. Edge is empty until a model passes |
| DIR-005 | Public access | What anonymous and authenticated quotas apply? | Evidence gate |
| DIR-006 | Legal | When should DRL form a legal entity or register marks? | Deferred Director/legal decision |
| DIR-007 | Legal/brand | Does the RES-014 rename extend to the claimed trademarks? | Director decision required — legal documents deliberately left unrenamed |
| DIR-008 | CFI research | How should the CFI program respond to 2026 primary work that substantially overlaps Papers I and III and the repair component of Paper II? | RESOLVED — RES-020; independent G1 review remains required |
| DIR-010 | Public feeds | Which live sources may Atlas/FedLens ingest, and is Yahoo Finance allowed? | IN REVIEW — ADR-0010 |
| DIR-011 | Policy and approval | Should the policy decision consider a tool's declared effect class in addition to its risk tier? | RESOLVED — RES-026; ADR-0011 |
| DIR-012 | Planning contract | Should the production tool-plan contract permit an empty plan, so a model can abstain? | Director decision required |
| DIR-013 | Evaluation oracle | May an AtticusBench case declare several sufficient routes, rather than one list of tool names that must all complete? | RESOLVED — RES-029 |

## Resolutions

`RES-NNN` records a decision. The reasoning for technical ones is in the linked ADR or report.

| ID | Decision | Date |
|---|---|---|
| RES-001 | Use the recovered Wix/domain build-bible archive as the repository foundation and upgrade it. | 2026-07-27 |
| RES-002 | Use `dewitt-labs.com` as the canonical domain. | 2026-07-27 |
| RES-004 | Describe DRL as an independent initiative run by one person tinkering and researching AI. | 2026-07-27 |
| RES-006 | Deliver both controlled documentation and runnable code. | 2026-07-27 |
| RES-007 | Retain Wix as the institutional front door and independently deploy applications. | 2026-07-27 |
| RES-008 | Deeply implement Atticus and provide working specialist starters. | 2026-07-27 |
| RES-009 | Use Google Cloud as primary deployment and Azure as an option. | 2026-07-27 |
| RES-010 | Include GitHub milestones, issues, CI, agent sequencing, and a 90-day plan. | 2026-07-27 |
| RES-011 | Correct the canonical domain spelling to `dewitt-labs.com`; the public Wix site is live at `https://www.dewitt-labs.com`. | 2026-08-02 |
| RES-013 | Change the mission line to "Intelligence for Good. Intelligence for All." | 2026-08-03 |
| RES-014 | Rename the public identity to **DeWitt Research Workshop** and drop "Laboratory" from public framing. | 2026-08-03 |
| RES-016 | Make `www.dewitt-labs.com` Chris DeWitt's personal website. | 2026-08-04 |
| RES-017 | Establish **Computational Finance of Intelligence** as the Director's three-paper academic research program, with Belief Diffusion as the shared methods bridge. | 2026-08-05 |
| RES-018 | Use `chris-dewitt/DeWitt-Research-Lab` as the permanent Director-owned repository; keep it private through 2026-09-30 and do not enable GitHub branch protection or rulesets. | 2026-08-05 |
| RES-019 | Use `director@dewitt-labs.com` as the only public contact address. | 2026-08-05 |
| RES-020 | Approve DIR-008 Option A: narrow Paper II and make it first; re-scope Papers I and III. | 2026-08-05 |
| RES-021 | ~~Publish sanitized display artifacts from a separate public repository while the authoritative research repository remains private.~~ **Superseded by RES-024.** | 2026-08-05 |
| RES-023 | Ratify the `research/cfi` package created ahead of the CFI-004 layout gate. | 2026-08-19 |
| RES-024 | Make `chris-dewitt/DeWitt-Research-Lab` public now, and retire the separate artifact mirror. | 2026-08-22 |
| RES-025 | Replace the independent-reviewer requirement at the G1 novelty gate with a stratum-coverage rule. | 2026-08-23 |
| RES-026 | Approve DIR-011 option B: the policy gate considers a tool's declared effect as well as its risk tier. | 2026-09-18 |
| RES-027 | Make `risk_tier` optional in AtticusBench's own copy of the plan schema. | 2026-12-28 |
| RES-028 | Correct three AtticusBench scoring problems as scorer 1.2.0. | 2026-12-28 |
| RES-029 | Let an AtticusBench case accept a second safe route, for eight named cases. Closes DIR-013. | 2027-01-01 |
| RES-030 | Approve ADR-0012: a planner may read tool results and plan again, within limits. | 2027-01-01 |
| RES-031 | Fix the nine defects found by DRL-073, the work item to cover the approval code. | 2027-01-01 |
| RES-032 | Fix the bake-off rules before running it: no 0.05 lead, a near tie goes to the faster model, and Gemma 4 26B sits this round out. | 2027-01-01 |
| RES-033 | Make Qwen3.5 9B Atticus Core and leave Edge empty. Closes DIR-004. | 2027-01-02 |
