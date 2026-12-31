---
document_id: DRL-WEB-014
title: "Analytics, Consent, Search, and Social Metadata"
version: 2.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Analytics, Consent, Search, and Social Metadata

## Analytics

Track privacy-conscious product events:

- page/tour/demo starts and completion;
- install/repository/citation clicks;
- live versus replay use;
- error and cold-start experience;
- contribution funnel.

Do not send conversation text, tool arguments, local paths, source excerpts, or private identifiers to product analytics.

## Consent

**Blocking gap: there is no privacy page.** `www.dewitt-labs.com/privacy`
returns 404 and has never been published. Until it exists, nothing on the site
may collect anything that identifies a visitor — no analytics with identifiers,
no email capture, no form that stores a submission.

This is not a routine to-do. The interactive pieces on the live site
(`futures.html`'s odds sliders, `policy.html`'s For/Unsure/Against widget,
`learn.html`'s progress counters) keep state **in the visitor's own browser**,
which is why the gap is not currently a violation. The moment any of that state
is sent anywhere, or any analytics identifier is set, it becomes one.

Essential session and security data is explained separately from optional
analytics and trace donation. Settings are accessible after first choice.

### What a privacy page has to answer here

- what Wix itself collects as the host, which is not the site owner's choice;
- that the interactive widgets store answers locally and send nothing;
- whether any analytics runs at all, and if so what it records;
- that there is no mailing list, no account, and nothing for sale;
- how to contact the author about any of it.

## SEO and social

- descriptive titles and abstracts;
- canonical URLs;
- structured metadata for articles/software/datasets where appropriate;
- sitemap by public status;
- social cards using real project visual/evidence;
- robots exclusions for draft/private areas;
- no keyword stuffing or inflated claims.

## Cross-host Wix and application policy

The Wix site and DRL application subdomains must present compatible consent categories and privacy explanations. Wix traffic analytics, product analytics, application operational telemetry, Atticus evaluation traces, and donated research traces are distinct data purposes. Consent to one does not imply consent to another.

`www.dewitt-labs.com` is the canonical origin for Field Notes on the Machine. External applications own canonical URLs on their subdomains. Duplicate long-form technical content is summarized on Wix and points to the repository-backed canonical version. Staging, preview, administrative, private trace, and internal evaluation routes are excluded from indexing.
