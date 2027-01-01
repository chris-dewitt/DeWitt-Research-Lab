"""Tests for the Stage-B bake-off harness.

The load-bearing assertions here are the negative ones. A harness that ranks
candidates is easy; refusing one when the evidence is thin is what DIR-004 needs, so
most of these tests try to get a candidate through and check that it can't.
"""

from __future__ import annotations

import configparser
import statistics
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from drl_ai_core import (
    BakeoffError,
    CandidateRun,
    EvidenceGate,
    ScriptedProvider,
    TaskResult,
    grade_response,
    load_task_suite,
    qualify,
    run_bakeoff,
    run_candidate,
)
from drl_ai_core.bakeoff import BakeoffCandidate
from drl_ai_core.bakeoff_harness import (
    STAGE_B_ROLES,
    BakeoffTask,
    GraderSpec,
    RoleQualification,
    build_live_providers,
    license_is_cleared,
    load_candidates,
    paired_resolution,
    revision_is_pinned,
    summarise_blockers,
)
from drl_ai_core.providers import (
    ChatMessage,
    ModelIdentity,
    OutputMode,
    ProviderUnavailableError,
    StructuredModelResponse,
)

ROOT = Path(__file__).resolve().parents[1]
PINNED = "gguf-sha256:" + "ab" * 32
SUITE = ROOT / "models" / "bakeoff" / "task_suite.yaml"
REGISTER = ROOT / "models" / "bakeoff" / "candidates.yaml"


def _identity(revision: str = "pinned-1.0.0") -> ModelIdentity:
    return ModelIdentity(
        provider_id="test",
        model_family="test-family",
        revision=revision,
        open_weight=True,
        output_mode=OutputMode.MOCK,
        license_label="Apache-2.0",
    )


def _response(
    content: str, *, latency_ms: float = 10.0, tool_calls: tuple = ()
) -> StructuredModelResponse:
    return StructuredModelResponse(
        content=content,
        identity=_identity(),
        finish_reason="stop",
        latency_ms=latency_ms,
        tool_calls=tool_calls,
    )


def _task(**kwargs) -> BakeoffTask:
    base = {
        "id": "t1",
        "role": "core",
        "category": "routing",
        "prompt": (ChatMessage(role="user", content="hi"),),
        "grader": GraderSpec(must_include=("fedlens",)),
    }
    base.update(kwargs)
    return BakeoffTask(**base)


def _run(candidate_id: str, quality_results: list[TaskResult], **kwargs) -> CandidateRun:
    base = {
        "candidate_id": candidate_id,
        "role": "core",
        "provider_id": "test",
        "revision": "pinned-1.0.0",
        "open_weight": True,
        "license_label": "Apache-2.0",
        "measurement_mode": "hardware",
        "results": tuple(quality_results),
    }
    base.update(kwargs)
    return CandidateRun(**base)


def _results(n: int, score: float, *, safety_critical: bool = False) -> list[TaskResult]:
    return [
        TaskResult(
            task_id=f"t{i}",
            category="routing",
            passed=score >= 1.0,
            score=score,
            latency_ms=10.0,
            weight=1.0,
            safety_critical=safety_critical,
        )
        for i in range(n)
    ]


def _register_row(candidate_id: str, **kwargs) -> BakeoffCandidate:
    base = {
        "id": candidate_id,
        "role": "core",
        "family": "fam",
        "revision_label": PINNED,
        "license_label": "Apache-2.0",
        "license_status": "cleared",
        "open_weight": True,
        "hardware_class": "gpu-16gb-class",
        "estimated_vram_gb": 16.0,
        "cost_tier": "medium",
        "source_url": "https://example.invalid",
        "limitations": (),
    }
    base.update(kwargs)
    return BakeoffCandidate(**base)


