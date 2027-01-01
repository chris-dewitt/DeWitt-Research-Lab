---
document_id: DRL-ADR-0013
title: "ADR-0013: Approvals refuse unclear input"
version: 1.0.0
status: APPROVED EXECUTION MISSION
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# ADR-0013: Approvals refuse unclear input

## In plain language

An approval is a person saying yes to one exact action, for a short time. The test suite
for DRL-073 (the work item to cover the approval code) found places where that was looser
than it sounds. You could issue one to nobody. You could use one before it started.

This change closes those gaps. Nothing that worked as intended stops working.

## Decision

1. **An approval needs a name and a session.** A blank one is refused when it is issued.
2. **It starts when it is issued and stops at its expiry time.** The expiry moment itself
   is now too late in both approval systems. They used to disagree.
3. **A time with no time zone is refused.** Issuing with one is an error. Using one is a
   denial, and the local runner writes that denial to its log.
4. **Every approval has its own id.** It now covers who, which session or workspace, and
   when. Two approvals of the same action used to share an id, so a log could not tell
   them apart.
5. **Log entries are numbered one at a time.** Two at once could get the same number.

## Consequences

- Approval ids look the same but have different values. Nothing looks an approval up by
  id, so none has to be reissued.
- An approval used at the exact instant it expires is now denied.
- An approval from the control plane still has no start time, because its data model does
  not carry one. It is only ever issued as of now.

## Left open

- The approval check compares the action and the session, but not who is asking. The
  permission model says an approval is for an exact actor.
- The local runner does not mark an approval as used. Applying the same write twice is
  stopped because the file has changed, so a write that changes nothing can be repeated.

Each of those changes what an approval means, so each needs its own decision.

## Security

Every change makes approval stricter. Tests cover each denial.
