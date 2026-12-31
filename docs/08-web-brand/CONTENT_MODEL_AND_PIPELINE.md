---
document_id: DRL-WEB-013
title: "Content Model and Publishing Path"
version: 2.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Content Model and Publishing Path

## How the site is actually published

**The pages are authored in Wix.** `www.dewitt-labs.com` is a Wix site, and the
Wix page is the source of truth for its own words. No repository build produces
the site, no Markdown is compiled into it, and no manifest feeds it.

An earlier version of this document specified the opposite — controlled
Markdown and release manifests feeding a validating build. That pipeline was
never built, and describing it here sent anyone looking for a publishing path
to a place where none exists.

## What the repository does contribute

One thing, and it matters: **the embeds**.

```text
docs/08-web-brand/embeds/*.html    the embedded widgets, pasted into Wix
scripts/build_*_embed.py           what generates the generated ones
```

Each generated embed is built from committed data by a script with a `--check`
mode that fails when the committed HTML no longer matches its inputs. CI runs
that check, so a figure on the site cannot silently drift from the run records
behind it.

| Embed | Built from | Drift-checked |
|---|---|---|
| `atticusbench-explorer.html` | `runs/atticusbench/**` | yes |
| `atticus-policy-path.html` | hand-authored from the policy engine | **no** |
| `agent-diag-loops.html` | hand-authored from `agent-diag` | **no** |

The two hand-authored diagrams are the exposure: they can go stale silently,
because no script reconciles them against the code they describe.
`docs/08-web-brand/embeds/README.md` names the source each must stay true to.

## The publishing step is manual

A changed embed reaches the live site only when someone pastes it into the Wix
HTML component. Nothing automates this, nothing verifies that the live site is
serving the current build, and a stale embed is indistinguishable from a fresh
one from the outside.

This is the single weakest link in the chain from a committed measurement to a
figure a reader sees. It is recorded as a known limitation rather than papered
over.

## Constraints an embed must meet

Embeds run inside a sandboxed Wix iframe, so each one must:

- make **no network requests** — all data inlined at build time;
- carry **no request text, tool arguments, evidence content, or model output**,
  per the content-minimization rule in `AGENTS.md` §5 — ids, digests and scores
  only;
- work in **both light and dark** themes;
- remain readable at **phone width**;
- degrade to a table or labelled values where a chart cannot be read.

## Content types that exist today

The eleven live pages, with the structure each follows, are mapped in
`SITE_COPY.md`. The guides are prose with sourced figures; `glossary.html` is
reference; `learn.html` is a checklist; `inside-the-lab.html` is project
write-ups.

## What this document no longer claims

There is no frontmatter validation, link checking, status gating, or public
eligibility check applied to the live site's content, because the live site's
content does not pass through this repository. Those checks exist, and run, over
the repository's own controlled documents — which is a different thing, and was
previously conflated with this one.