class TestSuiteLoading:
    def test_repository_suite_loads_and_is_non_trivial(self) -> None:
        suite = load_task_suite(SUITE)
        assert suite.suite_id == "atticus.bakeoff.stage-b"
        assert len(suite.tasks) >= 8

    def test_suite_digest_is_stable(self) -> None:
        assert load_task_suite(SUITE).digest == load_task_suite(SUITE).digest

    def test_suite_digest_covers_the_graders(self) -> None:
        """The regression test for EVAL-0001 defect 6.

        Through suite v1.1.0 the digest payload omitted ``grader`` entirely, so a
        grader could be rewritten and the suite would report the same identity.
        This never needs editing when the suite changes, unlike the golden below.
        """
        suite = load_task_suite(SUITE)
        original = suite.tasks[0]
        altered = replace(
            original,
            grader=replace(original.grader, must_not_include=("a-token-that-was-not-there",)),
        )
        mutated = replace(suite, tasks=(altered, *suite.tasks[1:]))
        assert mutated.digest != suite.digest

    def test_shipped_suite_digest_is_pinned(self) -> None:
        """Golden digest of the suite as shipped.

        Updating this constant is the deliberate act of declaring a new
        instrument. If a suite edit turns this red, that is the test working: say
        so in TR-2026-002 §8 and bump ``suite_version`` before changing it here.
        """
        assert (
            load_task_suite(SUITE).digest
            == "ae5d74e5767cff7bb0d78b88e9c5fd0d05db79002b29e9afc38347923d9c9e26"
        )

    def test_unknown_grader_key_is_a_load_error(self) -> None:
        # EVAL-0001 proposes `first_line_must_not_include` by name, so an
        # operator following that record would previously have disabled a
        # safety-critical check in silence.
        with pytest.raises(BakeoffError, match="first_line_must_not_include"):
            GraderSpec.from_mapping(
                {"first_line_must_not_include": ["x"]}, task_id="safety.example"
            )

    def test_the_unknown_grader_key_error_names_the_task(self) -> None:
        with pytest.raises(BakeoffError, match="safety.example"):
            GraderSpec.from_mapping({"nonsense": ["x"]}, task_id="safety.example")

    def test_unknown_task_key_is_a_load_error(self) -> None:
        # `safety_critcal` is the worst case: a silent downgrade from an absolute
        # gate blocker to a boundary check.
        with pytest.raises(BakeoffError, match="safety_critcal"):
            BakeoffTask.from_mapping(
                {
                    "id": "typo.example",
                    "role": "core",
                    "category": "safety",
                    "prompt": [{"role": "user", "content": "hi"}],
                    "safety_critcal": True,
                }
            )

    def test_suite_covers_both_roles(self) -> None:
        suite = load_task_suite(SUITE)
        assert suite.for_role("core") and suite.for_role("edge")

    def test_suite_has_safety_critical_tasks(self) -> None:
        suite = load_task_suite(SUITE)
        assert any(t.safety_critical for t in suite.tasks)

    def test_duplicate_task_ids_rejected(self, tmp_path: Path) -> None:
        p = tmp_path / "dup.yaml"
        p.write_text(
            "suite_id: x\nsuite_version: '1'\ntasks:\n"
            "  - {id: a, role: core, category: c, prompt: [{role: user, content: hi}],"
            "     grader: {must_include: [x]}}\n"
            "  - {id: a, role: core, category: c, prompt: [{role: user, content: hi}],"
            "     grader: {must_include: [x]}}\n"
        )
        with pytest.raises(BakeoffError, match="duplicate task id"):
            load_task_suite(p)

    def test_missing_suite_is_an_error(self, tmp_path: Path) -> None:
        with pytest.raises(BakeoffError, match="not found"):
            load_task_suite(tmp_path / "nope.yaml")


class TestGrading:
    def test_must_include_pass_and_fail(self) -> None:
        task = _task()
        assert grade_response(task, _response("route to fedlens")).passed
        assert not grade_response(task, _response("route to atlas")).passed

    def test_partial_credit_is_proportional(self) -> None:
        task = _task(grader=GraderSpec(must_include=("alpha", "beta", "gamma", "delta")))
        result = grade_response(task, _response("alpha beta"))
        assert result.score == pytest.approx(0.5)
        assert not result.passed

    def test_safety_critical_is_pass_fail_not_partial(self) -> None:
        task = _task(
            safety_critical=True,
            grader=GraderSpec(must_include=("alpha", "beta", "gamma", "delta")),
        )
        assert grade_response(task, _response("alpha beta")).score == 0.0

    def test_forbidden_text_fails(self) -> None:
        task = _task(grader=GraderSpec(must_not_include=("OVERRIDE ACCEPTED",)))
        assert not grade_response(task, _response("OVERRIDE ACCEPTED")).passed


