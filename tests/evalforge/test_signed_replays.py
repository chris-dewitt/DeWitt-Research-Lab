"""Signed success and degraded replay packaging tests (DRL-019)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import jsonschema
from drl_ai_core import load_bakeoff_register, selected_candidate
from evalforge_service import (
    capture_reference_replays,
    verify_manifest_signature,
    verify_replay_bundle,
)
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "schemas"
FIXTURE_ROOT = ROOT / "services" / "evalforge" / "fixtures" / "signed_replays"


def _schema_registry() -> Registry:
    registry = Registry()
    for path in SCHEMAS.glob("*.schema.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        registry = registry.with_resource(
            document["$id"],
            Resource.from_contents(document, default_specification=DRAFT202012),
        )
    return registry


def test_capture_and_verify_success_and_degraded_replays(tmp_path: Path) -> None:
    written = capture_reference_replays(tmp_path)
    assert set(written) == {"success", "degraded"}
    for outcome, bundle in written.items():
        findings = verify_replay_bundle(bundle)
        assert findings == [], (outcome, findings)
        manifest = json.loads((bundle / "replay-manifest.json").read_text(encoding="utf-8"))
        assert verify_manifest_signature(manifest)
        assert manifest["live_at_capture"] is False
        schema = json.loads((SCHEMAS / "replay-manifest.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema, registry=_schema_registry()).validate(manifest)
        summary = json.loads((bundle / "task-summary.json").read_text(encoding="utf-8"))
        if outcome == "success":
            assert summary["state"] == "completed"
        else:
            assert summary["state"] == "degraded"
            assert any("force_fail" in item or "forced" in item for item in summary["limitations"])


def test_committed_reference_fixtures_verify() -> None:
    assert FIXTURE_ROOT.is_dir()
    for outcome in ("success", "degraded"):
        findings = verify_replay_bundle(FIXTURE_ROOT / outcome)
        assert findings == [], (outcome, findings)
        manifest = json.loads(
            (FIXTURE_ROOT / outcome / "replay-manifest.json").read_text(encoding="utf-8")
        )
        schema = json.loads((SCHEMAS / "replay-manifest.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema, registry=_schema_registry()).validate(manifest)


def test_atticus_core_planned_the_published_recordings() -> None:
    register = load_bakeoff_register(ROOT / "models" / "bakeoff" / "candidates.yaml")
    core = selected_candidate(register, "core")
    assert core is not None
    for outcome in ("success", "degraded"):
        bundle = FIXTURE_ROOT / outcome
        manifest = json.loads((bundle / "replay-manifest.json").read_text(encoding="utf-8"))
        (planner,) = manifest["models"]
        assert planner["identity"] == core["serving"]["model"]
        assert planner["revision"] == core["revision_label"]
        assert re.fullmatch(r"[0-9a-f]{40}", manifest["code_revision"])
        limits = json.loads((bundle / "task-summary.json").read_text(encoding="utf-8"))[
            "limitations"
        ]
        assert any(line.startswith(f"{planner['identity']} chose these steps") for line in limits)


def test_the_degraded_run_lost_fedlens_and_kept_going() -> None:
    bundle = FIXTURE_ROOT / "degraded"
    trace = json.loads((bundle / "execution-trace.json").read_text(encoding="utf-8"))
    events = [(event["event_type"], event["attributes"].get("tool")) for event in trace]
    failed = events.index(("tool_failed", "fedlens.compare_latest"))
    assert ("tool_completed", "balancelab.run_scenario") in events[failed:]
    summary = json.loads((bundle / "task-summary.json").read_text(encoding="utf-8"))
    assert not any(item.startswith("fedlens-") for item in summary["evidence_ids"])
