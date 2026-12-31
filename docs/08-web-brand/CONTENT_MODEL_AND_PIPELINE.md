---
document_id: DRL-WEB-013
title: "Content Model and Publishing Path"
version: 3.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Content Model and Publishing Path

## How the site is actually published

`www.dewitt-labs.com` is a Wix site of the **editorless** kind: it is not built
in the Wix editor. It is a set of static files — thirteen hand-authored HTML
pages and an `assets/` tree — served by Wix hosting and uploaded through the
Wix headless files API. The deployed file *is* the page.

This has been checked directly rather than assumed: the file list, the page
bytes and the publish results all came back from that API on 2026-12-31.

Two earlier versions of this document were wrong about this, in opposite
directions. The first described controlled Markdown and release manifests
feeding a validating build; no such pipeline was ever built. The second
corrected that but replaced it with a different error — that pages are authored
inside Wix and reach the site by hand. They are files, and they are uploaded.

### What that means in practice

- An edit is a **read, change, write** against the live file set. It can be
  scripted, guarded and verified, and it does not go through the Wix editor.
- An upload is **atomic per publish and merges by default**: files not sent are
  preserved, and `replaceAll` is what makes the site exactly the files sent.
- `sitemap.xml` and `robots.txt` **cannot be published this way**. Wix serves
  its own at those paths and overrides any uploaded file. Wix's generated
  sitemap already lists every page.

## What the repository contributes: the figures, and how they reach a reader

```text
docs/08-web-brand/embeds/*.html    the figures
scripts/build_*_embed.py           what generates the generated ones
.github/workflows/publish-pages.yml  what publishes them
```

| Figure | Built from | Drift-checked | Published by |
|---|---|---|---|
| `atticusbench-explorer.html` | `runs/atticusbench/**` | yes | `publish-pages` |
| `atticus-policy-path.html` | hand-authored from the policy engine | no | `publish-pages` |
| `agent-diag-loops.html` | hand-authored from `agent-diag` | no | `publish-pages` |

For most of this repository's life these were built, checked, and served
nowhere. All three returned 404; no page linked to any of them; the drift check
on the explorer guarded a file no reader could reach. That is recorded because
it is the more useful half of the lesson: a check that passes on an artifact
nobody is served proves less than it appears to.

### The path a figure now takes

1. A generated figure is rebuilt from committed data by its script.
2. `publish-pages` runs `build_bench_embed.py --check` **before** publishing,
   so a figure that no longer matches the run records behind it fails the
   workflow instead of going out.
3. The workflow copies the figures into the published site beside the replay
   viewer, at `figures/`.
4. The website frames them from there.

The file CI checks is the file that is served. There is no copy step in between
for a human to forget, which is what the manual paste this document used to
describe got wrong in both directions.

### What is still weak

The frame on the website points at the published URL, so the figure and the
page around it are deployed by two different systems. If Pages has not run
since a figure changed, the page shows the previous one. The drift check
guarantees the published figure matches the data; it does not guarantee the
website is framing the newest publication.

## Constraints an embed must meet

There are **no iframes anywhere on the live site** — checked across all twelve
pages. An embed published here would therefore be first-party HTML in the page
or a page of its own, not sandboxed content, which makes these constraints
stricter rather than looser:

- make **no network requests** — all data inlined at build time;
- carry **no request text, tool arguments, evidence content, or model output**,
  per the content-minimization rule in `AGENTS.md` §5 — ids, digests and scores
  only;
- work in **both light and dark** themes;
- remain readable at **phone width**;
- degrade to a table or labelled values where a chart cannot be read;
- carry its own styles without colliding with `assets/site.css`.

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
