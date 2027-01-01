"""Page shell for the belief-trajectory viewer.

The stylesheet and the chrome every page shares — skip link, footer, the
standing synthetic-data caveat, and the keyboard-scrollable table wrapper.
Escaping lives here too: every interpolated value passes through ``_esc``.
Depends on nothing else in the viewer package.
"""

from __future__ import annotations

import html

_STYLE = """
:root {
  --canvas: #0b0b0c;
  --panel: #141416;
  --ink: #ede6d6;
  --muted: #9a948a;
  --line: #2a2a2e;
  --accent: #e0a94e;
  --ok: #7fb069;
  --bad: #d9694f;
  --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --sans: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 0;
  background: var(--canvas); color: var(--ink);
  font-family: var(--sans); line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 62rem; margin: 0 auto; padding: 2rem 1.25rem 5rem; }
a { color: var(--accent); text-underline-offset: 2px; }
a:focus-visible, button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
main:focus { outline: none; }
/* The skip link is the first focusable element and must be reachable, so it is
   moved off-screen rather than hidden — display:none would remove it from the
   tab order entirely, which is the bug this element exists to prevent. */
.skip {
  position: absolute; left: -9999px; top: 0;
  background: var(--panel); color: var(--ink);
  padding: .6rem .9rem; border: 1px solid var(--accent); border-radius: 2px;
  font-family: var(--mono); font-size: .8rem; z-index: 10;
}
.skip:focus { left: .5rem; top: .5rem; }
h1, h2, h3 { line-height: 1.2; font-weight: 600; }
h1 { font-size: clamp(1.5rem, 4vw, 2.1rem); margin: 0 0 .35rem; }
h2 { font-size: 1.15rem; margin: 2.5rem 0 .75rem; border-bottom: 1px solid var(--line);
     padding-bottom: .4rem; }
h3 { font-size: 1rem; margin: 0 0 .5rem; }
.kicker { font-family: var(--mono); font-size: .74rem; letter-spacing: .08em;
          text-transform: uppercase; color: var(--muted); margin: 0 0 1rem; }
nav { margin: 0 0 1.5rem; font-family: var(--mono); font-size: .78rem; }
.lede { color: var(--muted); max-width: 44rem; }
.meta { display: flex; flex-wrap: wrap; gap: .5rem; margin: 1rem 0 0; padding: 0;
        list-style: none; }
.meta li { font-family: var(--mono); font-size: .72rem; border: 1px solid var(--line);
           padding: .25rem .55rem; border-radius: 2px; color: var(--muted); }
/* These must outspecify `.meta li`, which sets colour and border on every tag. */
.meta li.tag-ok { color: var(--ok);
                  border-color: color-mix(in srgb, var(--ok) 45%, var(--line)); }
.meta li.tag-bad { color: var(--bad);
                   border-color: color-mix(in srgb, var(--bad) 45%, var(--line)); }
.meta li.tag-accent { color: var(--accent);
                      border-color: color-mix(in srgb, var(--accent) 45%, var(--line)); }
ul.cards { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr));
           margin: 1.5rem 0 0; padding: 0; list-style: none; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 3px;
        padding: 1.1rem 1.15rem; }
.card p { margin: 0 0 .8rem; color: var(--muted); font-size: .9rem; }
.chart-svg { display: block; width: 100%; height: auto; background: var(--panel);
             border: 1px solid var(--line); border-radius: 3px; }
.c-bg { fill: var(--panel); }
.c-zero { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 6 5;
          vector-effect: non-scaling-stroke; }
.c-jump { stroke: var(--bad); stroke-width: 1; stroke-dasharray: 2 4;
          vector-effect: non-scaling-stroke; }
.c-path { fill: none; stroke: var(--accent); stroke-width: 1.5; stroke-linejoin: round;
          stroke-linecap: round; vector-effect: non-scaling-stroke; }
figure { margin: 1.5rem 0 0; }
figcaption { color: var(--muted); font-size: .85rem; margin-top: .6rem; max-width: 44rem; }
table { width: 100%; border-collapse: collapse; font-size: .88rem; }
caption { text-align: left; font-family: var(--mono); font-size: .72rem;
          text-transform: uppercase; letter-spacing: .06em; color: var(--muted);
          padding-bottom: .5rem; }
th, td { text-align: left; padding: .5rem .6rem; border-bottom: 1px solid var(--line);
         vertical-align: top; }
th { font-family: var(--mono); font-size: .7rem; text-transform: uppercase;
     letter-spacing: .06em; color: var(--muted); font-weight: 500; }
tbody th[scope="row"] { text-transform: none; letter-spacing: 0; font-size: .78rem; }
tr.is-flagged td, tr.is-flagged th { color: var(--bad); }
code { font-family: var(--mono); font-size: .78rem; color: var(--muted);
       word-break: break-all; }
.scroll { overflow-x: auto; }
/* Negative offset so the ring is not clipped by the scroll container itself. */
.scroll:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: 3px;
         padding: 1.1rem 1.15rem; margin: 1.25rem 0 0; }
.panel.is-degraded { border-color: color-mix(in srgb, var(--bad) 45%, var(--line)); }
.panel.is-refused { border-color: color-mix(in srgb, var(--bad) 60%, var(--line)); }
.diagnostics { margin: 1rem 0 0; padding: 0; list-style: none; }
.diagnostics li { border-left: 2px solid var(--bad); padding: .5rem .8rem;
                  margin-bottom: .6rem; font-size: .88rem; color: var(--muted); }
.diagnostics strong { color: var(--bad); font-family: var(--mono); font-size: .78rem;
                      display: block; margin-bottom: .2rem; }
.verbatim { white-space: pre-wrap; margin: .6rem 0 0; }
.note { background: var(--panel); border-left: 2px solid var(--accent);
        padding: .9rem 1.1rem; margin: 1.5rem 0; font-size: .9rem; color: var(--muted); }
.note.note-bad { border-left-color: var(--bad); }
.note strong { color: var(--ink); }
ul.plain { padding-left: 1.1rem; color: var(--muted); font-size: .9rem; }
footer { margin-top: 4rem; padding-top: 1.25rem; border-top: 1px solid var(--line);
         font-family: var(--mono); font-size: .72rem; color: var(--muted); }
@media (prefers-reduced-motion: no-preference) {
  .card { transition: border-color .15s ease; }
  .card:hover { border-color: var(--accent); }
}
"""


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _page(title: str, body: str) -> str:
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n"
        f"<style>{_STYLE}</style>\n"
        "</head>\n<body>\n"
        '<a class="skip" href="#main">Skip to content</a>\n'
        f'<div class="wrap">\n{body}\n</div>\n'
        "</body>\n</html>\n"
    )


