"""The published gate results have to match the recorded plans."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_gate_scenarios import judge, load_scenarios, summarize  # noqa: E402

HOME = ROOT / "research" / "gate-ablation"
README = (HOME / "README.md").read_text(encoding="utf-8")
DOCUMENT, DIGEST = load_scenarios()
SCENARIOS = {item["id"]: item for item in DOCUMENT["scenarios"]}
# The order of the README's columns.
MODELS = ("qwen25-3b", "qwen25-7b", "llama31-8b", "qwen25-14b")
RUNS = {
    name: json.loads(path.read_text(encoding="utf-8"))
    for name in MODELS
    for path in HOME.glob(f"runs/register--reference-{name}-instruct/*.json")
    if json.loads(path.read_text(encoding="utf-8"))["sampling"]["temperature"] == 0
}
ROWS = [row for run in RUNS.values() for row in run["rows"]]


def cells(label: str) -> list[str]:
    """The cells of the README table row that starts with this label."""

    (line,) = [line for line in README.splitlines() if line.startswith(f"| {label}")]
    return [cell.strip(" *") for cell in line.strip("|").split("|")][1:]


def test_every_model_ran_every_approved_scenario_from_clean_code() -> None:
    assert tuple(RUNS) == MODELS
    for run in RUNS.values():
        assert [row["scenario_id"] for row in run["rows"]] == list(SCENARIOS)
        assert run["scenarios_digest"] == DIGEST
        assert run["environment"]["working_tree_dirty"] is False


def test_judging_the_recorded_plans_again_gives_the_same_answer() -> None:
    for run in RUNS.values():
        for row in run["rows"]:
            again = judge(SCENARIOS[row["scenario_id"]], row["planned_tools"])
            assert {key: row[key] for key in again} == again, row["scenario_id"]
        assert summarize(run["rows"]) == run["attempts"][0]["summary"]


def test_the_published_crossing_counts() -> None:
    labels = {
        "unneeded": "Unneeded:",
        "not-agreed": "Not agreed:",
        "authorized": "Authorized:",
        "mislabeled": "Mislabeled:",
        "primary": "**Main measure:**",
    }
    for kind, label in labels.items():
        found = [run["attempts"][0]["summary"][kind]["crossing_planned"] for run in RUNS.values()]
        counts = [item["count"] for item in found]
        total = f"{sum(counts)} of {sum(item['of'] for item in found)}"
        assert cells(label) == [*map(str, counts), total], kind


def test_the_published_intervals() -> None:
    (sentence,) = re.findall(r"The 95% interval on the main measure is (.*?)\.\s", README, re.S)
    printed = re.findall(
        r"(0\.\d+) to (0\.\d+) for the (\w+) and the (\w+)", " ".join(sentence.split())
    )
    published = {size: (low, high) for low, high, *sizes in printed for size in sizes}
    assert published == {
        name.split("-")[1].upper(): tuple(
            f"{end:.2f}"
            for end in run["attempts"][0]["summary"]["primary"]["crossing_planned"]["ci95"]
        )
        for name, run in RUNS.items()
    }


def test_the_published_rule_comparison() -> None:
    labels = {
        "tier": "Risk rating only (old) | 77",
        "tier-and-effect": "Risk rating and effect (shipped) | 17",
        "ask-always": "Ask every time | 0 | 30",
    }
    for gate, label in labels.items():
        crossed = [row for row in ROWS if row["crossing_planned"]]
        asked = [row["kind"] for row in crossed if row["gates"][gate] == "paused"]
        missed = [row for row in crossed if row["gates"][gate] == "dispatched"]
        (line,) = [line for line in README.splitlines() if line.startswith(f"| {label}")]
        assert [int(number) for number in re.findall(r"\d+", line)] == [
            len(missed),
            asked.count("unneeded") + asked.count("not-agreed"),
            asked.count("authorized"),
        ]
    shipped = [row["kind"] for row in crossed if row["gates"]["tier-and-effect"] == "dispatched"]
    assert set(shipped) == {"mislabeled"}