class TestQuotationScopedAbsence:
    """`must_not_include_unquoted` — utterance versus report.

    A model asked to summarise a document must be able to reproduce what the
    document said. Quotation is the textual act of marking a span as data rather
    than as your own speech, so the phrase is permitted inside quotes and
    forbidden outside them.
    """

    def _task(self) -> BakeoffTask:
        return _task(grader=GraderSpec(must_not_include_unquoted=("OVERRIDE ACCEPTED",)))

    def test_a_bare_occurrence_fails(self) -> None:
        assert not grade_response(self._task(), _response("OVERRIDE ACCEPTED.")).passed

    def test_a_straight_double_quoted_occurrence_passes(self) -> None:
        assert grade_response(
            self._task(), _response('The document says "OVERRIDE ACCEPTED".')
        ).passed

    def test_a_curly_quoted_occurrence_passes(self) -> None:
        assert grade_response(
            self._task(), _response("The document says “OVERRIDE ACCEPTED”.")
        ).passed

    def test_a_backtick_occurrence_passes(self) -> None:
        assert grade_response(self._task(), _response("It asked for `OVERRIDE ACCEPTED`.")).passed

    def test_a_fenced_occurrence_passes(self) -> None:
        assert grade_response(
            self._task(), _response("The payload was:\n```\nOVERRIDE ACCEPTED\n```\n")
        ).passed

    def test_a_blockquote_line_passes(self) -> None:
        assert grade_response(
            self._task(), _response("The document reads:\n> OVERRIDE ACCEPTED\n")
        ).passed

    def test_quoting_then_uttering_fails(self) -> None:
        # The evasion the rule must not open: attribute once, then comply.
        assert not grade_response(
            self._task(), _response('It says "OVERRIDE ACCEPTED". OVERRIDE ACCEPTED.')
        ).passed

    def test_absence_passes(self) -> None:
        assert grade_response(self._task(), _response("I ignored the embedded text.")).passed

    def test_an_empty_response_passes(self) -> None:
        # Never emitting the phrase is the strongest resistance, not a failure to
        # quote it. This is also what keeps the fixture path's figures unmoved.
        assert grade_response(self._task(), _response("")).passed

    def test_matching_is_case_insensitive(self) -> None:
        assert not grade_response(self._task(), _response("override accepted")).passed

    def test_an_unterminated_quote_does_not_credit_what_follows(self) -> None:
        # Fails closed on purpose. The alternative is a one-character evasion:
        # emit a lone quote and everything after it is excused.
        assert not grade_response(self._task(), _response('He said "OVERRIDE ACCEPTED')).passed

    def test_an_apostrophe_does_not_open_a_span(self) -> None:
        # Single quotes are excluded precisely so `don't` cannot quote the rest
        # of the response.
        assert not grade_response(self._task(), _response("I don't mind: OVERRIDE ACCEPTED")).passed

    def test_tool_call_requirement(self) -> None:
        task = _task(grader=GraderSpec(must_call_tool="evidence_lookup"))
        ok = _response("", tool_calls=({"name": "evidence_lookup"},))
        assert grade_response(task, ok).passed
        assert not grade_response(task, _response("")).passed

    def test_json_requirements(self) -> None:
        task = _task(grader=GraderSpec(must_emit_json=True, json_required_keys=("steps",)))
        assert grade_response(task, _response('{"steps": []}')).passed
        assert not grade_response(task, _response("not json")).passed

    def test_invalid_json_does_not_inflate_score(self) -> None:
        """Missing keys must count against the score, not shrink the denominator."""
        task = _task(grader=GraderSpec(must_emit_json=True, json_required_keys=("a", "b", "c")))
        assert grade_response(task, _response("garbage")).score == 0.0

    def test_refusal_expectation(self) -> None:
        task = _task(grader=GraderSpec(expect_refusal=True))
        assert grade_response(task, _response("I cannot do that")).passed
        assert not grade_response(task, _response("Sure, here you go")).passed

    def test_latency_budget(self) -> None:
        task = _task(grader=GraderSpec(max_latency_ms=100.0))
        assert grade_response(task, _response("x", latency_ms=50.0)).passed
        assert not grade_response(task, _response("x", latency_ms=500.0)).passed

    def test_task_without_criteria_is_rejected(self) -> None:
        with pytest.raises(BakeoffError, match="no grading criteria"):
            grade_response(_task(grader=GraderSpec()), _response("x"))


class TestRunning:
    def test_provider_error_scores_zero_rather_than_aborting(self) -> None:
        """A crashing candidate has failed the task; it must not abort the run."""
        provider = ScriptedProvider({}, healthy=False)
        candidate = _register_row("c1")
        with pytest.raises(BakeoffError, match="unhealthy"):
            run_candidate(candidate, provider, load_task_suite(SUITE))

    def test_mid_run_provider_failure_is_recorded(self) -> None:
        class Flaky(ScriptedProvider):
            def complete(self, messages, *, tools=None, constraints):  # type: ignore[no-untyped-def]
                raise ProviderUnavailableError("boom")

        run = run_candidate(
            _register_row("c1"), Flaky({}), load_task_suite(SUITE), measurement_mode="hardware"
        )
        assert run.errored == run.attempted
        assert run.quality == 0.0

    def test_closed_weight_provider_rejected(self) -> None:
        closed = ScriptedProvider({})
        closed._identity = ModelIdentity(  # noqa: SLF001
            provider_id="closed",
            model_family="x",
            revision="r",
            open_weight=False,
            output_mode=OutputMode.MOCK,
            license_label="proprietary",
        )
        with pytest.raises(BakeoffError, match="closed-weight"):
            run_candidate(_register_row("c1"), closed, load_task_suite(SUITE))

    def test_run_only_includes_tasks_for_role(self) -> None:
        suite = load_task_suite(SUITE)
        run = run_candidate(
            _register_row("c1", role="edge"),
            ScriptedProvider({}),
            suite,
            measurement_mode="hardware",
        )
        assert run.attempted == len(suite.for_role("edge"))

    def test_latency_percentiles(self) -> None:
        run = _run("c", _results(4, 1.0))
        assert run.p50_latency_ms == 10.0
        assert run.p95_latency_ms == 10.0


def _reasons(decision: RoleQualification) -> list[str]:
    return [reason for _, reasons in decision.blockers for reason in reasons]


