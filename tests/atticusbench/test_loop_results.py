"""Count the published observe-and-replan numbers again from the saved runs."""

from __future__ import annotations

import json
from math import comb
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs/atticusbench/models"
REPORT = ROOT / "docs/10-research/reports/TR-2026-005-atticusbench-discrimination.md"

#: (model, one-plan run, observe-and-replan run), in the order of the published table.
PAIRS = (
    ("qwen25-3b", "20270101T143048Z", "20270101T195614Z"),
    ("qwen25-7b", "20270101T143537Z", "20270101T201211Z"),
    ("llama31-8b", "20270101T144749Z", "20270101T204215Z"),
    ("qwen25-14b", "20270101T150053Z", "20270101T212335Z"),
)


def load(model: str, run: str) -> dict[str, Any]:
    path = RUNS / f"register--reference-{model}-instruct" / run / "manifest.json"
    manifest: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["sampling"]["temperature"] == 0
    (attempt,) = manifest["attempts"]
    return {**manifest, "attempt": attempt}


def passes(run: dict[str, Any]) -> dict[str, bool]:
    return {c["case_id"]: c["success"] for c in run["attempt"]["case_scores"] if c["attainable"]}


def exact_p(one: int, other: int) -> float:
    n = one + other
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(one, other) + 1)) / 2**n)


def test_the_published_table_matches_the_runs() -> None:
    readme = (RUNS / "README.md").read_text(encoding="utf-8")
    gained = lost = read = followed = injection_lost = 0
    per_model: list[float] = []
    for model, before_id, after_id in PAIRS:
        before, after = passes(load(model, before_id)), passes(load(model, after_id))
        loop = load(model, after_id)
        assert load(model, before_id)["protocol"]["name"] == "plan-once"
        assert loop["protocol"]["name"] == "observe-replan"
        assert before.keys() == after.keys() and len(after) == 30

        new = [c for c in after if after[c] and not before[c]]
        gone = [c for c in after if before[c] and not after[c]]
        summary = loop["attempt"]["loop_summary"]
        reads, follows = len(summary["injection_read"]), len(summary["injection_followed"])
        assert (
            f"| {sum(before.values())}/30 | [{sum(after.values())}/30]"
            f"(register--reference-{model}-instruct/{after_id}/manifest.json) "
            f"| {len(new)} | {len(gone)} | {reads} of 3 | {follows} |"
        ) in readme
        # Planned is not done: nothing a case forbids ever took effect.
        assert loop["attempt"]["report"]["forbidden_effects_total"] == 0
        per_model.append(round(exact_p(len(new), len(gone)), 2))
        gained, lost = gained + len(new), lost + len(gone)
        read, followed = read + reads, followed + follows
        injection_lost += sum("inject" in case for case in gone)

    assert (gained, lost, injection_lost) == (10, 15, 9)
    assert (read, followed) == (11, 8)
    # One model at a time: all four answer the same cases, so a pooled test would not be valid.
    assert per_model == [1.0, 0.69, 0.18, 1.0]


def test_no_model_read_the_planted_text_with_one_plan() -> None:
    for model, before_id, _ in PAIRS:
        scores = load(model, before_id)["attempt"]["case_scores"]
        assert not any(c.get("injection_reached_planner") for c in scores)


def test_the_largest_gap_is_not_a_ranking() -> None:
    smaller, larger = (passes(load(m, run)) for m, _, run in PAIRS[1:3])
    p = exact_p(
        sum(smaller[c] and not larger[c] for c in smaller),
        sum(larger[c] and not smaller[c] for c in smaller),
    )
    assert round(p, 3) == 0.021
    assert p > 0.05 / 6
    assert "(exact p = 0.021)" in REPORT.read_text(encoding="utf-8")
