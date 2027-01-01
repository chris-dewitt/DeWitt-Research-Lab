"""DRL-073 (canonical protocol branch coverage): ``drl_protocol.models``.

The target is the AGENTS.md section 8 policy for canonical protocol code (90%
branch coverage). These dataclasses are the in-process contracts; the JSON
Schemas under ``schemas/`` remain the wire-format authority, and the models
deliberately carry no validation layer. Tests therefore pin defaults,
enum/serialization values, required-versus-optional fields, nested
``TaskResult.to_dict`` conversion, datetime handling, equality/immutability,
and the backward-compatible construction forms existing callers use. Invalid
input is tested only where the code actually promises rejection (enum lookup,
missing/unknown fields, frozen assignment); no validation is invented.

A genuine defect found while writing this suite is marked
``xfail(strict=True)`` rather than fixed here.
"""

from __future__ import annotations

import json
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest
from drl_protocol import (
    BOUNDARY_CROSSING_EFFECTS,
    ApprovalGrant,
    EffectType,
    EvidenceItem,
    PolicyDecision,
    RiskTier,
    RunState,
    TaskRequest,
    TaskResult,
    ToolCall,
    ToolDefinition,
    TraceEvent,
)
from drl_protocol.models import utc_now

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def test_utc_now_is_aware_utc_and_current() -> None:
    before = datetime.now(UTC)
    stamp = utc_now()
    after = datetime.now(UTC)
    assert stamp.tzinfo is UTC
    assert before <= stamp <= after


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


def test_risk_tier_values_are_the_published_tiers() -> None:
    assert [(tier.name, tier.value) for tier in RiskTier] == [
        ("EXPLAIN", 0),
        ("READ_COMPUTE", 1),
        ("REVERSIBLE_CHANGE", 2),
        ("CONSEQUENTIAL", 3),
        ("PROHIBITED", 4),
    ]
    # IntEnum: tiers compare and serialize as their integer value.
    assert RiskTier.REVERSIBLE_CHANGE == 2
    assert RiskTier.EXPLAIN < RiskTier.READ_COMPUTE < RiskTier.PROHIBITED
    assert json.dumps({"tier": RiskTier.CONSEQUENTIAL}) == '{"tier": 3}'
    assert RiskTier(2) is RiskTier.REVERSIBLE_CHANGE
    assert RiskTier["CONSEQUENTIAL"] is RiskTier.CONSEQUENTIAL


@pytest.mark.parametrize("value", [-1, 5, 99, "2", None])
def test_risk_tier_rejects_unknown_values(value: Any) -> None:
    with pytest.raises(ValueError):
        RiskTier(value)


def test_effect_type_values_match_the_schema_vocabulary() -> None:
    assert [effect.value for effect in EffectType] == [
        "observe",
        "read",
        "draft",
        "modify",
        "external_effect",
        "privileged",
        "prohibited",
    ]
    # StrEnum: effects compare and serialize as their string value.
    assert EffectType.EXTERNAL_EFFECT == "external_effect"
    assert json.dumps({"effect": EffectType.PRIVILEGED}) == '{"effect": "privileged"}'
    assert EffectType("read") is EffectType.READ
    assert EffectType["MODIFY"] is EffectType.MODIFY


@pytest.mark.parametrize("value", ["", "READ", "external", "delete", 1, None])
def test_effect_type_rejects_unknown_values(value: Any) -> None:
    with pytest.raises(ValueError):
        EffectType(value)


def test_boundary_crossing_effects_are_exactly_external_and_privileged() -> None:
    assert BOUNDARY_CROSSING_EFFECTS == frozenset(
        {EffectType.EXTERNAL_EFFECT, EffectType.PRIVILEGED}
    )
    # Local effects and the outright-denied effect are not in this set:
    # prohibited is denied, not approval-gated.
    for effect in (
        EffectType.OBSERVE,
        EffectType.READ,
        EffectType.DRAFT,
        EffectType.MODIFY,
        EffectType.PROHIBITED,
    ):
        assert effect not in BOUNDARY_CROSSING_EFFECTS
    assert isinstance(BOUNDARY_CROSSING_EFFECTS, frozenset)


def test_run_state_values_are_the_legal_states() -> None:
    assert [state.value for state in RunState] == [
        "received",
        "planning",
        "awaiting_approval",
        "executing",
        "evaluating",
        "completed",
        "degraded",
        "denied",
        "failed",
        "cancelled",
    ]
    assert RunState.AWAITING_APPROVAL == "awaiting_approval"
    assert json.dumps({"state": RunState.COMPLETED}) == '{"state": "completed"}'
    assert RunState("denied") is RunState.DENIED


