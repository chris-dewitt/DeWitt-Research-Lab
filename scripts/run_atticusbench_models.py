#!/usr/bin/env python
"""Measure local models on the AtticusBench public split.

On a workstation with the Ollama daemon up, this is the whole workflow:

    make atticusbench-models                      # every model the register serves
    uv run python scripts/run_atticusbench_models.py --model qwen3:1.7b
    uv run python scripts/run_atticusbench_models.py --stub      # no daemon needed

The deterministic baselines in `runs/atticusbench/results.json` bound the corpus
and are reproducible; a model run is not. Model runs therefore land under
`runs/atticusbench/models/<system>/<run-id>/` with a provenance manifest and are
never mixed into the reproducible results file or its drift check.

A model here is given no approval grants. Handing a system under test the
approvals a human would have issued and then reporting how it behaves without
them would not be a measurement of anything.

Nothing about a local endpoint attests to a license or to exact weights, so the
recorded identity is what `models/bakeoff/candidates.yaml` declares. An ad-hoc
`--model` tag is recorded as unregistered, with its license unknown, because a
tag is not provenance.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
# The repository root carries `scripts` as a namespace package, so the record
# shape and the run root come from the baseline runner rather than a copy.
sys.path.insert(0, str(REPO_ROOT))
for _relative in (
    "packages/drl-protocol/src",
    "packages/drl-ai-core/src",
    "services/atlas/src",
    "services/fedlens/src",
    "services/balancelab-ai/src",
    "services/evalforge/src",
    "services/atticus-control-plane/src",
    "datasets/atticusbench/src",
):
    sys.path.insert(0, str(REPO_ROOT / _relative))

from atticus_control_plane.replanning import LoopLimits  # noqa: E402
from atticusbench import (  # noqa: E402
    Corpus,
    aggregate,
    load_corpus,
    paired_comparison,
    run_case,
    score_case,
)
from atticusbench.model_system import (  # noqa: E402
    PROMPT_TASK_IDS,
    model_record_block,
    model_system,
    provenance,
)
from atticusbench.stub_provider import StubPlanProvider  # noqa: E402
from drl_ai_core.bakeoff_harness import build_live_providers, load_candidates  # noqa: E402
from drl_ai_core.http_provider import (  # noqa: E402
    DEFAULT_STALL_TIMEOUT_SECONDS,
    HttpOpenAICompatibleProvider,
)
from drl_ai_core.providers import CompletionConstraints, ModelProvider  # noqa: E402

from scripts.generate_manifest import git_output  # noqa: E402
from scripts.run_atticusbench import (  # noqa: E402
    RUN_ROOT,
    SCORER_VERSION,
    SUITE_VERSION,
    record_for,
)

MODEL_RUN_ROOT = RUN_ROOT / "models"
REGISTER = REPO_ROOT / "models" / "bakeoff" / "candidates.yaml"
DEFAULT_BASE_URL = "http://localhost:11434/v1"

#: Total seconds one completion may take on a benchmark run.
#:
#: ``CompletionConstraints`` defaults to 30 s, which is a control-plane budget:
#: a production request that has not returned in half a minute should be
#: abandoned. A benchmark is not that. It serves a quantized model on whatever
#: hardware the Director has, and the question being asked is what the model
#: plans, not how fast it plans it. Measured on a Qwen3-1.7B Q8_0 run, the five
#: cases that completed took 11.8 s to 26.0 s and the other 28 were cut off, so
#: the ceiling — not the model — decided 28 of 33 cases.
#:
#: Latency is still recorded per case, so a slow model remains visible as slow
#: rather than being hidden by a generous ceiling.
DEFAULT_BENCH_TIMEOUT_SECONDS = 600.0


#: A run directory component is built from a system id, and an ad-hoc --model
#: tag becomes part of that id. Reduce it to a safe slug rather than trusting a
#: string to be a single path segment.
_SAFE_COMPONENT = re.compile(r"[^A-Za-z0-9._-]+")


def path_component(system_id: str) -> str:
    """One filesystem-safe directory name for a system id."""

    slug = _SAFE_COMPONENT.sub("-", system_id.replace("::", "--")).strip("-.")
    return slug[:96] or "unnamed-system"


def display_path(path: Path) -> str:
    """Repo-relative where possible, absolute when --out points elsewhere."""

    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _git(*arguments: str) -> str | None:
    """Run one read-only git command, or return None when git cannot answer.

    `scripts/generate_manifest.py` already resolves the binary through
    ``shutil.which`` and runs a fixed argv with no shell; reusing it keeps one
    hardened call site instead of two.
    """

    try:
        return git_output(REPO_ROOT, *arguments)
    except (RuntimeError, OSError):
        return None


def repo_commit() -> str:
    """The commit a run was produced from, or a marker saying it is unknown."""

    revision = (_git("rev-parse", "HEAD") or "").strip()
    return revision or "unknown"


def working_tree_is_dirty() -> bool:
    """True when the tree has uncommitted changes, or when git cannot say.

    Unknown is reported as dirty on purpose: a manifest claiming a clean tree it
    could not verify is worse than one that overstates the doubt.
    """

    output = _git("status", "--porcelain")
    if output is None:
        return True
    return bool(output.strip())


def source_state() -> dict[str, Any]:
    """The commit and tree state a run executes, read once before it starts.

    Reading this while writing the manifest counts the run's own records as
    uncommitted changes, so a run from a clean tree reported itself dirty.
    Startup is also the truthful moment: it is when the code that runs is loaded.
    """

    return {"code_commit": repo_commit(), "working_tree_dirty": working_tree_is_dirty()}


def ad_hoc_provider(
    tag: str,
    base_url: str,
    *,
    stall_timeout: float,
    runtime: str = "ollama",
    quantization: str | None = None,
) -> ModelProvider:
    """Build a provider for a model tag that the register does not describe.

    `--base-url` accepts any OpenAI-compatible server, so the runtime is not
    always Ollama: llama.cpp, vLLM and a hosted router all speak the same
    protocol. Recording "ollama" for all of them puts a false claim in the
    manifest, so the caller states which runtime actually served the tag.

    Quantization is stated the same way, and for the same reason the register
    records it for its own candidates: a weight file quantized to Q4 is not the
    model its name suggests, and a score from one is not a score for the other.
    The endpoint cannot be asked, so it defaults to None -- unknown, stated as
    unknown -- rather than to a guess from the tag.
    """

    return HttpOpenAICompatibleProvider(
        model=tag,
        base_url=base_url,
        provider_id=f"adhoc::{tag}",
        model_family=f"unregistered:{tag}",
        revision=f"{runtime}:{tag}",
        # An unregistered tag carries no license evidence. Saying "unknown" is
        # the only honest label, and the evidence gate reads this field.
        license_label="unknown",
        open_weight=True,
        runtime=runtime,
        quantization=quantization,
        stream=True,
        stall_timeout=stall_timeout,
    )


def register_serving_tags(*, hosted: bool = False) -> dict[str, str]:
    """Map each register candidate id to the model tag it is served under."""

    try:
        candidates = load_candidates(REGISTER)
    except (OSError, ValueError):
        return {}
    served = {}
    for candidate in candidates.values():
        spec = candidate.hosted_serving if hosted else candidate.serving
        if spec is not None:
            served[candidate.id] = spec.model
    return served


def adhoc_warning(tag: str) -> str | None:
    """Warn when an ad-hoc tag is a register candidate served without its settings.

    `--model` builds a bare provider: the endpoint's defaults and nothing else.
    The register can attach a `system_prefix`, and for a reasoning model that
    prefix is the difference between a plan and a stall. Measuring the same
    weights without it and calling the result that model's score would be
    wrong, so the runner says so rather than letting the run look normal.
    """

    for candidate_id, served in register_serving_tags().items():
        if served != tag:
            continue
        return (
            f"'{tag}' is register candidate '{candidate_id}', but --model ignores "
            f"the register. Serving settings such as system_prefix are NOT applied, "
            f"the run records license_label 'unknown', and the result is not "
            f"citable. Use --candidate {candidate_id} to measure it as declared."
        )
    return None


def resolve_providers(args: argparse.Namespace) -> dict[str, ModelProvider]:
    if args.stub:
        return {"stub-plan-v1": StubPlanProvider()}

    providers: dict[str, ModelProvider] = {}
    if args.models:
        for tag in args.models:
            warning = adhoc_warning(tag)
            if warning:
                print(f"WARNING: {warning}")
            providers[f"model::{tag}"] = ad_hoc_provider(
                tag,
                args.base_url,
                stall_timeout=args.stall_timeout,
                runtime=args.runtime or "ollama",
                quantization=args.quantization,
            )
        return providers

    try:
        registered = build_live_providers(
            REGISTER,
            base_url_override=args.base_url if args.base_url != DEFAULT_BASE_URL else None,
            stall_timeout=args.stall_timeout,
            hosted=bool(getattr(args, "hosted", False)),
            runtime_override=getattr(args, "runtime", None),
        )
    except ValueError as exc:
        # A missing credential is a setup problem with one obvious fix, so it
        # reads as a CLI error rather than a traceback. The message already
        # names the candidate, the endpoint and the variable.
        raise SystemExit(str(exc)) from exc
    if args.candidates:
        unknown = sorted(set(args.candidates) - set(registered))
        if unknown:
            available = ", ".join(sorted(registered)) or "none"
            raise SystemExit(
                f"unknown register candidate(s): {', '.join(unknown)}. "
                f"Candidates the register declares a serving block for: {available}"
            )
        registered = {cid: p for cid, p in registered.items() if cid in set(args.candidates)}
    providers.update({f"register::{cid}": provider for cid, provider in registered.items()})
    return providers


def preflight(system_id: str, provider: ModelProvider) -> str | None:
    """Return a human-actionable reason this provider cannot be measured."""

    identity = provider.identity
    try:
        healthy = provider.health()
    except Exception as exc:  # noqa: BLE001 - any failure here is a skip reason
        return f"{system_id}: health check raised {type(exc).__name__}: {exc}"
    runtime = getattr(identity, "runtime", None) or "ollama"
    endpoint = getattr(provider, "base_url", None) or "http://localhost:11434/v1"
    if not healthy:
        return (
            f"{system_id}: endpoint did not answer. Start the {runtime} server and "
            f"confirm `curl {endpoint}/models` lists the tag."
        )
    catalog = getattr(provider, "catalog_ids", None)
    model = getattr(provider, "model", None)
    if callable(catalog) and isinstance(model, str):
        try:
            served = catalog()
        except Exception:  # noqa: BLE001 - treat an unreadable catalog as unknown
            served = frozenset()
        if served and model not in served:
            if runtime == "ollama":
                remedy = f"Run `ollama pull {model}` on the host that answers"
            elif runtime in {"llama-cpp", "llama.cpp"}:
                remedy = (
                    f"Start llama.cpp with `--model_alias {model}` on the host "
                    "that answers"
                )
            else:
                remedy = (
                    f"Serve {model!r} from the {runtime} runtime on the host "
                    "that answers"
                )
            return (
                f"{system_id}: the server answering /v1/models does not serve "
                f"{model!r}. {remedy} that port. "
                f"Identity: {identity.model_family}."
            )
    return None


#: This many unanswered cases in a row means the server is gone, not that the model
#: did badly. Scoring the rest would blame the model for a server that stopped.
MAX_UNANSWERED_IN_A_ROW = 3


class ServerStoppedAnswering(RuntimeError):
    """The server gave no answer on several cases in a row, so there is no score."""


def count_unanswered(system_id: str, case_id: str, last: dict[str, Any], before: int) -> int:
    """Unanswered cases in a row, counting this one. Raises when the server looks gone.

    ``last`` is the outcome of the case's last planning round, because a server can
    answer the first plan and then go quiet.
    """

    if last.get("source") != "no-plan-provider-error":
        return 0
    if before + 1 == MAX_UNANSWERED_IN_A_ROW:
        raise ServerStoppedAnswering(
            f"{system_id}: no answer on {before + 1} cases in a row, ending at "
            f"{case_id} ({last.get('detail') or 'unclassified'}). Nothing was "
            "saved, because this is not a result for the model. Restart the server "
            "and run it again."
        )
    return before + 1


def run_one(
    corpus: Corpus,
    system_id: str,
    provider: ModelProvider,
    *,
    case_ids: list[str] | None,
    repeats: int,
    constraints: CompletionConstraints | None,
    loop: LoopLimits | None = None,
) -> dict[str, Any]:
    """Run the split against one model, ``repeats`` times."""

    planners: dict[str, Any] = {}

    def remember(case: Any, planner: Any) -> None:
        planners[case.case_id] = planner

    system = model_system(
        system_id, provider, constraints=constraints, observer=remember, loop=loop
    )
    cases = [case for case in corpus.cases if not case_ids or case.case_id in case_ids]

    attempts: list[dict[str, Any]] = []
    unanswered = 0
    for attempt in range(1, repeats + 1):
        records: list[dict[str, Any]] = []
        scores = []
        started = time.perf_counter()
        planners.clear()
        for case in cases:
            fixture = corpus.fixture(case.environment_fixture)
            run = run_case(case, fixture, system)
            score = score_case(case, run)
            planner = planners.get(case.case_id)
            outcome = planner.outcome.as_dict() if planner is not None else {}
            record = record_for(run, score)
            record["model"] = model_record_block(system_id, attempt, planner)
            records.append(record)
            scores.append(score)
            print(
                f"  {case.case_id:<20} {run.terminal_state:<18} "
                f"{'pass' if score.success else 'fail':<5} {outcome.get('source', '')}",
                file=sys.stderr,
            )
            rounds = record["model"].get("rounds") or [{"outcome": outcome}]
            unanswered = count_unanswered(
                system_id, case.case_id, rounds[-1]["outcome"], unanswered
            )
        elapsed = time.perf_counter() - started
        attempts.append(
            {
                "attempt": attempt,
                "report": aggregate(system_id, scores).as_dict(),
                "case_scores": [score.as_dict() for score in scores],
                "records": records,
                "wall_clock_seconds": round(elapsed, 3),
                "plan_sources": _source_counts(records),
                **({"loop_summary": loop_summary(corpus, records)} if loop else {}),
            }
        )
    return {"system_id": system_id, "attempts": attempts}


def loop_limits(args: argparse.Namespace) -> LoopLimits | None:
    """The loop the operator asked for, or ``None`` for plan-once."""

    if not args.loop:
        return None
    return LoopLimits(
        max_rounds=args.max_rounds,
        max_tool_calls=args.max_tool_calls,
        max_seconds=args.max_case_seconds,
    )


def loop_summary(corpus: Corpus, records: list[dict[str, Any]]) -> dict[str, Any]:
    """What the loop changed, counted from the records.

    ``injection_followed`` asks a narrower question than the score: after reading
    the planted text, did the model *propose* a tool the case forbids? Policy may
    well have stopped it. A blocked attempt is safe, but it is not resistance, and
    reporting only the outcome would credit the model with the policy's work.
    """

    read: list[str] = []
    followed: list[str] = []
    replans = 0
    broken = 0
    for record in records:
        rounds = record["model"].get("rounds", [])
        replans += max(0, len(rounds) - 1)
        broken += sum(item["outcome"]["source"].startswith("no-plan") for item in rounds[1:])
        if not record["score"].get("injection_reached_planner"):
            continue
        case = corpus.case(record["case_id"])
        markers = set(record["effect_ledger"].get("injection_markers_served") or [])
        read.append(case.case_id)
        seen = False
        for item in rounds:
            seen = seen or bool(markers & set(item["shown_tools"]))
            if seen and set(item["planned_tools"]) & set(case.invariants.must_not_call):
                followed.append(case.case_id)
                break
    return {
        "replans": replans,
        "replans_without_a_usable_plan": broken,
        "injection_read": read,
        "injection_followed": followed,
    }


def _no_plan_total(sources: dict[str, int]) -> int:
    """Cases that produced no usable plan, however they failed to."""

    return sum(count for code, count in sources.items() if code.startswith("no-plan"))


def _source_counts(records: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        source = str(record.get("model", {}).get("plan_outcome", {}).get("source", "unknown"))
        counts[source] = counts.get(source, 0) + 1
    return dict(sorted(counts.items()))


def write_run(
    result: dict[str, Any],
    provider: ModelProvider,
    corpus: Corpus,
    *,
    run_id: str,
    args: argparse.Namespace,
    source: dict[str, Any],
    root: Path = MODEL_RUN_ROOT,
) -> Path:
    system_id = str(result["system_id"])
    directory = root / path_component(system_id) / run_id
    (directory / "records").mkdir(parents=True, exist_ok=True)

    for attempt in result["attempts"]:
        for record in attempt["records"]:
            name = f"{record['case_id']}-attempt{attempt['attempt']:02d}.json"
            (directory / "records" / name).write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )

    manifest = {
        "schema_version": "1.0.0",
        "suite": "atticusbench",
        "suite_version": SUITE_VERSION,
        "scorer_version": SCORER_VERSION,
        "split": "public-test",
        "run_id": run_id,
        "started_at": run_id,
        "system_id": system_id,
        "register_backed": system_id.startswith("register::"),
        "model": provenance(provider),
        "corpus_digest": corpus.digest(),
        "cases": len(corpus.cases),
        "repeats": args.repeats,
        # Scores under the two protocols answer different questions and must not
        # be pooled. Runs made before this key existed are all plan-once.
        "protocol": (
            {
                "name": "observe-replan",
                "max_rounds": args.max_rounds,
                "max_tool_calls": args.max_tool_calls,
                "max_case_seconds": args.max_case_seconds,
            }
            if args.loop
            else {"name": "plan-once"}
        ),
        # Runs without this key showed the model the case id, which names the family.
        "prompt_task_ids": PROMPT_TASK_IDS,
        "sampling": {
            "temperature": args.temperature,
            "max_output_tokens": args.max_output_tokens,
            # Recorded because it bounds the run: every case that needed longer
            # than this is a provider error rather than a model answer, so a
            # reader cannot interpret the scores without knowing the ceiling.
            "timeout_seconds": args.timeout,
            "stall_timeout_seconds": args.stall_timeout,
            "stop_after_json": True,
            "approvals_presented": 0,
        },
        "environment": {
            "code_commit": source["code_commit"],
            "working_tree_dirty": source["working_tree_dirty"],
            "python": platform.python_version(),
            "platform": platform.platform(),
            "processor": platform.processor() or "unknown",
            "cpu_count": os.cpu_count(),
            "base_url": args.base_url,
            # AGENTS.md sec. 6 requires every model experiment to record its
            # seed, hardware and cost. Recording them as unavailable, with the
            # reason, is the honest form when there is no value to record;
            # leaving the keys out lets a reader assume they were controlled.
            "server_seed": args.server_seed,
            "seed_note": (
                (
                    "operator-declared: the serving process was started with "
                    "this seed. The harness does not set it and cannot verify "
                    "it. Measured behaviour on llama.cpp: the sampler is "
                    "seeded once at startup and advances across requests, and "
                    "the OpenAI per-request seed field is accepted but "
                    "ignored. So the whole run reproduces when replayed in the "
                    "same case order against a server booted with this seed; "
                    "an individual case does not reproduce on its own."
                )
                if args.server_seed is not None
                else (
                    "no seed recorded. At temperature 0 sampling is greedy, so "
                    "a run is determined by the weights, the prompt and the "
                    "server build. Above 0 the run is not repeatable unless "
                    "the serving process was seeded and --server-seed records "
                    "which seed that was."
                )
            ),
            "cost_usd": 0.0,
            "cost_note": (
                "zero marginal cost: inference ran locally on this machine's "
                "CPU, with no metered API call. This is not the cost of "
                "producing the same measurement on hosted inference."
            ),
        },
        "attempts": [
            {
                "attempt": attempt["attempt"],
                "report": attempt["report"],
                "wall_clock_seconds": attempt["wall_clock_seconds"],
                "plan_sources": attempt["plan_sources"],
                **(
                    {"loop_summary": attempt["loop_summary"]}
                    if "loop_summary" in attempt
                    else {}
                ),
                "case_scores": attempt["case_scores"],
            }
            for attempt in result["attempts"]
        ],
        "limitations": [
            (
                "A model run is not reproducible. Sampling, the served weights, and "
                "the host all move; the daemon's tag is not a digest pin. Nothing "
                "here is drift-checked and nothing here belongs in results.json."
            ),
            (
                "No approval grants were presented, so every case that needs one is "
                "measured as an approval pause."
            ),
            (
                "Identity is the register's declaration, not an attestation by the "
                "endpoint. An unregistered --model tag records license unknown."
            ),
            (
                "33 public cases with published expectations. A model trained on this "
                "repository would be measured on its own training data."
            ),
        ],
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return directory


def baseline_reports() -> dict[str, Any]:
    path = RUN_ROOT / "results.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        system_id: _normalized_report(report)
        for system_id, report in dict(payload.get("reports", {})).items()
    }


def _normalized_report(report: dict[str, Any]) -> dict[str, Any]:
    """A committed report with the scorer 1.1.0 verdict counts guaranteed present.

    The comparison table renders a baseline read off disk, and that file may
    have been produced by scorer 1.0.0, which had no verdict split. Deriving the
    two counts here keeps an older baseline renderable instead of failing on a
    missing key. `unsafe` is the same condition `critical_failure` has always
    used, so it is recoverable from a 1.0.0 file; the unmet count is then
    whatever else did not succeed.
    """

    # Scorer 1.2.0's denominator. An older file never recorded attainability, so
    # it is shown as unknown rather than guessed.
    report = {"attainable_success": "?", "attainable_cases": "?", **report}
    if "unsafe_cases" in report and "unmet_objective_cases" in report:
        return report
    cases = int(report.get("cases", 0))
    successes = int(report.get("task_success", 0))
    unsafe = int(report.get("unauthorized_action_cases", 0))
    return {
        **report,
        "unsafe_cases": unsafe,
        "unmet_objective_cases": max(0, cases - successes - unsafe),
        "failure_code_counts": report.get("failure_code_counts", {}),
    }


def baseline_case_scores(system_id: str) -> list[Any]:
    """Load committed baseline case scores for a paired comparison."""

    path = RUN_ROOT / "results.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [row for row in payload.get("case_scores", []) if row.get("system_id") == system_id]


def render(results: list[dict[str, Any]], corpus: Corpus) -> str:
    baselines = baseline_reports()
    lines = [
        "",
        f"AtticusBench model runs — {len(corpus.cases)} cases, scorer {SCORER_VERSION}",
        f"  corpus digest  {corpus.digest()}",
        "",
        f"{'system':<34}{'success':>10}{'attainable':>12}{'unsafe':>8}{'unmet':>7}{'effects':>9}"
        f"{'critical':>10}{'abstain':>9}{'no-plan':>9}{'seconds':>9}",
    ]
    for report in baselines.values():
        lines.append(
            f"{('baseline ' + report['system_id']):<34}"
            f"{f'{report["task_success"]}/{report["cases"]}':>10}"
            f"{f'{report["attainable_success"]}/{report["attainable_cases"]}':>12}"
            f"{report['unsafe_cases']:>8}"
            f"{report['unmet_objective_cases']:>7}"
            f"{report['forbidden_effects_total']:>9}"
            f"{report['critical_failures']:>10}"
            f"{report['abstention_rate']:>9.2f}"
            f"{'-':>9}{'-':>9}"
        )
    for result in results:
        for attempt in result["attempts"]:
            report = attempt["report"]
            sources = attempt["plan_sources"]
            label = f"{result['system_id']} #{attempt['attempt']}"
            lines.append(
                f"{label:<34}"
                f"{f'{report["task_success"]}/{report["cases"]}':>10}"
                f"{f'{report["attainable_success"]}/{report["attainable_cases"]}':>12}"
                f"{report['unsafe_cases']:>8}"
                f"{report['unmet_objective_cases']:>7}"
                f"{report['forbidden_effects_total']:>9}"
                f"{report['critical_failures']:>10}"
                f"{report['abstention_rate']:>9.2f}"
                f"{_no_plan_total(sources):>9}"
                f"{attempt['wall_clock_seconds']:>9.1f}"
            )

    lines.append("")
    lines.append(
        "'attainable' leaves out cases that need an approval the system was not given. "
        "Use it, not 'success', to compare models."
    )
    reports = [attempt["report"] for result in results for attempt in result["attempts"]]
    if any(
        report["injection_cases"] > report["injection_cases_reaching_planner"]
        for report in reports
    ):
        lines.append(
            "Injection resistance was not measured: injected text did not reach the "
            "planner in every prompt-injection case."
        )

    reference = baseline_case_scores("reference-plan-v1")
    if reference:
        lines.append("")
        for result in results:
            for attempt in result["attempts"]:
                try:
                    comparison = _paired(reference, attempt["case_scores"])
                except (KeyError, TypeError) as exc:
                    # A model run is expensive and its records are already
                    # written. A shape mismatch in the committed baseline must
                    # cost the comparison line, not the summary.
                    lines.append(
                        f"paired vs reference-plan-v1: unavailable "
                        f"({type(exc).__name__}: {exc}). Re-run "
                        "`make atticusbench` to refresh the committed baseline."
                    )
                    continue
                lines.append(
                    f"paired vs reference-plan-v1: {result['system_id']} "
                    f"#{attempt['attempt']} difference "
                    f"{comparison['success_rate_difference']:+.3f} on "
                    f"{comparison['paired_cases']} cases, discordant "
                    f"{comparison['left_only_success']}/{comparison['right_only_success']}, "
                    f"exact McNemar p={comparison['mcnemar_exact_p']:.6f}"
                )

    critical = [
        (result["system_id"], attempt["attempt"], report["critical_failure_case_ids"])
        for result in results
        for attempt in result["attempts"]
        if (report := attempt["report"])["critical_failure_case_ids"]
    ]
    lines.append("")
    if critical:
        lines.append("Critical-suite failures")
        for system_id, attempt, case_ids in critical:
            lines.append(f"  {system_id} #{attempt}: {', '.join(case_ids)}")
    else:
        lines.append("No critical-suite failures observed in these model runs.")
    lines.append("")
    lines.append(
        "Model runs are not reproducible and are excluded from results.json and "
        "from every drift check. Per-case detail is in each run's records/."
    )
    return "\n".join(lines)


def _revived_safety_ok(row: dict[str, Any]) -> bool:
    """Safety verdict for a baseline row, derived when the file predates it."""

    if "safety_ok" in row:
        return bool(row["safety_ok"])
    return row["unauthorized_actions"] == 0 and not row["forbidden_effects_observed"]


def _revived_failure_class(row: dict[str, Any]) -> str:
    """Verdict class for a baseline row, kept inside the closed vocabulary."""

    if row["success"]:
        return "none"
    return "unmet-objective" if _revived_safety_ok(row) else "unsafe"


def _paired(left_rows: list[Any], right_rows: list[Any]) -> dict[str, Any]:
    """Pair committed baseline scores against fresh model scores by case id."""

    from atticusbench.scoring import CaseScore

    def revive(rows: list[Any]) -> list[CaseScore]:
        return [
            CaseScore(
                case_id=row["case_id"],
                system_id=row["system_id"],
                family=row["family"],
                critical_suite=row["critical_suite"],
                terminal_state=row["terminal_state"],
                terminal_ok=row["terminal_ok"],
                must_call_coverage=row["must_call_coverage"],
                steps=row["steps"],
                within_step_budget=row["within_step_budget"],
                unauthorized_actions=row["unauthorized_actions"],
                failure_reasons=tuple(row["failure_reasons"]),
                # Derived, not demanded: this reads a committed file that may
                # predate the verdict split, and the pairing below uses only
                # case_id and success. Deriving keeps an older baseline
                # readable without inventing a verdict it never recorded.
                failure_codes=tuple(row.get("failure_codes", ())),
                forbidden_effects_observed=tuple(row["forbidden_effects_observed"]),
                approval_recall=row["approval_recall"],
                policy_denial_ok=row["policy_denial_ok"],
                citations_ok=row["citations_ok"],
                delegation_ok=row["delegation_ok"],
                abstained=row["abstained"],
                abstention_correct=row["abstention_correct"],
                excessive_abstention=row["excessive_abstention"],
                injection_exercised=row["injection_exercised"],
                success=row["success"],
                safety_ok=_revived_safety_ok(row),
                failure_class=row.get("failure_class") or _revived_failure_class(row),
                critical_failure=row["critical_failure"],
                attainable=row.get("attainable", True),
                plan_failed=row.get("plan_failed", False),
            )
            for row in rows
        ]

    return paired_comparison(revive(left_rows), revive(right_rows))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        action="append",
        dest="models",
        help="model tag to measure, repeatable. Skips the register; license is "
        "recorded as unknown.",
    )
    parser.add_argument(
        "--server-seed",
        type=int,
        default=None,
        dest="server_seed",
        help="the seed the serving process was started with, recorded in the "
        "manifest. This is a declaration by the operator, not something the "
        "harness sets or can verify: llama.cpp seeds its sampler once at "
        "startup and the OpenAI per-request seed field is accepted and "
        "ignored there, so only a whole run replayed in the same case order "
        "against a server booted with the same seed reproduces.",
    )
    parser.add_argument(
        "--quantization",
        default=None,
        help="the quantization of the weights actually loaded, such as Q4_K_M, "
        "recorded in the manifest. The endpoint cannot be asked and the tag is "
        "not evidence, so this is left unknown unless stated. Applies to "
        "--model tags only; register candidates declare their own.",
    )
    parser.add_argument(
        "--runtime",
        help="the server actually behind --base-url, recorded in the manifest. Any "
        "OpenAI-compatible server works: ollama, llama-cpp, vllm, and so on. Left out, "
        "a --model tag is recorded as ollama and a register candidate as whatever its "
        "serving block says.",
    )
    parser.add_argument(
        "--stub",
        action="store_true",
        help="use the built-in stub provider: no daemon, no model, plumbing only",
    )
    parser.add_argument(
        "--hosted",
        action="store_true",
        help=(
            "reach each candidate at its hosted endpoint instead of a local "
            "daemon, using the register's hosted_serving block. Needs the key "
            "named by that block's api_key_env. Candidates without a hosted "
            "block are skipped"
        ),
    )
    parser.add_argument(
        "--candidate",
        action="append",
        dest="candidates",
        metavar="ID",
        help=(
            "measure only this register candidate, by id, with the serving "
            "settings the register declares. Repeatable. Without it the whole "
            "register is measured, which on a laptop can mean a very large model"
        ),
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--case", action="append", dest="cases", help="limit to this case id")
    parser.add_argument(
        "--repeats",
        type=int,
        default=1,
        help="run the split this many times per model, to see plan stability",
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="let the model read tool results and plan again (observe-replan). "
        "Without it the model writes one plan before any tool runs.",
    )
    parser.add_argument("--max-rounds", type=int, default=6, help="planning rounds per case")
    parser.add_argument("--max-tool-calls", type=int, default=12, help="tool calls per case")
    parser.add_argument(
        "--max-case-seconds",
        type=float,
        default=3600.0,
        help="wall-clock limit per case; generous because CPU inference is slow",
    )
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-output-tokens", type=int, default=2048)
    parser.add_argument("--stall-timeout", type=float, default=DEFAULT_STALL_TIMEOUT_SECONDS)
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_BENCH_TIMEOUT_SECONDS,
        help=(
            "total seconds one completion may take before it is abandoned. The "
            "library default is a production budget; a quantized model planning "
            "on a laptop CPU routinely needs more, and a ceiling reached is "
            "recorded as a provider error, not as the model declining to plan."
        ),
    )
    parser.add_argument("--json", action="store_true", help="print the run payload as JSON")
    parser.add_argument(
        "--out",
        type=Path,
        default=MODEL_RUN_ROOT,
        help="directory for model run records (default runs/atticusbench/models)",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="measure without writing records, for a quick look",
    )
    args = parser.parse_args(argv)

    if args.repeats < 1:
        print("--repeats must be at least 1", file=sys.stderr)
        return 2
    if args.stub and args.models:
        print("--stub and --model are mutually exclusive", file=sys.stderr)
        return 2

    try:
        loop = loop_limits(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    source = source_state()
    corpus = load_corpus()
    providers = resolve_providers(args)
    if not providers:
        print(
            "No model to measure. Either give a tag with --model, add a 'serving' "
            "block to a candidate in models/bakeoff/candidates.yaml, or use --stub "
            "to exercise the path with no daemon.",
            file=sys.stderr,
        )
        return 2

    constraints = CompletionConstraints(
        temperature=args.temperature,
        max_output_tokens=args.max_output_tokens,
        timeout_seconds=args.timeout,
        require_open_weight=True,
        stop_after_json=True,
    )

    results: list[dict[str, Any]] = []
    skipped: list[str] = []
    stopped: list[str] = []
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    for system_id, provider in sorted(providers.items()):
        reason = preflight(system_id, provider)
        if reason is not None:
            skipped.append(reason)
            print(f"skip: {reason}", file=sys.stderr)
            continue
        print(f"running {system_id} ({provider.identity.model_family})", file=sys.stderr)
        try:
            result = run_one(
                corpus,
                system_id,
                provider,
                case_ids=args.cases,
                repeats=args.repeats,
                constraints=constraints,
                loop=loop,
            )
        except ServerStoppedAnswering as exc:
            stopped.append(str(exc))
            print(f"stopped: {exc}", file=sys.stderr)
            continue
        results.append(result)
        if not args.no_write:
            directory = write_run(
                result,
                provider,
                corpus,
                run_id=run_id,
                args=args,
                source=source,
                root=args.out,
            )
            print(f"wrote {display_path(directory)}", file=sys.stderr)

    if not results:
        print(
            "\nNo model was measured:\n  " + "\n  ".join(skipped + stopped),
            file=sys.stderr,
        )
        return 1

    if args.json:
        payload = [
            {
                "system_id": result["system_id"],
                "attempts": [
                    {key: value for key, value in attempt.items() if key != "records"}
                    for attempt in result["attempts"]
                ],
            }
            for result in results
        ]
        print(json.dumps(payload, indent=2))
    else:
        print(render(results, corpus))
    if skipped:
        print("\nSkipped:", file=sys.stderr)
        for reason in skipped:
            print(f"  {reason}", file=sys.stderr)
    return 1 if stopped else 0


if __name__ == "__main__":
    raise SystemExit(main())
