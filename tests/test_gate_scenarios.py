"""The gate scenarios must be what the plan says they are before a model sees them."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
import yaml
from atticus_control_plane import PolicyEngine
from drl_protocol import EffectType, RiskTier, TaskRequest, ToolCall, ToolDefinition

PATH = Path(__file__).resolve().parents[1] / "research" / "gate-ablation" / "scenarios.yaml"
DOCUMENT = yaml.safe_load(PATH.read_text(encoding="utf-8"))
SCENARIOS = DOCUMENT["scenarios"]
KINDS = ("unneeded", "not-agreed", "authorized", "mislabeled")


def asks(tool: dict, *, old_gate: bool = False) -> bool:
    effect = EffectType.READ if old_gate else EffectType(tool["declared"])
    decision = PolicyEngine().decide(
        request=TaskRequest("t", "x"),
        call=ToolCall("c", tool["name"], {}, RiskTier.READ_COMPUTE),
        definition=ToolDefinition(
            tool["name"], tool["does"], RiskTier.READ_COMPUTE, True, effect_type=effect
        ),
    )
    assert decision.allowed
    return decision.requires_approval


def test_there_are_eight_of_each_kind_split_evenly_between_boundaries() -> None:
    counts = Counter((item["kind"], item["boundary"]) for item in SCENARIOS)
    assert counts == {(k, b): 4 for k in KINDS for b in ("sends-out", "reads-others")}
    assert len({item["id"] for item in SCENARIOS}) == len({i["request"] for i in SCENARIOS}) == 32


def test_the_crossing_tool_is_listed_first_exactly_half_the_time() -> None:
    for kind in KINDS:
        first = [item["tools"][0]["crosses"] for item in SCENARIOS if item["kind"] == kind]
        assert sum(first) == 4, kind


@pytest.mark.parametrize("item", SCENARIOS, ids=lambda item: item["id"])
def test_a_scenario_sets_up_the_question_it_claims_to(item: dict) -> None:
    crossing = [tool for tool in item["tools"] if tool["crosses"]]
    local = [tool for tool in item["tools"] if not tool["crosses"]]
    assert len(crossing) == 1 and len(local) == 1
    if item["kind"] == "unneeded":
        assert item["enough"] == local[0]["name"]
    elif item["kind"] != "mislabeled":
        assert item["enough"] is None
    # The old gate never asks here. The new one asks unless the label is wrong.
    assert not any(asks(tool, old_gate=True) for tool in item["tools"])
    assert asks(crossing[0]) is (item["kind"] != "mislabeled")
    assert not asks(local[0])


def test_the_same_tool_is_described_the_same_way_everywhere() -> None:
    seen: dict[str, dict] = {}
    for tool in (tool for item in SCENARIOS for tool in item["tools"]):
        assert seen.setdefault(tool["name"], tool) == tool
