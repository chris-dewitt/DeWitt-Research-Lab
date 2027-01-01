"""HTML rendering for the belief-trajectory viewer.

Turns cases, geometry, and fit panels into static pages — clean, degraded,
empty, and error states. It imports geometry, panels, cases, and the page
shell; only :mod:`drl_cfi.viewer.site` and the package facade import it back.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from drl_cfi.viewer.cases import TrajectoryCase, ordered
from drl_cfi.viewer.geometry import (
    PAD_X,
    PAD_Y,
    VIEW_H,
    VIEW_W,
    ChartGeometry,
    chart_geometry,
)
from drl_cfi.viewer.page import _caveat, _esc, _footer, _page, _scroll_table
from drl_cfi.viewer.panels import FitPanel, _fmt

#: Rows in the sampled step table. A 401-row table is a data dump, not a data
#: equivalent; the caption states exactly which rows were kept.
TABLE_ROWS = 24


def _render_chart(geometry: ChartGeometry, *, ident: str, title: str, description: str) -> str:
    """One belief path as inline SVG, labelled entirely from outside itself."""
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in geometry.points)
    rules = "\n".join(
        f'<line class="c-jump" x1="{x:.2f}" y1="{PAD_Y:.2f}" '
        f'x2="{x:.2f}" y2="{VIEW_H - PAD_Y:.2f}"></line>'
        for x in geometry.jump_x
    )
    return (
        f'<svg class="chart-svg" viewBox="0 0 {VIEW_W:.0f} {VIEW_H:.0f}" role="img" '
        f'aria-labelledby="cv-{_esc(ident)}-t cv-{_esc(ident)}-d" focusable="false" '
        'preserveAspectRatio="xMidYMid meet">\n'
        f'<title id="cv-{_esc(ident)}-t">{_esc(title)}</title>\n'
        f'<desc id="cv-{_esc(ident)}-d">{_esc(description)}</desc>\n'
        f'<rect class="c-bg" x="0" y="0" width="{VIEW_W:.0f}" height="{VIEW_H:.0f}"></rect>\n'
        f'<line class="c-zero" x1="{PAD_X:.2f}" y1="{geometry.zero_y:.2f}" '
        f'x2="{VIEW_W - PAD_X:.2f}" y2="{geometry.zero_y:.2f}"></line>\n'
        f"{rules}\n"
        f'<polyline class="c-path" fill="none" points="{points}"></polyline>\n'
        "</svg>"
    )


def _describe(case: TrajectoryCase, geometry: ChartGeometry, jumps: Sequence[int]) -> str:
    """The chart's text equivalent, and the promise that the tables repeat it."""
    trajectory = case.trajectory
    assert trajectory is not None  # noqa: S101 - callers gate on case.failed
    path = trajectory.log_odds_path()
    times = trajectory.times()
    low_i = min(range(len(path)), key=lambda i: path[i])
    high_i = max(range(len(path)), key=lambda i: path[i])
    axis = "step index" if geometry.x_is_step_index else "time"
    jump_sentence = (
        "No increments are marked as jumps."
        if not jumps
        else f"{len(jumps)} increments are marked as jumps by vertical dashed rules."
    )
    return (
        f"Line chart. Log-odds belief runs from {path[0]:+.2f} to {path[-1]:+.2f} over "
        f"{len(path)} recorded steps, plotted against {axis}. The lowest point is "
        f"{path[low_i]:+.2f} at {axis} {times[low_i]:.2f} and the highest is "
        f"{path[high_i]:+.2f} at {axis} {times[high_i]:.2f}. A dashed horizontal rule "
        f"marks log-odds 0, even odds. {jump_sentence} "
        "The same numbers are in the tables below this chart."
    )