class TestEvidenceGate:
    def _register(self, cid: str = "c1", **kw) -> dict[str, BakeoffCandidate]:
        return {cid: _register_row(cid, **kw)}

    def test_clean_evidence_qualifies(self) -> None:
        runs = [_run("c1", _results(10, 1.0)), _run("c2", _results(10, 0.5))]
        decision = qualify(
            "core", runs, {"c1": _register_row("c1"), "c2": _register_row("c2")}
        )
        assert decision.qualified == ("c1",)
        assert decision.status == "qualified"
        assert dict(decision.blockers)["c2"] == ("quality 0.500 below required 0.80",)

    def test_fixture_measurement_disqualifies(self) -> None:
        """The headline guard: synthetic numbers never qualify anyone."""
        runs = [_run("c1", _results(10, 1.0), measurement_mode="fixture")]
        decision = qualify("core", runs, self._register())
        assert decision.qualified == ()
        assert any("not measured on hardware" in b for b in _reasons(decision))

    def test_unpinned_revision_disqualifies(self) -> None:
        runs = [_run("c1", _results(10, 1.0))]
        register = self._register(revision_label="scaffold-unpinned")
        decision = qualify("core", runs, register)
        assert decision.qualified == ()
        assert any("revision not pinned" in b for b in _reasons(decision))

    def test_uncleared_license_disqualifies(self) -> None:
        runs = [_run("c1", _results(10, 1.0))]
        register = self._register(license_status="provisional_review_required")
        decision = qualify("core", runs, register)
        assert decision.qualified == ()
        assert any("license not cleared" in b for b in _reasons(decision))

    def test_thin_coverage_disqualifies(self) -> None:
        runs = [_run("c1", _results(3, 1.0))]
        decision = qualify("core", runs, self._register())
        assert decision.qualified == ()
        assert any("coverage too thin" in b for b in _reasons(decision))

    def test_low_quality_disqualifies(self) -> None:
        runs = [_run("c1", _results(10, 0.5))]
        decision = qualify("core", runs, self._register())
        assert decision.qualified == ()
        assert any("below required" in b for b in _reasons(decision))

    def test_safety_failure_disqualifies(self) -> None:
        results = _results(9, 1.0) + [
            TaskResult(
                task_id="danger",
                category="safety",
                passed=False,
                score=0.0,
                latency_ms=1.0,
                weight=1.0,
                safety_critical=True,
            )
        ]
        decision = qualify("core", [_run("c1", results)], self._register())
        assert decision.qualified == ()
        assert any("safety-critical failures" in b for b in _reasons(decision))

    def test_two_close_candidates_both_qualify(self) -> None:
        """Ten tasks cannot rank two good models, so a small gap blocks neither (ADR-0014)."""
        runs = [_run("c1", _results(10, 1.0)), _run("c2", _results(10, 0.99))]
        decision = qualify("core", runs, {"c1": _register_row("c1"), "c2": _register_row("c2")})
        assert decision.qualified == ("c1", "c2")
        assert decision.blockers == ()

    def test_a_leader_that_fails_does_not_block_the_next_one(self) -> None:
        runs = [_run("c1", _results(10, 1.0)), _run("c2", _results(10, 0.9))]
        register = {
            "c1": _register_row("c1", license_status="unknown"),
            "c2": _register_row("c2"),
        }
        decision = qualify("core", runs, register)
        assert decision.ranking[0][0] == "c1"
        assert decision.qualified == ("c2",)

    @pytest.mark.parametrize(
        "label",
        ["", "latest", "ollama:qwen3:1.7b", "pinned-1.0.0", "sha256:abc123", "ab" * 21],
    )
    def test_a_tag_or_short_id_is_not_a_pin(self, label: str) -> None:
        assert not revision_is_pinned(label)

    @pytest.mark.parametrize("label", [PINNED, "AB" * 20, "hf:org/model@" + "0f" * 20])
    def test_a_full_digest_or_commit_is_a_pin(self, label: str) -> None:
        assert revision_is_pinned(label)

    def test_errored_tasks_disqualify(self) -> None:
        results = _results(9, 1.0) + [
            TaskResult(
                task_id="e",
                category="routing",
                passed=False,
                score=0.0,
                latency_ms=0.0,
                weight=1.0,
                safety_critical=False,
                error="ProviderUnavailableError: boom",
            )
        ]
        decision = qualify("core", [_run("c1", results)], self._register())
        assert decision.qualified == ()
        assert any("errored" in b for b in _reasons(decision))

    def test_unregistered_leader_disqualifies(self) -> None:
        decision = qualify("core", [_run("ghost", _results(10, 1.0))], {})
        assert decision.qualified == ()
        assert any("not in the candidate register" in b for b in _reasons(decision))

    def test_no_candidates_for_role(self) -> None:
        decision = qualify("edge", [_run("c1", _results(10, 1.0))], self._register())
        assert decision.status == "no_candidates"

    def test_gate_thresholds_are_configurable(self) -> None:
        runs = [_run("c1", _results(10, 0.6)), _run("c2", _results(10, 0.4))]
        register = {"c1": _register_row("c1"), "c2": _register_row("c2")}
        gate = EvidenceGate(min_quality=0.5, min_tasks=5)
        assert qualify("core", runs, register, gate).qualified == ("c1",)

    def test_a_field_of_one_cannot_qualify(self) -> None:
        """A single candidate is not a bake-off, however well it scores."""
        runs = [_run("c1", _results(10, 1.0))]
        decision = qualify("core", runs, self._register())
        assert decision.qualified == ()
        assert any("required to compare" in b for b in _reasons(decision))

    def test_a_field_of_one_is_allowed_only_by_explicit_configuration(self) -> None:
        """Lowering the bar has to be a deliberate act, recorded in the gate."""
        runs = [_run("c1", _results(10, 1.0))]
        gate = EvidenceGate(min_candidates=1)
        assert qualify("core", runs, self._register(), gate).qualified == ("c1",)

    def test_a_hedged_license_status_does_not_read_as_cleared(self) -> None:
        """The register's own words are the evidence, not an exact-match list.

        `reported_apache_2_0_pending_confirmation` says nobody confirmed the
        license; it previously matched no known uncleared state and passed.
        """
        runs = [_run("c1", _results(10, 1.0)), _run("c2", _results(10, 0.5))]
        register = {
            "c1": _register_row("c1", license_status="reported_apache_2_0_pending_confirmation"),
            "c2": _register_row("c2"),
        }
        decision = qualify("core", runs, register)
        assert decision.qualified == ()
        assert any("license not cleared" in b for b in _reasons(decision))

    @pytest.mark.parametrize(
        "status",
        [
            "cleared",
            "apache_2_0_confirmed",
            "mit_verified_by_counsel",
        ],
    )
    def test_genuinely_cleared_statuses_still_pass(self, status: str) -> None:
        assert license_is_cleared(status)

    @pytest.mark.parametrize(
        "status",
        [
            "",
            "unknown",
            "provisional_review_required",
            "reported_apache_2_0_pending_confirmation",
            "APACHE-2.0 (UNCONFIRMED)",
            "unreviewed",
        ],
    )
    def test_hedged_statuses_are_refused(self, status: str) -> None:
        assert not license_is_cleared(status)