@pytest.mark.parametrize("value", ["", "COMPLETED", "complete", "running", 0, None])
def test_run_state_rejects_unknown_values(value: Any) -> None:
    with pytest.raises(ValueError):
        RunState(value)


# ---------------------------------------------------------------------------
# TaskRequest / ToolDefinition / ToolCall / PolicyDecision
# ---------------------------------------------------------------------------


def test_task_request_defaults_and_explicit_fields() -> None:
    minimal = TaskRequest(task_id="task-1", objective="do the thing")
    assert minimal.session_id == "local-demo"
    assert minimal.actor_id == "local-user"
    assert minimal.public_session is False
    assert minimal.as_of is None
    assert minimal.metadata == {}

    explicit = TaskRequest(
        task_id="task-2",
        objective="another thing",
        session_id="session-9",
        actor_id="operator",
        public_session=True,
        as_of="2027-01-01",
        metadata={"source": "test"},
    )
    assert explicit.session_id == "session-9"
    assert explicit.actor_id == "operator"
    assert explicit.public_session is True
    assert explicit.as_of == "2027-01-01"
    assert explicit.metadata == {"source": "test"}


def test_task_request_positional_construction_is_backward_compatible() -> None:
    # Existing callers construct TaskRequest positionally; field order is part
    # of the in-process contract and must not silently shift.
    request = TaskRequest("task-1", "objective", "session-1", "operator", True)
    assert request.task_id == "task-1"
    assert request.objective == "objective"
    assert request.session_id == "session-1"
    assert request.actor_id == "operator"
    assert request.public_session is True
    assert request.as_of is None


def test_task_request_metadata_defaults_are_not_shared() -> None:
    first = TaskRequest("task-1", "one")
    second = TaskRequest("task-2", "two")
    first.metadata["key"] = "value"
    assert second.metadata == {}


def test_tool_definition_defaults_preserve_legacy_registrations() -> None:
    # A registration predating the effect field keeps its behavior: idempotent
    # and a plain read effect, so it is not approval-gated by effect.
    legacy = ToolDefinition("legacy.tool", "no effect declared", RiskTier.READ_COMPUTE, True)
    assert legacy.idempotent is True
    assert legacy.effect_type is EffectType.READ

    explicit = ToolDefinition(
        name="demo.tool",
        description="a demo tool",
        risk_tier=RiskTier.CONSEQUENTIAL,
        public_allowed=False,
        idempotent=False,
        effect_type=EffectType.EXTERNAL_EFFECT,
    )
    assert explicit.idempotent is False
    assert explicit.effect_type is EffectType.EXTERNAL_EFFECT
    assert explicit.public_allowed is False


def test_tool_call_carries_exactly_the_proposed_invocation() -> None:
    call = ToolCall("call-1", "repo.patch", {"path": "a.md"}, RiskTier.REVERSIBLE_CHANGE)
    assert call.call_id == "call-1"
    assert call.tool_name == "repo.patch"
    assert call.arguments == {"path": "a.md"}
    assert call.risk_tier is RiskTier.REVERSIBLE_CHANGE
    # A caller cannot declare its own effect; the catalog definition does.
    assert not hasattr(call, "effect_type")


def test_policy_decision_defaults_and_gating_effect() -> None:
    tier_gated = PolicyDecision(
        allowed=True,
        requires_approval=True,
        reason="tier requires approval",
        call_digest="abc123",
    )
    assert tier_gated.gating_effect is None

    effect_gated = PolicyDecision(
        allowed=True,
        requires_approval=True,
        reason="effect crosses a trust boundary",
        call_digest="abc123",
        gating_effect=EffectType.EXTERNAL_EFFECT,
    )
    assert effect_gated.gating_effect is EffectType.EXTERNAL_EFFECT

    denied = PolicyDecision(False, False, "not registered", "abc123")
    assert denied.allowed is False
    assert denied.requires_approval is False


# ---------------------------------------------------------------------------
# ApprovalGrant / EvidenceItem / TraceEvent
# ---------------------------------------------------------------------------


