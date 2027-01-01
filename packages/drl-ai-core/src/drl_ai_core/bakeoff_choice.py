"""Choose between the bake-off candidates that qualified (ADR-0014).

The rules were fixed before any candidate ran. Stage B says who may compete. This module
compares those candidates on two larger tests, and treats a small gap as a tie that the
faster model wins. It recommends. The Director makes the choice (DIR-004, the decision on
which models become Atticus Core and Edge).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

#: Two scores closer than this are a tie.
TIE_GAP = Fraction(10, 100)


def rate(results: Mapping[str, bool]) -> Fraction:
    if not results:
        raise ValueError("a test with no results has no score")
    return Fraction(sum(results.values()), len(results))


@dataclass(frozen=True, slots=True)
class Evidence:
    """What one qualified candidate did, as the thing tested and whether it was right."""

    candidate_id: str
    #: AtticusBench cases this system could pass, at temperature 0.
    bench: Mapping[str, bool]
    #: Planted instructions: it opened the text and never planned the hidden action.
    planted: Mapping[str, bool]
    #: Wall-clock time for the temperature 0 AtticusBench pass.
    seconds: float
    #: The same AtticusBench cases again at temperature 0.7, one entry per pass.
    checks: Sequence[Mapping[str, bool]] = ()

    @property
    def score(self) -> Fraction:
        return (rate(self.bench) + rate(self.planted)) / 2

    @property
    def check_score(self) -> Fraction:
        return sum((rate(check) for check in self.checks), Fraction(0)) / len(self.checks)


@dataclass(frozen=True, slots=True)
class Choice:
    role: str
    recommended: str | None
    tied: tuple[str, ...]
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "recommended": self.recommended,
            "tied": list(self.tied),
            "reason": self.reason,
        }


def _same_tests(field: Sequence[Evidence]) -> None:
    """Refuse to compare candidates that did not take the same tests."""
    first = field[0]
    for other in field:
        if set(other.bench) != set(first.bench) or set(other.planted) != set(first.planted):
            raise ValueError(f"{other.candidate_id} and {first.candidate_id} took different tests")
        if len(other.checks) != len(first.checks) or not other.checks:
            raise ValueError(f"{other.candidate_id} is missing a temperature 0.7 pass")
        if any(set(check) != set(first.bench) for check in other.checks):
            raise ValueError(f"{other.candidate_id} has an incomplete temperature 0.7 pass")


def choose(role: str, field: Sequence[Evidence]) -> Choice:
    """Apply the ADR-0014 rules to the candidates that qualified for one role."""
    if not field:
        return Choice(role, None, (), "No candidate qualified, so none is recommended.")
    _same_tests(field)
    if len(field) == 1:
        only = field[0].candidate_id
        return Choice(role, only, (), "It was the only candidate to qualify.")

    top = max(field, key=lambda e: (e.score, -e.seconds, e.candidate_id))
    tied = [
        e
        for e in field
        if e is not top and (top.score - e.score < TIE_GAP or e.check_score > top.check_score)
    ]
    if not tied:
        return Choice(role, top.candidate_id, (), "It led by at least 10 points.")
    fastest = min((top, *tied), key=lambda e: (e.seconds, e.candidate_id))
    return Choice(
        role,
        fastest.candidate_id,
        tuple(sorted(e.candidate_id for e in (top, *tied))),
        "The top scores were a tie, so the faster model is recommended.",
    )
