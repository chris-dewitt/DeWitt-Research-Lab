---
document_id: DRL-WEB-026
title: "Live Site State"
version: 1.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-30
---


# Live Site State

What `dewitt-labs.com` actually serves, checked rather than remembered.

This document exists because every other document in `docs/08-web-brand/`
describes a site that no longer exists. None of the twenty-five mentions the
live site's name, its pages, or its structure. Seven still give routing for
three paths that return 404. The newest of them was last touched on
2026-09-20.

A specification that quietly stops matching the thing it specifies is worse
than no specification: it is read as current and acted on.

## Method

Each path below was requested directly on 2026-12-30 and its HTTP status
recorded, following redirects. Nothing here is inferred from the repository.

```bash
curl -sS -o /dev/null -w '%{http_code}' -L https://dewitt-labs.com/<path>
```

Hosting was identified from the live response headers: `server: Pepyaka`,
`x-wix-request-id`, and `x-meta-site-id: bf04c6b9-68a5-4255-b70c-3941d753fb1c`,
which matches the Wix site named **Field Notes on the Machine**. The site is
*not* served from this repository, and no file in this repository is deployed
to it.

## What is live

Eleven pages answer 200:

| Path | What it is |
|---|---|
| `/` | Home |
| `/inside-the-lab.html` | Projects and systems |
| `/about-me.html` | About |
| `/history.html` | Guide |
| `/economy.html` | Guide |
| `/politics.html` | Guide |
| `/futures.html` | Guide |
| `/policy.html` | Guide |
| `/open-models.html` | Guide |
| `/learn.html` | Guide |
| `/glossary.html` | Guide |

## What is not live

| Path | Status | Where the repository still specifies it |
|---|---|---|
| `/research` | 404 | `SITE_COPY.md`, `RESEARCH_PAGE_COPY.md` |
| `/work` | 404 | `SITE_COPY.md` (with `/projects` redirects) |
| `/about` | 404 | `SITE_COPY.md` |
| `/privacy` | 404 | `SITE_COPY.md` lists creating it as outstanding Director work |

`/privacy` is the one of these four that is a gap rather than a rename: the
other three were replaced by `inside-the-lab.html` and `about-me.html`, but no
privacy page has ever been published. `ANALYTICS_CONSENT_AND_SEO.md` should be
read against that before anything is added to the site that collects anything.

## How the repository's documents stand against this

| Document | Standing |
|---|---|
| `SITE_COPY.md` | Describes a four-page portfolio at the dead paths. Superseded in substance. |
| `RESEARCH_PAGE_COPY.md` | Copy for `/research`, which does not exist. |
| `WIX_SITE_BUILD_PLAN.md`, `WIX_LIVE_PASTE_NOW.md`, `WIX_REMAINING_EDITOR_FIXES.md`, `WIX_EDITOR_HANDOFF_CHECKLIST.md` | Editor procedures written against the previous site's structure. |
| `COMMAND_PALETTE_AND_TMUX.md` | References the dead paths. |
| The remaining eighteen | Not checked against the live site. Their age (July–August 2026) and the rebuild between them make it unsafe to assume any of them current. |

Nothing in that table is a judgement about whether the *ideas* in those
documents are still wanted. It records only that they do not describe what is
being served today.

## What this document does not establish

- **Page content.** Only HTTP status was checked. What each page says, and
  whether its copy matches any specification here, was not verified.
- **Which of the older eighteen documents are still intended.** Marking them
  current, superseded, or archived is a Director decision, not an observation.
- **Why the site was rebuilt**, or what the intended structure now is. This
  records the result, not the intent.

## Keeping it true

Re-run the status checks above and update the two tables whenever the site's
page set changes. A dated observation is only useful while its date is near;
this one is worth rechecking before any work that assumes the site's shape.
