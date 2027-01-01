"""Site writing for the belief-trajectory viewer.

Writes the rendered pages to disk and describes what was published. The
metadata deliberately carries no timestamp, so the whole output stays
byte-identical across builds.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from drl_cfi.viewer.cases import TrajectoryCase, ordered
from drl_cfi.viewer.render import render_case_page, render_index


def build_site(cases: Sequence[TrajectoryCase], output_dir: Path) -> list[Path]:
    """Write the index and one page per case. Returns what was written, in order."""
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    index = output_dir / "index.html"
    index.write_text(render_index(cases), encoding="utf-8")
    written.append(index)
    for case in ordered(cases):
        page = output_dir / f"{case.name}.html"
        page.write_text(render_case_page(case), encoding="utf-8")
        written.append(page)
    return written


def site_metadata(cases: Sequence[TrajectoryCase]) -> dict[str, Any]:
    """Describe what was published.

    Deliberately carries no ``generated_at``. The whole output is byte-identical
    across builds, and a timestamp would be the one field that is not.
    """
    return {
        "case_count": len(cases),
        "cases": [
            {
                "name": case.name,
                "title": case.title,
                "state": case.state,
                "generator": case.generator,
                "fits": [
                    {
                        "model": panel.model,
                        "refused": panel.refused,
                        "diagnostics": [d.code for d in panel.diagnostics],
                    }
                    for panel in case.fits
                ],
            }
            for case in ordered(cases)
        ],
    }
