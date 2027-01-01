"""Chart geometry for the belief-trajectory viewer.

Pure arithmetic: mapping a belief path into SVG view coordinates without
touching HTML, so correctness (zero on the reference line, striding that keeps
the endpoint) is testable without grepping markup. Depends on nothing else in
the viewer package.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

#: Chart viewBox. Rendered at any width; nothing inside carries text, because a
#: label sized for 720 units is illegible once the box scales down to a 320px
#: screen. Every label lives in the HTML around the figure instead, which is
#: simultaneously the small-screen fix and the screen-reader fix.
VIEW_W, VIEW_H = 720.0, 240.0
PAD_X, PAD_Y = 6.0, 10.0

#: A safety valve, not a feature. No shipped fixture reaches it — the longest is
#: 401 points. It exists so a hand-built long path degrades to uniform striding
#: rather than emitting a megabyte of coordinates. Do not delete it as dead code;
#: it is covered by a library test.
MAX_POLYLINE_POINTS = 800

#: Vertical rules are drawn per detected jump. Past this count the chart is a
#: barcode and the table is the better reading, so drawing stops and the caption
#: says how many were omitted.
MAX_JUMP_RULES = 60


@dataclass(frozen=True, slots=True)
class ChartGeometry:
    """Everything needed to draw a belief path, computed without touching HTML.

    Separating the arithmetic from the markup is what lets the geometry be
    tested for correctness — that zero lands on the reference line, that a dense
    path strides without losing its endpoint — rather than by grepping a string
    of SVG for coordinates.
    """

    points: tuple[tuple[float, float], ...]
    zero_y: float
    jump_x: tuple[float, ...]
    y_low: float
    y_high: float
    t_low: float
    t_high: float
    plotted: int
    total: int
    stride: int
    jumps_drawn: int
    jumps_total: int
    x_is_step_index: bool

    @property
    def is_strided(self) -> bool:
        return self.stride > 1


def chart_geometry(
    times: Sequence[float],
    path: Sequence[float],
    *,
    jump_indices: Sequence[int] = (),
) -> ChartGeometry:
    """Map a belief path into view coordinates.

    The vertical domain **always contains zero**, even when the path never
    approaches it. That costs a little resolution on a path living far from even
    odds, and buys three things: the even-odds reference line is always present,
    pages are comparable to each other, and there is no ``zero is off-screen``
    branch to render or to test.
    """
    if len(path) < 2:
        raise ValueError("a chart needs at least two points")
    if len(times) != len(path):
        raise ValueError(f"times and path differ in length: {len(times)} vs {len(path)}")

    low = min(min(path), 0.0)
    high = max(max(path), 0.0)
    if high - low <= 0.0:
        # A path pinned at exactly zero for its whole length. Give it a unit
        # window rather than dividing by a zero span.
        low, high = -1.0, 1.0
    else:
        margin = 0.05 * (high - low)
        low -= margin
        high += margin
    span = high - low

    t_low, t_high = times[0], times[-1]
    # BeliefTrajectory permits equal timestamps (it only forbids *decreasing*
    # ones), so a path recorded without a clock still has to plot.
    x_is_step_index = not (t_high > t_low)
    if x_is_step_index:
        t_low, t_high = 0.0, float(len(path) - 1)

    inner_w = VIEW_W - 2.0 * PAD_X
    inner_h = VIEW_H - 2.0 * PAD_Y

    def x_of(value: float) -> float:
        return PAD_X + inner_w * (value - t_low) / (t_high - t_low)

    def y_of(value: float) -> float:
        return PAD_Y + inner_h * (high - value) / span

    total = len(path)
    stride = 1 if total <= MAX_POLYLINE_POINTS else math.ceil(total / MAX_POLYLINE_POINTS)
    kept = list(range(0, total, stride))
    if kept[-1] != total - 1:
        kept.append(total - 1)

    axis = [float(i) for i in range(total)] if x_is_step_index else list(times)
    points = tuple((x_of(axis[i]), y_of(path[i])) for i in kept)

    drawn: list[float] = []
    for index in sorted(jump_indices)[:MAX_JUMP_RULES]:
        # jump_indices are *increment* indices; the belief lands on the point
        # after the flagged increment.
        landing = index + 1
        if 0 <= landing < total:
            drawn.append(x_of(axis[landing]))

    return ChartGeometry(
        points=points,
        zero_y=y_of(0.0),
        jump_x=tuple(drawn),
        y_low=low,
        y_high=high,
        t_low=t_low,
        t_high=t_high,
        plotted=len(points),
        total=total,
        stride=stride,
        jumps_drawn=len(drawn),
        jumps_total=len(tuple(jump_indices)),
        x_is_step_index=x_is_step_index,
    )
