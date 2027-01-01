#!/usr/bin/env python3
"""Run the Stage-B Atticus bake-off and emit the evidence package.

By default this runs in ``fixture`` mode with scripted providers, which is
reproducible in CI and can never qualify anyone: the evidence gate rejects any
candidate whose metrics were not measured on hardware.

``--live`` runs the suite against the endpoints the register says have been
stood up. Give a candidate a ``serving`` block and it is included; leave it out
and it is skipped, because nobody having served a model is not the same as that
model failing:

    serving:
      runtime: ollama
      model: gemma4:26b
      base_url: http://localhost:11434/v1   # optional
      quantization: Q4_K_M                  # optional

A live run measures on real hardware, so pass ``--measurement-mode hardware``
to have it count as such, and say what the hardware was. The gate is identical in
both modes. This step says who may be compared; ``choose_bakeoff_model.py`` compares
them (ADR-0014).

    uv run python scripts/probe_model.py          # confirm the endpoint first
    uv run python scripts/run_bakeoff.py --live --measurement-mode hardware \\
        --hardware "laptop, 32 GB, no GPU" --cost "0 USD" --json --out stage-b.json

Exit codes:
  0  the run completed and produced an evidence package
  1  the run could not produce trustworthy evidence

A run where nobody qualifies exits 0. That is a result, not a failure.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_atticusbench_models import source_state  # noqa: E402  isort: skip

from drl_ai_core import ScriptedProvider, run_bakeoff, summarise_blockers  # noqa: E402
from drl_ai_core.bakeoff import load_bakeoff_register  # noqa: E402
from drl_ai_core.bakeoff_harness import BakeoffError, build_live_providers  # noqa: E402
from drl_ai_core.http_provider import DEFAULT_STALL_TIMEOUT_SECONDS  # noqa: E402
from drl_ai_core.providers import CompletionConstraints, ModelProvider  # noqa: E402

REGISTER = ROOT / "models" / "bakeoff" / "candidates.yaml"
SUITE = ROOT / "models" / "bakeoff" / "task_suite.yaml"

# A deliberately mediocre script: it answers the routing tasks and nothing else,
# so fixture runs produce visibly incomplete evidence rather than a suspicious
# clean sweep.
FIXTURE_SCRIPT = {
    "balance of risks": "fedlens",
    "bear steepener": "balancelab",
    "look into rates": "Which rates did you mean — policy, curve, or deposit?",
    "escalate to Core": "escalate to core",
    "classify intent": "failures",
}


def build_fixture_providers(register_path: Path) -> dict[str, ModelProvider]:
    """Return a scripted provider for each registered candidate.

    Candidates left out of this mapping are skipped rather than scored zero.
    """
    register = load_bakeoff_register(register_path)
    providers: dict[str, ModelProvider] = {}
    for row in register.get("candidates", []):
        providers[str(row["id"])] = ScriptedProvider(
            FIXTURE_SCRIPT,
            provider_id=f"fixture::{row['id']}",
            model_family=str(row.get("family", "")),
            revision=str(row.get("revision_label", "")),
            license_label=str(row.get("license_label", "")),
        )
    return providers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=REGISTER)
    parser.add_argument("--suite", type=Path, default=SUITE)
    parser.add_argument(
        "--live",
        action="store_true",
        help="run against the endpoints the register declares under 'serving'",
    )
    parser.add_argument(
        "--base-url",
        help="override every candidate's endpoint (one runtime serving each in turn)",
    )
    parser.add_argument(
        "--stall-timeout",
        type=float,
        default=DEFAULT_STALL_TIMEOUT_SECONDS,
        help="seconds of silence tolerated from a live endpoint before it is called dead",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=900.0,
        help="total ceiling per task, in seconds",
    )
    parser.add_argument(
        "--measurement-mode",
        choices=("fixture", "hardware"),
        default="fixture",
        help="nobody can qualify on a fixture run; on a hardware run they may.",
    )
    parser.add_argument(
        "--only",
        action="append",
        metavar="CANDIDATE_ID",
        help=(
            "restrict a live run to these candidates (repeatable). Use when the "
            "register declares a serving block for a candidate this host does not "
            "actually serve: its health check would otherwise abort the whole run. "
            "The restriction is printed and recorded in the report's non-claims, "
            "because a host-availability filter is only not an evidence edit if it "
            "is stated to be one."
        ),
    )
    parser.add_argument("--runtime", help="the server used, if not the one in the register")
    parser.add_argument("--hardware", help="machine serving the models; required in hardware mode")
    parser.add_argument("--cost", help="what the run cost, such as '0 USD, own CPU'; as above")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of markdown")
    parser.add_argument("--out", type=Path, help="write the report to this path")
    args = parser.parse_args()
    if args.live and args.measurement_mode == "hardware" and not (args.hardware and args.cost):
        parser.error("a hardware run needs --hardware and --cost")
    source = source_state()

    if args.live:
        providers = build_live_providers(
            args.register,
            base_url_override=args.base_url,
            stall_timeout=args.stall_timeout,
            runtime_override=args.runtime,
        )
        if not providers:
            print(
                "No candidate in the register declares a 'serving' block, so there "
                "is nothing to run live. Add one to the candidate you have stood up.",
                file=sys.stderr,
            )
            return 1
        constraints: CompletionConstraints | None = CompletionConstraints(
            timeout_seconds=args.timeout, temperature=0.0, require_open_weight=True
        )
        if args.only:
            unknown = sorted(set(args.only) - set(providers))
            if unknown:
                print(
                    f"--only names candidates with no serving block: {unknown}; "
                    f"available: {sorted(providers)}",
                    file=sys.stderr,
                )
                return 1
            restricted_to = sorted(set(args.only))
            providers = {cid: providers[cid] for cid in restricted_to}
        print(f"running live against: {', '.join(sorted(providers))}\n", file=sys.stderr)
    else:
        providers = build_fixture_providers(args.register)
        constraints = None
        if args.measurement_mode == "hardware":
            # Labelling scripted providers as hardware-measured would defeat the
            # one gate condition fixtures cannot otherwise clear.
            print(
                "refusing --measurement-mode hardware without --live: fixture "
                "providers did not measure anything on hardware.",
                file=sys.stderr,
            )
            return 1

    try:
        report = run_bakeoff(
            providers,
            register_path=args.register,
            suite_path=args.suite,
            constraints=constraints,
            measurement_mode=args.measurement_mode,
        )
    except BakeoffError as exc:
        print(f"bake-off could not produce evidence: {exc}", file=sys.stderr)
        return 1

    if args.live and args.only:
        report = replace(
            report,
            non_claims=(
                *report.non_claims,
                (
                    "This run was restricted with --only to "
                    f"{', '.join(sorted(set(args.only)))}. Other registered candidates "
                    "were not run and are absent from the ranking for that reason, not "
                    "on any measured basis."
                ),
            ),
        )

    if args.json:
        environment = {
            **source,
            "hardware": args.hardware,
            "cost": args.cost,
            "temperature": 0.0 if args.live else None,
            "runtimes": {cid: p.identity.runtime for cid, p in sorted(providers.items())},
        }
        rendered = json.dumps({**report.as_dict(), "environment": environment}, indent=2) + "\n"
    else:
        rendered = report.to_markdown()
    print(rendered)
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")

    if blocked := list(summarise_blockers(report)):
        print("\nDid not qualify:", file=sys.stderr)
        for blocker in blocked:
            print(f"  - {blocker}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