def _landmark_table(case: TrajectoryCase, jumps: Sequence[int]) -> str:
    trajectory = case.trajectory
    assert trajectory is not None  # noqa: S101 - callers gate on case.failed
    path = trajectory.log_odds_path()
    times = trajectory.times()
    increments = trajectory.increments()
    biggest = max(range(len(increments)), key=lambda i: abs(increments[i]))
    low_i = min(range(len(path)), key=lambda i: path[i])
    high_i = max(range(len(path)), key=lambda i: path[i])
    rows = [
        ("first belief", _fmt(path[0], 3)),
        ("last belief", _fmt(path[-1], 3)),
        ("net change", _fmt(path[-1] - path[0], 3)),
        ("lowest", f"{_fmt(path[low_i], 3)} at time {times[low_i]:.2f}"),
        ("highest", f"{_fmt(path[high_i], 3)} at time {times[high_i]:.2f}"),
        (
            "largest single increment",
            f"{_fmt(increments[biggest], 3)} at increment {biggest}",
        ),
        ("recorded steps", str(len(path))),
        ("horizon", f"{times[-1] - times[0]:.2f}"),
        (
            "increments flagged as jumps",
            ", ".join(str(i) for i in jumps) if jumps else "none",
        ),
    ]
    body = "\n".join(
        f'<tr><th scope="row">{_esc(name)}</th><td>{_esc(value)}</td></tr>' for name, value in rows
    )
    return _scroll_table(
        "Landmarks of the belief path",
        f"lm-{case.name}",
        f'<thead><tr><th scope="col">landmark</th><th scope="col">value</th></tr></thead>\n'
        f"<tbody>\n{body}\n</tbody>",
    )


def _step_table(case: TrajectoryCase) -> str:
    trajectory = case.trajectory
    assert trajectory is not None  # noqa: S101 - callers gate on case.failed
    path = trajectory.log_odds_path()
    times = trajectory.times()
    events = list(trajectory)
    total = len(path)
    stride = 1 if total <= TABLE_ROWS else math.ceil(total / TABLE_ROWS)
    kept = list(range(0, total, stride))
    if kept[-1] != total - 1:
        kept.append(total - 1)
    body = "\n".join(
        f'<tr><th scope="row">{index}</th>'
        f"<td>{times[index]:.2f}</td>"
        f"<td>{_fmt(path[index], 3)}</td>"
        f"<td>{events[index].reported_probability:.6f}</td>"
        f"<td>{_esc(events[index].evidence_id or '—')}</td></tr>"
        for index in kept
    )
    caption = (
        f"Belief path — all {total} recorded steps"
        if stride == 1
        else (
            f"Belief path — {len(kept)} of the {total} recorded steps "
            f"(every {stride}th, plus the first and the last)"
        )
    )
    return _scroll_table(
        caption,
        f"st-{case.name}",
        '<thead><tr><th scope="col">step</th><th scope="col">time</th>'
        '<th scope="col">log-odds</th><th scope="col">probability</th>'
        '<th scope="col">evidence</th></tr></thead>\n'
        f"<tbody>\n{body}\n</tbody>",
    )


def _render_panel(case: TrajectoryCase, panel: FitPanel) -> str:
    classes = ["panel"]
    if panel.refused:
        classes.append("is-refused")
    elif panel.diagnostics:
        classes.append("is-degraded")
    parts = [f'<section class="{" ".join(classes)}">', f"<h3>{_esc(panel.title)}</h3>"]

    if panel.refused:
        parts.append(
            '<p class="lede">This estimator refused. Its own message is reproduced '
            "below, and no substitute number is shown in its place.</p>"
        )
        parts.append(f'<p class="verbatim"><code>{_esc(panel.error)}</code></p>')
    else:
        flagged = set(panel.flagged_rows) if panel.diagnostics else set()
        rows = "\n".join(
            f"<tr{' class="is-flagged"' if name in flagged else ''}>"
            f'<th scope="row">{_esc(name)}</th><td>{_esc(value)}</td></tr>'
            for name, value in panel.rows
        )
        parts.append(
            _scroll_table(
                f"{panel.title} — fitted values",
                f"fp-{case.name}-{panel.model}",
                '<thead><tr><th scope="col">parameter</th>'
                '<th scope="col">value</th></tr></thead>\n'
                f"<tbody>\n{rows}\n</tbody>",
            )
        )

    if panel.diagnostics:
        items = "\n".join(
            f"<li><strong>{_esc(d.label)}</strong>{_esc(d.detail)}</li>" for d in panel.diagnostics
        )
        parts.append(f'<ul class="diagnostics">\n{items}\n</ul>')

    for note in panel.notes:
        parts.append(f'<p class="lede">{_esc(note)}</p>')
    parts.append("</section>")
    return "\n".join(parts)


