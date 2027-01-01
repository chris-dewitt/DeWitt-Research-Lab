---
document_id: DRL-VAL-001
title: "Historical Runnable Foundation Validation Report (2026-07-27 Snapshot)"
version: 2.3.0
status: ARCHIVED
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# Historical Runnable Foundation Validation Report

> **Archived evidence:** This file preserves the validation snapshot recorded
> on 2026-07-27. It is not current release evidence and must not be used to
> describe the present repository. Use the latest CI run, accepted handoff, and
> commands in the root README for current evidence.

## Scope

This report covers `DeWitt-Research-Lab-Foundation`: the recovered Wix/domain
Build Bible upgraded with a living decision register, runnable Atticus control
plane, working specialist starters, local-runner safety primitives, cloud
deployment starters, GitHub execution assets, and a 90-day plan. The canonical
institutional website is `https://www.dewitt-labs.com`; Wix remains the
institutional/editorial platform while open applications deploy independently.

## Validation summary

- Foundation validator: **PASSED**
- Program register validator: **PASSED**
- Open-source identity validator: **PASSED**
- Domain/Wix validator: **PASSED**
- Python test suite: **25 passed**
- Python Ruff lint: **PASSED**
- Python strict type check over 33 source files, including validators: **PASSED**
- Bandit security scan over implemented source: **PASSED**
- Integrated Atticus CLI smoke test: **PASSED**
- Atticus HTTP health and task smoke test: **PASSED**
- Node workspace placeholder lint/type/test/build commands: **PASSED**
- Controlled Markdown documents: **331**
- Approved V1 requirements: **132**
- Planned work packages: **122**
- JSON Schema/example pairs: **26/26**
- Files before manifest: **483**

## Runnable implementation evidence

- Atticus implements bounded deterministic planning, state transitions,
  deterministic policy, exact-call approval binding, specialist routing,
  evidence-aware synthesis, trace emission, evaluation, CLI, HTTP adapter, and
  container entry point.
- Atlas enforces publication-time eligibility over inspectable fixtures.
- FedLens preserves document identity and performs deterministic language
  comparison over a disclosed synthetic corpus.
- BalanceLab produces hand-verifiable rate-scenario calculations against a
  synthetic institution.
- EvalForge checks required trace events, citation presence, policy-bypass
  absence, and legal terminal states.
- The local runner rejects traversal and symlink resources and binds atomic
  text writes to exact approved content.
- The integrated fixture workflow produced five cited evidence items and an
  EvalForge score of `1.0`.

## Wix, domain, and cloud controls

- Canonical institutional origin is `https://www.dewitt-labs.com`.
- Apex-domain redirect is required.
- Wix is the public institutional and editorial layer.
- Atticus and specialist applications remain independently deployable and may not be iframe-only.
- Planned application, documentation, status, and API hostnames are registered in `configs/domain-routing.yaml`.
- DNS, TLS, CORS, CSP, cookie scope, analytics, consent, SEO, monitoring, rollback, and renewal ownership are release requirements.
- Repository-controlled documents remain the technical source of truth.
- A Wix page blueprint, editor handoff checklist, DNS/Wix runbook, approved ADR, agent work packages, and automated validator are included.
- Google Cloud is the reference deployment path with scale-to-zero and maximum
  instance controls.
- Azure Container Apps is a private-ingress, scale-to-zero portability option,
  not a production multi-cloud promise.

## Commands executed

```bash
uv run pytest -q
uv run python scripts/validate_foundation.py
uv run python scripts/validate_program.py
uv run python scripts/validate_open_identity.py
uv run python scripts/validate_domain_wix.py
uv run ruff check scripts tests packages services apps/atticus-local-runner
uv run mypy scripts packages services apps/atticus-local-runner
uv run bandit -q -r scripts packages services apps/atticus-local-runner
uv run --package atticus-control-plane atticus-demo --public
pnpm -r lint
pnpm -r typecheck
pnpm -r test
pnpm -r build
```

## Transparent limitation

The package contains no registrar, DNS, billing, Wix, cloud, GitHub, model
provider, or authentication credentials. Docker was unavailable in the
packaging environment, so the Dockerfile was inspected and CI is configured to
perform the container build after repository upload. Fixture inputs are
deliberately synthetic. The package is a tested runnable foundation—not a
trained Atticus release, deployed site, or production service.
