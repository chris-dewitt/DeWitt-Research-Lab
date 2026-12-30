---
document_id: DRL-WEB-EMBEDS
title: "Site embeds"
version: 1.0.0
status: APPROVED OPERATING PROCEDURE
owner: Christopher Noxon DeWitt
last_updated: 2026-12-30
---


# Site embeds

Self-contained HTML for the Wix HTML component. Each file here is **generated
from committed run artifacts**, never hand-edited, so an embed cannot show a
number the repository cannot reproduce.

| Embed | Generator | Drift check |
|---|---|---|
| `atticusbench-explorer.html` | `scripts/build_bench_embed.py` | `--check` |

## Why generated rather than written

The site is the one place these numbers are read by people who will not clone
the repository. A hand-written embed drifts from the runs the moment either
changes, and the drift is invisible: the page still renders, it just lies. The
generator reads `runs/atticusbench/results.json` and every manifest under
`runs/atticusbench/models/`, so regenerating is the only way to change a figure.

```bash
uv run python scripts/build_bench_embed.py          # regenerate
uv run python scripts/build_bench_embed.py --check   # fail if it drifted
```

## Constraints these files are built to

- **No network.** No external scripts, stylesheets, fonts or images. A Wix HTML
  component is a sandboxed iframe, and a remote dependency is one the site does
  not control.
- **No content.** Only an allowlist of per-case fields reaches the page
  (`CASE_FIELDS` in the generator): ids, verdicts, codes and scores. No request
  text, tool arguments, evidence content, trace messages or model output. The
  records upstream are already minimised; the allowlist is restated here because
  this output is public.
- **Readable in both themes.** The component inherits nothing from the Wix
  theme, so the embed carries its own light and dark palettes and respects
  `prefers-color-scheme`, with a manual toggle.
- **Works at phone width.** The tables reflow and the bars stack.

## Putting one on the site

1. Regenerate and run `--check`.
2. Open the file, select all, copy.
3. In the Wix editor: Add → Embed Code → Embed HTML → Code, paste, set the
   component height to about 1100px on desktop and 1500px on mobile.
4. Publish, then open the live page and confirm the numbers match the
   `--check` output. The component does not re-render on a repository change:
   a changed run means repeating these steps.

## Known limitation

An embed is a snapshot of the runs at the moment it was generated. There is no
live link between the site and the repository, so a run committed after the
last paste is not on the site until someone repeats step 3. The `--check` mode
catches the file drifting from the runs; it cannot catch the *site* drifting
from the file.
