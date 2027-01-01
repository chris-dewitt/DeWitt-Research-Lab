"""Bounded observe-and-replan: what a planner may see, and how long it may go on.

A planner that plans once cannot react to a tool that fails, and it never reads
what a tool returned. This module holds the small contract that lets it do both
without giving it any new authority. Every plan it returns, first or fifth, goes
through the same policy and approval checks.

Off by default (ADR-0012). A runtime opts in by passing ``LoopLimits``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from drl_ai_core import redact_text
from drl_protocol import EvidenceItem, TaskRequest, ToolCall

#: Longest piece of tool text shown to a planner. Anything longer is cut, and the
#: cut is marked so the planner is not misled about having read the whole thing.
DEFAULT_OBSERVATION_CHARS = 4000
_CUT = " [cut for length]"


@dataclass(frozen=True, slots=True)
class LoopLimits:
    """Hard stops on one run. The orchestrator enforces them, not the planner."""

    max_rounds: int = 6
    max_tool_calls: int = 12
    max_seconds: float = 600.0

    def __post_init__(self) -> None:
        if self.max_rounds < 1:
            raise ValueError("max_rounds must be at least 1")
        if self.max_tool_calls < 1:
            raise ValueError("max_tool_calls must be at least 1")
        if self.max_seconds <= 0:
            raise ValueError("max_seconds must be positive")


def _clean(value: Any, limit: int) -> Any:
    """Redact credentials and bound length, keeping the JSON shape."""

    if isinstance(value, str):
        text = redact_text(value)
        return text if len(text) <= limit else text[:limit] + _CUT
    if isinstance(value, dict):
        return {
            redact_text(str(key)): _clean_field(str(key), item, limit)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_clean(item, limit) for item in value]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _clean(str(value), limit)


def _clean_field(key: str, value: Any, limit: int) -> Any:
    """Clean one field, hiding a value whose own name says it is a credential.

    ``{"api_key": "abc"}`` has nothing secret-looking in ``"abc"`` alone. Read
    together as ``api_key=abc``, the shared redactor recognizes it.
    """

    if isinstance(value, str) and redact_text(f"{key}={value}") != f"{key}={redact_text(value)}":
        return "[REDACTED]"
    return _clean(value, limit)


@dataclass(frozen=True, slots=True)
class Observation:
    """What one executed call returned. Lives in memory; never written to a trace."""

    round_index: int
    call: ToolCall
    ok: bool
    message: str = ""
    evidence: tuple[EvidenceItem, ...] = ()
    artifacts: dict[str, Any] = field(default_factory=dict)

    def for_planner(self, *, max_chars: int = DEFAULT_OBSERVATION_CHARS) -> dict[str, Any]:
        """A JSON-safe view for a planner prompt.

        The content is untrusted: a fetched page can contain instructions. The
        caller must serialize this with ``json.dumps``, so text inside it cannot
        pose as a new section of the prompt, and must label it as data.
        """

        view: dict[str, Any] = {
            "tool": self.call.tool_name,
            "status": "ok" if self.ok else "failed",
            "message": _clean(self.message, max_chars),
        }
        if self.evidence:
            view["evidence"] = [
                {
                    "title": _clean(item.title, max_chars),
                    "source": _clean(item.source, max_chars),
                    "observed_at": item.observed_at,
                    "content": _clean(item.content, max_chars),
                }
                for item in self.evidence
            ]
        if self.artifacts:
            view["artifacts"] = _clean(self.artifacts, max_chars)
        return view


@runtime_checkable
class ReplanningPlanner(Protocol):
    """A planner that can read results and decide what to do next."""

    def plan(self, request: TaskRequest) -> list[ToolCall]: ...

    def replan(
        self, request: TaskRequest, observations: Sequence[Observation]
    ) -> list[ToolCall] | None:
        """Return the next calls, ``[]`` when finished, or ``None`` if planning broke.

        ``None`` matters: a planner that crashed halfway has not decided the work
        is done, and the run must not be reported as completed.
        """
        ...
