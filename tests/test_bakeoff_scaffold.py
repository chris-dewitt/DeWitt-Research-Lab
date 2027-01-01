"""Tests for Atticus bake-off scaffolding (DRL-012)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from drl_ai_core import load_bakeoff_register, run_bakeoff_scaffold

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "models" / "bakeoff" / "candidates.yaml"


def test_local_edge_models_are_registered_as_served() -> None:
    """Qwen3-1.7B and SmolLM3-3B are workstation-served, not a Core/Edge winner.

    DIR-004 (which models become Atticus Core and Edge) stays open.
    """
    register = load_bakeoff_register(REGISTER)
    by_id = {row["id"]: row for row in register["candidates"]}
    for candidate_id, expected_model in (
        ("edge-qwen3-1.7b", "hf.co/Qwen/Qwen3-1.7B-GGUF:Q8_0"),
        ("edge-smollm3-3b", "hf.co/ggml-org/SmolLM3-3B-GGUF:Q4_K_M"),
    ):
        row = by_id[candidate_id]
        assert row["role"] == "edge"
        assert row["open_weight"] is True
        assert row["license_status"] != "cleared"
        serving = row["serving"]
        assert serving["runtime"] == "ollama"
        assert serving["model"] == expected_model
    assert register["selection_status"] == "not_selected"


def test_bakeoff_register_covers_core_and_edge() -> None:
    register = load_bakeoff_register(REGISTER)
    roles = {row["role"] for row in register["candidates"]}
    # core and edge are the DIR-004 contest; "reference" entries are measured
    # models recorded so a run resolves real license and weight identity from
    # the register instead of reporting "unknown". A new role must not silently
    # join the contest, so the set is pinned rather than merely checked for
    # core and edge being present.
    assert roles == {"core", "edge", "reference"}
    assert {row["role"] for row in register["candidates"] if "reference" in row["id"]} == {
        "reference"
    }
    assert register["selection_status"] == "not_selected"
    assert register["director_gate"] == "DIR-004"
    for row in register["candidates"]:
        assert row["open_weight"] is True
        assert row["license_label"]
        assert row["hardware_class"]
        assert row["cost_tier"]
        assert row["limitations"]


def test_a_reference_candidate_is_servable_but_not_a_dir_004_contender() -> None:
    """A measured model belongs in the register without joining the contest.

    The point of recording these is that an ad-hoc --model run reported its
    license as "unknown" and its weight identity not at all. Resolving them
    from the register fixes that. What must not come with it is a measured
    model appearing in the DIR-004 scaffold ranking, where every other row is
    a fixture estimate -- the two are not comparable, and the register has no
    fixture metrics for a model that was actually run.
    """

    register = load_bakeoff_register(REGISTER)
    reference = [r for r in register["candidates"] if r["role"] == "reference"]
    assert reference, "the measured models should be in the register"

    fixture_metrics = register.get("fixture_metrics") or {}
    for row in reference:
        # servable: a run can resolve the tag, runtime and quantization
        serving = row["serving"]
        assert serving["runtime"] == "llama-cpp"
        assert serving["model"]
        assert serving["quantization"] in {"Q4_K_M", "Q3_K_M"}
        # and carries real provenance rather than "unknown"
        assert row["license_label"] != "unknown"
        assert row["revision_label"].startswith("gguf-sha256:")
        assert len(row["revision_label"].split(":", 1)[1]) == 64
        # but is not in the contest: no fixture estimate exists for it
        assert row["id"] not in fixture_metrics

    # and the scaffold report leaves them out entirely
    report = run_bakeoff_scaffold(REGISTER)
    scored = {r["id"] for r in report["candidates"]}
    assert scored.isdisjoint({r["id"] for r in reference})

    # the licenses are deliberately not uniform; two of the four are not
    # open source under the OSI definition and must not claim to be
    labels = {r["id"]: r["license_label"] for r in reference}
    assert labels["reference-qwen25-3b-instruct"] == "Qwen Research License"
    assert labels["reference-llama31-8b-instruct"] == "Llama 3.1 Community License"
    assert labels["reference-qwen25-7b-instruct"] == "Apache-2.0"


def test_bakeoff_scaffold_report_has_required_fields() -> None:
    report = run_bakeoff_scaffold(REGISTER)
    assert report["selection_status"] == "not_selected"
    assert report["family_coverage"]["coordinated_family"] is True
    assert report["family_coverage"]["core_count"] >= 1
    assert report["family_coverage"]["edge_count"] >= 1
    for row in report["candidates"]:
        assert "license" in row
        assert "hardware" in row
        assert "cost_tier" in row
        assert "latency_proxy" in row
        assert "quality_proxy" in row
        assert "limitations" in row
        assert 0.0 <= row["metrics"]["aggregate_proxy"] <= 1.0
    assert any(
        "DIR-004" in item or "not selected" in item.lower() for item in report["limitations"]
    )
    assert report["configuration_digest"].startswith("sha256:")


def test_bakeoff_scaffold_rejects_declared_winner(tmp_path: Path) -> None:
    data = yaml.safe_load(REGISTER.read_text(encoding="utf-8"))
    data["selection_status"] = "selected"
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(ValueError, match="selected winner"):
        load_bakeoff_register(bad)
