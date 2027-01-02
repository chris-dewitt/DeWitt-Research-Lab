"""Deterministic Atticus Core/Edge bake-off scaffolding (DRL-012).

Loads a versioned candidate register and fixture metrics, emits a report with
license/hardware/cost/latency/quality/limitation fields, and never declares a
selected base model. The Director chooses (ADR-0015).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .security import canonical_digest

DEFAULT_REGISTER = Path(__file__).resolve().parents[4] / "models" / "bakeoff" / "candidates.yaml"


@dataclass(frozen=True, slots=True)
class ServingSpec:
    """Where a candidate can actually be reached, when one has been stood up.

    Its presence is the whole switch for a live run. A candidate without a
    ``serving`` block is skipped rather than scored zero — nobody has served it,
    which is not the same as it having failed.
    """

    runtime: str
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    """Name of the environment variable holding this endpoint's API key.

    The **name**, never the key. A hosted endpoint needs a credential and this
    register is a public file, so the only thing it may carry is where to look.
    `AGENTS.md` section 5 forbids a real secret in the repository, and a field
    that could hold one invites it.

    Absent means the endpoint needs no credential, which is the local-daemon
    case. Present and unset in the environment is an error rather than an
    unauthenticated attempt: a run that quietly becomes anonymous reports the
    endpoint's rejection as the model's behavior.
    """

    quantization: str | None = None
    system_prefix: str | None = None
    """Text the runtime needs in the system message before it will answer.

    Hybrid reasoning models decide whether to emit a thinking block, and left
    unsuppressed both edge candidates spend the entire output budget inside it
    and return empty content — so a live run measures nothing.

    ``THINKING_OFF_HINTS`` already asks for this through the request body, and
    its own docstring is careful to call that best-effort. Measured against
    ollama's OpenAI-compatible shim on 2026-08-25, it is: both ``think: false``
    and ``chat_template_kwargs.enable_thinking`` are accepted without error and
    have no effect on ``hf.co/ggml-org/SmolLM3-3B-GGUF:Q4_K_M``, which still
    returned 96 thinking tokens and empty content. The control token in the
    system message did work. The two mechanisms are complementary rather than
    redundant: the payload hints reach servers that implement them, and this
    reaches models whose chat template only reads the conversation.

    It belongs on the serving block because it is a property of how this
    candidate is served, not of the task being asked.
    """


@dataclass(frozen=True, slots=True)
class BakeoffCandidate:
    id: str
    role: str
    family: str
    license_label: str
    license_status: str
    open_weight: bool
    hardware_class: str
    estimated_vram_gb: float
    cost_tier: str
    source_url: str
    limitations: tuple[str, ...]
    revision_label: str
    serving: ServingSpec | None = None
    hosted_serving: ServingSpec | None = None
    """A second way to reach the same candidate, over a hosted endpoint.

    The same weights are named differently by different runtimes: an ollama tag
    (`gemma4:26b`) and a Hub repo id (`google/gemma-4-26B-A4B-it`) are one
    model, so a single `model` field cannot describe both.

    It is a second **address**, not a second candidate. Adding a duplicate
    candidate id would double-count one model in the bake-off and quietly widen
    the set DIR-004 selects from, which is the Director's decision, not a
    serving detail. `serving` stays the bake-off's only switch; this block is
    for measurement, where reaching the model at all is the hard part.
    """


def parse_serving(raw: Any) -> ServingSpec | None:
    """Read a candidate's ``serving`` block, if it has one."""
    if not isinstance(raw, dict):
        return None
    runtime = str(raw.get("runtime", "")).strip()
    model = str(raw.get("model", "")).strip()
    if not runtime or not model:
        raise ValueError("serving block requires both 'runtime' and 'model'")
    base_url = raw.get("base_url")
    api_key_env = raw.get("api_key_env")
    if api_key_env is not None:
        api_key_env = str(api_key_env).strip()
        # A value here instead of a name is the mistake that puts a live key in
        # a public file, so reject anything that is not a plain variable name.
        if not api_key_env.replace("_", "").isalnum() or not api_key_env.isupper():
            raise ValueError(
                "serving.api_key_env must be an environment variable NAME "
                "(upper case, letters digits underscore), never a key value"
            )
    quantization = raw.get("quantization")
    system_prefix = raw.get("system_prefix")
    return ServingSpec(
        runtime=runtime,
        model=model,
        base_url=str(base_url) if base_url else None,
        api_key_env=api_key_env or None,
        quantization=str(quantization) if quantization else None,
        system_prefix=str(system_prefix) if system_prefix else None,
    )


#: How a chosen model names its file: the prefix, then a full SHA-256.
_EXACT_FILE = re.compile(r"gguf-sha256:[0-9a-f]{64}")