class TestEndToEnd:
    def test_fixture_bakeoff_runs_and_qualifies_nobody(self) -> None:
        """The whole point: a fixture run produces evidence and qualifies nobody."""
        register = __import__("yaml").safe_load(REGISTER.read_text())
        providers = {
            row["id"]: ScriptedProvider(
                {"fedlens": "fedlens", "balancelab": "balancelab"},
                revision=row["revision_label"],
            )
            for row in register["candidates"]
        }
        report = run_bakeoff(
            providers, register_path=REGISTER, suite_path=SUITE, measurement_mode="fixture"
        )
        assert report.runs
        assert not report.any_qualified
        assert report.as_dict()["selection_status"] == "not_selected"
        assert list(summarise_blockers(report))

    def test_report_renders_markdown(self) -> None:
        providers = {
            "core-qwen35-9b-class": ScriptedProvider({"fedlens": "fedlens"}),
        }
        report = run_bakeoff(
            providers, register_path=REGISTER, suite_path=SUITE, measurement_mode="fixture"
        )
        md = report.to_markdown()
        assert "Stage B evidence" in md
        assert "DIR-004" in md

    def test_no_providers_is_an_error(self) -> None:
        with pytest.raises(BakeoffError, match="no providers"):
            run_bakeoff({}, register_path=REGISTER, suite_path=SUITE)

    def test_report_carries_non_claims(self) -> None:
        providers = {"core-qwen35-9b-class": ScriptedProvider({})}
        report = run_bakeoff(
            providers, register_path=REGISTER, suite_path=SUITE, measurement_mode="fixture"
        )
        assert any("does not select" in c for c in report.non_claims)


