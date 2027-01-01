"""Tests for the power simulator behind TR-2026-005.

AGENTS.md section 7 asks deterministic statistical logic for hand-verifiable
examples, invariant tests, and boundary and invalid-input tests. The invalid
input that matters here is the one version 1.1.0 of the report actually got
wrong: an effect size larger than the discordance rate that is supposed to
produce it.
"""

from __future__ import annotations

import math
import random

import pytest

from scripts.atticusbench_power import (
    OBSERVED_DISCORDANCE,
    feasible,
    mcnemar_p,
    power,
    table,
)


def seeded(seed: int) -> random.Random:
    """One suppression point for the simulation's generator.

    Every generator in this file is a seeded Mersenne Twister, which is the
    correct choice for a reproducible simulation and which a cryptographic
    generator cannot replace: the published table has to regenerate from a
    recorded seed. Routing them all through here keeps the S311 check live for
    any direct use added later, rather than silencing it for the whole file.
    """

    return random.Random(seed)  # noqa: S311  # nosec B311 - reproducible simulation, not crypto


def test_mcnemar_matches_a_hand_computed_example() -> None:
    """b=0, c=5 is (1/2)^5 in one tail, doubled."""

    assert mcnemar_p(0, 5) == pytest.approx(2 * (1 / 32))


def test_mcnemar_is_one_when_nothing_is_discordant() -> None:
    """A pair that never disagrees carries no evidence either way."""

    assert mcnemar_p(0, 0) == 1.0


def test_mcnemar_is_symmetric_in_its_two_cells() -> None:
    for b in range(6):
        for c in range(6):
            assert mcnemar_p(b, c) == mcnemar_p(c, b)


def test_mcnemar_is_a_probability() -> None:
    for b in range(8):
        for c in range(8):
            assert 0.0 <= mcnemar_p(b, c) <= 1.0


def test_an_even_split_is_never_evidence() -> None:
    """b == c is the null exactly, so it can never reject."""

    for n in range(1, 7):
        assert mcnemar_p(n, n) == 1.0


def test_a_difference_cannot_exceed_its_discordance() -> None:
    """The identity the report's 1.1.0 power table violated."""

    assert feasible(0.20, 0.25)
    assert feasible(0.25, 0.25)
    assert not feasible(0.30, 0.25)
    # and sign does not matter: the test is two-sided
    assert feasible(-0.25, 0.25)
    assert not feasible(-0.30, 0.25)


def test_power_refuses_the_exact_error_the_report_made() -> None:
    """A 30-point effect at 25% discordance must raise, not return a number."""

    with pytest.raises(ValueError, match="cannot occur at"):
        power(
            29,
            0.30,
            0.25,
            trials=10,
            alpha=0.05,
            rng=seeded(0),
        )


def test_power_is_reproducible_from_its_seed() -> None:
    kwargs = {"trials": 200, "alpha": 0.05}
    first = power(29, 0.14, 0.45, rng=seeded(7), **kwargs)
    second = power(29, 0.14, 0.45, rng=seeded(7), **kwargs)
    assert first == second


def test_power_rises_with_sample_size() -> None:
    kwargs = {"trials": 400, "alpha": 0.05}
    small = power(29, 0.14, 0.45, rng=seeded(11), **kwargs)
    large = power(300, 0.14, 0.45, rng=seeded(11), **kwargs)
    assert large > small


def test_power_rises_with_effect_size() -> None:
    kwargs = {"trials": 400, "alpha": 0.05}
    weak = power(100, 0.09, 0.45, rng=seeded(13), **kwargs)
    strong = power(100, 0.30, 0.45, rng=seeded(13), **kwargs)
    assert strong > weak


def test_a_zero_effect_rejects_at_about_alpha() -> None:
    """With no true difference, rejection is the false-positive rate.

    The exact test is conservative on discrete data, so this is bounded above
    by alpha rather than equal to it.
    """

    got = power(100, 0.0, 0.45, trials=500, alpha=0.05, rng=seeded(17))
    assert got <= 0.05


def test_the_table_marks_an_infeasible_cell_rather_than_omitting_it() -> None:
    rendered = table(
        [29],
        [0.30],
        0.25,
        trials=10,
        alpha=0.05,
        seed=1,
    )
    assert "infeasible" in rendered


def test_observed_discordance_brackets_the_simulated_rate() -> None:
    """The report simulates at the widest observed rate; it must be in the set."""

    assert max(OBSERVED_DISCORDANCE) == 0.45
    assert all(0.0 <= d <= 1.0 for d in OBSERVED_DISCORDANCE)


def test_the_published_table_regenerates_from_its_recorded_seed() -> None:
    """The exact figures TR-2026-005 section 4 prints."""

    rendered = table(
        [29, 100, 300, 600],
        [0.09, 0.14, 0.30],
        0.45,
        trials=2000,
        alpha=0.05,
        seed=20270101,
    )
    assert "| 9% | 6% | 26% | 60% | 91% |" in rendered
    assert "| 14% | 14% | 52% | 95% | 100% |" in rendered
    assert "| 30% | 63% | 100% | 100% | 100% |" in rendered


def test_binomial_tail_identity_holds_for_the_symmetric_case() -> None:
    """Sanity-check mcnemar_p against the closed form for b=0."""

    for c in range(1, 10):
        assert mcnemar_p(0, c) == pytest.approx(min(1.0, 2 * (0.5**c)))
        assert mcnemar_p(0, c) == pytest.approx(
            min(1.0, 2 * math.comb(c, 0) / (2**c))
        )
