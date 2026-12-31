---
document_id: DRL-WEB-008
title: "Research Archive and Controlled Document Experience"
version: 2.0.0
status: IN REVIEW
owner: Christopher Noxon DeWitt
last_updated: 2026-12-31
---


# Research Archive and Controlled Document Experience

## Scope

This specifies a **research archive that is not built**. There is no `/research`
route on the live site; the path returns 404. The repository's controlled
documents carry the frontmatter described here, but no public archive renders
them.


## Content types

- working paper;
- technical report;
- benchmark/model/data report;
- architecture note;
- experiment note;
- teaching note;
- release note;
- failure report.

## Document chrome

Display DRL ID, title, authors, abstract, status, revision, date, citation, license, related code/data/model, replication status, and change history.

Research document view supports reading mode, margin outline, footnotes/citations, figures/tables, code, downloadable source, and machine-readable metadata.

Draft/review documents are labeled and not indexed as finished publications. Superseded documents point to replacement.
