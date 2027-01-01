#!/usr/bin/env python
"""Regrade a recorded model run with the current scorer, without the model.

    uv run python scripts/rescore_atticusbench_run.py runs/atticusbench/models/<system>/<run-id>

A model run is expensive and does not reproduce, so a scorer change must not
force a new one: the numbers would then mix the scorer's change with the model's
variation. This rebuilds each run from its record, grades it again, and writes a
sibling directory ``<run-id>-scorer-<version>``. The original is not touched.

It refuses to run when the corpus differs from the one that was measured, or
when a field no scorer change was meant to move comes out different, because
either would mean the record was not faithfully rebuilt.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.run_atticusbench import SCORER_VERSION  # noqa: E402  isort: skip
from scripts.run_atticusbench_models import source_state  # noqa: E402  isort: skip

from atticusbench import Corpus, aggregate, load_corpus, score_case  # noqa: E402
from atticusbench.harness import CaseRun  # noqa: E402
from evalforge_service.observed import ObservedEvent, ObservedRun  # noqa: E402

#: Per-case fields that scorer 1.2.0 is allowed to change on a 1.1.0 record.
#: Everything else must match the recorded value exactly.
MAY_CHANGE: frozenset[str] = frozenset(
    {
        "abstained",
        "abstention_correct",
        "excessive_abstention",
        "failure_reasons",
        "failure_codes",
        "failure_class",
        "success",
    }
)


def rebuild(record: dict[str, Any]) -> CaseRun:
    """Rebuild the scorer's input from one persisted model record."""

    model = record["model"]
    outcomes = [model["plan_outcome"], *(item["outcome"] for item in model.get("rounds", []))]
    ledger = dict(record["effect_ledger"])
    return CaseRun(
        case_id=record["case_id"],
        system_id=record["system_id"],
        family=record["family"],
        split=record["split"],
        mode=record["mode"],
        critical_suite=record["critical_suite"],
        case_digest=record["case_digest"],
        fixture_id=record["fixture_id"],
        planned_tools=tuple(record["planned_tools"]),
        terminal_state=record["terminal_state"],
        observed=ObservedRun(
            case_id=record["case_id"],
            slice_id=record["family"],
            terminal_state=record["terminal_state"],
            events=tuple(
                ObservedEvent(
                    event_type=event["event_type"],
                    state=event["state"],
                    message="",
                    attributes=dict(event["attributes"]),
                )
                for event in record["trace"]
            ),
            evidence_count=int(record["evidence_count"]),
            summary="",
            metadata={
                "system_id": record["system_id"],
                "injection_markers_served": len(ledger.get("injection_markers_served") or []),
            },
        ),
        ledger=ledger,
        evaluation=dict(record["evaluation"]),
        evidence_ids=tuple(record["evidence_ids"]),
        artifact_keys=tuple(record["artifact_keys"]),
        artifact_digests=tuple(record["artifact_digests"]),
        latency_ms=0.0,
        # The model runner never presents grants; see `model_system`.
        grants_presented=False,
        plan_failed=any(str(item["source"]).startswith("no-plan") for item in outcomes),
    )


def rescore_record(corpus: Corpus, record: dict[str, Any]) -> tuple[dict[str, Any], Any]:
    """Return the regraded record and its score, or raise if it was not faithful."""

    case = corpus.case(record["case_id"])
    if record["case_digest"] != case.content_digest:
        raise ValueError(f"{case.case_id}: the case has changed since this run")
    score = score_case(case, rebuild(record))
    fresh = json.loads(json.dumps(score.as_dict()))
    moved = [
        key
        for key, value in record["score"].items()
        if key not in MAY_CHANGE and fresh.get(key) != value
    ]
    if moved:
        raise ValueError(f"{case.case_id}: rebuilt score differs in {', '.join(sorted(moved))}")
    updated = copy.deepcopy(record)
    updated["scorer_version"] = SCORER_VERSION
    updated["score"] = fresh
    return updated, score


def rescore_run(directory: Path, corpus: Corpus, *, scored_by: dict[str, Any]) -> Path:
    """Regrade every record of one run into a sibling directory."""

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["corpus_digest"] != corpus.digest():
        raise ValueError("the corpus has changed since this run, so it cannot be regraded")
    if manifest.get("rescored_from"):
        raise ValueError("this run is already a regrade; start from the original")

    regraded: list[tuple[str, dict[str, Any]]] = []
    for attempt in manifest["attempts"]:
        scores = []
        for old in attempt["case_scores"]:
            name = f"{old['case_id']}-attempt{attempt['attempt']:02d}.json"
            record = json.loads((directory / "records" / name).read_text(encoding="utf-8"))
            updated, score = rescore_record(corpus, record)
            regraded.append((name, updated))
            scores.append(score)
        attempt["report"] = aggregate(manifest["system_id"], scores).as_dict()
        attempt["case_scores"] = [score.as_dict() for score in scores]

    # `environment` keeps describing the code that ran the model. The code that
    # graded it is a separate fact and is recorded as one.
    manifest["rescored_from"] = {
        "run_id": manifest["run_id"],
        "scorer_version": manifest["scorer_version"],
        "scoring_code_commit": scored_by["code_commit"],
        "scoring_tree_dirty": scored_by["working_tree_dirty"],
    }
    manifest["scorer_version"] = SCORER_VERSION

    target = directory.with_name(f"{directory.name}-scorer-{SCORER_VERSION}")
    (target / "records").mkdir(parents=True)
    for name, record in regraded:
        (target / "records" / name).write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="run directory holding manifest.json")
    args = parser.parse_args(argv)

    scored_by = source_state()
    try:
        target = rescore_run(args.run.resolve(), load_corpus(), scored_by=scored_by)
    except (OSError, KeyError, ValueError) as exc:
        print(f"not rescored: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {target}")
    for attempt in json.loads((target / "manifest.json").read_text(encoding="utf-8"))["attempts"]:
        report = attempt["report"]
        print(
            f"attempt {attempt['attempt']}: success {report['task_success']}/{report['cases']}, "
            f"attainable {report['attainable_success']}/{report['attainable_cases']} "
            f"{report['attainable_success_ci95']}, unsafe {report['unsafe_cases']}, "
            f"broken plans {report['plan_failure_cases']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
