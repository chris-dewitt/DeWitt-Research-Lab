"""DRL-073 (approval-binding branch coverage): both ``approvals.py`` modules.

Two approval implementations exist and both are live, so both are tested:

- ``atticus_control_plane.approvals.ApprovalService`` binds an approval to one
  exact tool call and session for the control-plane orchestrator.
- ``atticus_local_runner.approvals.ApprovedWriteFlow`` binds an approval to one
  exact write proposal and workspace root for the local runner, with a redacted
  audit log.

Neither is canonical-over-the-other or dead code: the first is wired into the
orchestrator/runtime, the second is the local runner's only write path. The
targets are the AGENTS.md section 8 policy for approval binding (95% branch
coverage) and requirements DRL-SEC-003 (scoped, digest-bound, expiring
approval) and DRL-SEC-004 (changed arguments invalidate a prior approval).

Tests that pin a genuine defect found while writing this suite are marked
``xfail(strict=True)`` with the reason, per the DRL-073 instruction not to
change approval logic in a coverage change. Everything else characterizes
behavior the code or its specification actually promises; no validation is
invented for these unvalidated dataclasses.
"""

from __future__ import annotations

import contextlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from atticus_control_plane.approvals import ApprovalService
from atticus_local_runner import (
    DEFAULT_APPROVAL_TTL_SECONDS,
    MAX_APPROVAL_TTL_SECONDS,
    ApprovedWriteFlow,
    AuditEvent,
    LocalApprovalGrant,
    LocalAuditLog,
    SandboxedWorkspace,
)
from atticus_local_runner import approvals as local_approvals
from drl_protocol import ApprovalGrant, RiskTier, ToolCall

ISSUED = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def _call(**overrides: Any) -> ToolCall:
    fields: dict[str, Any] = {
        "call_id": "call-1",
        "tool_name": "repo.patch",
        "arguments": {"path": "notes/a.md", "count": 1},
        "risk_tier": RiskTier.REVERSIBLE_CHANGE,
    }
    fields.update(overrides)
    return ToolCall(**fields)


def _flow(tmp_path: Path) -> ApprovedWriteFlow:
    return ApprovedWriteFlow(SandboxedWorkspace(tmp_path))


# ---------------------------------------------------------------------------
# Control plane: ApprovalService digest binding
# ---------------------------------------------------------------------------


def test_control_digest_is_deterministic_hex_and_order_insensitive() -> None:
    service = ApprovalService()
    digest = service.digest(_call())
    assert digest == service.digest(_call())
    assert len(digest) == 64
    assert all(char in "0123456789abcdef" for char in digest)
    # Argument key order, including nested mappings, is not meaningful.
    reordered = _call(arguments={"count": 1, "path": "notes/a.md"})
    assert service.digest(reordered) == digest
    nested_a = _call(arguments={"opts": {"b": 2, "a": 1}})
    nested_b = _call(arguments={"opts": {"a": 1, "b": 2}})
    assert service.digest(nested_a) == service.digest(nested_b)


@pytest.mark.parametrize(
    "changed",
    [
        _call(call_id="call-2"),
        _call(tool_name="repo.other"),
        _call(arguments={"path": "notes/b.md", "count": 1}),
        _call(arguments={"path": "notes/a.md", "count": 2}),
        _call(arguments={"path": "notes/a.md"}),
        _call(arguments={"path": "notes/a.md", "count": 1, "extra": None}),
        # Type changes are argument changes: 1, "1", and True are distinct.
        _call(arguments={"path": "notes/a.md", "count": "1"}),
        _call(arguments={"path": "notes/a.md", "count": True}),
        _call(arguments={"path": "notes/a.md", "count": 1.0}),
        # List order inside arguments is meaningful.
        _call(arguments={"path": "notes/a.md", "count": 1, "steps": ["a", "b"]}),
        _call(risk_tier=RiskTier.CONSEQUENTIAL),
        _call(risk_tier=RiskTier.READ_COMPUTE),
    ],
)
def test_control_digest_changes_with_any_bound_field(changed: ToolCall) -> None:
    service = ApprovalService()
    assert service.digest(changed) != service.digest(_call())