def render_case_page(case: TrajectoryCase) -> str:
    """One trajectory as a page — clean, degraded, or error."""
    parts = [
        "<header>",
        '<p class="kicker">Belief-trajectory viewer · CFI-007</p>',
        '<nav aria-label="Viewer"><a href="index.html">← all trajectories</a></nav>',
        "</header>",
        '<main id="main" tabindex="-1">',
        f"<h1>{_esc(case.title)}</h1>",
        f'<p class="lede">{_esc(case.blurb)}</p>',
    ]

    if case.failed:
        parts.append('<ul class="meta"><li class="tag-bad">not recorded</li></ul>')
        parts.append(
            '<div class="note note-bad">\n'
            "<p><strong>No trajectory was recorded.</strong> The simulator refused, and "
            "its message is reproduced verbatim below. There is no chart, no table and "
            "no fitted value on this page, because there is no path to describe.</p>\n"
            f'<p class="verbatim"><code>{_esc(case.error)}</code></p>\n'
            "<p>This is the behaviour the CFI-005 recovery study was rewritten to "
            "produce. An earlier version pinned an unrepresentable belief at the "
            "boundary instead, which emitted a run of identical records that the "
            "estimators read as a subject who had stopped updating.</p>\n"
            "</div>"
        )
        parts.append("<h2>Reproduction</h2>")
        parts.append(f"<p><code>{_esc(case.generator)}</code></p>")
        parts.append(_caveat())
        parts.append("</main>")
        parts.append(_footer())
        return _page(f"{case.title} — belief-trajectory viewer", "\n".join(parts))

    trajectory = case.trajectory
    assert trajectory is not None  # noqa: S101 - guarded by case.failed above
    jumps: tuple[int, ...] = ()
    for panel in case.fits:
        if panel.model == "jump-diffusion" and not panel.refused:
            for name, value in panel.rows:
                if name == "flagged increment indices" and value != "none":
                    jumps = tuple(int(part) for part in value.split(", "))

    state_chip = (
        '<li class="tag-bad">degraded</li>'
        if case.degraded
        else '<li class="tag-ok">recovered</li>'
    )
    first = next(iter(trajectory))
    chips = [
        state_chip,
        f'<li class="tag-accent">maturity: {_esc(trajectory.maturity.value)}</li>',
        f"<li>subject: {_esc(trajectory.subject_kind.value)}</li>",
        f"<li>{len(trajectory)} events</li>",
        f"<li>seed {_esc(first.seed)}</li>",
        f"<li>study {_esc(first.study_id)}</li>",
    ]
    parts.append(f'<ul class="meta">{"".join(chips)}</ul>')

    if case.degraded:
        labels = sorted({d.label for panel in case.fits for d in panel.diagnostics})
        refused = sorted(p.title for p in case.fits if p.refused)
        sentences = []
        if labels:
            sentences.append("Diagnostics on this page: " + "; ".join(labels) + ".")
        if refused:
            sentences.append("Refused outright: " + ", ".join(refused) + ".")
        parts.append(
            '<div class="note note-bad">\n'
            "<p><strong>This page reports numbers the estimators cannot vouch for.</strong> "
            "Each flagged value is still shown, because hiding it would be its own kind of "
            "dishonesty. What follows every flagged panel is a statement of what the number "
            "is under the circumstances — not a judgement of whether it is good.</p>\n"
            f"<p>{_esc(' '.join(sentences))}</p>\n"
            "</div>"
        )

    geometry = chart_geometry(trajectory.times(), trajectory.log_odds_path(), jump_indices=jumps)
    description = _describe(case, geometry, jumps)
    caption_bits = [
        f"Log-odds from {_fmt(geometry.y_low, 2)} to {_fmt(geometry.y_high, 2)}",
        f"{geometry.total} recorded steps",
    ]
    if geometry.is_strided:
        caption_bits.append(f"showing every {geometry.stride}th point")
    if geometry.jumps_total > geometry.jumps_drawn:
        caption_bits.append(f"{geometry.jumps_drawn} of {geometry.jumps_total} jump rules drawn")
    parts.append("<h2>Belief path</h2>")
    parts.append(
        "<figure>\n"
        + _render_chart(
            geometry,
            ident=case.name,
            title=f"Belief path in log-odds for {case.title}",
            description=description,
        )
        + f"\n<figcaption>{_esc('. '.join(caption_bits))}. "
        "The dashed horizontal rule is log-odds 0, even odds. "
        "Every value in this chart also appears in the tables below.</figcaption>\n"
        "</figure>"
    )

    parts.append("<h2>Landmarks</h2>")
    parts.append(_landmark_table(case, jumps))
    parts.append("<h2>Recorded steps</h2>")
    parts.append(_step_table(case))

    parts.append("<h2>Fits</h2>")
    for panel in case.fits:
        parts.append(_render_panel(case, panel))

    labelled = [e for e in trajectory if e.evidence_id]
    parts.append("<h2>Evidence</h2>")
    if labelled:
        names = sorted({e.evidence_id for e in labelled if e.evidence_id})
        items = "".join(f"<li><code>{_esc(name)}</code></li>" for name in names)
        parts.append(f'<ul class="plain">{items}</ul>')
    else:
        parts.append(
            '<p class="lede">This trajectory carries no evidence labels. It records how a '
            "belief moved, not what moved it, so no per-evidence ratio can be attributed "
            "to it.</p>"
        )

    parts.append("<h2>Reproduction</h2>")
    parts.append(f"<p><code>{_esc(case.generator)}</code></p>")
    parts.append(
        "<p><code>uv run python scripts/build_belief_site.py --out site/beliefs "
        "--metadata</code></p>"
    )

    provenance = [
        ("study", first.study_id),
        ("run", first.run_id),
        ("subject", f"{first.subject_id} ({first.subject_kind.value})"),
        ("model or cohort revision", first.model_or_cohort_revision),
        ("code revision", first.code_revision),
        ("configuration digest", first.config_digest),
        ("seed", str(first.seed)),
        ("maturity", trajectory.maturity.value),
        ("rights record", first.source_rights_id),
    ]
    rows = "\n".join(
        f'<tr><th scope="row">{_esc(name)}</th><td><code>{_esc(value)}</code></td></tr>'
        for name, value in provenance
    )
    parts.append("<h2>Provenance</h2>")
    parts.append(
        _scroll_table(
            "Where this trajectory came from",
            f"pv-{case.name}",
            '<thead><tr><th scope="col">field</th><th scope="col">value</th></tr></thead>\n'
            f"<tbody>\n{rows}\n</tbody>",
        )
    )

    parts.append(_caveat())
    parts.append("</main>")
    parts.append(_footer())
    return _page(f"{case.title} — belief-trajectory viewer", "\n".join(parts))