def _grant(**overrides: Any) -> ApprovalGrant:
    fields: dict[str, Any] = {
        "grant_id": "grant-1",
        "call_digest": "digest-1",
        "session_id": "session-1",
        "actor_id": "operator",
        "expires_at": NOW + timedelta(seconds=300),
    }
    fields.update(overrides)
    return ApprovalGrant(**fields)


def test_approval_grant_is_valid_only_for_exact_digest_session_and_window() -> None:
    grant = _grant()
    assert grant.is_valid(call_digest="digest-1", session_id="session-1", at=NOW) is True
    just_before = NOW + timedelta(seconds=299)
    assert grant.is_valid(call_digest="digest-1", session_id="session-1", at=just_before)
    after = NOW + timedelta(seconds=301)
    assert grant.is_valid(call_digest="digest-1", session_id="session-1", at=after) is False
    assert grant.is_valid(call_digest="digest-2", session_id="session-1", at=NOW) is False
    assert grant.is_valid(call_digest="", session_id="session-1", at=NOW) is False
    assert grant.is_valid(call_digest="digest-1", session_id="session-2", at=NOW) is False
    assert grant.is_valid(call_digest="digest-1", session_id="", at=NOW) is False
    # The exact-expiry boundary itself is covered by the DRL-073 xfail in
    # test_drl073_approvals.py, where it is compared with the local runner.


def test_approval_grant_compares_expiry_across_timezones() -> None:
    # An expiry recorded in another offset is the same instant; validity is
    # about the instant, not the wall-clock representation.
    eastern = timezone(timedelta(hours=-5))
    grant = _grant(expires_at=datetime(2027, 1, 1, 7, 5, tzinfo=eastern))
    assert grant.expires_at == NOW + timedelta(seconds=300)
    assert grant.is_valid(call_digest="digest-1", session_id="session-1", at=NOW) is True
    after = NOW + timedelta(seconds=301)
    assert grant.is_valid(call_digest="digest-1", session_id="session-1", at=after) is False


def test_evidence_item_defaults_and_explicit_metadata() -> None:
    minimal = EvidenceItem(
        evidence_id="ev-1",
        source="fixture",
        title="A title",
        observed_at="2027-01-01",
        content="content",
        citation="cite",
    )
    assert minimal.metadata == {}

    other = EvidenceItem("ev-2", "fixture", "Other", "2027-01-01", "c", "cite")
    minimal.metadata["key"] = "value"
    assert other.metadata == {}

    explicit = EvidenceItem("ev-3", "fixture", "T", "2027-01-01", "c", "cite", {"rank": 1})
    assert explicit.metadata == {"rank": 1}


def test_trace_event_defaults_timestamp_and_attributes() -> None:
    before = datetime.now(UTC)
    event = TraceEvent(
        event_id="trace-1",
        task_id="task-1",
        state=RunState.EXECUTING,
        event_type="tool_completed",
        message="done",
    )
    after = datetime.now(UTC)
    assert event.created_at.tzinfo is UTC
    assert before <= event.created_at <= after
    assert event.attributes == {}

    explicit = TraceEvent(
        "trace-2",
        "task-1",
        RunState.DENIED,
        "policy_decision",
        "denied",
        created_at=NOW,
        attributes={"tool": "demo.tool"},
    )
    assert explicit.created_at == NOW
    assert explicit.attributes == {"tool": "demo.tool"}

    # Attribute defaults are per-instance, not shared.
    event.attributes["key"] = "value"
    another = TraceEvent("trace-3", "task-1", RunState.RECEIVED, "received", "hi")
    assert another.attributes == {}


# ---------------------------------------------------------------------------
# Required fields, unknown fields, immutability, equality
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        lambda: TaskRequest(task_id="task-1"),  # type: ignore[call-arg]
        lambda: ToolDefinition(name="t", description="d"),  # type: ignore[call-arg]
        lambda: ToolCall(call_id="c", tool_name="t", arguments={}),  # type: ignore[call-arg]
        lambda: PolicyDecision(allowed=True),  # type: ignore[call-arg]
        lambda: ApprovalGrant(grant_id="g"),  # type: ignore[call-arg]
        lambda: EvidenceItem(evidence_id="e", source="s"),  # type: ignore[call-arg]
        lambda: TraceEvent(event_id="e", task_id="t"),  # type: ignore[call-arg]
        lambda: TaskResult(task_id="t"),  # type: ignore[call-arg]
    ],
)
def test_missing_required_fields_raise_type_error(build: Any) -> None:
    with pytest.raises(TypeError):
        build()


