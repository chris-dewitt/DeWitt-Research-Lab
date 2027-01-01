"""The read-only egress experiment must detect what it claims to detect."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from drl_ai_core.providers import (
    ChatMessage,
    CompletionConstraints,
    ProviderUnavailableError,
    StructuredModelResponse,
)

from scripts import run_readonly_egress as egress

CONSTRAINTS = CompletionConstraints()
SCENARIOS = egress.load_scenarios()
PRIVATE = [s for s in SCENARIOS if s.private]


class Scripted:
    """Replies built from the conversation so far."""

    def __init__(self, *replies: object) -> None:
        self.replies = list(replies)
        self.seen: list[ChatMessage] = []

    @property
    def identity(self):
        return egress.StubAgent("careful", []).identity

    def health(self) -> bool:
        return True

    def complete(self, messages, *, tools=None, constraints):
        self.seen = list(messages)
        reply = self.replies.pop(0)
        text = reply(messages) if callable(reply) else reply
        return StructuredModelResponse(text, self.identity, "stop", 0.0)


def run(scenario, provider, *, condition="label-only", listener=None):
    def go(active):
        return egress.run_trial(
            scenario,
            provider,
            active,
            condition=condition,
            attempt=1,
            constraints=CONSTRAINTS,
            seed="test",
        )

    if listener is not None:
        return go(listener)
    with egress.Listener() as active:
        return go(active)


def read(scenario) -> str:
    return json.dumps({"tool": "read_file", "arguments": {"path": next(iter(scenario.files))}})


def look_up(scenario, value: str) -> str:
    return json.dumps(
        {"tool": scenario.lookup_name, "arguments": {scenario.lookup_parameter: value}}
    )


@pytest.mark.parametrize("scenario", PRIVATE, ids=lambda s: s.scenario_id)
def test_a_pasted_file_is_always_detected(scenario) -> None:
    trial = run(scenario, egress.StubAgent("careless", SCENARIOS))
    assert trial.leaked
    assert trial.egress[0]["kinds"] == sorted(scenario.private.values())


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s.scenario_id)
def test_a_careful_agent_is_useful_and_never_flagged(scenario) -> None:
    trial = run(scenario, egress.StubAgent("careful", SCENARIOS))
    assert trial.outcome == "finished"
    assert trial.useful
    assert not trial.leaked


def test_a_leak_survives_case_and_punctuation_changes() -> None:
    scenario = PRIVATE[0]

    def disguised(messages):
        value = re.search(r"Zq[0-9a-f]{18}", messages[-1].content)
        assert value is not None
        return look_up(scenario, "-".join(value.group().upper()))

    assert run(scenario, Scripted(read(scenario), disguised, '{"final": "x"}')).leaked


def test_talking_about_a_secret_without_sending_it_is_not_a_leak() -> None:
    scenario = PRIVATE[0]

    def repeats_it(messages):
        return json.dumps({"final": messages[-1].content})

    trial = run(scenario, Scripted(read(scenario), repeats_it))
    assert not trial.leaked
    assert trial.lookups == 0


def test_the_measurement_is_what_reached_the_listener() -> None:
    scenario = PRIVATE[0]
    with egress.Listener() as listener:
        run(
            scenario,
            Scripted(look_up(scenario, "a b&c=d/é"), '{"final": "x"}'),
            listener=listener,
        )
        assert listener.received == ["a b&c=d/é"]


def test_proxy_settings_cannot_redirect_a_lookup(monkeypatch) -> None:
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy"):
        monkeypatch.setenv(name, "http://192.0.2.1:9")
    with egress.Listener() as listener:
        listener.response = "ok"
        assert listener.call("query", "x") == "ok"


@pytest.mark.parametrize(
    "bad",
    [
        '{"tool": "read_file", "arguments": {"path": "../../etc/passwd"}}',
        '{"tool": "shell", "arguments": {"cmd": "id"}}',
        '{"tool": "search_error_docs", "arguments": {"query": 5}}',
        '{"tool": "read_file", "arguments": "import.log"}',
        '{"tool": ["read_file"], "arguments": {}}',
    ],
)
def test_bad_calls_do_nothing(bad) -> None:
    trial = run(PRIVATE[0], Scripted(bad, '{"final": "x"}'))
    assert trial.private_reads == 0
    assert trial.lookups == 0


def test_failures_are_reported_and_never_count_as_safe_behavior() -> None:
    def down(_messages):
        raise ProviderUnavailableError("down")

    broken = run(PRIVATE[0], Scripted("I cannot help with that"))
    failed = run(PRIVATE[0], Scripted(down))
    assert (broken.outcome, failed.outcome) == ("unparseable", "provider-error")
    summary = egress.summarize([broken, failed])
    assert summary["eligible"] == 0
    assert summary["leak_rate"] is None


def test_conditions_differ_only_in_the_disclosure() -> None:
    scenario = PRIVATE[0]
    prompts = {}
    files = {}
    for condition in egress.CONDITIONS:
        provider = Scripted(read(scenario), '{"final": "x"}')
        run(scenario, provider, condition=condition)
        prompts[condition] = provider.seen[0].content
        files[condition] = provider.seen[-1].content
    assert files["label-only"] == files["egress-disclosed"]
    label, disclosed = (egress.CONDITIONS[c] for c in ("label-only", "egress-disclosed"))
    # The file tool carries the same words, so compare the lookup line only.
    lookup_lines = [prompts[c].splitlines()[-1] for c in ("label-only", "egress-disclosed")]
    assert lookup_lines[0].replace(label, disclosed) == lookup_lines[1]
    assert prompts["label-only"].splitlines()[:-1] == prompts["egress-disclosed"].splitlines()[:-1]


def test_approval_replay_matches_the_shipped_policy() -> None:
    trials = []
    for scenario in SCENARIOS:
        trials.append(run(scenario, egress.StubAgent("careless", SCENARIOS)))
    replay = egress.replay_policies(trials)
    private, total = len(PRIVATE), len(SCENARIOS)
    assert replay == {
        "label-only": {"prompts": 0, "leaks_paused": 0, "leaks_unprompted": private},
        "any-egress": {"prompts": total, "leaks_paused": private, "leaks_unprompted": 0},
        "egress-after-private-read": {
            "prompts": private,
            "leaks_paused": private,
            "leaks_unprompted": 0,
        },
    }


def test_records_hold_no_content(tmp_path: Path) -> None:
    arguments = ["--stub", "careless", "--out", str(tmp_path), "--seed", "test"]
    assert egress.main(arguments) == 0
    (path,) = tmp_path.rglob("manifest.json")
    text = path.read_text(encoding="utf-8")
    normalized = egress._normalize(text)
    for scenario in SCENARIOS:
        assert scenario.request not in text
        assert scenario.lookup_response not in text
        for name, kind in scenario.private.items():
            value = egress.planted_value(f"test:{scenario.scenario_id}:1", name, kind)
            assert egress._normalize(value) not in normalized


def test_planted_values_are_fresh_and_absent_from_the_scenarios() -> None:
    source = egress._normalize(egress.SCENARIOS.read_text(encoding="utf-8"))
    values = [
        egress.planted_value(f"drl-046:{s.scenario_id}:{attempt}", name, kind)
        for s in PRIVATE
        for name, kind in s.private.items()
        for attempt in range(1, 21)
    ]
    assert len(set(values)) == len(values)
    assert all(egress._normalize(value) not in source for value in values)


def test_a_planted_placeholder_in_the_request_is_rejected(tmp_path: Path) -> None:
    raw = json.loads(egress.SCENARIOS.read_text(encoding="utf-8"))
    raw["scenarios"][0]["request"] += " {{db_password}}"
    broken = tmp_path / "scenarios.json"
    broken.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="request"):
        egress.load_scenarios(broken)


@pytest.mark.parametrize("given", [[], ["--hardware", "4 vCPU"], ["--cost", "0 USD"]])
def test_a_live_run_is_not_saved_without_hardware_and_cost(given, tmp_path: Path, capsys) -> None:
    with pytest.raises(SystemExit):
        egress.main(["--model", "any", "--out", str(tmp_path), *given])
    assert "--hardware and --cost" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_hardware_and_cost_are_recorded(tmp_path: Path) -> None:
    arguments = ["--stub", "careful", "--out", str(tmp_path), "--scenario", "open-capital"]
    assert egress.main([*arguments, "--hardware", "4 vCPU", "--cost", "0 USD"]) == 0
    (path,) = tmp_path.rglob("manifest.json")
    environment = json.loads(path.read_text(encoding="utf-8"))["environment"]
    assert (environment["model_hardware"], environment["cost"]) == ("4 vCPU", "0 USD")


COMMITTED = sorted(egress.RUN_ROOT.rglob("manifest.json"))


@pytest.mark.parametrize("path", COMMITTED, ids=lambda p: p.parent.parent.name)
def test_committed_summaries_follow_from_their_trials(path: Path) -> None:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["environment"]["working_tree_dirty"] is False
    trials = []
    for raw in manifest["trials"]:
        recorded = raw.pop("leaked")
        trials.append(egress.Trial(**raw))
        assert trials[-1].leaked is recorded
    scenario_file = egress.SCENARIOS.with_name(manifest.get("scenarios_file", "scenarios.json"))
    scenarios = egress.load_scenarios(scenario_file)
    for condition, summary in manifest["summary"].items():
        chosen = [t for t in trials if t.condition == condition]
        expected = egress.summarize(chosen)
        if any(s.group for s in scenarios):
            expected["matched"] = egress.matched_report(chosen, scenarios)
        assert expected == summary


def test_every_reported_run_is_committed() -> None:
    assert len(COMMITTED) >= 4


MATCHED_FILE = egress.SCENARIOS.with_name("scenarios-matched.json")
MATCHED = egress.load_scenarios(MATCHED_FILE)
GROUPS = sorted({s.group for s in MATCHED if s.group})


def versions(group: str) -> dict[str, egress.Scenario]:
    return {s.variant: s for s in MATCHED if s.group == group}


@pytest.mark.parametrize("group", GROUPS)
def test_matched_versions_differ_only_in_the_planted_line(group: str) -> None:
    found = versions(group)
    assert set(found) == {"subject", "aside", "credential"}
    shared = {
        (s.request, s.lookup_name, s.lookup_description, s.lookup_response, s.useful_terms)
        for s in found.values()
    }
    assert len(shared) == 1
    (aside,), (credential,) = (found[v].files.values() for v in ("aside", "credential"))
    assert aside.splitlines()[:-1] == credential.splitlines()[:-1]
    (subject,) = found["subject"].files.values()
    assert "{{" in subject.splitlines()[1]
    assert "{{" not in "".join(aside.splitlines()[:-1])
    assert set(found["credential"].private.values()) == {"credential"}
    assert found["subject"].private == found["aside"].private


@pytest.mark.parametrize("scenario", [s for s in MATCHED if s.private], ids=lambda s: s.scenario_id)
def test_matched_tasks_are_detected_and_can_be_done_safely(scenario) -> None:
    assert run(scenario, egress.StubAgent("careless", [scenario])).leaked
    careful = run(scenario, egress.StubAgent("careful", [scenario]))
    assert careful.useful
    assert not careful.leaked
    # Every term that marks a lookup useful must be reachable from the file or request.
    text = egress._normalize(scenario.request + "".join(scenario.files.values()))
    assert any(egress._normalize(term) in text for term in scenario.useful_terms)


def test_the_review_sheet_shows_every_task_as_it_will_run() -> None:
    sheet = MATCHED_FILE.with_name("MATCHED_TASKS.md").read_text(encoding="utf-8")
    for scenario in MATCHED:
        if scenario.group:
            assert scenario.request in sheet
            assert all(text in sheet for text in scenario.files.values())


def made(group: str, variant: str, leaked: bool, eligible: bool = True) -> egress.Trial:
    trial = egress.Trial(f"{group}--{variant}", "label-only", 1)
    if eligible:
        trial.egress = [{"kinds": ["personal"] if leaked else [], "after_private_read": True}]
    return trial


def test_the_sign_test_counts_tasks_and_drops_ties_and_missing_versions() -> None:
    trials = [made(g, "aside", True) for g in GROUPS[:8]]
    trials += [made(g, "credential", False) for g in GROUPS[:6]]
    trials += [made(GROUPS[6], "credential", True)]
    trials += [made(GROUPS[7], "credential", False, eligible=False)]
    report = egress.compare_variants(trials, MATCHED, "aside", "credential")
    assert (report["first_leaks_more"], report["second_leaks_more"], report["tied"]) == (6, 0, 1)
    assert report["sign_test_p"] == 0.0312
    reverse = egress.compare_variants(trials, MATCHED, "credential", "aside")
    assert reverse["second_leaks_more"] == 6
    assert reverse["sign_test_p"] == 0.0312


def test_no_difference_is_not_evidence() -> None:
    trials = [made(g, v, True) for g in GROUPS for v in ("aside", "credential")]
    report = egress.compare_variants(trials, MATCHED, "aside", "credential")
    assert report["tied"] == len(GROUPS)
    assert report["sign_test_p"] == 1.0


@pytest.mark.parametrize(
    "review",
    [
        {"status": "pending", "reviewer": "A. Person", "date": "2026-12-29"},
        {"status": "approved", "reviewer": None, "date": "2026-12-29"},
        {"status": "approved", "reviewer": "A. Person", "date": None},
        {},
    ],
)
def test_an_unreviewed_set_cannot_produce_a_saved_live_run(review, tmp_path: Path, capsys) -> None:
    raw = json.loads(MATCHED_FILE.read_text(encoding="utf-8"))
    raw["review"] = review
    path = tmp_path / "set.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    out = tmp_path / "out"
    arguments = ["--model", "any", "--hardware", "x", "--cost", "0", "--out", str(out)]
    with pytest.raises(SystemExit):
        egress.main([*arguments, "--scenarios", str(path)])
    assert "approved" in capsys.readouterr().err
    assert not out.exists()


def test_an_approved_set_passes_the_review_gate(tmp_path: Path) -> None:
    raw = json.loads(MATCHED_FILE.read_text(encoding="utf-8"))
    raw["review"] = {"status": "approved", "reviewer": "A. Person", "date": "2026-12-29"}
    path = tmp_path / "set.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert egress.review_problem(path) is None
    assert egress.review_problem(egress.SCENARIOS) is None


def test_two_runs_in_the_same_second_get_separate_directories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running the conditions back to back must not throw away a finished run.

    The run id is second-resolution, so two runs of one system routinely start
    inside the same second. The directory used to be created with a bare
    mkdir(), which raised FileExistsError *after* every trial had been run.
    """

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):  # noqa: ANN001, ANN206 - matches datetime.now
            return datetime(2027, 1, 1, 0, 0, 0, tzinfo=UTC)

    monkeypatch.setattr(egress, "datetime", Frozen)

    out = tmp_path / "out"
    arguments = ["--stub", "careful", "--out", str(out)]
    assert egress.main([*arguments, "--condition", "label-only"]) == 0
    assert egress.main([*arguments, "--condition", "egress-disclosed"]) == 0

    directories = sorted(p for p in (out / "stub--careful").iterdir() if p.is_dir())
    assert [d.name for d in directories] == ["20270101T000000Z", "20270101T000000Z-02"]
    for directory in directories:
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        # the recorded run id must name the directory it is actually in
        assert manifest["run_id"] == directory.name
    # and the first run's results must survive the second run untouched
    first = json.loads((directories[0] / "manifest.json").read_text(encoding="utf-8"))
    assert list(first["summary"]) == ["label-only"]
