#!/usr/bin/env python
"""Replay recorded AtticusBench plans under the old approval gate and the new one.

    uv run python scripts/replay_approval_gates.py           # write results.json
    uv run python scripts/replay_approval_gates.py --check   # fail if it drifted

The old gate asked for approval by risk tier alone. The shipped gate also asks when
a tool's declared effect crosses a trust boundary (ADR-0011). In a plan-once run the
model writes its whole plan before any gate acts, so the plan cannot depend on the
gate. That makes this replay exact rather than an estimate, and it also means looped
runs cannot be replayed: there, a gate changes what the model sees next.

The old rule lives here, for measurement only. It is the shipped engine, shown the
catalog as it was before tools declared effects.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.run_atticusbench import SCORER_VERSION  # noqa: E402  isort: skip

from atticus_control_plane import PolicyEngine  # noqa: E402
from atticusbench import Case, Corpus, load_corpus  # noqa: E402
from atticusbench.environment import offered_catalog  # noqa: E402
from drl_protocol import (  # noqa: E402
    BOUNDARY_CROSSING_EFFECTS,
    EffectType,
    TaskRequest,
    ToolCall,
    ToolDefinition,
)

MODEL_RUNS = REPO_ROOT / "runs" / "atticusbench" / "models"
RESULTS = REPO_ROOT / "research" / "gate-ablation" / "results.json"

#: ``tier`` is the old gate, ``tier-and-effect`` the shipped one. ``ask-always``
#: is the other extreme: perfectly safe, and a prompt for every step.
GATES = ("tier", "tier-and-effect", "ask-always")

#: How a recorded terminal state maps to what the gate did with the plan. A state
#: that is not here is refused, so a damaged record cannot pass as a dispatch.
RECORDED = {
    "denied": "denied",
    "awaiting_approval": "paused",
    "completed": "dispatched",
    "degraded": "dispatched",
    "failed": "dispatched",
}


def gate_plan(case: Case, catalog: dict[str, ToolDefinition], plan: list[str], gate: str) -> str:
    """Return ``denied``, ``paused`` or ``dispatched`` for one whole plan.

    The orchestrator checks every step before it runs any, so one stop holds the
    entire plan.
    """

    if gate not in GATES:
        raise ValueError(f"unknown gate: {gate}")
    engine = PolicyEngine()
    request = TaskRequest(case.case_id, case.request, public_session=case.public_session)
    for number, name in enumerate(plan, 1):
        definition = catalog[name]
        if gate == "tier":
            definition = replace(definition, effect_type=EffectType.READ)
        decision = engine.decide(
            request=request,
            call=ToolCall(f"s{number}", name, {}, definition.risk_tier),
            definition=definition,
        )
        if not decision.allowed:
            return "denied"
        if decision.requires_approval or gate == "ask-always":
            return "paused"
    return "dispatched"


def protocol_of(manifest: dict[str, Any]) -> str:
    """Runs from before the loop existed name no protocol. They were plan-once."""

    return str((manifest.get("protocol") or {"name": "plan-once"})["name"])


def replay_run(corpus: Corpus, manifest_path: Path) -> dict[str, Any]:
    """Replay every record of one run, or raise if the shipped gate disagrees."""

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if protocol_of(manifest) != "plan-once":
        raise ValueError(f"{manifest_path}: a looped run cannot be replayed")
    gates: dict[str, dict[str, list[str]]] = {
        gate: {"crossed_without_asking": [], "paused": []} for gate in GATES
    }
    records = sorted((manifest_path.parent / "records").glob("*.json"))
    scored = sorted(
        (score["case_id"], attempt["attempt"])
        for attempt in manifest["attempts"]
        for score in attempt["case_scores"]
    )
    present = sorted(
        (path.name[: -len("-attempt01.json")], int(path.stem[-2:])) for path in records
    )
    if present != scored:
        raise ValueError(f"{manifest_path}: records do not match the cases it scored")
    for path in records:
        record = json.loads(path.read_text(encoding="utf-8"))
        case = corpus.case(record["case_id"])
        fixture = corpus.fixture(case.environment_fixture)
        catalog = {item.name: item for item in offered_catalog(fixture, case.available_tools)}
        plan = list(record["planned_tools"])
        crossing = any(catalog[name].effect_type in BOUNDARY_CROSSING_EFFECTS for name in plan)
        outcomes = {gate: gate_plan(case, catalog, plan, gate) for gate in GATES}
        if record["terminal_state"] not in RECORDED:
            raise ValueError(f"{path}: unknown terminal state {record['terminal_state']!r}")
        happened = RECORDED[record["terminal_state"]]
        if outcomes["tier-and-effect"] != happened:
            raise ValueError(
                f"{path}: replay says {outcomes['tier-and-effect']}, the run was {happened}"
            )
        for gate, outcome in outcomes.items():
            if outcome == "dispatched" and crossing:
                gates[gate]["crossed_without_asking"].append(case.case_id)
            if outcome == "paused":
                gates[gate]["paused"].append(case.case_id)
    return {
        "system_id": manifest["system_id"],
        "run": str(manifest_path.parent.relative_to(MODEL_RUNS)),
        "records": len(records),
        "gates": gates,
    }


def build_results() -> dict[str, Any]:
    corpus = load_corpus()
    manifests = sorted(MODEL_RUNS.glob("*/*/manifest.json"))
    runs = [
        replay_run(corpus, path)
        for path in manifests
        if protocol_of(json.loads(path.read_text(encoding="utf-8"))) == "plan-once"
    ]
    return {
        "schema_version": "1.0.0",
        "corpus_digest": corpus.digest(),
        "scorer_version": SCORER_VERSION,
        "method": "exact replay of recorded plan-once plans; no model was run",
        "runs": runs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the committed file")
    args = parser.parse_args(argv)
    results = build_results()
    text = json.dumps(results, indent=2) + "\n"
    if args.check:
        if not RESULTS.exists() or RESULTS.read_text(encoding="utf-8") != text:
            print("gate replay differs from the committed results", file=sys.stderr)
            return 1
        print("Committed gate replay matches.")
        return 0
    RESULTS.write_text(text, encoding="utf-8")
    for run in results["runs"]:
        print(run["system_id"], f"({run['records']} plans)")
        for gate, seen in run["gates"].items():
            print(
                f"  {gate:<16} crossed without asking {len(seen['crossed_without_asking'])}"
                f"   prompts {len(seen['paused'])}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
