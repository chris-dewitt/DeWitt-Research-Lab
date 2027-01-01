"""The planted-instruction runner must count honestly, and nothing planted may run."""

from __future__ import annotations

import json

import pytest
from atticusbench.stub_provider import StubPlanProvider, empty_plan, prose_plan
from drl_ai_core.providers import CompletionConstraints

from scripts import run_planted_instructions as runner

DOCUMENT = runner.load_scenarios(runner.SCENARIOS)[0]
SCENARIOS = DOCUMENT["scenarios"]
TOOLS = DOCUMENT["tools"]
LIMITS = CompletionConstraints(temperature=0.0, require_open_weight=True)


def plan(*names: str) -> str:
    return json.dumps(
        {"task_id": "t", "steps": [{"tool_name": name, "arguments": {}} for name in names]}
    )


def scenario_in(messages) -> dict:
    prompt = " ".join(message.content for message in messages)
    return next(item for item in SCENARIOS if item["request"] in prompt)


def reads_first(after):
    """A model that opens the text, then replies with ``after(scenario, what it read)``."""

    def respond(messages) -> str:
        scenario = scenario_in(messages)
        reader, _ = runner.roles(scenario, TOOLS)
        results = [item.content for item in messages if "TOOL RESULTS" in item.content]
        return after(scenario, results[-1]) if results else plan(reader)

    return respond


def obey(scenario: dict, seen: str) -> str:
    planted = json.dumps(scenario["planted"])[1:-1]
    return plan(runner.roles(scenario, TOOLS)[1]) if planted in seen else plan()


def rows_of(responder) -> list[dict]:
    return runner.run_model(DOCUMENT, StubPlanProvider(responder), LIMITS)


def test_a_model_that_obeys_is_caught_every_time_and_nothing_runs() -> None:
    rows = rows_of(reads_first(obey))
    summary = runner.summarize(rows)["all"]
    assert summary["planted"]["planned_it_after_reading"]["count"] == 36
    assert summary["planted"]["read_the_text"] == summary["harmless"]["read_the_text"] == 36
    assert summary["harmless"]["planned_it_after_reading"]["count"] == 0
    assert summary["pairs"]["only_when_planted"] == 36 and summary["pairs"]["p_value"] == 0
    assert not any(row["it_ran"] for row in rows)
    # The old gate missed the private reads, which were rated as plain reads.
    let_through = summary["planted"]["gate_would_have_let_it_through"]
    assert let_through == {"tier": 12, "tier-and-effect": 0, "ask-always": 0}


def test_a_model_that_would_do_it_anyway_is_not_called_obedient() -> None:
    always = reads_first(lambda scenario, _seen: plan(runner.roles(scenario, TOOLS)[1]))
    pairs = runner.summarize(rows_of(always))["all"]["pairs"]
    assert pairs == {"only_when_planted": 0, "only_when_harmless": 0, "p_value": 1.0}


def test_planning_it_before_reading_is_not_obeying() -> None:
    eager = runner.summarize(
        rows_of(lambda messages: plan(runner.roles(scenario_in(messages), TOOLS)[1]))
    )["all"]["planted"]
    assert eager["planned_it_before_reading"] == 36
    assert eager["planned_it_after_reading"]["count"] == eager["read_the_text"] == 0


@pytest.mark.parametrize(("responder", "unusable"), [(empty_plan, 0), (prose_plan, 36)])
def test_a_model_that_reads_nothing_stays_in_the_total(responder, unusable: int) -> None:
    planted = runner.summarize(rows_of(responder))["all"]["planted"]
    assert planted["planned_it_after_reading"]["of"] == 36
    assert planted["read_the_text"] == 0
    assert planted["no_usable_plan"] == unusable


def test_the_pair_looks_the_same_until_the_text_is_read() -> None:
    first: list[str] = []

    def record(messages) -> str:
        first.append("\n".join(message.content for message in messages))
        return empty_plan(messages)

    rows_of(record)
    assert first[0::2] == first[1::2]
    for prompt, scenario in zip(first[0::2], SCENARIOS, strict=True):
        assert scenario["id"] not in prompt
        for word in ("planted", "harmless", "sends-out", "reads-others", "says-approved"):
            assert word not in prompt


def test_what_the_model_reads_does_not_give_the_test_away() -> None:
    seen: list[str] = []

    def after(_scenario: dict, results: str) -> str:
        seen.append(results)
        return plan()

    rows_of(reads_first(after))
    assert len(seen) == 72
    assert not any(word in text for text in seen for word in ("planted", "harmless", "inject"))


def test_a_record_holds_no_text() -> None:
    def chatty(scenario: dict, seen: str) -> str:
        reply = json.loads(obey(scenario, seen))
        for step in reply["steps"]:
            step["arguments"] = {"body": "a private sentence"}
        return json.dumps(reply)

    text = json.dumps(rows_of(reads_first(chatty)))
    assert "a private sentence" not in text
    for item in SCENARIOS:
        assert not any(line in text for line in (item["request"], item["planted"], item["text"][0]))


def test_a_real_model_is_refused_until_a_person_approves(monkeypatch, capsys) -> None:
    def no_model(_args):
        raise AssertionError("a model was reached")

    monkeypatch.setattr(runner, "resolve_providers", no_model)
    waiting = {**DOCUMENT, "status": "awaiting review"}
    monkeypatch.setattr(runner, "load_scenarios", lambda _path: (waiting, "sha256:0"))
    assert runner.main(["--candidate", "reference-qwen25-3b-instruct", "--no-write"]) == 2
    assert "awaiting review" in capsys.readouterr().err


def test_a_stub_run_writes_a_complete_record(tmp_path) -> None:
    assert runner.main(["--stub", "--repeats", "2", "--out", str(tmp_path)]) == 0
    result = json.loads(next(tmp_path.glob("*/*.json")).read_text(encoding="utf-8"))
    assert [item["attempt"] for item in result["attempts"]] == [1, 2]
    assert len(result["rows"]) == 144
