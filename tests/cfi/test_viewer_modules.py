"""Tests for the CFI-007 viewer's module split (DRL-071).

The viewer used to be one 1,478-line module. It is now a package split by
concern, with ``drl_cfi.viewer`` as a facade. These tests pin the two things
a split can silently break: that the facade re-exports the *same* objects the
submodules define (not copies that can drift), and that the public surface —
``__all__`` included — is exactly what the single module exposed.
"""

from __future__ import annotations

from drl_cfi import viewer
from drl_cfi.viewer import cases, diagnostics, geometry, page, panels, render, site

# The single module's __all__, verbatim. The split must not grow or shrink it:
# constants and panel builders were importable but unlisted, and stay that way.
EXPECTED_ALL = [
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


class TestFacadeSurface:
    def test_all_is_unchanged(self) -> None:
        assert viewer.__all__ == EXPECTED_ALL

    def test_every_all_name_is_importable_from_the_facade(self) -> None:
        for name in EXPECTED_ALL:
            assert hasattr(viewer, name), name

    def test_unlisted_but_importable_names_survive(self) -> None:
        # Imported by tests/cfi/test_viewer.py and scripts/build_belief_site.py
        # before the split, so they are part of the de facto surface.
        assert viewer.MAX_POLYLINE_POINTS == 800
        assert viewer.PAD_X == 6.0
        assert viewer.PAD_Y == 10.0
        assert viewer.VIEW_W == 720.0
        assert viewer.VIEW_H == 240.0
        assert viewer.ZERO_SCALE == 1e-12
        assert viewer.TABLE_ROWS == 24
        assert viewer.MAX_JUMP_RULES == 60
        assert viewer.JUMP_FRACTION_CEILING == 0.10


class TestFacadeIdentity:
    """Re-exports are the submodule objects themselves, never wrappers."""

    def test_geometry(self) -> None:
        assert viewer.ChartGeometry is geometry.ChartGeometry
        assert viewer.chart_geometry is geometry.chart_geometry

    def test_diagnostics(self) -> None:
        assert viewer.Diagnostic is diagnostics.Diagnostic
        assert viewer.diagnose_diffusion is diagnostics.diagnose_diffusion
        assert viewer.diagnose_ornstein_uhlenbeck is diagnostics.diagnose_ornstein_uhlenbeck
        assert viewer.diagnose_jump_diffusion is diagnostics.diagnose_jump_diffusion
        assert viewer.diagnose_bayesian is diagnostics.diagnose_bayesian
        assert viewer.diagnose_asymmetric_bayesian is diagnostics.diagnose_asymmetric_bayesian

    def test_panels(self) -> None:
        assert viewer.FitPanel is panels.FitPanel
        assert viewer.diffusion_panel is panels.diffusion_panel
        assert viewer.ornstein_uhlenbeck_panel is panels.ornstein_uhlenbeck_panel
        assert viewer.jump_diffusion_panel is panels.jump_diffusion_panel
        assert viewer.bayesian_panel is panels.bayesian_panel
        assert viewer.asymmetric_bayesian_panel is panels.asymmetric_bayesian_panel

    def test_cases(self) -> None:
        assert viewer.BeliefSiteError is cases.BeliefSiteError
        assert viewer.TrajectoryCase is cases.TrajectoryCase
        assert viewer.default_cases is cases.default_cases
        assert viewer.ordered is cases.ordered
        assert viewer.select_cases is cases.select_cases

    def test_render_and_site(self) -> None:
        assert viewer.render_case_page is render.render_case_page
        assert viewer.render_index is render.render_index
        assert viewer.build_site is site.build_site
        assert viewer.site_metadata is site.site_metadata


class TestSubmodulesStandAlone:
    """Each extracted module is usable without going through the facade."""

    def test_geometry_maps_zero_onto_the_reference_line(self) -> None:
        geo = geometry.chart_geometry([0.0, 1.0, 2.0], [-1.0, 0.0, 1.0])
        assert geo.points[1][1] == geo.zero_y

    def test_page_escaping_covers_quotes(self) -> None:
        assert page._esc('<a href="x">&</a>') == "&lt;a href=&quot;x&quot;&gt;&amp;&lt;/a&gt;"

    def test_cases_and_render_agree_on_the_empty_state(self) -> None:
        assert cases.select_cases(cases.default_cases(), empty=True) == ()
        assert "empty state" in render.render_index(())
