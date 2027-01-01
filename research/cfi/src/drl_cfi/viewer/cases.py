"""Synthetic fixture cases for the belief-trajectory viewer.

The cases are defined by seed rather than committed, so the seed *is* the
fixture and cannot drift from the code that produces it. Depends on
:mod:`drl_cfi.viewer.panels` to take the fits each page shows; rendering
depends on this module, not the other way round.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from drl_cfi.baselines import (
    simulate_asymmetric_bayesian,
    simulate_bayesian,
    simulate_diffusion,
    simulate_jump_diffusion,
    simulate_ornstein_uhlenbeck,
)
from drl_cfi.beliefs import BeliefTrajectory
from drl_cfi.viewer.panels import (
    FitPanel,
    asymmetric_bayesian_panel,
    bayesian_panel,
    diffusion_panel,
    jump_diffusion_panel,
    ornstein_uhlenbeck_panel,
)


class BeliefSiteError(RuntimeError):
    """The requested site cannot be built."""


@dataclass(frozen=True, slots=True)
class TrajectoryCase:
    """One page's worth of subject: a path, the fits taken from it, or a refusal."""

    name: str
    title: str
    blurb: str
    generator: str
    trajectory: BeliefTrajectory | None = None
    fits: tuple[FitPanel, ...] = ()
    error: str | None = None

    @property
    def failed(self) -> bool:
        return self.trajectory is None

    @property
    def degraded(self) -> bool:
        return not self.failed and any(panel.degraded for panel in self.fits)

    @property
    def state(self) -> str:
        if self.failed:
            return "error"
        return "degraded" if self.degraded else "clean"


_ALTERNATING: tuple[float, ...] = (0.6, -0.5, 0.7, -0.4, 0.55, -0.65, 0.45, -0.35) * 4
_SEED = 20260825