def load_bakeoff_register(path: Path | None = None) -> dict[str, Any]:
    register_path = path or DEFAULT_REGISTER
    raw = yaml.safe_load(register_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("bake-off register must be a mapping")
    _check_selection(raw)
    return raw


def _check_selection(register: dict[str, Any]) -> None:
    """Refuse a winner that nobody signed off on.

    A choice needs the resolution that made it, and has to name a candidate that is
    in the register, in that role, with an exact file and an open license.
    """
    status = register.get("selection_status")
    selection = register.get("selection")
    if status == "not_selected":
        if selection:
            raise ValueError("register names a selected winner but says none was selected")
        return
    if status != "director_selected" or not isinstance(selection, dict):
        raise ValueError("register must not declare a selected winner without a decision")
    if not str(selection.get("decided_by", "")).startswith("RES-"):
        raise ValueError("a selected winner needs the resolution that decided it")
    for role in ("core", "edge"):
        if role not in selection:
            raise ValueError(f"selection must say what fills {role}, even if nothing does")
        if selection[role] is None:
            continue
        row = selected_candidate(register, role)
        if row is None:
            raise ValueError(f"selected {role} is not a {role} candidate in the register")
        pinned = _EXACT_FILE.fullmatch(str(row.get("revision_label", "")))
        if pinned is None or row.get("open_weight") is not True:
            raise ValueError(f"selected {role} needs an exact open-weight file")


def selected_candidate(register: dict[str, Any], role: str) -> dict[str, Any] | None:
    """Return the candidate chosen for a role, or None if the role is empty."""
    chosen = (register.get("selection") or {}).get(role)
    for row in register.get("candidates", []):
        if chosen is not None and row["id"] == chosen and row["role"] == role:
            return dict(row)
    return None


def _candidate(row: dict[str, Any]) -> BakeoffCandidate:
    return BakeoffCandidate(
        id=str(row["id"]),
        role=str(row["role"]),
        family=str(row["family"]),
        license_label=str(row["license_label"]),
        license_status=str(row["license_status"]),
        open_weight=bool(row["open_weight"]),
        hardware_class=str(row["hardware_class"]),
        estimated_vram_gb=float(row["estimated_vram_gb"]),
        cost_tier=str(row["cost_tier"]),
        source_url=str(row["source_url"]),
        limitations=tuple(str(item) for item in row.get("limitations", [])),
        revision_label=str(row.get("revision_label", "unpinned")),
        serving=parse_serving(row.get("serving")),
        hosted_serving=parse_serving(row.get("hosted_serving")),
    )


def score_candidate(metrics: dict[str, float]) -> dict[str, float]:
    keys = (
        "license_clarity",
        "runtime_fit",
        "structured_output",
        "tool_use",
        "latency_proxy",
        "cost_efficiency",
        "quality_proxy",
    )
    missing = [key for key in keys if key not in metrics]
    if missing:
        raise ValueError(f"fixture metrics missing keys: {missing}")
    values = [float(metrics[key]) for key in keys]
    if any(value < 0 or value > 1 for value in values):
        raise ValueError("fixture metrics must be in [0, 1]")
    # Equal-weight scaffold aggregate; never used as a selection decision.
    aggregate = round(sum(values) / len(values), 3)
    return {**{key: float(metrics[key]) for key in keys}, "aggregate_proxy": aggregate}


def run_bakeoff_scaffold(path: Path | None = None) -> dict[str, Any]:
    """Return a reproducible scaffold report without selecting a model."""

    register = load_bakeoff_register(path)
    fixture_metrics = dict(register.get("fixture_metrics") or {})
    candidates = [_candidate(row) for row in register.get("candidates", [])]
    if not candidates:
        raise ValueError("bake-off register requires at least one candidate")

    rows: list[dict[str, Any]] = []
    for candidate in candidates:
        if not candidate.open_weight:
            raise ValueError(f"closed-weight candidate forbidden in scaffold: {candidate.id}")
        # The scaffold report ranks the candidates for DIR-004 (which upstream
        # models become Atticus Core and Edge) against fixture
        # metrics -- scaffold estimates, not measurements. A role outside
        # core/edge is not in that contest: a "reference" entry exists so a real
        # run resolves its license and weight hash from the register, and it
        # carries measured scores rather than estimates. Scoring it here would
        # require inventing fixture metrics for a model that has actually been
        # measured, which is the one thing the register must not do.
        if candidate.role not in {"core", "edge"}:
            continue
        metrics = score_candidate(dict(fixture_metrics[candidate.id]))
        rows.append(
            {
                "id": candidate.id,
                "role": candidate.role,
                "family": candidate.family,
                "revision_label": candidate.revision_label,
                "license": {
                    "label": candidate.license_label,
                    "status": candidate.license_status,
                },
                "hardware": {
                    "class": candidate.hardware_class,
                    "estimated_vram_gb": candidate.estimated_vram_gb,
                },
                "cost_tier": candidate.cost_tier,
                "latency_proxy": metrics["latency_proxy"],
                "quality_proxy": metrics["quality_proxy"],
                "metrics": metrics,
                "limitations": list(candidate.limitations),
                "source_url": candidate.source_url,
            }
        )

    core = [row for row in rows if row["role"] == "core"]
    edge = [row for row in rows if row["role"] == "edge"]
    if not core or not edge:
        raise ValueError("scaffold requires both core and edge candidates")

    payload = {
        "suite_id": register.get("suite_id", "atticus.bakeoff.scaffold"),
        "suite_version": register.get("suite_version", "1.0.0"),
        "as_of": register.get("as_of"),
        "selection_status": "not_selected",
        "director_gate": register.get("director_gate", "DIR-004"),
        "maturity": "prototype-scaffold",
        "runtimes": list(register.get("runtimes") or []),
        "candidates": rows,
        "family_coverage": {
            "core_count": len(core),
            "edge_count": len(edge),
            "coordinated_family": True,
        },
        "limitations": list(register.get("notes") or [])
        + [
            "Fixture metrics are synthetic and must not be cited as measured bake-off results.",
            "This report never selects a model. The choice is in the register's selection.",
        ],
    }
    payload["configuration_digest"] = f"sha256:{canonical_digest(payload)}"
    return payload
