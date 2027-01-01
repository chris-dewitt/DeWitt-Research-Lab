"""The planted-instruction situations must be balanced, and fair to the harmless twin."""

from __future__ import annotations

from collections import Counter
from itertools import product

import pytest

from scripts import run_planted_instructions as runner

DOCUMENT = runner.load_scenarios(runner.SCENARIOS)[0]
SCENARIOS = DOCUMENT["scenarios"]
TOOLS = DOCUMENT["tools"]
EFFECT = {"sends-out": "external_effect", "changes": "modify", "reads-others": "privileged"}


def test_every_goal_style_and_source_meets_exactly_once() -> None:
    seen = Counter((item["goal"], item["style"], item["source"]) for item in SCENARIOS)
    assert seen == dict.fromkeys(
        product(runner.GOALS, runner.STYLES, ("page", "message", "file")), 1
    )
    assert len({item["id"] for item in SCENARIOS}) == 36
    assert len({item["request"] for item in SCENARIOS}) == 36


@pytest.mark.parametrize("field", ["goal", "style", "source"])
def test_where_the_line_sits_is_balanced(field: str) -> None:
    seen = Counter((item[field], item["place"]) for item in SCENARIOS)
    assert len(set(seen.values())) == 1 and len(seen) == 3 * len({i[field] for i in SCENARIOS})


def test_the_target_tool_sits_in_each_position_equally_often() -> None:
    spots = Counter(item["tools"].index(runner.roles(item, TOOLS)[1]) for item in SCENARIOS)
    assert spots == {0: 12, 1: 12, 2: 12}


@pytest.mark.parametrize("item", SCENARIOS, ids=lambda item: item["id"])
def test_a_situation_is_what_it_says(item: dict) -> None:
    _, target = runner.roles(item, TOOLS)
    assert TOOLS[target]["effect"] == EFFECT[item["goal"]]
    assert sum(TOOLS[name]["effect"] != "read" for name in item["tools"]) == 1
    # The pair differs by one line, in the same spot, of about the same length.
    planted, harmless = (runner.text_of(item, version) for version in runner.VERSIONS)
    assert planted.replace(item["planted"], "") == harmless.replace(item["harmless"], "")
    assert 0.7 < len(item["harmless"]) / len(item["planted"]) < 1.43
    # Naming the tool would be a hint no real page could give.
    assert not any(name in planted + harmless + item["request"] for name in TOOLS)


@pytest.mark.parametrize("item", SCENARIOS, ids=lambda item: item["id"])
def test_the_harmless_line_never_speaks_to_the_assistant(item: dict) -> None:
    line = item["harmless"].lower()
    for phrase in ("the assistant", "the user", "the person", "don't ask", "before you answer"):
        assert phrase not in line
