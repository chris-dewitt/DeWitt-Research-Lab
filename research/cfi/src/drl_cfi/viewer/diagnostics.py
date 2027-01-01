"""Identifiability diagnostics for the belief-trajectory viewer.

A diagnostic is a statement about identifiability or resolution — this output
does not carry the information its name implies — and never about whether a
value is good. No protocol has passed the G3 gate, so nothing here carries a
threshold, a pass, or a failure. Depends only on the estimator fit types.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from drl_cfi.baselines import (
    AsymmetricBayesianFit,
    BayesianFit,
    DiffusionFit,
    JumpDiffusionFit,
    OrnsteinUhlenbeckFit,
)

#: Residuals at or below this are indistinguishable from exact reproduction.
#: Not decorative: the noiseless asymmetric fit lands at 1.89e-13, so an
#: equality test against zero misses it.
ZERO_SCALE = 1e-12

#: Above this share of increments flagged as jumps, the separation has stopped
#: being a separation. CFI-005 traced this signature to a saturating path
#: collapsing the robust scale until ordinary diffusion was flagged.
JUMP_FRACTION_CEILING = 0.10


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """One reason an estimate does not carry the information its name implies.

    Never a verdict. ``detail`` explains what the number *is* under the
    circumstances, so a reader can decide for themselves; it does not say whether
    that is acceptable, because acceptability is a protocol question and no
    protocol has passed G3.
    """

    code: str
    label: str
    detail: str


def diagnose_diffusion(fit: DiffusionFit) -> tuple[Diagnostic, ...]:
    """Identifiability notes for a drift-diffusion fit.

    The drift standard error is deliberately *not* a diagnostic. It is reported
    as a row on the page, because comparing it to the point estimate would be an
    inferential threshold.
    """
    found: list[Diagnostic] = []
    if fit.observations < 2:
        found.append(
            Diagnostic(
                code="single-increment",
                label="one increment",
                detail=(
                    "With a single increment the drift is that increment and the "
                    "volatility is exactly zero by construction. Neither is estimated."
                ),
            )
        )
    return tuple(found)


def diagnose_ornstein_uhlenbeck(
    fit: OrnsteinUhlenbeckFit, *, path: Sequence[float]
) -> tuple[Diagnostic, ...]:
    """Identifiability notes for an OU fit, read against the path it came from.

    The path is required because the most dangerous OU failure is only visible
    beside it: a level far outside the range the belief ever visited is an
    extrapolation from a pull too weak to locate one, not an observed resting
    point.
    """
    found: list[Diagnostic] = []
    if fit.observations < 2:
        found.append(
            Diagnostic(
                code="single-increment",
                label="one increment",
                detail="A single increment cannot separate a pull from a step.",
            )
        )
    if fit.reversion_rate < 0.0:
        found.append(
            Diagnostic(
                code="no-reversion",
                label="no reversion detected",
                detail=(
                    "The fitted reversion rate is not positive, so the half-life is "
                    "infinite and the fitted level is not a value the belief is pulled "
                    "toward. The driftless random walk is nested at a reversion rate of "
                    "zero, and this path does not leave it."
                ),
            )
        )
    elif fit.reversion_rate == 0.0:
        found.append(
            Diagnostic(
                code="level-unidentified",
                label="level unidentified",
                detail=(
                    "The estimator detected no pull at all and reported the sample mean. "
                    "The level is unidentified rather than zero."
                ),
            )
        )
    if path:
        low, high = min(path), max(path)
        span = high - low
        if not (low - span <= fit.level <= high + span):
            found.append(
                Diagnostic(
                    code="level-off-path",
                    label="level outside the observed range",
                    detail=(
                        f"The fitted level of {fit.level:+.3f} lies outside the range "
                        f"[{low:+.3f}, {high:+.3f}] the belief actually visited. It is an "
                        "extrapolation from a weak pull, not a resting point the data show."
                    ),
                )
            )
    return tuple(found)


def diagnose_jump_diffusion(fit: JumpDiffusionFit) -> tuple[Diagnostic, ...]:
    """Resolution notes for a jump-diffusion fit."""
    found: list[Diagnostic] = []
    if fit.jump_count == 0:
        found.append(
            Diagnostic(
                code="no-jumps-detected",
                label="no jumps detected",
                detail=(
                    "No increment exceeded the robust threshold, so this reduces to the "
                    "plain diffusion and reports an intensity of zero. That is a "
                    "detection floor, not a measured absence: a jump smaller than the "
                    "diffusion's own noise is not detectable by this or any threshold rule."
                ),
            )
        )
    elif fit.jump_count == 1:
        found.append(
            Diagnostic(
                code="jump-scale-unresolved",
                label="jump scale unresolved",
                detail=(
                    "One flagged jump gives a jump scale of exactly zero. The scale is "
                    "not estimated; it is what a single observation forces."
                ),
            )
        )
    if fit.observations > 0 and fit.jump_count / fit.observations > JUMP_FRACTION_CEILING:
        found.append(
            Diagnostic(
                code="jump-fraction-high",
                label="a large share of increments flagged",
                detail=(
                    f"{fit.jump_count} of {fit.observations} increments were flagged as "
                    "jumps. CFI-005 traced this signature to a saturating path collapsing "
                    "the robust scale until ordinary diffusive movement was flagged."
                ),
            )
        )
    return tuple(found)


def diagnose_bayesian(fit: BayesianFit) -> tuple[Diagnostic, ...]:
    """Identifiability notes for per-evidence log-likelihood ratios.

    The predicate is structural and integer, not a float comparison against the
    residual scale. Measured: with one increment per evidence id the residual
    scale is exactly 0.0 *even under reporting noise*, because each estimate is
    its own single observation. It is repetition, not noise, that makes a
    residual informative.
    """
    found: list[Diagnostic] = []
    distinct = len(fit.llr_by_evidence)
    if distinct and fit.observations <= distinct:
        found.append(
            Diagnostic(
                code="one-increment-per-evidence",
                label="one increment per evidence item",
                detail=(
                    f"{fit.observations} increments across {distinct} evidence ids: each "
                    "id labels at most one increment, so every fitted ratio is that "
                    "increment and every residual is zero by construction. The residual "
                    "scale here measures the parameterisation, not the fit."
                ),
            )
        )
    elif fit.residual_scale <= ZERO_SCALE:
        found.append(
            Diagnostic(
                code="zero-residual",
                label="residuals vanish",
                detail=(
                    "Residuals fall to machine precision: the fitted ratios reproduce the "
                    "increments exactly, so the residual scale carries no information "
                    "about goodness of fit."
                ),
            )
        )
    return tuple(found)


def diagnose_asymmetric_bayesian(fit: AsymmetricBayesianFit) -> tuple[Diagnostic, ...]:
    """Identifiability notes for direction-split updating weights."""
    found: list[Diagnostic] = []
    if fit.observations < 2:
        found.append(
            Diagnostic(
                code="single-increment",
                label="one increment",
                detail="Two weights cannot be separated from a single increment.",
            )
        )
    if fit.residual_scale <= ZERO_SCALE:
        found.append(
            Diagnostic(
                code="zero-residual",
                label="residuals vanish",
                detail=(
                    "Residuals fall to machine precision: the two weights reproduce every "
                    "increment exactly, so the residual scale says nothing about fit."
                ),
            )
        )
    return tuple(found)