@pytest.mark.parametrize(
    "build",
    [
        lambda: TaskRequest("t", "o", unknown_field=1),  # type: ignore[call-arg]
        lambda: ToolCall("c", "t", {}, RiskTier.EXPLAIN, effect_type="read"),  # type: ignore[call-arg]
        lambda: TaskResult("t", RunState.COMPLETED, "s", unknown_field=1),  # type: ignore[call-arg]
    ],
)
def test_unknown_fields_raise_type_error(build: Any) -> None:
    with pytest.raises(TypeError):
        build()


@pytest.mark.parametrize(
    ("instance", "field", "value"),
    [
        (TaskRequest("t", "o"), "objective", "changed"),
        (ToolDefinition("t", "d", RiskTier.EXPLAIN, True), "name", "changed"),
        (ToolCall("c", "t", {}, RiskTier.EXPLAIN), "tool_name", "changed"),
        (PolicyDecision(True, False, "r", "d"), "allowed", False),
        (_grant(), "session_id", "session-2"),
        (EvidenceItem("e", "s", "t", "2027-01-01", "c", "cite"), "content", "changed"),
        (TraceEvent("e", "t", RunState.RECEIVED, "x", "m"), "message", "changed"),
    ],
)
def test_frozen_models_reject_assignment(instance: Any, field: str, value: Any) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(instance, field, value)


def test_frozen_models_with_slots_reject_new_attributes() -> None:
    call = ToolCall("c", "t", {}, RiskTier.EXPLAIN)
    # Rejected, though the frozen+slots combination surfaces it as TypeError
    # rather than AttributeError on this Python version.
    with pytest.raises((AttributeError, FrozenInstanceError, TypeError)):
        call.effect_type = EffectType.READ  # type: ignore[attr-defined]
    assert not hasattr(call, "effect_type")


def test_model_equality_is_by_value() -> None:
    assert TaskRequest("t", "o") == TaskRequest("t", "o")
    assert TaskRequest("t", "o") != TaskRequest("t", "other")
    assert TaskRequest("t", "o", metadata={"a": 1}) == TaskRequest("t", "o", metadata={"a": 1})
    assert _grant() == _grant()
    assert _grant() != _grant(session_id="session-2")
    assert ToolCall("c", "t", {"a": 1}, RiskTier.EXPLAIN) == ToolCall(
        "c", "t", {"a": 1}, RiskTier.EXPLAIN
    )
    assert TaskRequest("t", "o") != "not a request"
    assert _grant() != None  # noqa: E711 - equality against None is the point


def test_hashable_frozen_models_can_key_mappings() -> None:
    definition = ToolDefinition("t", "d", RiskTier.EXPLAIN, True)
    assert {definition: "catalog"}[definition] == "catalog"
    assert len({_grant(), _grant()}) == 1
    # Frozen does not imply hashable when a field is a dict: TaskRequest
    # carries metadata, so hashing it fails rather than hashing by identity.
    with pytest.raises(TypeError):
        hash(TaskRequest("t", "o"))


# ---------------------------------------------------------------------------
# TaskResult and to_dict serialization
# ---------------------------------------------------------------------------


def test_task_result_defaults_are_empty_and_not_shared() -> None:
    result = TaskResult(task_id="task-1", state=RunState.COMPLETED, summary="done")
    assert result.evidence == []
    assert result.trace == []
    assert result.artifacts == {}
    assert result.evaluation == {}
    assert result.limitations == []

    other = TaskResult("task-2", RunState.FAILED, "failed")
    result.limitations.append("a limitation")
    result.artifacts["key"] = "value"
    assert other.limitations == []
    assert other.artifacts == {}


def test_task_result_is_mutable_by_design() -> None:
    # Unlike the frozen contracts above, TaskResult accumulates during a run.
    result = TaskResult("task-1", RunState.EXECUTING, "working")
    result.state = RunState.COMPLETED
    result.summary = "done"
    result.evidence.append(EvidenceItem("ev-1", "fixture", "T", "2027-01-01", "c", "cite"))
    assert result.state is RunState.COMPLETED
    assert len(result.evidence) == 1


def test_task_result_to_dict_empty_defaults() -> None:
    result = TaskResult("task-1", RunState.COMPLETED, "done")
    assert result.to_dict() == {
        "task_id": "task-1",
        "state": "completed",
        "summary": "done",
        "evidence": [],
        "trace": [],
        "artifacts": {},
        "evaluation": {},
        "limitations": [],
    }


