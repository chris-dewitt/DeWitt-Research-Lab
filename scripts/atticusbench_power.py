#!/usr/bin/env python3
"""Power of the exact paired McNemar test, for sizing AtticusBench.

TR-2026-005 reports a power table. Version 1.0.0 of that report gave no way to
reproduce it, and the assumption behind it was not feasible: a 25% discordance
rate cannot produce a 30-point true difference. For a paired comparison the
discordant cells are what the test sees, so with

    delta = p_b - p_c      (the true success-rate difference)
    d     = p_b + p_c      (the discordance rate)

the identity ``|delta| <= d`` holds by construction. Asking for a 30-point
effect at 25% discordance asks for an outcome the model forbids. This script
takes ``d`` per effect size instead of fixing it once, and refuses an
infeasible pair rather than reporting a number for it.

Every figure in the report's power table comes from this script at its default
seed. Run it with no arguments to regenerate the table.
"""

from __future__ import annotations

import argparse
import math
import random
from collections.abc import Sequence

#: Discordance observed between model pairs on the attainable subset of the
#: public seed: 10% at the closest pair, 28% median, 45% at the widest. A
#: simulation meant to size *this* suite has to sit in that range, and has to
#: leave room for the effect it is testing.
OBSERVED_DISCORDANCE = (0.10, 0.28, 0.45)


def mcnemar_p(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value from the two discordant counts."""

    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1))
    return float(min(1.0, 2 * tail / (2**n)))


def feasible(delta: float, discordance: float) -> bool:
    """Whether a true difference is reachable at a given discordance rate."""

    return abs(delta) <= discordance


def power(
    n_cases: int,
    delta: float,
    discordance: float,
    *,
    trials: int,
    alpha: float,
    rng: random.Random,
) -> float:
    """Share of simulated suites where the exact test rejects at ``alpha``.

    ``delta`` and ``discordance`` fix the two discordant-cell probabilities:
    ``p_b = (d + delta) / 2`` and ``p_c = (d - delta) / 2``. Concordant cases
    carry no information for the test, so they are drawn but never inspected.
    """

    if not feasible(delta, discordance):
        raise ValueError(
            f"a {delta:.0%} difference cannot occur at {discordance:.0%} "
            "discordance: |delta| <= discordance always holds for a paired "
            "comparison, so this cell has no meaning"
        )
    p_b = (discordance + delta) / 2
    p_c = (discordance - delta) / 2
    rejected = 0
    for _ in range(trials):
        b = c = 0
        for _case in range(n_cases):
            draw = rng.random()
            if draw < p_b:
                b += 1
            elif draw < p_b + p_c:
                c += 1
        if mcnemar_p(b, c) < alpha:
            rejected += 1
    return rejected / trials


def table(
    sizes: Sequence[int],
    effects: Sequence[float],
    discordance: float,
    *,
    trials: int,
    alpha: float,
    seed: int,
) -> str:
    # A seeded Mersenne Twister is the right generator for this and a
    # cryptographic one would be wrong: the table has to regenerate
    # byte-for-byte from a recorded seed, which `secrets` cannot do by
    # design. No value here is a key, a token or a nonce.
    rng = random.Random(seed)  # noqa: S311  # nosec B311 - reproducible simulation, not crypto
    head = f"| true difference | {' | '.join(f'n={n}' for n in sizes)} |"
    rule = "|---" * (len(sizes) + 1) + "|"
    lines = [head, rule]
    for delta in effects:
        cells = []
        for n in sizes:
            if not feasible(delta, discordance):
                cells.append("infeasible")
            else:
                got = power(
                    n, delta, discordance, trials=trials, alpha=alpha, rng=rng
                )
                cells.append(f"{got:.0%}")
        lines.append(f"| {delta:.0%} | {' | '.join(cells)} |")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20270101)
    parser.add_argument("--trials", type=int, default=2000)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument(
        "--discordance",
        type=float,
        default=0.45,
        help="discordance rate to simulate at. Defaults to the widest rate "
        "observed between model pairs on the public seed, which is the only "
        "one of the three that leaves room for the larger effects.",
    )
    parser.add_argument("--sizes", type=int, nargs="+", default=[29, 100, 300, 600])
    parser.add_argument(
        "--effects",
        type=float,
        nargs="+",
        default=[0.09, 0.14, 0.30],
        help="true success-rate differences, as fractions. The default set is "
        "the 3B-to-14B contrast, the observed min-to-max spread, and a large "
        "effect.",
    )
    args = parser.parse_args(argv)

    print(f"observed discordance between model pairs: {OBSERVED_DISCORDANCE}")
    print(
        f"simulating at discordance={args.discordance:.0%}, "
        f"alpha={args.alpha}, trials={args.trials}, seed={args.seed}\n"
    )
    print(
        table(
            args.sizes,
            args.effects,
            args.discordance,
            trials=args.trials,
            alpha=args.alpha,
            seed=args.seed,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