def default_cases() -> tuple[TrajectoryCase, ...]:
    """Build every shipped fixture from its seed.

    Generated rather than committed on purpose. A committed JSON path would be a
    second copy of information that already lives in ``baselines.py``, free to
    drift from it silently; and the error case cannot be committed at all,
    because that state *is* the simulator refusing to record. There is no
    artifact, only a refusal.
    """
    cases: list[TrajectoryCase] = []

    walk = simulate_diffusion(drift=0.4, volatility=0.8, steps=400, dt=0.05, seed=_SEED)
    cases.append(
        TrajectoryCase(
            name="diffusion",
            title="Drifting belief",
            blurb="A belief that drifts steadily upward under constant volatility.",
            generator=(
                f"simulate_diffusion(drift=0.4, volatility=0.8, steps=400, dt=0.05, seed={_SEED})"
            ),
            trajectory=walk,
            fits=(diffusion_panel(walk),),
        )
    )

    reverting = simulate_ornstein_uhlenbeck(
        reversion_rate=1.5, level=0.7, volatility=0.6, steps=400, dt=0.05, seed=_SEED
    )
    cases.append(
        TrajectoryCase(
            name="ornstein-uhlenbeck",
            title="Reverting belief",
            blurb="A belief pulled back toward a resting level whenever it wanders.",
            generator=(
                "simulate_ornstein_uhlenbeck(reversion_rate=1.5, level=0.7, "
                f"volatility=0.6, steps=400, dt=0.05, seed={_SEED})"
            ),
            trajectory=reverting,
            fits=(ornstein_uhlenbeck_panel(reverting), diffusion_panel(reverting)),
        )
    )

    jumpy = simulate_jump_diffusion(
        drift=0.0,
        volatility=0.5,
        jump_intensity=0.8,
        jump_mean=0.0,
        jump_scale=1.2,
        steps=400,
        dt=0.05,
        seed=_SEED,
    )
    cases.append(
        TrajectoryCase(
            name="jump-diffusion",
            title="Belief with discrete revisions",
            blurb=(
                "A diffusing belief interrupted by occasional jumps. The plain "
                "diffusion fit is shown alongside, because ignoring the jumps nearly "
                "doubles the volatility it reports."
            ),
            generator=(
                "simulate_jump_diffusion(drift=0.0, volatility=0.5, jump_intensity=0.8, "
                f"jump_mean=0.0, jump_scale=1.2, steps=400, dt=0.05, seed={_SEED})"
            ),
            trajectory=jumpy,
            fits=(jump_diffusion_panel(jumpy), diffusion_panel(jumpy)),
        )
    )

    repeated = simulate_bayesian(
        list(_ALTERNATING),
        seed=_SEED,
        report_noise=0.2,
        evidence_ids=["e-confirm", "e-disconfirm"] * 16,
    )
    cases.append(
        TrajectoryCase(
            name="bayesian-repeated-evidence",
            title="Bayesian updating, evidence repeated",
            blurb=(
                "Two evidence items shown sixteen times each. Because each ratio is "
                "estimated from many increments, the residual scale carries real "
                "information about fit."
            ),
            generator=(
                f"simulate_bayesian(ALTERNATING, seed={_SEED}, report_noise=0.2, "
                'evidence_ids=["e-confirm", "e-disconfirm"] * 16)'
            ),
            trajectory=repeated,
            fits=(bayesian_panel(repeated), asymmetric_bayesian_panel(repeated, _ALTERNATING)),
        )
    )

    one_shot = simulate_asymmetric_bayesian(
        list(_ALTERNATING),
        confirming_weight=1.4,
        disconfirming_weight=0.6,
        seed=_SEED,
        report_noise=0.25,
    )
    cases.append(
        TrajectoryCase(
            name="bayesian-one-shot-evidence",
            title="Bayesian updating, evidence never repeated",
            blurb=(
                "The same subject, with every evidence item unique. The asymmetric fit "
                "recovers both weights; the per-evidence fit cannot, and says so."
            ),
            generator=(
                "simulate_asymmetric_bayesian(ALTERNATING, confirming_weight=1.4, "
                f"disconfirming_weight=0.6, seed={_SEED}, report_noise=0.25)"
            ),
            trajectory=one_shot,
            fits=(
                asymmetric_bayesian_panel(one_shot, _ALTERNATING),
                bayesian_panel(one_shot),
            ),
        )
    )

    cases.append(
        TrajectoryCase(
            name="walk-fitted-as-reverting",
            title="A walk, asked the wrong questions",
            blurb=(
                "The same path as the drifting belief, handed to three more estimators. "
                "Each answers. Only one of the answers means anything."
            ),
            generator=(
                "simulate_diffusion(drift=0.4, volatility=0.8, steps=400, dt=0.05, "
                f"seed={_SEED})  # the same trajectory as 'diffusion'"
            ),
            trajectory=walk,
            fits=(
                diffusion_panel(walk),
                ornstein_uhlenbeck_panel(walk),
                jump_diffusion_panel(walk),
                bayesian_panel(walk),
            ),
        )
    )

    try:
        simulate_diffusion(drift=50.0, volatility=0.1, steps=200, dt=0.1, seed=3)
    except ValueError as exc:
        cases.append(
            TrajectoryCase(
                name="saturated-belief",
                title="A belief the schema cannot record",
                blurb=(
                    "A drift strong enough to carry the belief past the representable "
                    "range. The simulator refuses rather than pinning the report at the "
                    "boundary and emitting zeros the estimators would read as data."
                ),
                generator=(
                    "simulate_diffusion(drift=50.0, volatility=0.1, steps=200, dt=0.1, seed=3)"
                ),
                error=str(exc),
            )
        )
    else:  # pragma: no cover - reachable only if the saturation guard is removed
        raise BeliefSiteError(
            "the saturated-belief fixture no longer raises; the guard that makes "
            "unrepresentable beliefs loud has regressed"
        )

    return tuple(cases)


_STATE_RANK = {"clean": 0, "degraded": 1, "error": 2}


def ordered(cases: Sequence[TrajectoryCase]) -> list[TrajectoryCase]:
    """Clean first, then degraded, then error.

    Shared by the index and the metadata so the two cannot disagree about order.
    Alphabetical would open the site on a diagnosed page, and a reader has to see
    what a recovered fit looks like before a diagnosed one means anything.
    """
    return sorted(cases, key=lambda case: (_STATE_RANK[case.state], case.name))


def select_cases(
    cases: Sequence[TrajectoryCase],
    *,
    only: Sequence[str] | None = None,
    empty: bool = False,
) -> tuple[TrajectoryCase, ...]:
    """Choose which cases to build.

    An empty result is reachable only through ``empty=True``. A misspelled
    ``only`` raises instead, so the empty state can never be arrived at by
    accident and then read as "there was nothing to show".
    """
    if empty:
        return ()
    if only is None:
        return tuple(cases)
    known = {case.name: case for case in cases}
    unknown = [name for name in only if name not in known]
    if unknown:
        raise BeliefSiteError(
            f"unknown fixture(s): {', '.join(sorted(unknown))}; known: {', '.join(sorted(known))}"
        )
    return tuple(known[name] for name in only)