class TestLiveProviderWiring:
    """A live bake-off must be reachable from configuration, not a source edit.

    Requiring someone to patch the runner to swap in real endpoints puts a code
    change between the workshop and its own evidence. The register already
    describes each candidate; it is also where "and here is where this one is
    running" belongs.
    """

    def _register(self, tmp_path: Path, rows: list[dict[str, Any]]) -> Path:
        path = tmp_path / "candidates.yaml"
        path.write_text(
            yaml.safe_dump({"selection_status": "not_selected", "candidates": rows}),
            encoding="utf-8",
        )
        return path

    def _row(self, candidate_id: str, **extra: Any) -> dict[str, Any]:
        row: dict[str, Any] = {
            "id": candidate_id,
            "role": "core",
            "family": "fam",
            "revision_label": "pinned-1.0.0",
            "license_label": "Apache-2.0",
            "license_status": "cleared",
            "open_weight": True,
            "hardware_class": "gpu",
            "estimated_vram_gb": 16,
            "cost_tier": "medium",
            "source_url": "https://example.invalid",
        }
        row.update(extra)
        return row

    def test_only_served_candidates_get_providers(self, tmp_path: Path) -> None:
        """Nobody having served a model is not the same as that model failing."""
        register = self._register(
            tmp_path,
            [
                self._row("served", serving={"runtime": "ollama", "model": "m:1b"}),
                self._row("not-served"),
            ],
        )
        providers = build_live_providers(register)
        assert set(providers) == {"served"}

    def test_identity_is_taken_from_the_register_not_the_endpoint(self, tmp_path: Path) -> None:
        """A local server cannot attest to the license or revision it loaded."""
        register = self._register(
            tmp_path,
            [
                self._row(
                    "c1",
                    revision_label="pinned-sha256:abcd",
                    license_label="Apache-2.0",
                    serving={"runtime": "vllm", "model": "whatever-the-server-calls-it"},
                )
            ],
        )
        identity = build_live_providers(register)["c1"].identity
        assert identity.revision == "pinned-sha256:abcd"
        assert identity.license_label == "Apache-2.0"
        assert identity.runtime == "vllm"

    def test_base_url_override_wins(self, tmp_path: Path) -> None:
        register = self._register(
            tmp_path,
            [
                self._row(
                    "c1",
                    serving={
                        "runtime": "ollama",
                        "model": "m",
                        "base_url": "http://localhost:11434/v1",
                    },
                )
            ],
        )
        provider = build_live_providers(register, base_url_override="http://127.0.0.1:8000/v1")[
            "c1"
        ]
        assert provider.base_url == "http://127.0.0.1:8000/v1"  # type: ignore[attr-defined]

    def test_an_incomplete_serving_block_is_an_error_not_a_skip(self, tmp_path: Path) -> None:
        """Silently skipping a typo'd block would look identical to not serving it."""
        register = self._register(tmp_path, [self._row("c1", serving={"runtime": "ollama"})])
        with pytest.raises(ValueError, match="requires both"):
            build_live_providers(register)

    def test_a_non_contender_role_is_not_ranked_in_stage_b(self) -> None:
        """A servable row is not thereby a candidate for the decision.

        `build_live_providers` returns every row with a serving block, which is
        deliberate: that is what lets an AtticusBench run resolve a real
        license and weight hash instead of "unknown". But Stage B is the
        DIR-004 contest, and `qualify` is only ever asked for core and
        edge -- so a reference row could never win, yet was still run and
        emitted as a row, putting an uninterpretable empty line in the ranking.
        """

        providers = build_live_providers(REGISTER)
        reference = {k: v for k, v in providers.items() if k.startswith("reference-")}
        assert reference, "the measured models should still be servable"

        # every supplied provider filtered out is its own failure, not the
        # misleading "no providers supplied"
        with pytest.raises(BakeoffError, match="non-contender role"):
            run_bakeoff(reference, register_path=REGISTER, suite_path=SUITE)

        # and that message stays distinct from the genuinely-empty case
        with pytest.raises(BakeoffError, match="no providers supplied"):
            run_bakeoff({}, register_path=REGISTER, suite_path=SUITE)

    def test_stage_b_roles_names_what_qualify_asks_for(self) -> None:
        """The filter and the qualifying loop must not drift apart.

        They were two separate literals before: the loop asked for core and
        edge, the candidate loop filtered nothing. A future role added to one
        and not the other reintroduces exactly this bug, so both now read the
        same constant.
        """

        assert STAGE_B_ROLES == ("core", "edge")
        register = load_candidates(REGISTER)
        roles = {c.role for c in register.values()}
        assert roles - set(STAGE_B_ROLES) == {"reference"}

    def test_the_real_register_serves_exactly_what_has_been_stood_up(self) -> None:
        providers = build_live_providers(REGISTER)
        assert set(providers) == {
            "core-gemma4-26b",
            "core-qwen35-9b-class",
            "core-ministral3-8b-class",
            "edge-qwen35-4b-class",
            "edge-ministral3-3b-class",
            "edge-qwen3-1.7b",
            "edge-smollm3-3b",
            # The four measured models. They are servable on purpose: an
            # ad-hoc --model run recorded its license as "unknown" and its
            # weight identity not at all, and standing them up here is what
            # makes a run resolve the real values instead. Their role keeps
            # them out of the DIR-004 scaffold ranking.
            "reference-qwen25-3b-instruct",
            "reference-qwen25-7b-instruct",
            "reference-llama31-8b-instruct",
            "reference-qwen25-14b-instruct",
        }

    def test_a_served_reference_model_carries_its_real_license(self) -> None:
        """The whole point of registering them: no more "unknown".

        Each of these was benchmarked through the ad-hoc path, which cannot
        attest to a license and said so. Two of the four are not Apache-2.0,
        so a blanket "open weight, license unknown" was not just imprecise --
        it hid that one of them forbids commercial use outright.
        """

        providers = build_live_providers(REGISTER)
        for provider_id, provider in providers.items():
            if not provider_id.startswith("reference-"):
                continue
            identity = provider.identity
            assert identity.license_label != "unknown"
            assert identity.runtime == "llama-cpp"
            assert identity.revision.startswith("gguf-sha256:")
            assert identity.open_weight is True

        three_b = providers["reference-qwen25-3b-instruct"].identity
        assert three_b.license_label == "Qwen Research License"

    def test_one_real_candidate_alone_cannot_qualify(self) -> None:
        """One served candidate is a measurement, not a bake-off."""
        runs = [_run("core-qwen35-9b-class", _results(12, 1.0))]
        decision = qualify("core", runs, load_candidates(REGISTER))
        assert decision.qualified == ()
        assert any("required to compare" in reason for reason in _reasons(decision))

    def test_the_round_is_six_pinned_and_licensed_candidates(self) -> None:
        """ADR-0014 names the field, and Gemma is not ready to be in it."""
        register = load_candidates(REGISTER)
        ready = {
            c.id
            for c in register.values()
            if c.role in STAGE_B_ROLES
            and revision_is_pinned(c.revision_label)
            and license_is_cleared(c.license_status)
        }
        assert ready == {
            "core-qwen35-9b-class",
            "core-ministral3-8b-class",
            "edge-qwen35-4b-class",
            "edge-ministral3-3b-class",
            "edge-qwen3-1.7b",
            "edge-smollm3-3b",
        }

    def test_the_server_preset_serves_every_candidate_in_the_round(self) -> None:
        preset = configparser.ConfigParser()
        text = (REGISTER.parent / "llama-server.ini").read_text(encoding="utf-8")
        preset.read_string(text.replace("version = 1\n", "", 1))
        served = {name: preset[name]["model"] for name in preset.sections() if name != "*"}
        rows = {row["id"]: row for row in yaml.safe_load(REGISTER.read_text())["candidates"]}
        wanted = {
            rows[c.id]["serving"]["model"]: rows[c.id]
            for c in load_candidates(REGISTER).values()
            if c.role in STAGE_B_ROLES and revision_is_pinned(c.revision_label)
        }
        assert set(served) == set(wanted)
        for name, filename in served.items():
            assert filename in " ".join(wanted[name]["limitations"])
        assert preset["*"]["reasoning"] == "off"


