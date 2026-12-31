---
document_id: DRL-WEB-001
title: "Website Product and Design Specification"
version: 6.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Website Product and Design Specification

## Product definition

`https://www.dewitt-labs.com` is **Field Notes on the Machine**, a publication
about artificial intelligence written for people who are not in the field.

It is not a portfolio, not a laboratory homepage, and not a business. It sells
nothing: no clients, no ads, no investors, nothing to buy. The footer says so,
and that line is load-bearing rather than decorative.

An earlier version of this document defined the site as a personal academic
portfolio whose purpose was to present its author's education, interests, and
trajectory to admissions readers. The site that exists is a different product,
and the change was deliberate: eleven pages, eight of them guides, roughly
fifteen thousand words, dozens of original explanatory graphics, and figures
that can be followed back to their sources.

## Who is behind it

Christopher Noxon DeWitt, a student in the Master of Applied Data Science
program at the University of North Carolina at Chapel Hill, who engineers
complex systems at work and studies them part time.

That matters to the product in exactly one way: **the author builds the things
he writes about**, and the projects page exists to prove it. The credentials
themselves live on `about-me.html`, one click from anywhere, and never in the
hero. The writing argues for itself.

## Audience

A general reader who keeps encountering claims about artificial intelligence and
wants to understand what is actually known, what is contested, and what is being
guessed at. Not peers, not admissions readers, not recruiters — though any of
them may read it.

The test for a page is whether someone with no background finishes it knowing
something true that they can check.

## Routes

Eleven live pages: home, eight guides, `inside-the-lab.html`,
`about-me.html`. The full map and the structure each guide follows are in
`SITE_COPY.md`; the homepage's own composition is in `HOMEPAGE_SPEC.md`.

`/research`, `/work` and `/about` were replaced by that structure and now return
404.

## Design

A publication, not a terminal. Light default theme, a readable prose column,
generous type, and charts that look like figures in an article rather than
panels in a dashboard.

Specifically **not** used, despite earlier specifications: the cream-on-black
research-terminal aesthetic, tmux-style panels, a command palette, a status
console, a fake laboratory map, institutional seals, or department language.
Those were designed for a product this is not, and they would make the writing
harder to read for the audience above.

## Evidence standard

Every figure carries its source inline, and every chart credits its data. A
graphic that is a sketch rather than a measurement says so **inside the
graphic**, where the label travels with it — the scenario shapes on
`futures.html` and the attention diagram on `history.html` both do this.

This is the site's defining editorial habit and the thing most worth protecting.
A number without a traceable source does not go up.

## Open-by-construction obligations

Per `OPEN_RESEARCH_CHARTER.md`, openness has to be visible rather than claimed:
projects link to public repositories, `open-models.html` treats downloadable
weights as a subject in its own right, and the terms *open source*, *open
weight* and *source available* are used precisely and never interchangeably.