def test_control_digest_list_order_matters() -> None:
    service = ApprovalService()
    forward = _call(arguments={"steps": ["a", "b"]})
    backward = _call(arguments={"steps": ["b", "a"]})
    assert service.digest(forward) != service.digest(backward)


def test_control_grant_fields_and_default_ttl() -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    assert grant.call_digest == service.digest(call)
    assert grant.grant_id == f"grant-{grant.call_digest[:16]}"
    assert grant.session_id == "session-1"
    assert grant.actor_id == "operator"
    assert grant.expires_at == ISSUED + timedelta(seconds=300)


def test_control_grant_default_clock_is_aware_utc() -> None:
    before = datetime.now(UTC)
    grant = ApprovalService().grant(_call(), session_id="s", actor_id="operator")
    after = datetime.now(UTC)
    assert grant.expires_at.tzinfo is UTC
    assert before + timedelta(seconds=300) <= grant.expires_at
    assert grant.expires_at <= after + timedelta(seconds=300)


@pytest.mark.parametrize("ttl", [1, 2, 299, 300, 3599, 3600])
def test_control_grant_accepts_ttl_within_bounds(ttl: int) -> None:
    grant = ApprovalService().grant(
        _call(), session_id="s", actor_id="operator", ttl_seconds=ttl, now=ISSUED
    )
    assert grant.expires_at == ISSUED + timedelta(seconds=ttl)


@pytest.mark.parametrize("ttl", [0, -1, -3600, 3601, 86_400])
def test_control_grant_rejects_ttl_outside_bounds(ttl: int) -> None:
    with pytest.raises(ValueError, match="between 1 and 3600"):
        ApprovalService().grant(
            _call(), session_id="s", actor_id="operator", ttl_seconds=ttl, now=ISSUED
        )


def test_control_verify_accepts_exact_call_and_session_until_expiry() -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    assert service.verify(grant, call, session_id="session-1", now=ISSUED) is True
    just_before = ISSUED + timedelta(seconds=299, microseconds=999_999)
    assert service.verify(grant, call, session_id="session-1", now=just_before) is True
    # Default clock: a grant issued "now" verifies without an injected time.
    fresh = service.grant(call, session_id="session-1", actor_id="operator")
    assert service.verify(fresh, call, session_id="session-1") is True


def test_control_verify_denies_after_expiry() -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(
        call, session_id="session-1", actor_id="operator", ttl_seconds=60, now=ISSUED
    )
    after = ISSUED + timedelta(seconds=60, microseconds=1)
    assert service.verify(grant, call, session_id="session-1", now=after) is False
    long_after = ISSUED + timedelta(days=365)
    assert service.verify(grant, call, session_id="session-1", now=long_after) is False


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: ApprovalGrant.is_valid uses at <= expires_at, so a "
        "control-plane grant is still valid at its exact expiry instant, "
        "while LocalApprovalGrant.is_valid denies at expiry (at < expires_at). "
        "The two approval systems disagree on the boundary; expires_at should "
        "be the first invalid instant in both."
    ),
)
def test_control_verify_denies_at_exact_expiry_instant() -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(
        call, session_id="session-1", actor_id="operator", ttl_seconds=60, now=ISSUED
    )
    at_expiry = ISSUED + timedelta(seconds=60)
    assert service.verify(grant, call, session_id="session-1", now=at_expiry) is False


@pytest.mark.parametrize(
    "session_id",
    ["session-2", "Session-1", "session-1 ", " session-1", "", "session-1\x00"],
)
def test_control_verify_denies_any_other_session(session_id: str) -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    assert service.verify(grant, call, session_id=session_id, now=ISSUED) is False