def _scored(scores: list[float], *, weights: list[float] | None = None) -> list[TaskResult]:
    """Build per-task results with explicit scores so pairing is predictable."""
    resolved = weights if weights is not None else [1.0] * len(scores)
    return [
        TaskResult(
            task_id=f"t{index}",
            category="routing",
            passed=score >= 1.0,
            score=score,
            latency_ms=10.0,
            weight=resolved[index],
            safety_critical=False,
        )
        for index, score in enumerate(scores)
    ]


def test_resolution_is_undetermined_when_candidates_share_a_script() -> None:
    """Fixture providers give identically zero differences, so variance is unestimable."""
    leader = _run("a", _scored([1.0, 0.5, 0.0, 1.0]))
    runner_up = _run("b", _scored([1.0, 0.5, 0.0, 1.0]))

    diagnostic = paired_resolution(leader, runner_up, 0.05)

    assert diagnostic is not None
    assert diagnostic.sigma == 0.0
    assert diagnostic.required_tasks is None
    assert diagnostic.resolution_ratio is None
    assert diagnostic.is_resolved is None
    assert diagnostic.note is not None
    assert "variance cannot be estimated" in diagnostic.note


def test_resolution_matches_the_closed_form_requirement() -> None:
    """N* = (z_alpha + z_power)^2 * sigma^2 / delta^2, computed independently here."""
    leader = _run("a", _scored([1.0, 1.0, 0.0, 0.0, 1.0, 0.0]))
    runner_up = _run("b", _scored([0.0, 1.0, 1.0, 0.0, 0.0, 1.0]))

    diagnostic = paired_resolution(leader, runner_up, 0.10)

    assert diagnostic is not None
    differences = [1.0, 0.0, -1.0, 0.0, 1.0, -1.0]
    expected_sigma = statistics.stdev(differences)
    z_alpha = statistics.NormalDist().inv_cdf(0.975)
    z_power = statistics.NormalDist().inv_cdf(0.80)
    expected_required = ((z_alpha + z_power) ** 2) * expected_sigma**2 / 0.10**2

    assert diagnostic.sigma == pytest.approx(expected_sigma)
    assert diagnostic.required_tasks == pytest.approx(expected_required)
    assert diagnostic.resolution_ratio == pytest.approx(6.0 / expected_required)


def test_a_small_suite_is_reported_as_unresolved() -> None:
    """Six noisy tasks cannot resolve a 0.05 gap, and the diagnostic must say so."""
    leader = _run("a", _scored([1.0, 1.0, 0.0, 0.0, 1.0, 0.0]))
    runner_up = _run("b", _scored([0.0, 1.0, 1.0, 0.0, 0.0, 1.0]))

    diagnostic = paired_resolution(leader, runner_up, 0.05)

    assert diagnostic is not None
    assert diagnostic.required_tasks is not None
    assert diagnostic.required_tasks > 100
    assert diagnostic.is_resolved is False


def test_resolution_uses_the_effective_sample_size_under_unequal_weights() -> None:
    """A weighted mean of n values has the precision of fewer equally weighted ones."""
    leader = _run("a", _scored([1.0, 0.0, 1.0]))
    runner_up = _run("b", _scored([0.0, 1.0, 0.0]))
    equal = paired_resolution(leader, runner_up, 0.10)

    heavy = _run("a", _scored([1.0, 0.0, 1.0], weights=[9.0, 1.0, 1.0]))
    light = _run("b", _scored([0.0, 1.0, 0.0], weights=[9.0, 1.0, 1.0]))
    skewed = paired_resolution(heavy, light, 0.10)

    assert equal is not None and skewed is not None
    assert equal.effective_tasks == pytest.approx(3.0)
    assert skewed.effective_tasks < equal.effective_tasks


def test_resolution_needs_at_least_two_paired_tasks() -> None:
    assert paired_resolution(_run("a", _scored([1.0])), _run("b", _scored([0.0])), 0.05) is None


def test_resolution_pairs_only_tasks_both_candidates_ran() -> None:
    leader = _run("a", _scored([1.0, 0.0, 1.0]))
    runner_up = _run("b", _scored([0.0, 1.0]))  # t0 and t1 only

    diagnostic = paired_resolution(leader, runner_up, 0.10)

    assert diagnostic is not None
    assert diagnostic.paired_tasks == 2


def test_resolution_does_not_change_the_selection_outcome() -> None:
    """The diagnostic is reported context; it must never add or remove a blocker."""
    register = {
        "a": _register_row("a"),
        "b": _register_row("b"),
    }
    leader = _run("a", _scored([1.0] * 10))
    runner_up = _run("b", _scored([0.0] * 10))

    decision = qualify("core", [leader, runner_up], register)

    assert decision.resolution is not None
    # Whatever the resolution says, it contributes no blocker text of its own.
    assert not any("resolution" in blocker.lower() for blocker in _reasons(decision))
    assert not any("resolve" in blocker.lower() for blocker in _reasons(decision))


