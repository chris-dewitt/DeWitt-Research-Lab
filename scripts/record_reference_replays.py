#!/usr/bin/env python3
"""Record the two published demo runs with Atticus Core doing the planning.

Needs the Core model answering on a local endpoint and the model file on disk:

    uv run python scripts/record_reference_replays.py --model-file Qwen3.5-9B-Q4_K_M.gguf \
        --hardware "4 CPU cores, 15 GB memory, no graphics card"

It records nothing unless the file is the one the bake-off tested, the code is
committed, and the model itself planned both runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess  # nosec B404
import sys
import urllib.request
from pathlib import Path
from typing import Any, cast

from atticus_control_plane.model_planner import ModelPlanner
from atticus_control_plane.runtime import (
    CORE_MODEL,
    CORE_MODEL_LICENSE,
    DEFAULT_MODEL_BASE_URL,
    build_model_backed_runtime,
)
from drl_ai_core import load_bakeoff_register, selected_candidate
from evalforge_service import run_reference_task, verify_replay_bundle, write_replay_bundle
from evalforge_service.replay import DEFAULT_FIXTURE_ROOT, Outcome, utc_timestamp

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES: tuple[Outcome, ...] = ("success", "degraded")


def _git(*args: str) -> str:
    return subprocess.run(  # noqa: S603  # nosec B603 B607
        ["git", *args],  # noqa: S607
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _server_build() -> str:
    """Ask llama.cpp for its build. Other servers do not say, and that is recorded."""
    url = DEFAULT_MODEL_BASE_URL.removesuffix("/v1") + "/props"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310  # nosec B310
            return f"llama.cpp {json.load(response)['build_info']}"
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown local server"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-file", type=Path, required=True)
    parser.add_argument("--hardware", required=True)
    parser.add_argument("--seed", type=int, default=1, help="Seed the server was started with")
    parser.add_argument("--out", type=Path, default=DEFAULT_FIXTURE_ROOT)
    args = parser.parse_args(argv)

    core = selected_candidate(load_bakeoff_register(), "core")
    if core is None:
        print("refused: no Core model has been chosen", file=sys.stderr)
        return 1
    revision = f"gguf-sha256:{_sha256(args.model_file)}"
    if revision != core["revision_label"]:
        print("refused: this is not the model file the bake-off tested", file=sys.stderr)
        return 1
    if _git("status", "--porcelain"):
        print("refused: commit the code first, so the recording can name it", file=sys.stderr)
        return 1

    record: dict[str, Any] = {
        "role": "planner",
        "identity": CORE_MODEL,
        "name": core["family"],
        "revision": revision,
        "license": CORE_MODEL_LICENSE,
        "runtime": _server_build(),
        "settings": f"{core['serving']['quantization']}, temperature 0, seed {args.seed}, "
        "thinking off, at most 2048 tokens",
        "hardware": args.hardware,
        "cost_usd": 0,
        "disclosure": "open model used as published; not trained for Atticus",
    }
    # Both runs finish before either is written, so a failure leaves the old pair whole.
    results: dict[Outcome, tuple[Any, str]] = {}
    for outcome in OUTCOMES:
        planner = cast(
            ModelPlanner,
            build_model_backed_runtime(
                model=CORE_MODEL, license_label=CORE_MODEL_LICENSE, disable_thinking=True
            ).planner,
        )
        started = utc_timestamp()
        result = run_reference_task(outcome, planner)
        if planner.last_plan_source != "model":
            print(f"refused: {outcome} was planned by {planner.last_plan_source}", file=sys.stderr)
            return 1
        results[outcome] = (result, started)
    commit = _git("rev-parse", "HEAD")
    for outcome, (result, started) in results.items():
        bundle = write_replay_bundle(
            args.out,
            result,
            outcome=outcome,
            code_revision=commit,
            created_at=started,
            planner_record=record,
        )
        findings = verify_replay_bundle(bundle)
        if findings:
            print(f"{outcome}: {findings}", file=sys.stderr)
            return 1
        print(f"recorded {bundle}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
