---
document_id: DRL-PRG-095
title: "Release Dashboard and Weekly Program Review"
version: 1.5.0
status: APPROVED FOUNDATION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-02
---

# Release Dashboard and Weekly Program Review

## Purpose

Give the Director a concise, evidence-backed view of program health. Update the
dashboard weekly and before any public claim.

## Weekly review agenda

1. Director decisions, blockers, and the assumed-silence check.
2. Active issue and the dependency it unblocks.
3. Exact local and CI evidence for the current revision.
4. Material risks and privacy or public-claim drift.
5. Cloud and model spend, including `$0` when undeployed.
6. Claims that lack evidence or an honest maturity label.
7. The next single dependency-unblocking issue.

## Dashboard — 2027-01-02

| Field | Current value |
|---|---|
| Active milestone | M4 Public Research Foundation |
| Active issue | DRL-012 base-model bake-off: measured, waiting on the choice |
| Last green remote foundation CI | PR #138 |
| Open P1 Director decisions | DIR-002 cloud scope |
| Evidence-ready prototypes | Atticus integrated path, specialist fixtures, replay viewer/export, reports, teaching lab |
| Specified-only surfaces | lab-web, atticus-console, Atticus Core/Edge weights, live cloud deployment |
| Website | `www.dewitt-labs.com` is live; content is edited separately |
| Repository visibility | **Public since 2026-08-23** under RES-024 |
| Cloud/model spend | `$0` recorded; no live project or model training authorized |
| Public-claim boundary | Do not call the system V1, production, or an open-weight model release |
| Top release blocker | None on visibility; RES-024 cleared it |
| Next unblocking issue | DRL-012, which settles DIR-004 (which upstream models become Atticus Core and Edge) |

## Release-readiness scorecard

| Gate family | Public-source milestone | V1 target | Current state |
|---|---|---|---|
| Source content and metadata | Required | Required | Complete (DRL-034) |
| Automated public-source audit | Required | Required | Runs on every pull request |
| CI and reproducibility | Required | Required | Runs on every pull request |
| Protocol and policy behavior | Useful evidence | Hard gate | Prototype tests present |
| Open-weight production path | Not required | Required | Selection gate open |
| Website | Linked identity surface | Linked identity surface | Live; independently edited |
| Cloud deployment | Not required | Preview target | No deployment authorized |

Public-source readiness is a bounded milestone and does not imply V1 readiness.
Repository visibility is authorized separately by RES-024.