def _footer() -> str:
    return (
        "<footer>\n"
        "<p>Christopher Noxon DeWitt · Charlotte, North Carolina · Status: Prototype</p>\n"
        "<p>Independent student research artifact. UNC-Chapel Hill is identified "
        "for educational context and does not endorse this project.</p>\n"
        '<p><a href="https://www.dewitt-labs.com">Return to academic portfolio →</a></p>\n'
        "</footer>"
    )


def _caveat() -> str:
    """The standing disclosure, on every page without exception."""
    return (
        '<div class="note">\n'
        "<p><strong>Every path here is synthetic.</strong> These trajectories were "
        "generated by <code>drl_cfi.baselines</code> from a fixed seed. No human and no "
        "model was observed, no dataset is implicated, and each record says so in its "
        "own <code>source_rights_id</code>.</p>\n"
        "<p>The fits are reported <strong>without a verdict</strong>. Whether a given "
        "estimate is fit for a purpose depends on an estimand and a tolerance that a "
        "preregistered protocol fixes, and no protocol has passed the G3 gate. This "
        "viewer reports and stops.</p>\n"
        "</div>"
    )


def _scroll_table(caption: str, caption_id: str, inner: str) -> str:
    """Wrap a table so a keyboard user can actually scroll it.

    The region takes its accessible name from the caption, so a screen-reader
    user reaching it by tab knows which table they are in rather than hearing an
    unnamed scrollable region.
    """
    return (
        f'<div class="scroll" tabindex="0" role="region" aria-labelledby="{_esc(caption_id)}">\n'
        f'<table>\n<caption id="{_esc(caption_id)}">{_esc(caption)}</caption>\n'
        f"{inner}\n</table>\n</div>"
    )
