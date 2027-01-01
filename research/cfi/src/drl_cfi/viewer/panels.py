"""Fit panels for the belief-trajectory viewer.

An estimator's output, or its refusal, made renderable: each panel builder
runs one estimator and packages its rows, diagnostics, and notes — or the
estimator's own refusal message, verbatim and without a substitute number.
Depends on :mod:`drl_cfi.viewer.diagnostics`, never on rendering.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from drl_cfi.baselines import (
    JUMP_THRESHOLD,
    fit_asymmetric_bayesian,
    fit_bayesian,
    fit_diffusion,
    fit_jump_diffusion,
    fit_ornstein_uhlenbeck,
)
from drl_cfi.beliefs import BeliefTrajectory
from drl_cfi.viewer.diagnostics import (
    Diagnostic,
    diagnose_asymmetric_bayesian,
    diagnose_bayesian,
    diagnose_diffusion,
    diagnose_jump_diffusion,
    diagnose_ornstein_uhlenbeck,
)


@dataclass(frozen=True, slots=True)
class FitPanel:
    """One estimator applied to one trajectory.

    ``error`` holds the estimator's own message when it refused. A refusal is
    reported verbatim and **never** accompanied by a substitute number.
    """

    model: str
    title: str
    rows: tuple[tuple[str, str], ...] = ()
    diagnostics: tuple[Diagnostic, ...] = ()
    notes: tuple[str, ...] = ()
    error: str | None = None
    flagged_rows: tuple[str, ...] = ()

    @property
    def refused(self) -> bool:
        return self.error is not None

    @property
    def degraded(self) -> bool:
        return self.refused or bool(self.diagnostics)


def _fmt(value: float, places: int = 4) -> str:
    """Format a number for a table cell.

    Normalises ``-0.0`` to ``0.0`` — it is the same number and the minus sign
    reads as information — and renders an infinite half-life as words, since a
    bare ``inf`` looks like a bug rather than the statement that there is no
    reversion to have a half-life.
    """
    if math.isinf(value):
        return "∞ — no reversion detected"
    if math.isnan(value):
        return "not a number"
    if value == 0.0:
        value = 0.0
    return f"{value:+.{places}f}"


def diffusion_panel(trajectory: BeliefTrajectory) -> FitPanel:
    """Drift and volatility, with the drift's own precision reported beside it."""
    try:
        fit = fit_diffusion(trajectory)
    except ValueError as exc:  # noqa: BLE001 - see _refused
        return _refused("diffusion", "Drift-diffusion", exc)
    horizon = math.fsum(trajectory.intervals())
    standard_error = fit.volatility / math.sqrt(horizon) if horizon > 0 else math.inf
    return FitPanel(
        model="diffusion",
        title="Drift-diffusion",
        rows=(
            ("drift", _fmt(fit.drift)),
            ("volatility", _fmt(fit.volatility)),
            ("increments", str(fit.observations)),
            ("horizon", _fmt(horizon, 3)),
            ("drift standard error (σ/√T)", _fmt(standard_error)),
        ),
        diagnostics=diagnose_diffusion(fit),
        notes=(
            "The drift standard error is reported, never compared to the drift. "
            "Comparing them would be an inferential threshold, and no protocol has "
            "passed the G3 gate that would fix one.",
        ),
    )


def ornstein_uhlenbeck_panel(trajectory: BeliefTrajectory) -> FitPanel:
    """Mean reversion, checked against the range the belief actually visited."""
    try:
        fit = fit_ornstein_uhlenbeck(trajectory)
    except ValueError as exc:  # noqa: BLE001 - see _refused
        return _refused("ornstein-uhlenbeck", "Ornstein-Uhlenbeck", exc)
    path = trajectory.log_odds_path()
    return FitPanel(
        model="ornstein-uhlenbeck",
        title="Ornstein-Uhlenbeck",
        rows=(
            ("reversion rate", _fmt(fit.reversion_rate)),
            ("level", _fmt(fit.level)),
            ("volatility", _fmt(fit.volatility)),
            ("half-life", _fmt(fit.half_life)),
            ("observed range", f"{_fmt(min(path), 3)} to {_fmt(max(path), 3)}"),
        ),
        diagnostics=diagnose_ornstein_uhlenbeck(fit, path=path),
        notes=(
            "CFI-005 measured this estimator's reversion rate as biased upward by "
            "about 10.7 percent, the classic small-sample bias of the autoregressive "
            "coefficient. It reports belief as more strongly mean-reverting than it is.",
        ),
        flagged_rows=("level", "reversion rate", "half-life"),
    )


