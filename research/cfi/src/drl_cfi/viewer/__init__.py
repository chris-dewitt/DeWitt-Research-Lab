"""Belief-trajectory viewer — the CFI-007 local instrument.

CFI-005 produced estimators and a recovery study, but both speak only in
terminal text. This module renders a belief path and the fits taken from it as
static HTML you can look at.

It exists because of one measurement. Fit the Ornstein-Uhlenbeck estimator to a
pure drifting walk and it reports a resting level of −16.53 log-odds — a
probability of 0.000000066 — for a path that never once dropped below even odds.
The number is not wrong; the model was simply asked a question the data cannot
answer, and nothing in the return value says so. **A viewer that printed that
level beside the others would be the same failure this laboratory has now
recorded twice: an instrument quietly producing a plausible number instead of
refusing.**

So every estimate here travels with diagnostics. A diagnostic is a statement
about *identifiability or resolution* — this output does not carry the
information its name implies — and never about whether a value is good.
``RecoveryReport`` deliberately carries no verdict because G3 has not been
passed, and this renderer inherits that: no page in the generated site contains a
threshold, a pass, or a failure.

The renderer is deliberately **not** re-exported from ``drl_cfi/__init__.py``.
That package's ``__all__`` is a curated numerical API; HTML generation is not
mathematics and does not belong in it.

Everything is stdlib and deterministic. Fixtures are generated from fixed seeds
rather than committed, so the seed *is* the fixture and cannot drift from the
code that produces it.

The implementation is split by concern — ``geometry`` (chart arithmetic),
``diagnostics`` (identifiability notes), ``panels`` (estimator output made
renderable), ``cases`` (seeded fixtures), ``page`` (shell and escaping),
``render`` (pages), and ``site`` (writing and metadata) — with dependencies
pointing one way, toward ``site``. This package facade re-exports the public names so
``from drl_cfi.viewer import ...`` keeps working exactly as it did when this
was a single module.
"""

from __future__ import annotations

from drl_cfi.viewer.cases import (
    BeliefSiteError,
    TrajectoryCase,
    default_cases,
    ordered,
    select_cases,
)
from drl_cfi.viewer.diagnostics import JUMP_FRACTION_CEILING as JUMP_FRACTION_CEILING
from drl_cfi.viewer.diagnostics import ZERO_SCALE as ZERO_SCALE
from drl_cfi.viewer.diagnostics import (
    Diagnostic,
    diagnose_asymmetric_bayesian,
    diagnose_bayesian,
    diagnose_diffusion,
    diagnose_jump_diffusion,
    diagnose_ornstein_uhlenbeck,
)
from drl_cfi.viewer.geometry import MAX_JUMP_RULES as MAX_JUMP_RULES
from drl_cfi.viewer.geometry import MAX_POLYLINE_POINTS as MAX_POLYLINE_POINTS
from drl_cfi.viewer.geometry import PAD_X as PAD_X
from drl_cfi.viewer.geometry import PAD_Y as PAD_Y
from drl_cfi.viewer.geometry import VIEW_H as VIEW_H
from drl_cfi.viewer.geometry import VIEW_W as VIEW_W
from drl_cfi.viewer.geometry import (
    ChartGeometry,
    chart_geometry,
)
from drl_cfi.viewer.panels import FitPanel
from drl_cfi.viewer.panels import asymmetric_bayesian_panel as asymmetric_bayesian_panel
from drl_cfi.viewer.panels import bayesian_panel as bayesian_panel
from drl_cfi.viewer.panels import diffusion_panel as diffusion_panel
from drl_cfi.viewer.panels import jump_diffusion_panel as jump_diffusion_panel
from drl_cfi.viewer.panels import ornstein_uhlenbeck_panel as ornstein_uhlenbeck_panel
from drl_cfi.viewer.render import TABLE_ROWS as TABLE_ROWS
from drl_cfi.viewer.render import render_case_page, render_index
from drl_cfi.viewer.site import build_site, site_metadata

__all__ = [
    "BeliefSiteError",
    "ChartGeometry",
    "Diagnostic",
    "FitPanel",
    "TrajectoryCase",
    "build_site",
    "chart_geometry",
    "default_cases",
    "diagnose_asymmetric_bayesian",
    "diagnose_bayesian",
    "diagnose_diffusion",
    "diagnose_jump_diffusion",
    "diagnose_ornstein_uhlenbeck",
    "ordered",
    "render_case_page",
    "render_index",
    "select_cases",
    "site_metadata",
]
