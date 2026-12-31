---
document_id: DRL-WEB-007
title: "Project Page and Case Study Template"
version: 2.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Project Page and Case Study Template

## Scope

The live site has **no per-project pages**. Projects appear as write-ups on the
single `inside-the-lab.html` page: the featured three follow a Problem / What I
built / What happened shape, and the rest are shorter cards. The fuller template
below — maturity badges, live and replay actions, a visual loop, trust-boundary
sections — is the target for a project page should one be built, not a
description of what a reader sees today.


## Opening

- project name and one-line purpose;
- maturity and release;
- live/replay/repository/install actions;
- four verified proof points;
- 20-second visual loop with reduced-motion/static alternative.

## Sections

1. Problem and users.
2. Signature workflow.
3. Live/replay demonstration.
4. Architecture and trust boundaries.
5. Data/model/calculation ownership.
6. Key engineering decisions and alternatives.
7. Evaluation and operational results.
8. Security/privacy.
9. Related failures and negative results.
10. Open-source packages/APIs.
11. Reproduction and deployment.
12. Lessons, limitations, roadmap.
13. Secondary contribution route.

Project page loads content from project-controlled docs and release manifests. A project cannot claim stable status if its manifest says prototype.

## Open-source identity requirements

- Open models, open-source software, public evaluation, local operation, and reproducible research must be visible without opening a footer or README.
- Every project page identifies upstream models/software, artifact licenses, maturity, local/self-hosted path, evaluation evidence, and contribution entry points.
- The public Atticus interface exposes the active model identity, version, routing mode, and whether output is live, replayed, cached, or illustrative.
- A dedicated Open Source portal presents Atticus model releases, datasets, packages, benchmarks, upstream contributions, self-hosting profiles, open exceptions, and independent replications.
- A `REPRODUCE` action is generated from tested release metadata rather than hand-authored marketing commands.
- The website credits upstream projects through a useful dependency graph, not a logo wall or implied endorsement.