def jump_diffusion_panel(
    trajectory: BeliefTrajectory, *, threshold: float = JUMP_THRESHOLD
) -> FitPanel:
    """Diffusion and discrete revisions, separated by a robust threshold."""
    try:
        fit = fit_jump_diffusion(trajectory, threshold=threshold)
    except ValueError as exc:  # noqa: BLE001 - see _refused
        return _refused("jump-diffusion", "Jump-diffusion", exc)
    gaps = trajectory.intervals()
    mean_gap = math.fsum(gaps) / len(gaps)
    # Approximate: the estimator's own robust scale is not exposed on the fit, and
    # recomputing the median absolute deviation here would duplicate estimator
    # logic that could then drift from it. The label says so.
    approx_threshold = threshold * fit.volatility * math.sqrt(mean_gap)
    indices = ", ".join(str(i) for i in fit.jump_indices) if fit.jump_indices else "none"
    return FitPanel(
        model="jump-diffusion",
        title="Jump-diffusion",
        rows=(
            ("drift", _fmt(fit.drift)),
            ("volatility", _fmt(fit.volatility)),
            ("jump intensity", _fmt(fit.jump_intensity)),
            ("jump mean", _fmt(fit.jump_mean)),
            ("jump scale", _fmt(fit.jump_scale)),
            ("jumps detected", f"{fit.jump_count} of {fit.observations} increments"),
            ("flagged increment indices", indices),
            (
                "approximate detection threshold (uses the fitted volatility, "
                "not the estimator's internal robust scale)",
                _fmt(approx_threshold),
            ),
        ),
        diagnostics=diagnose_jump_diffusion(fit),
        notes=(
            "CFI-005 measured this estimator recovering about 66 percent of simulated "
            "jumps in its reference design, because a jump below the detection "
            "threshold is indistinguishable from diffusion. It under-reports rather "
            "than guessing.",
        ),
        flagged_rows=("jump intensity", "jump scale", "jumps detected"),
    )


def bayesian_panel(trajectory: BeliefTrajectory) -> FitPanel:
    """Per-evidence log-likelihood ratios."""
    try:
        fit = fit_bayesian(trajectory)
    except ValueError as exc:  # noqa: BLE001 - see _refused
        return _refused("bayesian", "Exact Bayesian updating", exc)
    ratios = tuple(
        (f"log-likelihood ratio · {name}", _fmt(value))
        # sorted, never set iteration: hash order would break byte-identical output
        for name, value in sorted(fit.llr_by_evidence.items())
    )
    return FitPanel(
        model="bayesian",
        title="Exact Bayesian updating",
        rows=(
            *ratios,
            ("distinct evidence ids", str(len(fit.llr_by_evidence))),
            ("increments", str(fit.observations)),
            ("residual scale", _fmt(fit.residual_scale)),
        ),
        diagnostics=diagnose_bayesian(fit),
        notes=(
            "In log-odds, Bayes' rule is addition: each evidence item contributes its "
            "log-likelihood ratio and nothing else.",
        ),
        flagged_rows=("residual scale",),
    )


def asymmetric_bayesian_panel(
    trajectory: BeliefTrajectory, nominal_llrs: Sequence[float]
) -> FitPanel:
    """Separate weights on confirming and disconfirming evidence."""
    try:
        fit = fit_asymmetric_bayesian(trajectory, nominal_llrs)
    except ValueError as exc:  # noqa: BLE001 - see _refused
        return _refused("asymmetric-bayesian", "Asymmetric Bayesian updating", exc)
    return FitPanel(
        model="asymmetric-bayesian",
        title="Asymmetric Bayesian updating",
        rows=(
            ("confirming weight", _fmt(fit.confirming_weight)),
            ("disconfirming weight", _fmt(fit.disconfirming_weight)),
            ("asymmetry", _fmt(fit.asymmetry)),
            ("increments", str(fit.observations)),
            ("residual scale", _fmt(fit.residual_scale)),
        ),
        diagnostics=diagnose_asymmetric_bayesian(fit),
        notes=(
            "Exact Bayesian updating is nested here at weights of one and one, so the "
            "asymmetry is the signed distance from exact updating.",
        ),
        flagged_rows=("residual scale",),
    )


def _refused(model: str, title: str, exc: ValueError) -> FitPanel:
    """Render an estimator's own refusal, verbatim and without a substitute.

    Only ``ValueError`` reaches here. ``SchemaError``, ``SaturatedBeliefError``
    and ``LinearAlgebraError`` are all subclasses of it, so one clause covers
    every documented refusal. Catching ``Exception`` instead would render a bug
    in this module as an estimator refusal — which is exactly the failure this
    laboratory has recorded twice, an instrument quietly producing a plausible
    output instead of stopping.
    """
    return FitPanel(model=model, title=title, error=str(exc))