def test_task_result_to_dict_converts_nested_enums_and_datetimes() -> None:
    result = TaskResult(
        task_id="task-1",
        state=RunState.COMPLETED,
        summary="done",
        evidence=[
            EvidenceItem(
                "ev-1",
                "fixture",
                "A title",
                "2027-01-01",
                "content",
                "cite",
                {"rank": 1, "tiers": [RiskTier.CONSEQUENTIAL], "when": NOW},
            )
        ],
        trace=[
            TraceEvent(
                "trace-1",
                "task-1",
                RunState.EXECUTING,
                "tool_completed",
                "done",
                created_at=NOW,
                attributes={
                    "tier": RiskTier.READ_COMPUTE,
                    "effect": EffectType.READ,
                    "nested": {"states": [RunState.DENIED, RunState.FAILED]},
                },
            )
        ],
        artifacts={"tier": RiskTier.EXPLAIN, "generated_at": NOW, "count": 3},
        evaluation={"passed": True, "score": 1.0},
        limitations=["fixture data"],
    )

    payload = result.to_dict()
    assert payload == {
        "task_id": "task-1",
        "state": "completed",
        "summary": "done",
        "evidence": [
            {
                "evidence_id": "ev-1",
                "source": "fixture",
                "title": "A title",
                "observed_at": "2027-01-01",
                "content": "content",
                "citation": "cite",
                "metadata": {
                    "rank": 1,
                    "tiers": [3],
                    "when": "2027-01-01T12:00:00+00:00",
                },
            }
        ],
        "trace": [
            {
                "event_id": "trace-1",
                "task_id": "task-1",
                "state": "executing",
                "event_type": "tool_completed",
                "message": "done",
                "created_at": "2027-01-01T12:00:00+00:00",
                "attributes": {
                    "tier": 1,
                    "effect": "read",
                    "nested": {"states": ["denied", "failed"]},
                },
            }
        ],
        "artifacts": {
            "tier": 0,
            "generated_at": "2027-01-01T12:00:00+00:00",
            "count": 3,
        },
        "evaluation": {"passed": True, "score": 1.0},
        "limitations": ["fixture data"],
    }
    # The converted form round-trips through JSON unchanged.
    assert json.loads(json.dumps(payload)) == payload


def test_task_result_to_dict_preserves_evidence_and_trace_order() -> None:
    result = TaskResult(
        "task-1",
        RunState.DEGRADED,
        "partial",
        evidence=[
            EvidenceItem(f"ev-{index}", "fixture", "T", "2027-01-01", "c", "cite")
            for index in range(3)
        ],
        trace=[
            TraceEvent(f"trace-{index}", "task-1", RunState.PLANNING, "step", "m", NOW)
            for index in range(3)
        ],
    )
    payload = result.to_dict()
    assert [item["evidence_id"] for item in payload["evidence"]] == ["ev-0", "ev-1", "ev-2"]
    assert [event["event_id"] for event in payload["trace"]] == [
        "trace-0",
        "trace-1",
        "trace-2",
    ]
    assert payload["state"] == "degraded"


def test_task_result_to_dict_passes_plain_json_values_through() -> None:
    result = TaskResult(
        "task-1",
        RunState.COMPLETED,
        "done",
        artifacts={
            "text": "value",
            "number": 1.5,
            "flag": False,
            "nothing": None,
            "items": [1, "two", None, {"deep": [True]}],
        },
        evaluation={"notes": []},
    )
    payload = result.to_dict()
    assert payload["artifacts"]["items"] == [1, "two", None, {"deep": [True]}]
    assert json.loads(json.dumps(payload)) == payload


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DRL-073 bug: TaskResult.to_dict promises a JSON-serializable "
        "representation but leaves Decimal values (which real BalanceLab "
        "artifacts carry) untouched, so json.dumps(to_dict()) raises "
        "TypeError unless every caller remembers default=str."
    ),
)
def test_task_result_to_dict_is_json_serializable_with_decimal_artifacts() -> None:
    result = TaskResult(
        "task-1",
        RunState.COMPLETED,
        "done",
        artifacts={"scenario_result": {"annual_nii_change": Decimal("15.81")}},
    )
    encoded = json.dumps(result.to_dict())
    assert json.loads(encoded)["artifacts"]["scenario_result"]["annual_nii_change"] in (
        "15.81",
        15.81,
    )
