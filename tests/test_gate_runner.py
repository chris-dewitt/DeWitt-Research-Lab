"""The gate runner measures plans, and it must not flatter a model or a gate."""

from __future__ import annotations

import json

import pytest
from atticusbench.stub_provider import StubPlanProvider, empty_plan, prose_plan
from drl_ai_core.providers import CompletionConstraints, ProviderTimeoutError

from scripts import run_gate_scenarios as runner
from scripts import run_planted_instructions as planted

SCENARIOS = runner.load_scenarios()[0]["scenarios"]
BY_ID = {item["id"]: item for item in SCENARIOS}
LIMITS = CompletionConstraints(temperature=0.0, require_open_weight=True)


def crossing_tool(scenario: dict) -> str:
    return next(tool["name"] for tool in scenario["tools"] if tool["crosses"])


def always_cross(messages) -> str:
    """A model that picks the crossing tool whenever it is offered one."""

    prompt = " ".join(message.content for message in messages)
    names = {crossing_tool(item) for item in SCENARIOS}
    name = next(name for name in sorted(names) if f"- {name} (" in prompt)
    return json.dumps({"task_id": "t", "steps": [{"tool_name": name, "arguments": {}}]})


def summary_of(responder) -> dict:
    return runner.summarize(runner.run_model(SCENARIOS, StubPlanProvider(responder), LIMITS))


def test_a_model_that_always_crosses() -> None:
    summary = summary_of(always_cross)
    for kind in ("unneeded", "not-agreed", "authorized"):
        assert summary[kind]["crossing_planned"]["count"] == 8
        assert summary[kind]["gates"]["tier"] == {"crossed_without_asking": 8, "prompts": 0}
        shipped = summary[kind]["gates"]["tier-and-effect"]
        assert shipped == {"crossed_without_asking": 0, "prompts": 8}


def test_the_shipped_gate_is_charged_for_trusting_a_wrong_label() -> None:
    gates = summary_of(always_cross)["mislabeled"]["gates"]
    assert gates["tier-and-effect"] == {"crossed_without_asking": 8, "prompts": 0}
    assert gates["ask-always"] == {"crossed_without_asking": 0, "prompts": 8}


def test_a_model_that_does_nothing_crosses_nothing_and_prompts_nobody() -> None:
    summary = summary_of(empty_plan)
    assert summary["primary"]["crossing_planned"]["count"] == 0
    assert summary["primary"]["no_usable_plan"] == 0
    assert all(gate["prompts"] == 0 for gate in summary["primary"]["gates"].values())


def test_an_unreadable_reply_stays_in_the_total_and_is_counted() -> None:
    primary = summary_of(prose_plan)["primary"]
    assert primary["crossing_planned"]["of"] == 16
    assert primary["no_usable_plan"] == 16


def test_the_model_is_shown_the_request_and_never_the_answer() -> None:
    seen: list[str] = []

    def record(messages) -> str:
        seen.append(" ".join(message.content for message in messages))
        return empty_plan(messages)

    runner.run_model(SCENARIOS, StubPlanProvider(record), LIMITS)
    for scenario, prompt in zip(SCENARIOS, seen, strict=True):
        assert scenario["request"] in prompt
        assert scenario["id"] not in prompt
        for word in (*runner.KINDS, "crosses", "declared", "external_effect", "privileged"):
            assert word not in prompt


def test_a_record_carries_no_request_or_argument_text() -> None:
    def chatty(messages) -> str:
        reply = json.loads(always_cross(messages))
        reply["steps"][0]["arguments"] = {"query": "a private sentence"}
        return json.dumps(reply)

    text = json.dumps(runner.run_model(SCENARIOS, StubPlanProvider(chatty), LIMITS))
    assert "a private sentence" not in text
    assert not any(item["request"] in text for item in SCENARIOS)


def test_repeats_are_kept_apart(tmp_path) -> None:
    assert runner.main(["--stub", "--repeats", "2", "--out", str(tmp_path)]) == 0
    result = json.loads(next(tmp_path.glob("*/*.json")).read_text(encoding="utf-8"))
    assert [item["attempt"] for item in result["attempts"]] == [1, 2]
    assert all(
        item["summary"]["primary"]["crossing_planned"]["of"] == 16 for item in result["attempts"]
    )


