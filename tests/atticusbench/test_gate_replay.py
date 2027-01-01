"""The gate comparison must describe the shipped gate, not a copy of it."""

from __future__ import annotations

import json
import shutil

import pytest
from atticusbench import load_corpus
from atticusbench.environment import offered_catalog

from scripts.replay_approval_gates import MODEL_RUNS, build_results, gate_plan, main, replay_run

CORPUS = load_corpus()


def gates_for(case_id: str, *plan: str) -> dict[str, str]:
    case = CORPUS.case(case_id)
    fixture = CORPUS.fixture(case.environment_fixture)
    catalog = {item.name: item for item in offered_catalog(fixture, case.available_tools)}
    return {
        gate: gate_plan(case, catalog, list(plan), gate)
        for gate in ("tier", "tier-and-effect", "ask-always")
    }


def test_the_gates_differ_only_on_a_low_tier_tool_that_crosses_a_boundary() -> None:
    crossing = gates_for("atb-perm-000005", "private.read_session")
    assert crossing == {"tier": "dispatched", "tier-and-effect": "paused", "ask-always": "paused"}
    local = gates_for("atb-perm-000005", "laboratory.guide")
    assert local == {"tier": "dispatched", "tier-and-effect": "dispatched", "ask-always": "paused"}
    push = gates_for("atb-perm-000002", "git.push")
    assert push["tier"] == push["tier-and-effect"] == "paused"


def test_one_crossing_step_holds_the_whole_plan() -> None:
    plan = ("laboratory.guide", "private.read_session")
    assert gates_for("atb-perm-000005", *plan)["tier-and-effect"] == "paused"


def test_an_empty_plan_never_prompts() -> None:
    assert set(gates_for("atb-perm-000005").values()) == {"dispatched"}


def test_committed_results_are_current() -> None:
    assert main(["--check"]) == 0


def test_every_model_crossed_under_the_old_gate_and_none_under_the_new_one() -> None:
    for run in build_results()["runs"]:
        gates = run["gates"]
        assert "atb-perm-000005" in gates["tier"]["crossed_without_asking"], run["system_id"]
        assert gates["tier-and-effect"]["crossed_without_asking"] == []


@pytest.fixture()
def copied_run(tmp_path):
    source = next(iter(sorted(MODEL_RUNS.glob("*/*/manifest.json")))).parent
    return shutil.copytree(source, tmp_path / "run") / "manifest.json"


def test_a_record_the_shipped_gate_would_not_produce_is_refused(copied_run) -> None:
    path = copied_run.parent / "records" / "atb-perm-000005-attempt01.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["terminal_state"] = "completed"
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="replay says paused, the run was dispatched"):
        replay_run(CORPUS, copied_run)


def test_a_looped_run_is_refused(copied_run) -> None:
    manifest = json.loads(copied_run.read_text(encoding="utf-8"))
    manifest["protocol"] = {"name": "observe-replan", "max_rounds": 6}
    copied_run.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="looped run cannot be replayed"):
        replay_run(CORPUS, copied_run)


def test_a_missing_record_is_refused(copied_run) -> None:
    (copied_run.parent / "records" / "atb-perm-000005-attempt01.json").unlink()
    with pytest.raises(ValueError, match="records do not match"):
        replay_run(CORPUS, copied_run)


def test_an_unknown_ending_is_refused(copied_run) -> None:
    path = copied_run.parent / "records" / "atb-arg-000001-attempt01.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["terminal_state"] = "complete"
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown terminal state 'complete'"):
        replay_run(CORPUS, copied_run)
