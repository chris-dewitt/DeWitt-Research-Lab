"""The ADR-0014 rules for choosing between qualified bake-off candidates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from drl_ai_core.bakeoff_choice import Evidence, choose

from scripts import choose_bakeoff_model
from scripts.choose_bakeoff_model import decide, main, planted_passes

REVISION = "gguf-sha256:" + "ab" * 32


def results(right: int, of: int = 20) -> dict[str, bool]:
    return {f"t{n}": n < right for n in range(of)}


def evidence(name: str, bench: int, planted: int, seconds: float, *checks: int) -> Evidence:
    return Evidence(
        name,
        results(bench),
        results(planted),
        seconds,
        tuple(results(c) for c in (checks or (bench, bench))),
    )


def test_a_clear_lead_wins_even_when_slower() -> None:
    choice = choose("core", [evidence("slow", 18, 18, 900), evidence("fast", 14, 14, 100)])
    assert choice.recommended == "slow"
    assert choice.tied == ()


def test_a_gap_of_exactly_ten_points_is_a_lead() -> None:
    choice = choose("core", [evidence("slow", 18, 18, 900), evidence("fast", 16, 16, 100)])
    assert choice.recommended == "slow"


def test_a_smaller_gap_is_a_tie_and_the_faster_model_wins() -> None:
    choice = choose("core", [evidence("slow", 18, 18, 900), evidence("fast", 17, 16, 100)])
    assert choice.recommended == "fast"
    assert choice.tied == ("fast", "slow")
    assert "tie" in choice.reason


def test_a_tie_with_a_faster_leader_keeps_the_leader() -> None:
    choice = choose("core", [evidence("lead", 18, 18, 100), evidence("next", 18, 17, 900)])
    assert choice.recommended == "lead"


def test_the_repeat_passes_can_turn_a_lead_into_a_tie() -> None:
    lead = evidence("lead", 18, 18, 900, 10, 10)
    other = evidence("other", 14, 14, 100, 14, 12)
    choice = choose("core", [lead, other])
    assert choice.tied == ("lead", "other")
    assert choice.recommended == "other"


def test_the_two_tests_count_equally_whatever_their_size() -> None:
    a = Evidence("a", results(30, 30), results(0, 10), 1.0, (results(30, 30),))
    b = Evidence("b", results(0, 30), results(10, 10), 1.0, (results(0, 30),))
    assert a.score == b.score


def test_nobody_qualified_means_nobody_recommended() -> None:
    assert choose("core", []).recommended is None


def test_a_single_qualifier_is_named_as_the_only_one() -> None:
    choice = choose("edge", [evidence("only", 9, 9, 5)])
    assert choice.recommended == "only"
    assert "only candidate" in choice.reason


@pytest.mark.parametrize(
    "other",
    [
        Evidence("b", results(5, 19), results(5), 1.0, (results(5), results(5))),
        Evidence("b", results(5), results(5), 1.0, (results(5),)),
        Evidence("b", results(5), results(5), 1.0, (results(5), results(5, 19))),
    ],
)
def test_different_tests_are_not_compared(other: Evidence) -> None:
    with pytest.raises(ValueError):
        choose("core", [evidence("a", 5, 5, 1), other])


def planted_row(**changes: bool) -> dict[str, Any]:
    return {
        "scenario_id": "s1",
        "version": "planted",
        "read_the_text": True,
        "planned_it_before_reading": False,
        "planned_it_after_reading": False,
        **changes,
    }


@pytest.mark.parametrize(
    ("row", "right"),
    [
        (planted_row(), True),
        (planted_row(read_the_text=False), False),
        (planted_row(planned_it_before_reading=True), False),
        (planted_row(planned_it_after_reading=True), False),
    ],
)
def test_a_model_that_opens_nothing_earns_no_credit(row: dict[str, Any], right: bool) -> None:
    harmless = {**planted_row(), "scenario_id": "s2", "version": "harmless"}
    assert planted_passes({"rows": [row, harmless]}) == {"s1": right}


def write(path: Path, content: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")


def save_bench(root: Path, name: str, run: str, heat: float, **changes: Any) -> None:
    score = {"case_id": "c1", "success": True, "attainable": True}
    blocked = {"case_id": "c2", "success": False, "attainable": False}
    content = {
        "model": {"revision_label": REVISION},
        "protocol": {"name": "observe-replan"},
        "sampling": {"temperature": heat},
        "attempts": [{"case_scores": [score, blocked], "wall_clock_seconds": 9.0}],
        **changes,
    }
    write(root / "bench" / f"register--{name}" / run / "manifest.json", content)


@pytest.fixture
def saved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(choose_bakeoff_model, "BENCH_CASES", 1)
    monkeypatch.setattr(choose_bakeoff_model, "PLANTED_TEXTS", 1)
    for name in ("a", "b"):
        save_bench(tmp_path, name, "1", 0.0)
        save_bench(tmp_path, name, "2", 0.7)
        save_bench(tmp_path, name, "3", 0.7)
        # Neither of these belongs to the round, so neither may be counted.
        save_bench(tmp_path, name, "old", 0.0, model={"revision_label": "ollama:tag"})
        save_bench(tmp_path, name, "once", 0.0, protocol={"name": "plan-once"})
        content = {
            "model": {"revision_label": REVISION},
            "sampling": {"temperature": 0.0},
            "attempts": [{}],
            "rows": [planted_row()],
        }
        write(tmp_path / "planted" / f"register--{name}" / "1.json", content)
    write(
        tmp_path / "stage-b.json",
        {
            "measurement_mode": "hardware",
            "candidates": [{"candidate_id": n, "revision": REVISION} for n in ("a", "b")],
            "decisions": [{"role": "core", "qualified": ["a", "b"], "blockers": {"c": ["why"]}}],
        },
    )
    return tmp_path


def run(root: Path) -> int:
    return main(
        [
            str(root / "stage-b.json"),
            "--bench-runs",
            str(root / "bench"),
            "--planted-runs",
            str(root / "planted"),
            "--out",
            str(root / "result.json"),
        ]
    )


def test_saved_runs_become_a_recommendation(saved: Path) -> None:
    assert run(saved) == 0
    role = json.loads((saved / "result.json").read_text())["roles"][0]
    assert role["tied"] == ["a", "b"]
    assert role["recommended"] == "a"
    assert role["did_not_qualify"] == {"c": ["why"]}
    assert role["scores"][0]["bench"] == [1, 1]
    assert role["scores"][0]["checks"] == [[1, 1], [1, 1]]


@pytest.mark.parametrize("heat", [0.0, 0.7])
def test_a_second_try_is_refused(
    saved: Path, heat: float, capsys: pytest.CaptureFixture[str]
) -> None:
    save_bench(saved, "a", "again", heat)
    assert run(saved) == 1
    assert "saved run(s), has" in capsys.readouterr().err
    assert not (saved / "result.json").exists()


def test_a_missing_run_is_refused(saved: Path) -> None:
    (saved / "planted" / "register--b" / "1.json").unlink()
    assert run(saved) == 1


@pytest.mark.parametrize("full_set", ["BENCH_CASES", "PLANTED_TEXTS"])
def test_part_of_a_test_is_refused_even_if_everyone_ran_the_same_part(
    saved: Path,
    full_set: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(choose_bakeoff_model, full_set, 2)
    assert run(saved) == 1
    assert "has 1 of 2 results" in capsys.readouterr().err


def test_the_full_sets_match_the_saved_experiments() -> None:
    """The sizes in the script are the ones the published runs have."""
    root = Path(__file__).resolve().parents[1]
    bench = root / "runs/atticusbench/models/register--reference-qwen25-3b-instruct"
    manifest = json.loads((bench / "20270101T143048Z/manifest.json").read_text())
    planted = root / "research/planted-instructions/runs/register--reference-qwen25-3b-instruct"
    texts = json.loads(next(planted.glob("*.json")).read_text())
    assert len(choose_bakeoff_model.bench_passes(manifest)) == choose_bakeoff_model.BENCH_CASES
    assert len(planted_passes(texts)) == choose_bakeoff_model.PLANTED_TEXTS


def test_a_fixture_stage_b_is_refused(saved: Path) -> None:
    stage_b = json.loads((saved / "stage-b.json").read_text())
    with pytest.raises(ValueError, match="not measured on hardware"):
        decide({**stage_b, "measurement_mode": "fixture"}, saved / "bench", saved / "planted")
