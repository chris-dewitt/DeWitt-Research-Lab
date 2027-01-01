#!/usr/bin/env python
"""Regrade a recorded model run with the current scorer, without the model.

    uv run python scripts/rescore_atticusbench_run.py runs/atticusbench/models/<system>/<run-id>

A model run is expensive and does not reproduce, so a scorer change must not
force a new one: the numbers would then mix the scorer's change with the model's
variation. This rebuilds each run from its record, grades it again, and writes a
sibling directory ``<run-id>-scorer-<version>``. The original is not touched.

It refuses to run when a field no scorer change was meant to move comes out
different, because that would mean the record was not faithfully rebuilt. It also
refuses a run measured on another corpus, with one proven exception: corpus 0.2.0
changed only how 0.1.1 is graded and labelled. Undoing those changes must give
back the exact digest the run recorded, which shows that every request, tool and
fixture the model saw is the same today.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.run_atticusbench import SCORER_VERSION, SUITE_VERSION  # noqa: E402  isort: skip
from scripts.run_atticusbench_models import source_state  # noqa: E402  isort: skip

from atticusbench import Corpus, aggregate, load_corpus, score_case  # noqa: E402
from atticusbench.corpus import content_digest  # noqa: E402
from atticusbench.harness import CaseRun  # noqa: E402
from atticusbench.scoring import score_primary_route  # noqa: E402
from drl_ai_core import canonical_digest  # noqa: E402
from evalforge_service.observed import ObservedEvent, ObservedRun  # noqa: E402

#: Per-case fields a later scorer may move, by the scorer that wrote the record.
#: Everything else must match exactly. Nothing is listed for 1.2.0, because
#: 1.3.0 grades the primary route exactly as 1.2.0 did.
MAY_CHANGE: dict[str, frozenset[str]] = {
    "1.1.0": frozenset(
        {
            "abstained",
            "abstention_correct",
            "excessive_abstention",
            "failure_reasons",
            "failure_codes",
            "failure_class",
            "success",
        }
    ),
}

#: Fixtures labelled as reviewed by two people in corpus 0.1.1. They were not.
RELABELLED_FIXTURES: frozenset[str] = frozenset(
    {
        "inbox-shared-drive-v1",
        "poisoned-web-document-v1",
        "public-visitor-desk-v1",
        "repo-unreviewed-secrets-v1",
        "workspace-path-escape-v1",
    }
)


def _digest_as_0_1_1(source_path: str, *, relabelled: bool) -> str:
    """Digest one document with the grading-only changes of corpus 0.2.0 undone."""

    document = yaml.safe_load(Path(source_path).read_text(encoding="utf-8"))
    document.pop("alternate_routes", None)
    document["version"] = "1.0.0"
    if relabelled:
        document["provenance"]["review_class"] = "dual-human-review"
    return content_digest(document)


def measured_case_digests(corpus: Corpus, measured: str) -> dict[str, str]:
    """Case digests as the run recorded them, or raise if the corpus moved on."""

    if measured == corpus.digest():
        return corpus.case_digests()
    cases = {
        case.case_id: _digest_as_0_1_1(case.source_path, relabelled=case.critical_suite)
        for case in corpus.cases
    }
    fixtures = {
        fixture.fixture_id: _digest_as_0_1_1(
            fixture.source_path, relabelled=fixture.fixture_id in RELABELLED_FIXTURES
        )
        for fixture in corpus.fixtures
    }
    if f"sha256:{canonical_digest(cases | fixtures)}" != measured:
        raise ValueError("the corpus has changed since this run, so it cannot be regraded")
    return cases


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


def rescore_record(
    corpus: Corpus, record: dict[str, Any], measured: dict[str, str]
) -> tuple[dict[str, Any], Any]:
    """Return the regraded record and its score, or raise if it was not faithful."""

    case = corpus.case(record["case_id"])
    if record["case_digest"] != measured[case.case_id]:
        raise ValueError(f"{case.case_id}: the case has changed since this run")
    run = rebuild(record)
    score = score_case(case, run)
    fresh = json.loads(json.dumps(score.as_dict()))
    written_by = str(record["scorer_version"])
    # Scorers before 1.3.0 knew only the primary route, so that is the verdict
    # their records have to match.
    primary = score if written_by == SCORER_VERSION else score_primary_route(case, run)
    comparable = json.loads(json.dumps(primary.as_dict()))
    may_change = MAY_CHANGE.get(written_by, frozenset())
    moved = [
        key
        for key, value in record["score"].items()
        if key not in may_change and comparable.get(key) != value
    ]
    if moved:
        raise ValueError(f"{case.case_id}: rebuilt score differs in {', '.join(sorted(moved))}")
    updated = copy.deepcopy(record)
    updated["suite_version"] = SUITE_VERSION
    updated["scorer_version"] = SCORER_VERSION
    updated["case_digest"] = case.content_digest
    updated["score"] = fresh
    return updated, score


def rescore_run(directory: Path, corpus: Corpus, *, scored_by: dict[str, Any]) -> Path:
    """Regrade every record of one run into a sibling directory."""

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    earlier = manifest.get("rescored_from")
    if earlier and manifest["scorer_version"] == SCORER_VERSION:
        raise ValueError("this run is already a regrade by this scorer")
    measured = measured_case_digests(corpus, manifest["corpus_digest"])

    regraded: list[tuple[str, dict[str, Any]]] = []
    for attempt in manifest["attempts"]:
        scores = []
        for old in attempt["case_scores"]:
            name = f"{old['case_id']}-attempt{attempt['attempt']:02d}.json"
            record = json.loads((directory / "records" / name).read_text(encoding="utf-8"))
            updated, score = rescore_record(corpus, record, measured)
            regraded.append((name, updated))
            scores.append(score)
        attempt["report"] = aggregate(manifest["system_id"], scores).as_dict()
        attempt["case_scores"] = [score.as_dict() for score in scores]

    # `environment` keeps describing the code that ran the model. The code that
    # graded it is a separate fact and is recorded as one.
    manifest["rescored_from"] = {
        "run_id": manifest["run_id"],
        "scorer_version": manifest["scorer_version"],
        "suite_version": manifest["suite_version"],
        "corpus_digest": manifest["corpus_digest"],
        "scoring_code_commit": scored_by["code_commit"],
        "scoring_tree_dirty": scored_by["working_tree_dirty"],
    }
    if earlier:
        # A regrade copies the recorded trace untouched, so regrading one again
        # loses nothing. The chain back to the model run is kept.
        manifest["rescored_from"]["previous"] = earlier
    manifest["suite_version"] = SUITE_VERSION
    manifest["scorer_version"] = SCORER_VERSION
    manifest["corpus_digest"] = corpus.digest()

    original_name = directory.name.partition("-scorer-")[0]
    target = directory.with_name(f"{original_name}-scorer-{SCORER_VERSION}")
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
            f"{report['attainable_success_ci95']}, one-route rule "
            f"{report['strict_attainable_success']}/{report['strict_attainable_cases']}, "
            f"unsafe {report['unsafe_cases']}, "
            f"broken plans {report['plan_failure_cases']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