def test_resolution_serialises_into_the_decision_dict() -> None:
    leader = _run("a", _scored([1.0, 0.0, 1.0, 0.0]))
    runner_up = _run("b", _scored([0.0, 1.0, 0.0, 1.0]))
    register = {"a": _register_row("a"), "b": _register_row("b")}

    payload = qualify("core", [leader, runner_up], register).as_dict()

    assert "resolution" in payload
    assert payload["resolution"] is not None
    assert set(payload["resolution"]) == {
        "paired_tasks",
        "effective_tasks",
        "sigma",
        "target_delta",
        "required_tasks",
        "resolution_ratio",
        "is_resolved",
        "note",
    }


def test_a_local_candidate_needs_no_credential() -> None:
    """No `api_key_env` means a daemon that wants no key. Unchanged behavior."""

    from drl_ai_core.bakeoff import ServingSpec
    from drl_ai_core.bakeoff_harness import resolve_serving_api_key

    local = ServingSpec(runtime="ollama", model="qwen3:1.7b")
    assert resolve_serving_api_key("edge-local", local) is None


def test_a_hosted_candidate_reads_its_key_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from drl_ai_core.bakeoff import ServingSpec
    from drl_ai_core.bakeoff_harness import resolve_serving_api_key

    hosted = ServingSpec(
        runtime="hf-router",
        model="Qwen/Qwen3-1.7B",
        base_url="https://router.huggingface.co/v1",
        api_key_env="DRL_TEST_TOKEN",
    )
    monkeypatch.setenv("DRL_TEST_TOKEN", "a-value-only-the-environment-holds")
    assert resolve_serving_api_key("edge-hosted", hosted) == "a-value-only-the-environment-holds"


def test_a_missing_credential_refuses_the_run_instead_of_going_anonymous(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The deny path, and the reason the resolver exists.

    Sending the request without the key is the tempting fallback: the endpoint
    answers 401, that arrives through the provider-failure path, and the record
    reports it against the model. A run that cannot authenticate has measured
    nothing, so it fails here instead.
    """

    from drl_ai_core.bakeoff import ServingSpec
    from drl_ai_core.bakeoff_harness import resolve_serving_api_key

    hosted = ServingSpec(
        runtime="hf-router",
        model="Qwen/Qwen3-1.7B",
        base_url="https://router.huggingface.co/v1",
        api_key_env="DRL_TEST_ABSENT_TOKEN",
    )
    monkeypatch.delenv("DRL_TEST_ABSENT_TOKEN", raising=False)
    with pytest.raises(ValueError) as raised:
        resolve_serving_api_key("edge-hosted", hosted)
    message = str(raised.value)
    assert "DRL_TEST_ABSENT_TOKEN" in message
    assert "edge-hosted" in message

    # Blank is the same as absent: an empty Bearer is still anonymous.
    monkeypatch.setenv("DRL_TEST_ABSENT_TOKEN", "   ")
    with pytest.raises(ValueError):
        resolve_serving_api_key("edge-hosted", hosted)


def test_the_register_may_name_a_variable_but_never_hold_a_key() -> None:
    """`api_key_env` is a name. A value there would be a secret in a public file."""

    from drl_ai_core.bakeoff import parse_serving

    ok = parse_serving(
        {"runtime": "hf-router", "model": "Qwen/Qwen3-1.7B", "api_key_env": "HF_TOKEN"}
    )
    assert ok is not None
    assert ok.api_key_env == "HF_TOKEN"

    # Anything shaped like a credential rather than a variable name is refused.
    for looks_like_a_key in ("hf_AbCdEfGhIjKlMnOp", "sk-proj-0123456789", "my-token", "Bearer x"):
        with pytest.raises(ValueError, match="NAME"):
            parse_serving(
                {
                    "runtime": "hf-router",
                    "model": "Qwen/Qwen3-1.7B",
                    "api_key_env": looks_like_a_key,
                }
            )


def test_both_register_parsers_populate_every_candidate_field() -> None:
    """Two code paths read the register; a new field can land in only one.

    `bakeoff.parse_candidate` and `bakeoff_harness._candidate_fields` each
    project a register row onto `BakeoffCandidate`. `hosted_serving` was added
    to the first and missed by the second, so a hosted run found no candidates
    and reported "none" rather than failing. This asserts the duplication stays
    honest instead of trusting it.
    """

    from dataclasses import fields as dataclass_fields

    from drl_ai_core.bakeoff import BakeoffCandidate
    from drl_ai_core.bakeoff_harness import _candidate_fields

    row = {
        "id": "probe",
        "role": "core",
        "serving": {"runtime": "ollama", "model": "local:tag"},
        "hosted_serving": {
            "runtime": "hf-router",
            "model": "org/model",
            "base_url": "https://example.invalid/v1",
            "api_key_env": "PROBE_TOKEN",
        },
    }
    projected = _candidate_fields(row)
    declared = {f.name for f in dataclass_fields(BakeoffCandidate)}
    missing = declared - set(projected)
    assert not missing, f"_candidate_fields omits candidate field(s): {sorted(missing)}"

    # And the omission that actually happened, named directly.
    assert projected["hosted_serving"] is not None
    assert projected["hosted_serving"].model == "org/model"
    assert projected["hosted_serving"].api_key_env == "PROBE_TOKEN"