def test_control_verify_denies_missing_grant() -> None:
    service = ApprovalService()
    assert service.verify(None, _call(), session_id="session-1", now=ISSUED) is False
    assert service.verify(None, _call(), session_id="session-1") is False


@pytest.mark.parametrize(
    "changed",
    [
        _call(call_id="call-2"),
        _call(tool_name="repo.other"),
        _call(arguments={"path": "notes/a.md", "count": 99}),
        _call(risk_tier=RiskTier.CONSEQUENTIAL),
    ],
)
def test_control_verify_denies_changed_call(changed: ToolCall) -> None:
    # DRL-SEC-004: changed arguments or effect invalidate a prior approval.
    service = ApprovalService()
    grant = service.grant(_call(), session_id="session-1", actor_id="operator", now=ISSUED)
    assert service.verify(grant, changed, session_id="session-1", now=ISSUED) is False


def test_control_verify_denies_mutated_arguments_after_grant() -> None:
    # ToolCall is frozen but its arguments dict is not; mutating the dict
    # after approval must not ride on the earlier grant.
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    call.arguments["path"] = "notes/elsewhere.md"
    assert service.verify(grant, call, session_id="session-1", now=ISSUED) is False


@pytest.mark.parametrize(
    "tampered",
    [
        {"call_digest": "0" * 64},
        {"call_digest": ""},
        {"session_id": "session-2"},
        {"expires_at": ISSUED - timedelta(seconds=1)},
    ],
)
def test_control_verify_denies_tampered_grant_fields(tampered: dict[str, Any]) -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    forged = replace(grant, **tampered)
    assert service.verify(forged, call, session_id="session-1", now=ISSUED) is False


def test_control_verify_is_stateless_replay_is_consumed_upstream() -> None:
    # ApprovalService.verify is a pure check and does not consume the grant.
    # One-use enforcement lives in the orchestrator's spent-grant set, so a
    # second verify here still passes; this pins that layering deliberately
    # rather than claiming one-use semantics this module does not provide.
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    assert service.verify(grant, call, session_id="session-1", now=ISSUED) is True
    assert service.verify(grant, call, session_id="session-1", now=ISSUED) is True
    # The same grant replayed into another session is still denied.
    assert service.verify(grant, call, session_id="session-2", now=ISSUED) is False


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: ApprovalService.grant accepts a blank actor_id and an "
        "empty session_id, issuing an approval bound to nobody in no session. "
        "The local runner rejects a blank actor; the approval model requires "
        "an exact actor. Grant should fail closed on blank identity fields."
    ),
)
@pytest.mark.parametrize(
    ("session_id", "actor_id"),
    [("", "operator"), ("session-1", ""), ("session-1", "   "), ("", "")],
)
def test_control_grant_rejects_blank_session_or_actor(session_id: str, actor_id: str) -> None:
    with pytest.raises(ValueError):
        ApprovalService().grant(_call(), session_id=session_id, actor_id=actor_id, now=ISSUED)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: grant_id is derived only from the call digest, so grants "
        "for the same call issued to different actors/sessions at different "
        "times with different TTLs share one grant_id. Audit records cannot "
        "distinguish them."
    ),
)
def test_control_grant_ids_distinguish_actor_session_and_time() -> None:
    service = ApprovalService()
    call = _call()
    first = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    second = service.grant(
        call,
        session_id="session-2",
        actor_id="someone-else",
        ttl_seconds=60,
        now=ISSUED + timedelta(hours=1),
    )
    assert first.grant_id != second.grant_id


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: verify with a naive (timezone-less) now raises TypeError "
        "instead of denying. Malformed time input should fail closed with a "
        "False verdict, not crash the caller."
    ),
)
def test_control_verify_denies_naive_timestamp_instead_of_raising() -> None:
    service = ApprovalService()
    call = _call()
    grant = service.grant(call, session_id="session-1", actor_id="operator", now=ISSUED)
    naive = datetime(2027, 1, 1, 12, 0)  # noqa: DTZ001 - the malformed input under test
    assert service.verify(grant, call, session_id="session-1", now=naive) is False


