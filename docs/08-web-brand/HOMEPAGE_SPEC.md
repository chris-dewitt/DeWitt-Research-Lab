---
document_id: DRL-WEB-004
title: "Homepage Specification"
version: 6.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Homepage Specification

## What the homepage is for

The homepage at `https://www.dewitt-labs.com` opens a publication, not a
portfolio. A first-time reader should understand within one screen that this is
writing about artificial intelligence for people outside the field, by someone
who builds things and shows his working.

The page earns the rest of the site in four moves: a claim, something to try,
proof the author builds, and a number with a source.

## The four moves, in order

**1. Hero — the claim.** A headline that names the subject in human terms, two
sentences, two buttons. Currently *"From the lab to the power grid"*. No job
title, no credentials in the hero; those belong on `/about-me.html`.

**2. Try it — the interactive.** A working widget above the fold-and-a-half,
currently the fraud scorer: sliders for amount, purchase count, distance,
merchant risk, new device and late hour, and a *Score a purchase* button. It
makes an abstract subject tangible in one interaction and costs the reader
nothing.

**3. Inside the lab — the proof.** Three teaser cards, one or two sentences
each, linking into `/inside-the-lab.html`. These exist so that the opinions in
the guides are read as coming from someone who ships.

**4. The chart — the evidence habit.** One chart with a visible source credit,
and a small set of stat callouts, each one line with its own source. Currently
training compute 2010–2026, credited to Epoch AI under CC BY 4.0.

Then the seven guide teasers, two or three sentences each, and the footer.

## Openness, on the page itself

The Open Research Charter requires that openness is visible rather than
claimed, and the homepage is where that is first tested. Three things carry it:

- **Open Source links out, repeatedly.** The projects teasers point at public
  repositories, and the footer links the GitHub profile directly. A reader can
  go from a claim to the code behind it without asking for anything.
- **An open-weight guide is one of the seven teasers.** `/open-models.html` is
  not buried: the homepage treats "weights you can download" as a subject
  worth a reader's time.
- **The "not a business" paragraph is the proof.** No clients, no ads, no
  investors, nothing for sale. Openness is cheap to assert and expensive to
  mean; this is the line that costs something.

Use the words precisely, here and everywhere: *open source*, *open weight* and
*source available* are three different claims, and the charter does not permit
them to be used interchangeably.

## Rules

- **Every number carries its source, inline.** This is the site's defining
  habit and the homepage sets the expectation for all eight guides. A figure
  without a traceable source does not go on this page.
- **Nothing is for sale, and the page says so.** The footer's "not a business"
  paragraph is load-bearing, not boilerplate: no clients, no ads, no investors,
  nothing to buy.
- **The interactive must work without explanation.** A reader who ignores the
  labels and drags a slider should still learn something.
- **A chart that is illustrative says so.** Where a graphic is a sketch rather
  than data — the scenario shapes on `/futures.html`, the attention diagram on
  `/history.html` — the label is part of the graphic, not a caption below it.
- **No credentials in the hero.** The writing argues for itself; the author is
  one click away.

## What does not belong here

A status console, a command palette, a terminal aesthetic, or a research-paper
index. Those were specified for an earlier version of this site that was never
built in that form, and they do not fit a publication whose readers are not
engineers.

## Open gap

There is no `/privacy` page; the path 404s. Nothing on the homepage may collect
anything — not analytics with identifiers, not an email field — until one
exists. See `ANALYTICS_CONSENT_AND_SEO.md`.
