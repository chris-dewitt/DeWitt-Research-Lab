---
document_id: DRL-WEB-022
title: "Field Notes on the Machine — Site Map and Copy"
version: 4.1.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Field Notes on the Machine

`dewitt-labs.com` is a publication about artificial intelligence, written for
people who are not in the field. It is not a portfolio, and it sells nothing.

Eleven pages: a home page, eight guides, a projects page, and an about page.
Every guide carries a byline, a reading time, a table of contents, and a
previous/next link, so the set reads as a sequence or as reference, either way.

Checked against the live site on 2026-12-31.

## Page map

| Page | Path | What it is |
|---|---|---|
| Home | `/` | The argument in miniature, plus a live fraud-scoring widget and the compute chart |
| Twenty years | `/history.html` | Machine learning 2006–2026 in four eras |
| Money and work | `/economy.html` | Whether the buildout shows up in growth, productivity, jobs, power |
| Rules and power | `/politics.html` | Who writes the rules: states, Washington, Europe, chips |
| Five futures | `/futures.html` | Five scenarios to 2035, worst to best, with an odds widget |
| What to do | `/policy.html` | Twelve proposals, each with its strongest objection |
| Open models | `/open-models.html` | What open weights are, how far behind, what your machine can run |
| Learn to build | `/learn.html` | Seven stages of free courses, books and tools |
| Glossary | `/glossary.html` | 82 terms, illustrated, with a walkthrough of how a model writes |
| Inside the lab | `/inside-the-lab.html` | Projects: featured three, garage, systems, games, music |
| About me | `/about-me.html` | Who is writing this |

The guides run in a chain: home → history → economy → politics → futures →
policy → open-models → learn → glossary.

## House pattern

Every guide page uses the same shape, and the shape is doing work — a reader
who learns it on one page can navigate the rest without thinking:

- a **kicker** above the headline naming the beat (Economy, Politics, 2026 to 2035);
- a **byline with a date**, "By Chris DeWitt · Updated December 2026";
- an **on-this-page** list with a reading time;
- **H2 sections**, each usually opening with a claim and then the evidence for it;
- a **chart or diagram** wherever a number is doing persuasive work, with a
  `Data:` credit under it;
- a **"Worth passing on"** callout near the end;
- **previous/next** links.

Two pages break the pattern deliberately. `glossary.html` is A-to-Z reference
with a category filter rather than a read-through. `learn.html` is a checklist
with progress counters rather than prose.

## What is actually on these pages

This is the part most easily forgotten when planning new work, so it is written
down: **the site is already dense with original explanatory graphics.** Not
stock images — diagrams built to explain one mechanism each.

- **history** — ImageNet error rates in 2012; training compute on a
  thousandfold scale, 2010–2026; a Guess/Score/Trace/Nudge learning loop; an
  attention diagram, labelled as illustrative rather than from a real model; an
  agent loop.
- **economy** — 2026 capex by company; GDP contribution by quarter split into
  equipment and software; data-centre electricity 2014/2023/2028; the circular
  Nvidia → OpenAI → data-centre diagram; Amazon's free cash flow before and
  after.
- **politics** — 587 state bills against 47 that became law; the EU AI Act
  timeline; an ASML → TSMC → Nvidia supply chain; organised opposition groups
  396 → 833; Pew concern by year with a table.
- **futures** — the 2024 researcher survey, 10% by 2027 against 50% by 2047;
  five scenario "shapes", labelled as sketches; **five sliders that rebalance to
  100%** so a reader can record their own odds.
- **policy** — stat cards; Gallup support by party; the federal AI testing
  budget; wage-insurance replacement rates; effective tax rates on workers
  against equipment; grid headroom; a **twelve-by-five matrix** of who has to
  act; a For/Unsure/Against widget per proposal.
- **open-models** — a closed / open-weight / open-source comparison table;
  months behind the frontier; a **hardware selector** that maps machine and
  memory to the model sizes it can run.
- **glossary** — the most visual page on the site. A six-step token pipeline
  with next-token probabilities, and small diagrams for activation curves,
  CNN edge filters, context windows, GANs, LoRA matrices, mixture-of-experts
  routing, the perceptron, prompt injection, RLHF, the transformer stack.
  Interactive: a gradient-descent stepper, a temperature control, a type-in
  tokeniser, a bits-per-weight selector. Photographs credited to Wikimedia
  Commons.
- **home** — the compute chart with five sourced stat callouts, and the fraud
  scorer, which also appears on `inside-the-lab.html`.

## Sourcing

Claims carry inline links, and charts carry a `Data:` credit. Sources seen
include `arxiv.org`, `nber.org`, `epoch.ai`, `federalregister.gov`,
`whitehouse.gov`, and `commons.wikimedia.org` for image credits.

This is the site's strongest editorial habit and the one most worth protecting:
a number on this site can be followed back to where it came from.

## Inside the lab

Five bands, in order: the featured three write-ups (the research lab,
`agent-diag`, the fraud case study), each with Problem / What I built / What
happened; the garage (Project Atticus, Punk-AI); systems and experiments
(PageLab, waldb, quorumkv, each with an interactive visual); games (Dead Drift,
Zero Souls Aboard, Timeline Rental, NULL HORIZON); and music (Superposition
Sessions).

The research-lab write-up links the recorded-run viewer at
`https://chris-dewitt.github.io/DeWitt-Research-Lab/`, which replays committed
runs in the browser, and the policy engine's source on GitHub. Those two links
are what turn "I built an agent system" into something a reader can check.

## Known gaps

Things that are true today and worth fixing, rather than things to admire.
Resolved entries are struck through rather than deleted, so that a claim made
here can be traced to what happened to it:

- ~~`/privacy` does not exist.~~ **Published 2026-12-31.** `privacy.html` is
  live and linked from the footer of every page. It states what the audit
  found: no cookies, no analytics, no network calls from the site's own code,
  and local storage used only by the odds sliders, the proposal marks and the
  learn checklist.
- **`learn.html` is the thinnest page** — roughly 25 links with one-line
  descriptions, no original prose, no graphics, in a set where every other page
  carries both. `open-models.html` is next-thinnest.
- **In-body cross-linking is sparse** outside the glossary. Politics, futures,
  open-models and learn link to other guides only through the footer chain,
  which wastes the structure the rest of the site has built.
- ~~`futures.html` has no callout.~~ **Not true, and this entry was wrong.**
  It carries the same `aside.hook` share block as its siblings, under the
  kicker "Your odds" rather than "Worth passing on". The difference is a label,
  not a missing feature.
- **`agent-diag`'s only branch is named `westworld`**, and it is that
  repository's default branch, so the site's link to it resolves correctly. The
  cost is convention, not breakage: a reader who edits the URL to `/main`, or
  any tool that assumes `main` exists, gets a 404. Renaming it would need the
  site's link updated in the same change.

## Scope of this document

A map and a house style, not the copy itself. The pages are authored in Wix and
are the source of truth for their own words; this records what exists, how it is
shaped, and where the gaps are, so that planning does not start from memory.
Re-read the live pages before relying on any detail here.