def test_control_service_is_safe_under_concurrent_grant_and_verify() -> None:
    service = ApprovalService()
    call = _call()

    def grant_and_verify(index: int) -> bool:
        session = f"session-{index % 4}"
        grant = service.grant(call, session_id=session, actor_id="operator", now=ISSUED)
        return service.verify(grant, call, session_id=session, now=ISSUED)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(grant_and_verify, range(64)))
    assert all(results)


def test_control_grant_is_immutable() -> None:
    grant = ApprovalService().grant(
        _call(), session_id="session-1", actor_id="operator", now=ISSUED
    )
    with pytest.raises(FrozenInstanceError):
        grant.session_id = "session-2"  # type: ignore[misc]
    assert isinstance(grant, ApprovalGrant)


# ---------------------------------------------------------------------------
# Local runner: ApprovedWriteFlow, LocalApprovalGrant, LocalAuditLog
# ---------------------------------------------------------------------------


def test_local_ttl_constants() -> None:
    assert DEFAULT_APPROVAL_TTL_SECONDS == 300
    assert MAX_APPROVAL_TTL_SECONDS == 3600


def test_local_propose_audits_byte_count_without_content(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposed_content = "api_key=not-a-real-secret\ncafé\n"
    proposal = flow.propose("notes/a.md", proposed_content, now=ISSUED)
    (event,) = flow.audit_log.events()
    assert event.event == "write-proposed"
    assert event.sequence == 1
    assert event.occurred_at == ISSUED
    assert event.relative_path == "notes/a.md"
    assert event.proposal_digest == proposal.digest
    # Byte count is UTF-8 bytes (é is two), and content itself never audits.
    expected_bytes = len(proposed_content.encode("utf-8"))
    assert event.detail == f"{expected_bytes} bytes proposed"
    assert "not-a-real-secret" not in flow.audit_log.to_jsonl()


def test_local_approve_grant_fields_and_default_ttl(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    assert grant.proposal_digest == proposal.digest
    assert grant.workspace_root == str(flow.workspace.root)
    assert grant.actor_id == "operator"
    assert grant.issued_at == ISSUED
    assert grant.expires_at == ISSUED + timedelta(seconds=DEFAULT_APPROVAL_TTL_SECONDS)
    assert grant.grant_id.startswith("local-grant-")
    assert len(grant.grant_id) == len("local-grant-") + 16
    event = flow.audit_log.events()[-1]
    assert event.event == "approval-granted"
    assert "actor=operator" in event.detail
    assert grant.expires_at.isoformat() in event.detail


def test_local_approve_default_clock_and_injected_audit_log(tmp_path: Path) -> None:
    audit = LocalAuditLog()
    flow = ApprovedWriteFlow(SandboxedWorkspace(tmp_path), audit)
    assert flow.audit_log is audit
    proposal = flow.propose("a.md", "content\n")
    before = datetime.now(UTC)
    grant = flow.approve(proposal, actor_id="operator")
    after = datetime.now(UTC)
    assert before <= grant.issued_at <= after
    assert grant.expires_at == grant.issued_at + timedelta(seconds=300)
    # A second flow sharing the log continues its sequence.
    other_root = tmp_path / "other"
    other_root.mkdir()
    other = ApprovedWriteFlow(SandboxedWorkspace(other_root), audit)
    other.propose("b.md", "x\n", now=ISSUED)
    assert [event.sequence for event in audit.events()] == [1, 2, 3]


def test_local_flow_creates_its_own_audit_log_by_default(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    assert isinstance(flow.audit_log, LocalAuditLog)
    assert flow.audit_log.events() == ()


@pytest.mark.parametrize("ttl", [1, 300, 3599, MAX_APPROVAL_TTL_SECONDS])
def test_local_approve_accepts_ttl_within_bounds(tmp_path: Path, ttl: int) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", ttl_seconds=ttl, now=ISSUED)
    assert grant.expires_at == ISSUED + timedelta(seconds=ttl)


@pytest.mark.parametrize("ttl", [0, -1, -3600, MAX_APPROVAL_TTL_SECONDS + 1, 86_400])
def test_local_approve_rejects_ttl_outside_bounds(tmp_path: Path, ttl: int) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    with pytest.raises(ValueError, match="TTL must be between 1 and 3600"):
        flow.approve(proposal, actor_id="operator", ttl_seconds=ttl, now=ISSUED)
    # A rejected approval leaves no grant event behind.
    assert [event.event for event in flow.audit_log.events()] == ["write-proposed"]


@pytest.mark.parametrize("actor_id", ["", " ", "   ", "\t", "\n", " \t\n "])
def test_local_approve_rejects_blank_actor(tmp_path: Path, actor_id: str) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    with pytest.raises(ValueError, match="identified local actor"):
        flow.approve(proposal, actor_id=actor_id, now=ISSUED)
    assert [event.event for event in flow.audit_log.events()] == ["write-proposed"]


def test_local_grant_id_depends_on_proposal_and_actor(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    first = flow.propose("a.md", "one\n", now=ISSUED)
    second = flow.propose("a.md", "two\n", now=ISSUED)
    grant_a = flow.approve(first, actor_id="operator", now=ISSUED)
    grant_b = flow.approve(second, actor_id="operator", now=ISSUED)
    grant_c = flow.approve(first, actor_id="someone-else", now=ISSUED)
    assert len({grant_a.grant_id, grant_b.grant_id, grant_c.grant_id}) == 3


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: local grant_id is derived only from proposal digest and "
        "actor, so re-approving the same proposal later with a different TTL "
        "reuses the earlier grant_id. Audit records citing grant=... cannot "
        "distinguish the two approvals."
    ),
)
def test_local_grant_ids_distinguish_reapproval_time_and_ttl(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    first = flow.approve(proposal, actor_id="operator", ttl_seconds=300, now=ISSUED)
    second = flow.approve(
        proposal,
        actor_id="operator",
        ttl_seconds=60,
        now=ISSUED + timedelta(hours=2),
    )
    assert first.grant_id != second.grant_id


def test_local_grant_is_valid_matrix(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", ttl_seconds=60, now=ISSUED)
    root = str(flow.workspace.root)
    assert grant.is_valid(proposal_digest=proposal.digest, workspace_root=root, at=ISSUED)
    just_before = ISSUED + timedelta(seconds=59, microseconds=999_999)
    assert grant.is_valid(proposal_digest=proposal.digest, workspace_root=root, at=just_before)
    # The local boundary is exclusive: at expires_at the grant is dead.
    at_expiry = ISSUED + timedelta(seconds=60)
    assert not grant.is_valid(proposal_digest=proposal.digest, workspace_root=root, at=at_expiry)
    after = ISSUED + timedelta(seconds=61)
    assert not grant.is_valid(proposal_digest=proposal.digest, workspace_root=root, at=after)
    assert not grant.is_valid(proposal_digest="0" * 64, workspace_root=root, at=ISSUED)
    assert not grant.is_valid(proposal_digest="", workspace_root=root, at=ISSUED)
    assert not grant.is_valid(
        proposal_digest=proposal.digest, workspace_root=root + "/elsewhere", at=ISSUED
    )
    assert not grant.is_valid(proposal_digest=proposal.digest, workspace_root=root + "/", at=ISSUED)
    assert not grant.is_valid(proposal_digest=proposal.digest, workspace_root="", at=ISSUED)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: LocalApprovalGrant.is_valid never checks issued_at, so a "
        "grant whose issued_at is in the future (clock rollback or a forged "
        "record) is already valid. Validity should start at issuance."
    ),
)
def test_local_grant_not_valid_before_issuance(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    before_issuance = ISSUED - timedelta(seconds=1)
    assert not grant.is_valid(
        proposal_digest=proposal.digest,
        workspace_root=str(flow.workspace.root),
        at=before_issuance,
    )


def test_local_apply_success_writes_and_audits(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("notes/plan.md", "Atticus plan.\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    destination = flow.apply(proposal, grant, now=ISSUED + timedelta(seconds=299))
    assert destination == flow.workspace.root / "notes" / "plan.md"
    assert destination.read_text(encoding="utf-8") == "Atticus plan.\n"
    events = flow.audit_log.events()
    assert [event.event for event in events] == [
        "write-proposed",
        "approval-granted",
        "write-applied",
    ]
    assert [event.sequence for event in events] == [1, 2, 3]
    assert events[-1].detail == f"grant={grant.grant_id}"
    assert all(event.proposal_digest == proposal.digest for event in events)


def test_local_apply_default_clock(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n")
    grant = flow.approve(proposal, actor_id="operator")
    destination = flow.apply(proposal, grant)
    assert destination.read_text(encoding="utf-8") == "content\n"


@pytest.mark.parametrize(
    ("grant_kind", "reason"),
    [
        ("none", "no approval grant presented"),
        ("wrong-digest", "approval bound to a different proposal"),
        ("wrong-workspace", "approval bound to a different workspace"),
        ("expired", "approval expired"),
        ("at-expiry", "approval expired"),
    ],
)
def test_local_apply_denials_are_audited_and_write_nothing(
    tmp_path: Path, grant_kind: str, reason: str
) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", ttl_seconds=60, now=ISSUED)
    presented: LocalApprovalGrant | None = grant
    checked_at = ISSUED
    if grant_kind == "none":
        presented = None
    elif grant_kind == "wrong-digest":
        presented = replace(grant, proposal_digest="0" * 64)
    elif grant_kind == "wrong-workspace":
        presented = replace(grant, workspace_root=str(tmp_path / "elsewhere"))
    elif grant_kind == "expired":
        checked_at = ISSUED + timedelta(seconds=61)
    elif grant_kind == "at-expiry":
        checked_at = ISSUED + timedelta(seconds=60)

    with pytest.raises(PermissionError, match=reason):
        flow.apply(proposal, presented, now=checked_at)

    assert not (tmp_path / "a.md").exists()
    last = flow.audit_log.events()[-1]
    assert last.event == "apply-denied"
    assert last.detail == reason
    assert last.occurred_at == checked_at
    assert last.proposal_digest == proposal.digest


def test_local_apply_denial_reason_precedence(tmp_path: Path) -> None:
    # A grant wrong in several ways reports the first binding that failed:
    # digest before workspace before expiry. The audit trail stays precise
    # without revealing more than the one failed check.
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", ttl_seconds=60, now=ISSUED)
    expired = ISSUED + timedelta(hours=1)

    all_wrong = replace(grant, proposal_digest="0" * 64, workspace_root="/elsewhere")
    with pytest.raises(PermissionError, match="different proposal"):
        flow.apply(proposal, all_wrong, now=expired)

    workspace_and_expired = replace(grant, workspace_root="/elsewhere")
    with pytest.raises(PermissionError, match="different workspace"):
        flow.apply(proposal, workspace_and_expired, now=expired)

    reasons = [event.detail for event in flow.audit_log.events() if event.event == "apply-denied"]
    assert reasons == [
        "approval bound to a different proposal",
        "approval bound to a different workspace",
    ]


def test_local_apply_denies_grant_for_other_proposal_or_workspace(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    approved = flow.propose("a.md", "approved\n", now=ISSUED)
    other = flow.propose("b.md", "other\n", now=ISSUED)
    grant = flow.approve(approved, actor_id="operator", now=ISSUED)
    with pytest.raises(PermissionError, match="different proposal"):
        flow.apply(other, grant, now=ISSUED)
    assert not (tmp_path / "b.md").exists()

    # Identical content proposed in a different workspace has a different
    # digest (the root is bound into it) and the grant does not transfer.
    other_root = tmp_path / "elsewhere"
    other_root.mkdir()
    foreign = ApprovedWriteFlow(SandboxedWorkspace(other_root))
    foreign_proposal = foreign.propose("a.md", "approved\n", now=ISSUED)
    assert foreign_proposal.digest != approved.digest
    with pytest.raises(PermissionError, match="different proposal"):
        foreign.apply(foreign_proposal, grant, now=ISSUED)
    assert not (other_root / "a.md").exists()


def test_local_apply_denies_when_workspace_changed_after_approval(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    target = tmp_path / "config.md"
    target.write_text("original\n", encoding="utf-8")
    proposal = flow.propose("config.md", "updated\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    target.write_text("changed underneath\n", encoding="utf-8")

    with pytest.raises(PermissionError, match="changed after approval"):
        flow.apply(proposal, grant, now=ISSUED)

    assert target.read_text(encoding="utf-8") == "changed underneath\n"
    last = flow.audit_log.events()[-1]
    assert last.event == "apply-denied"
    assert last.detail == "workspace changed after approval"


def test_local_apply_replay_of_a_real_write_is_denied(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    flow.apply(proposal, grant, now=ISSUED)
    # The flow keeps no consumption state; replay is denied because applying
    # changed the workspace, so the approved diff no longer matches.
    with pytest.raises(PermissionError, match="changed after approval"):
        flow.apply(proposal, grant, now=ISSUED)
    assert (tmp_path / "a.md").read_text(encoding="utf-8") == "content\n"
    assert flow.audit_log.events()[-1].event == "apply-denied"


def test_local_apply_replay_of_a_noop_write_is_idempotent(tmp_path: Path) -> None:
    # Characterization, not a one-use claim: re-applying a proposal whose
    # content already matches the file succeeds again and changes nothing.
    # The approval model asks for one use or a bounded count; this flow
    # tracks neither, and only the workspace-change check stops real replays.
    flow = _flow(tmp_path)
    (tmp_path / "a.md").write_text("same\n", encoding="utf-8")
    proposal = flow.propose("a.md", "same\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    flow.apply(proposal, grant, now=ISSUED)
    flow.apply(proposal, grant, now=ISSUED)
    assert (tmp_path / "a.md").read_text(encoding="utf-8") == "same\n"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: apply with a naive (timezone-less) now raises TypeError "
        "from the expiry comparison and records no apply-denied audit event. "
        "Malformed time input should be denied and audited, not crash."
    ),
)
def test_local_apply_denies_naive_timestamp_and_audits(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    naive = datetime(2027, 1, 1, 12, 0)  # noqa: DTZ001 - the malformed input under test
    with pytest.raises(PermissionError):
        flow.apply(proposal, grant, now=naive)
    assert flow.audit_log.events()[-1].event == "apply-denied"


def test_local_grant_and_audit_event_are_immutable(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    grant = flow.approve(proposal, actor_id="operator", now=ISSUED)
    with pytest.raises(FrozenInstanceError):
        grant.actor_id = "someone-else"  # type: ignore[misc]
    event = flow.audit_log.events()[0]
    assert isinstance(event, AuditEvent)
    with pytest.raises(FrozenInstanceError):
        event.detail = "rewritten"  # type: ignore[misc]


def test_local_audit_log_empty_and_jsonl_round_trip() -> None:
    audit = LocalAuditLog()
    assert audit.events() == ()
    assert audit.to_jsonl() == ""

    first = audit.record(
        "write-proposed", relative_path="a.md", proposal_digest="digest-1", now=ISSUED
    )
    assert first.sequence == 1
    assert first.detail == ""
    second = audit.record(
        "approval-granted",
        relative_path="a.md",
        proposal_digest="digest-1",
        detail="actor=operator",
        now=ISSUED + timedelta(seconds=5),
    )
    assert second.sequence == 2
    assert isinstance(audit.events(), tuple)

    lines = audit.to_jsonl().splitlines()
    assert len(lines) == 2
    records = [json.loads(line) for line in lines]
    assert records[0] == {
        "sequence": 1,
        "occurred_at": ISSUED.isoformat(),
        "event": "write-proposed",
        "relative_path": "a.md",
        "proposal_digest": "digest-1",
        "detail": "",
    }
    assert records[1]["detail"] == "actor=operator"
    # Keys are sorted in the serialized form.
    assert list(records[0]) == sorted(records[0])


def test_local_audit_log_default_timestamp_is_aware_utc() -> None:
    audit = LocalAuditLog()
    before = datetime.now(UTC)
    event = audit.record("write-proposed", relative_path="a.md", proposal_digest="d")
    after = datetime.now(UTC)
    assert event.occurred_at.tzinfo is UTC
    assert before <= event.occurred_at <= after


@pytest.mark.parametrize(
    "detail",
    [
        "api_key=not-a-real-secret",
        "token: not-a-real-secret",
        "password=not-a-real-secret",
        "secret: not-a-real-secret",
        "Authorization Bearer abcdefghijklmnop",
        "-----BEGIN " + "RSA PRIVATE KEY-----",
    ],
)
def test_local_audit_log_redacts_secret_shaped_detail(detail: str) -> None:
    audit = LocalAuditLog()
    event = audit.record(
        "write-proposed", relative_path="config.env", proposal_digest="d", detail=detail
    )
    assert "not-a-real-secret" not in event.detail
    assert "abcdefghijklmnop" not in event.detail
    assert "[REDACTED]" in event.detail
    assert "not-a-real-secret" not in audit.to_jsonl()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: audit redaction misses a bare '-----BEGIN PRIVATE "
        "KEY-----' header (the pattern requires a qualifier such as RSA "
        "before PRIVATE KEY), so that marker reaches the audit log "
        "unredacted. The pattern lives in drl_ai_core.redact_text."
    ),
)
def test_local_audit_log_redacts_bare_private_key_header() -> None:
    audit = LocalAuditLog()
    event = audit.record(
        "write-proposed",
        relative_path="key.pem",
        proposal_digest="d",
        detail="-----BEGIN " + "PRIVATE KEY-----",
    )
    assert "[REDACTED]" in event.detail


def test_local_approve_audit_redacts_secret_shaped_actor(tmp_path: Path) -> None:
    flow = _flow(tmp_path)
    proposal = flow.propose("a.md", "content\n", now=ISSUED)
    flow.approve(proposal, actor_id="api_key=not-a-real-secret", now=ISSUED)
    event = flow.audit_log.events()[-1]
    assert "not-a-real-secret" not in event.detail
    assert "[REDACTED]" in event.detail
    assert "not-a-real-secret" not in flow.audit_log.to_jsonl()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: LocalAuditLog.record computes sequence from len(events) "
        "before appending, with no lock. Two threads recording at once can "
        "both read the same length and mint duplicate sequence numbers, so "
        "the append-only audit trail cannot be ordered reliably."
    ),
)
def test_local_audit_log_sequences_are_unique_under_concurrency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Force the race: both threads meet inside redaction before either appends.
    # If a lock lets only one in, the wait gives up and the test carries on, so a
    # fix that holds a lock across redaction passes here instead of looking broken.
    barrier = threading.Barrier(2)
    real_redact = local_approvals.redact_text

    def rendezvous_redact(detail: str) -> str:
        with contextlib.suppress(threading.BrokenBarrierError):
            barrier.wait(timeout=2)
        return real_redact(detail)

    monkeypatch.setattr(local_approvals, "redact_text", rendezvous_redact)
    audit = LocalAuditLog()

    def record(index: int) -> None:
        audit.record(
            "write-proposed",
            relative_path=f"file-{index}.md",
            proposal_digest="digest",
            detail="detail",
            now=ISSUED,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(record, range(2)))

    sequences = [event.sequence for event in audit.events()]
    assert sorted(sequences) == [1, 2]