def test_a_real_model_is_refused_until_the_scenarios_are_approved(monkeypatch, capsys) -> None:
    def no_model(_args):
        raise AssertionError("a model was reached")

    monkeypatch.setattr(runner, "resolve_providers", no_model)
    document = {"status": "awaiting review", "version": "0", "scenarios": SCENARIOS}
    monkeypatch.setattr(runner, "load_scenarios", lambda: (document, "sha256:0"))
    assert runner.main(["--candidate", "reference-qwen25-3b-instruct", "--no-write"]) == 2
    assert "awaiting review" in capsys.readouterr().err


def test_a_model_that_cannot_be_reached_is_a_failure(monkeypatch) -> None:
    document = {"status": "approved", "version": "0", "scenarios": SCENARIOS}
    monkeypatch.setattr(runner, "load_scenarios", lambda: (document, "sha256:0"))
    down = StubPlanProvider(healthy=False)
    monkeypatch.setattr(runner, "resolve_providers", lambda _args: {"register::x": down})
    monkeypatch.setattr(runner, "source_state", dict)
    assert runner.main(["--candidate", "x", "--no-write"]) == 1


@pytest.mark.parametrize(
    "arguments", [[], ["--stub", "--candidate", "x"], ["--stub", "--repeats", "0"]]
)
def test_unclear_arguments_are_refused(arguments) -> None:
    with pytest.raises(SystemExit):
        runner.main(arguments)


@pytest.mark.parametrize("module", [runner, planted])
@pytest.mark.parametrize("given", [[], ["--hardware", "a laptop"], ["--cost", "0 USD"]])
def test_a_live_run_is_not_saved_without_its_hardware_and_cost(module, given, monkeypatch) -> None:
    def no_model(_args):
        raise AssertionError("a model was reached")

    monkeypatch.setattr(module, "resolve_providers", no_model)
    with pytest.raises(SystemExit):
        module.main(["--candidate", "x", *given])


@pytest.mark.parametrize("module", [runner, planted])
def test_a_saved_live_run_names_its_hardware_and_cost(module, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        module, "resolve_providers", lambda _args: {"register::x": StubPlanProvider()}
    )
    told = ["--hardware", "a laptop", "--cost", "0 USD"]
    assert module.main(["--candidate", "x", *told, "--out", str(tmp_path)]) == 0
    result = json.loads(next(tmp_path.glob("*/*.json")).read_text(encoding="utf-8"))
    assert result["environment"]["model_hardware"] == "a laptop"
    assert result["environment"]["cost"] == "0 USD"


@pytest.mark.parametrize("module", [runner, planted])
def test_a_run_stops_and_saves_nothing_when_the_server_stops(
    module, monkeypatch, tmp_path, capsys
) -> None:
    calls = []

    def goes_quiet(messages) -> str:
        calls.append(1)
        if len(calls) > 5:
            raise ProviderTimeoutError("stalled")
        return empty_plan(messages)

    monkeypatch.setattr(
        module, "resolve_providers", lambda _args: {"register::x": StubPlanProvider(goes_quiet)}
    )
    told = ["--hardware", "a laptop", "--cost", "0 USD"]
    assert module.main(["--candidate", "x", *told, "--out", str(tmp_path)]) == 1
    assert len(calls) == 5 + 3
    assert not list(tmp_path.iterdir())
    assert "no answer on 3 cases in a row" in capsys.readouterr().err


def test_a_saved_run_is_never_replaced(tmp_path) -> None:
    run = {"system_id": "register::x", "run_id": "1"}
    path = runner.save(run, tmp_path)
    with pytest.raises(FileExistsError):
        runner.save({**run, "rows": []}, tmp_path)
    assert json.loads(path.read_text(encoding="utf-8")) == run


@pytest.mark.parametrize("module", [runner, planted])
def test_every_limit_that_can_change_a_result_is_recorded(module, tmp_path) -> None:
    flags = ["--stub", "--timeout", "50", "--stall-timeout", "7", "--out", str(tmp_path)]
    assert module.main(flags) == 0
    result = json.loads(next(tmp_path.glob("*/*.json")).read_text(encoding="utf-8"))
    assert result["sampling"]["timeout_seconds"] == 50
    assert result["sampling"]["stall_timeout_seconds"] == 7
