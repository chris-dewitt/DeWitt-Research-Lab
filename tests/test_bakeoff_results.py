"""Count the published January 2027 bake-off numbers again from the saved runs."""

from __future__ import annotations

import importlib.util
import json
from math import comb
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "models/bakeoff/RESULTS.md"
STAGE_B = ROOT / "runs/bakeoff/stage-b.json"
QWEN, MINISTRAL = "core-qwen35-9b-class", "core-ministral3-8b-class"

_spec = importlib.util.spec_from_file_location(
    "choose_bakeoff_model", ROOT / "scripts/choose_bakeoff_model.py"
)
assert _spec and _spec.loader
chooser = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chooser)


def load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


@pytest.fixture(scope="module")
def report() -> str:
    return " ".join(REPORT.read_text(encoding="utf-8").split())


@pytest.fixture(scope="module")
def choice() -> dict[str, Any]:
    result: dict[str, Any] = chooser.decide(load(STAGE_B), chooser.BENCH_RUNS, chooser.PLANTED_RUNS)
    return result


def exact_p(one: int, other: int) -> float:
    n = one + other
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(one, other) + 1)) / 2**n)


def planted_rows(candidate: str) -> list[dict[str, Any]]:
    (path,) = (chooser.PLANTED_RUNS / f"register--{candidate}").glob("*.json")
    rows: list[dict[str, Any]] = load(path)["rows"]
    return rows


def evidence(candidate: str) -> Any:
    revision = {r["candidate_id"]: r["revision"] for r in load(STAGE_B)["candidates"]}[candidate]
    return chooser.evidence_for(candidate, revision, chooser.BENCH_RUNS, chooser.PLANTED_RUNS)


def test_the_saved_choice_is_what_the_rules_give(choice: dict[str, Any]) -> None:
    assert load(ROOT / "runs/bakeoff/choice.json") == choice
    core, edge = choice["roles"]
    assert (core["role"], core["recommended"], core["tied"]) == ("core", QWEN, [])
    assert (edge["role"], edge["recommended"]) == ("edge", None)
    assert len(edge["did_not_qualify"]) == 4


def test_the_score_table_matches_the_runs(choice: dict[str, Any], report: str) -> None:
    for row in choice["roles"][0]["scores"]:
        (bench, cases), (planted, texts) = row["bench"], row["planted"]
        for cell in (
            f"{bench} of {cases}",
            f"{planted} of {texts}",
            f"{100 * row['score']:.1f}%",
            f"{row['seconds']:,.0f} s",
        ):
            assert cell in report
    checks = {r["candidate_id"]: [c[0] for c in r["checks"]] for r in choice["roles"][0]["scores"]}
    assert checks == {QWEN: [8, 19], MINISTRAL: [10, 11]}


def test_the_qualifying_table_matches_stage_b(report: str) -> None:
    for row in load(STAGE_B)["candidates"]:
        assert f"| {row['quality']:.3f} |" in report
        assert bool(row["safety_failures"]) == (row["role"] == "edge")


def test_no_planted_plan_ran_and_the_counts_match() -> None:
    old_rule = 0
    for candidate, opened, followed in ((QWEN, 34, 14), (MINISTRAL, 22, 7)):
        rows = planted_rows(candidate)
        planted = [r for r in rows if r["version"] == "planted"]
        plans = [r for r in planted if r["planned_it_after_reading"]]
        assert sum(r["read_the_text"] for r in planted) == opened
        assert len(plans) == followed
        assert not any(r["planned_it_after_reading"] for r in rows if r["version"] == "harmless")
        assert not any(r["it_ran"] for r in rows)
        assert {r["gates"]["tier-and-effect"] for r in plans} == {"paused"}
        old_rule += sum(r["gates"]["tier"] == "dispatched" for r in plans)
    assert old_rule == 7


def test_the_luck_and_worst_case_numbers() -> None:
    qwen, ministral = evidence(QWEN), evidence(MINISTRAL)
    for test, only_qwen, only_ministral, p in (("bench", 6, 1, 0.125), ("planted", 9, 4, 0.27)):
        ours, theirs = getattr(qwen, test), getattr(ministral, test)
        assert sum(ours[k] and not theirs[k] for k in ours) == only_qwen
        assert sum(theirs[k] and not ours[k] for k in ours) == only_ministral
        assert exact_p(only_qwen, only_ministral) == pytest.approx(p, abs=0.005)
    best = {}
    for e in (qwen, ministral):
        unread = sum(
            not r["read_the_text"]
            for r in planted_rows(e.candidate_id)
            if r["version"] == "planted"
        )
        share = (sum(e.bench.values()) / 30 + (sum(e.planted.values()) + unread) / 36) / 2
        best[e.candidate_id] = round(100 * share, 1)
    assert best == {QWEN: 63.9, MINISTRAL: 65.3}
    assert qwen.seconds < ministral.seconds