def render_index(cases: Sequence[TrajectoryCase]) -> str:
    """The index, including the deliberate empty state."""
    parts = [
        "<header>",
        '<p class="kicker">Belief-trajectory viewer · CFI-007</p>',
        "</header>",
        '<main id="main" tabindex="-1">',
        "<h1>Synthetic belief trajectories</h1>",
        '<p class="lede">Belief in a binary proposition, in log-odds, moving under the '
        "model families the Computational Finance of Intelligence bridge starts from. "
        "Each page shows one path, the estimators applied to it, and — where an estimator "
        "returned a number it cannot vouch for — what that number actually is.</p>",
    ]

    if not cases:
        parts.append(
            '<p class="lede">No trajectories were selected, so there is nothing to show. '
            "This is the viewer's empty state, rendered deliberately: a build that "
            "produces no pages says so, rather than producing a page that looks like a "
            "result.</p>"
        )
        parts.append(
            "<p><code>uv run python scripts/build_belief_site.py --out site/beliefs</code></p>"
        )
    else:
        items = []
        for case in ordered(cases):
            chip = {
                "clean": '<li class="tag-ok">recovered</li>',
                "degraded": '<li class="tag-bad">degraded</li>',
                "error": '<li class="tag-bad">not recorded</li>',
            }[case.state]
            count = f"<li>{len(case.fits)} fits</li>" if case.fits else "<li>no fits</li>"
            items.append(
                '<li class="card">\n'
                f"<h3>{_esc(case.title)}</h3>\n"
                f"<p>{_esc(case.blurb)}</p>\n"
                f'<ul class="meta">{chip}{count}</ul>\n'
                f'<p style="margin-top:.9rem"><a href="{_esc(case.name)}.html">'
                f"Open the {_esc(case.title.lower())} trajectory →</a></p>\n"
                "</li>"
            )
        parts.append(f'<ul class="cards">\n{"".join(items)}\n</ul>')

    parts.append(_caveat())
    parts.append("</main>")
    parts.append(_footer())
    return _page("Synthetic belief trajectories — belief-trajectory viewer", "\n".join(parts))
