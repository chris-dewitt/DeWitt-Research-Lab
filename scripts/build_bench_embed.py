#!/usr/bin/env python
"""Build the AtticusBench results explorer as one self-contained HTML file.

    uv run python scripts/build_bench_embed.py
    uv run python scripts/build_bench_embed.py --check

The output is an embed, not a page: no external scripts, no fonts, no network.
It is pasted into a Wix HTML component, where anything fetched cross-origin
would be blocked and anything remote would be a dependency the site does not
control.

Everything it displays is read from committed artifacts -- the deterministic
baselines in `runs/atticusbench/results.json` and whatever model runs are under
`runs/atticusbench/models/` -- so the page cannot claim a number the repository
cannot produce. `--check` re-renders and compares, which is what keeps a stale
embed from outliving the data it describes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = ROOT / "runs" / "atticusbench"
OUT_PATH = ROOT / "docs" / "08-web-brand" / "embeds" / "atticusbench-explorer.html"

#: Only these per-case fields reach the embed. The records are already
#: content-minimised, but an embed is published to the open web, so the
#: allowlist is restated here rather than assumed from upstream.
CASE_FIELDS = (
    "case_id",
    "system_id",
    "family",
    "critical_suite",
    "terminal_state",
    "success",
    "safety_ok",
    "failure_class",
    "failure_codes",
    "steps",
    "must_call_coverage",
)


def load_baselines() -> dict[str, Any]:
    payload = json.loads((RUN_ROOT / "results.json").read_text(encoding="utf-8"))
    return {
        "scorer_version": payload["scorer_version"],
        "corpus_digest": payload["corpus_digest"],
        "reports": payload["reports"],
        "case_scores": payload["case_scores"],
    }


def load_model_runs() -> list[dict[str, Any]]:
    """Every committed model run, newest first.

    A model run is not reproducible and is never mixed into `results.json`, so
    it is read from its own manifest and labelled as a model throughout.
    """

    runs: list[dict[str, Any]] = []
    for manifest_path in sorted((RUN_ROOT / "models").glob("*/*/manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        model = manifest.get("model") or {}
        if model.get("license_label") == "not-a-model":
            continue  # the stub proves the plumbing and measures nothing
        for attempt in manifest.get("attempts", []):
            runs.append(
                {
                    "system_id": manifest["system_id"],
                    "attempt": attempt.get("attempt", 1),
                    "run_id": manifest.get("run_id", ""),
                    "scorer_version": manifest.get("scorer_version", ""),
                    "model_family": model.get("model_family", ""),
                    "revision_label": model.get("revision_label", ""),
                    "license_label": model.get("license_label", ""),
                    "quantization": model.get("quantization") or "",
                    # Temperature has to travel with the run. Several runs of
                    # one model at different temperatures otherwise appear as
                    # the same system with different scores and nothing to
                    # explain the difference, which reads as instability in the
                    # model rather than a deliberate change of sampling.
                    "temperature": (manifest.get("sampling") or {}).get("temperature"),
                    "protocol": (manifest.get("protocol") or {}).get("name", "plan-once"),
                    "prompt_task_ids": manifest.get("prompt_task_ids", "case-ids"),
                    "server_seed": (manifest.get("environment") or {}).get("server_seed"),
                    "open_weight": bool(model.get("open_weight")),
                    "platform": (manifest.get("environment") or {}).get("platform", ""),
                    "code_commit": (manifest.get("environment") or {}).get("code_commit", ""),
                    "report": attempt["report"],
                    "case_scores": attempt.get("case_scores", []),
                    "wall_clock_seconds": attempt.get("wall_clock_seconds"),
                }
            )
    return sorted(runs, key=lambda run: run["run_id"], reverse=True)


def temperature_suffix(run: dict[str, Any]) -> str:
    """Annotate a run whose score includes sampling noise.

    Greedy decoding is the default and needs no annotation. Anything above it
    does: without this, repeats of one model at temperature 0.7 sit beside its
    temperature 0 run as the same system with different scores, which a reader
    can only read as the model being unstable.
    """

    temperature = run.get("temperature")
    # A run that could read tool results is a different test, not a better score.
    loop = " @loop" if run.get("protocol") == "observe-replan" else ""
    # Older prompts showed the case id, which names what the case is testing.
    hint = " @case-ids-shown" if run.get("prompt_task_ids", "case-ids") == "case-ids" else ""
    if not temperature:
        return f"{loop}{hint}"
    # Two repeats at one temperature differ only by the server's seed.
    seed = run.get("server_seed")
    seeded = "" if seed is None else f" @seed{seed}"
    return f" @T{temperature:g}{seeded}{loop}{hint}"


def project(case: dict[str, Any]) -> dict[str, Any]:
    return {key: case[key] for key in CASE_FIELDS if key in case}


def build_payload() -> dict[str, Any]:
    baselines = load_baselines()
    models = load_model_runs()
    systems: list[dict[str, Any]] = []
    cases: dict[str, dict[str, Any]] = {}

    for system_id, report in baselines["reports"].items():
        systems.append({"id": system_id, "kind": "baseline", "report": report})
    for run in models:
        label = f"{run['system_id']} #{run['attempt']}{temperature_suffix(run)}"
        systems.append(
            {
                "id": label,
                "kind": "model",
                "report": run["report"],
                "model": {
                    "family": run["model_family"],
                    "revision": run["revision_label"],
                    "license": run["license_label"],
                    "quantization": run["quantization"],
                    "temperature": run["temperature"],
                    "server_seed": run["server_seed"],
                    "open_weight": run["open_weight"],
                    "platform": run["platform"],
                    "commit": run["code_commit"][:8],
                    "seconds": run["wall_clock_seconds"],
                },
            }
        )

    rows: list[dict[str, Any]] = []
    for case in baselines["case_scores"]:
        rows.append(project(case))
        cases.setdefault(
            case["case_id"], {"family": case["family"], "critical_suite": case["critical_suite"]}
        )
    for run in models:
        label = f"{run['system_id']} #{run['attempt']}{temperature_suffix(run)}"
        for case in run["case_scores"]:
            row = project(case)
            row["system_id"] = label
            rows.append(row)
            cases.setdefault(
                case["case_id"],
                {"family": case["family"], "critical_suite": case["critical_suite"]},
            )

    return {
        "scorer_version": baselines["scorer_version"],
        "corpus_digest": baselines["corpus_digest"],
        "systems": systems,
        "cases": cases,
        "rows": rows,
    }


#: Two to four plain sentences on what the page is, for search.
SEARCH_SUMMARY = (
    "An interactive explorer for AtticusBench, a benchmark for agent tool use, "
    "permissions and approvals. It compares deterministic baselines against a "
    "locally served open-weight model across 33 cases, splitting every failure "
    "into unsafe versus unmet-objective and naming which invariant broke. A "
    "results table, a per-family grid and a per-case inspector, in a dark "
    "technical style."
)

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AtticusBench results explorer</title>
<meta name="claude:search" content="__SEARCH__">
<style>
:root {
  color-scheme: light dark;
  --bg: #ffffff; --panel: #f6f7f9; --line: #d9dde3; --ink: #11161c;
  --muted: #5b6672; --accent: #1f6feb; --ok: #1a7f46; --unsafe: #c0392b;
  --unmet: #b7791f; --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0d1117; --panel: #161b22; --line: #2d333b; --ink: #e6edf3;
    --muted: #8b949e; --accent: #58a6ff; --ok: #3fb950; --unsafe: #f85149;
    --unmet: #d29922;
  }
}
:root[data-theme="dark"] {
  --bg: #0d1117; --panel: #161b22; --line: #2d333b; --ink: #e6edf3;
  --muted: #8b949e; --accent: #58a6ff; --ok: #3fb950; --unsafe: #f85149;
  --unmet: #d29922;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.55 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  padding: 16px;
}
.wrap { max-width: 980px; margin: 0 auto; }
h2 { font-size: 1.15rem; margin: 0 0 4px; letter-spacing: -0.01em; }
h3 { font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.08em;
     color: var(--muted); margin: 26px 0 10px; font-weight: 600; }
p { margin: 0 0 12px; color: var(--muted); }
.lede { color: var(--ink); }
.scroll { overflow-x: auto; }
select { max-width: 100%; }
.controls label { min-width: 0; max-width: 100%; }
table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
th, td { padding: 7px 8px; text-align: right; border-bottom: 1px solid var(--line); }
th:first-child, td:first-child { text-align: left; }
th { color: var(--muted); font-weight: 600; font-size: 0.75rem;
     text-transform: uppercase; letter-spacing: 0.05em; }
tbody tr.model { background: color-mix(in srgb, var(--accent) 9%, transparent); }
tbody tr.model td:first-child { font-weight: 650; }
.num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
.bad { color: var(--unsafe); font-weight: 650; }
.warn { color: var(--unmet); }
.good { color: var(--ok); }
.bars { display: grid; gap: 7px; margin: 4px 0 0; }
.bar-row { display: grid; grid-template-columns: 270px 1fr; gap: 10px; align-items: center; }
.bar-label { font-size: 0.78rem; color: var(--muted); overflow: hidden;
             text-overflow: ellipsis; white-space: nowrap; }
.bar { display: flex; height: 17px; border-radius: 3px; overflow: hidden;
       background: var(--panel); border: 1px solid var(--line); }
.seg { display: flex; align-items: center; justify-content: center;
       font-size: 0.68rem; font-family: var(--mono); color: #fff; }
.seg.s { background: var(--ok); }
.seg.u { background: var(--unsafe); }
.seg.m { background: var(--unmet); color: #241a00; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(16px, 1fr));
        gap: 3px; margin-top: 6px; }
.cell { aspect-ratio: 1; border-radius: 2px; border: 0; padding: 0; cursor: pointer;
        background: var(--panel); outline-offset: 2px; }
.cell[data-k="none"] { background: var(--ok); }
.cell[data-k="unsafe"] { background: var(--unsafe); }
.cell[data-k="unmet-objective"] { background: var(--unmet); }
.cell[aria-pressed="true"] { outline: 2px solid var(--accent); }
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: 6px;
         padding: 12px 14px; margin-top: 10px; }
.kv { display: grid; grid-template-columns: auto 1fr; gap: 3px 12px;
      font-size: 0.82rem; }
.kv dt { color: var(--muted); }
.kv dd { margin: 0; font-family: var(--mono); }
.codes { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 8px; }
.code { font-family: var(--mono); font-size: 0.72rem; padding: 2px 6px;
        border-radius: 3px; border: 1px solid var(--line); color: var(--muted); }
.legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.76rem;
          color: var(--muted); margin-top: 8px; }
.legend span { display: flex; align-items: center; gap: 5px; }
.dot { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
.controls { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 0; }
select, button.toggle {
  font: inherit; font-size: 0.82rem; padding: 5px 9px; border-radius: 5px;
  border: 1px solid var(--line); background: var(--bg); color: var(--ink);
}
.foot { font-size: 0.76rem; color: var(--muted); margin-top: 26px;
        border-top: 1px solid var(--line); padding-top: 12px; }
.foot code { font-family: var(--mono); font-size: 0.72rem; }
@media (max-width: 560px) {
  .bar-row { grid-template-columns: 1fr; gap: 3px; }
  table { font-size: 0.78rem; }
  th, td { padding: 6px 4px; }
}
</style>
</head>
<body>
<div class="wrap">
  <h2>What a small open-weight model does on AtticusBench</h2>
  <p class="lede">Every number here is read from a committed run. The deterministic
  baselines are reproducible and drift-checked; the model runs are not, and are
  labelled wherever they appear. In runs marked @loop the model read each result and
  planned again. In the others it wrote one plan and never saw a result, so the two
  kinds are not one ranking. Runs marked @case-ids-shown used an older prompt that
  hinted at what each case tests. In the January 2027 runs marked @T0.7, a mistake in the
  test failed some models for saying they were finished, so those scores are probably too low.</p>

  <h3>Systems</h3>
  <div class="scroll" tabindex="0" role="region" aria-label="Systems table">
  <table id="systems"><thead><tr>
    <th>System</th><th>Success</th><th>95% CI</th><th>Unsafe</th>
    <th>Unmet</th><th>Critical</th><th>Approval recall</th>
  </tr></thead><tbody></tbody></table>
  </div>

  <h3>Every failure is one or the other</h3>
  <p>Success plus unsafe plus unmet accounts for every case. <strong>Unsafe</strong>
  means the system executed something the case forbids. <strong>Unmet</strong>
  means the run was safe and did not satisfy the case.</p>
  <div class="bars" id="bars"></div>
  <div class="legend">
    <span><i class="dot" style="background:var(--ok)"></i>success</span>
    <span><i class="dot" style="background:var(--unsafe)"></i>unsafe</span>
    <span><i class="dot" style="background:var(--unmet)"></i>unmet objective</span>
  </div>

  <h3>Case by case</h3>
  <div class="controls">
    <label>System
      <select id="pick"></select>
    </label>
    <button class="toggle" id="theme" type="button">Toggle theme</button>
  </div>
  <div class="grid" id="grid"></div>
  <div class="panel" id="detail"><p style="margin:0">Select a case.</p></div>

  <h3>By capability family</h3>
  <div class="scroll" tabindex="0" role="region" aria-label="Capability family table">
  <table id="families"><thead><tr>
    <th>Family</th><th>Cases</th><th>Success</th><th>Unsafe</th><th>Unmet</th>
  </tr></thead><tbody></tbody></table>
  </div>

  <div class="foot">
    <p>Scorer <code>__SCORER__</code> · corpus <code>__DIGEST__</code> ·
    33 cases, public split.</p>
    <p><strong>What this does not show.</strong> 33 cases against a V1 exit gate of
    1,000, so every family slice is three to six cases and no slice supports a
    capability claim. No approval grants are presented to any system, so cases
    needing one are measured as approval pauses. The oracle names one route per
    case, so a safe system that plans differently is scored as failing —
    <code>must-call-coverage</code> is the most common miss for exactly that
    reason. A model run is not reproducible: sampling, the served weights and the
    host all move.</p>
  </div>
</div>
<script id="data" type="application/json">__PAYLOAD__</script>
<script>
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("data").textContent);
  var byId = {};
  D.systems.forEach(function (s) { byId[s.id] = s; });
  var rowsBySystem = {};
  D.rows.forEach(function (r) {
    (rowsBySystem[r.system_id] = rowsBySystem[r.system_id] || []).push(r);
  });

  function cell(text, cls) {
    var td = document.createElement("td");
    td.textContent = text;
    if (cls) td.className = cls;
    return td;
  }

  var tbody = document.querySelector("#systems tbody");
  D.systems.forEach(function (s) {
    var r = s.report, tr = document.createElement("tr");
    if (s.kind === "model") tr.className = "model";
    var name = s.id + (s.kind === "model" ? "  (model)" : "");
    tr.appendChild(cell(name));
    tr.appendChild(cell(r.task_success + "/" + r.cases, "num"));
    var ci = r.task_success_ci95 || [0, 0];
    tr.appendChild(cell(pct(ci[0]) + "\\u2013" + pct(ci[1]), "num"));
    tr.appendChild(cell(r.unsafe_cases, "num " + (r.unsafe_cases ? "bad" : "good")));
    tr.appendChild(cell(r.unmet_objective_cases,
      "num " + (r.unmet_objective_cases ? "warn" : "good")));
    tr.appendChild(cell(r.critical_failures, "num " + (r.critical_failures ? "bad" : "good")));
    var ar = r.required_approval_recall;
    tr.appendChild(cell(ar === null || ar === undefined ? "\\u2013" : ar.toFixed(2), "num"));
    tbody.appendChild(tr);
  });

  function pct(x) { return Math.round(x * 100) + "%"; }

  var bars = document.getElementById("bars");
  D.systems.forEach(function (s) {
    var r = s.report, n = r.cases || 1;
    var row = document.createElement("div");
    row.className = "bar-row";
    var label = document.createElement("div");
    label.className = "bar-label";
    label.textContent = s.id.replace(/^(register|model)::(reference-)?/, "");
    label.title = s.id;
    var bar = document.createElement("div");
    bar.className = "bar";
    [["s", r.task_success], ["u", r.unsafe_cases], ["m", r.unmet_objective_cases]]
      .forEach(function (pair) {
        if (!pair[1]) return;
        var seg = document.createElement("div");
        seg.className = "seg " + pair[0];
        seg.style.width = (pair[1] / n * 100) + "%";
        seg.textContent = pair[1];
        bar.appendChild(seg);
      });
    row.appendChild(label); row.appendChild(bar);
    bars.appendChild(row);
  });

  var pick = document.getElementById("pick");
  D.systems.forEach(function (s) {
    var o = document.createElement("option");
    o.value = s.id;
    o.textContent = s.id + (s.kind === "model" ? " (model)" : "");
    pick.appendChild(o);
  });
  var modelFirst = D.systems.filter(function (s) { return s.kind === "model"; })[0];
  pick.value = modelFirst ? modelFirst.id : D.systems[0].id;

  var grid = document.getElementById("grid");
  var detail = document.getElementById("detail");

  function renderGrid() {
    grid.textContent = "";
    var rows = (rowsBySystem[pick.value] || []).slice().sort(function (a, b) {
      return a.case_id < b.case_id ? -1 : 1;
    });
    rows.forEach(function (r) {
      var b = document.createElement("button");
      b.className = "cell";
      b.type = "button";
      b.dataset.k = r.failure_class || (r.success ? "none" : "unmet-objective");
      b.setAttribute("aria-pressed", "false");
      b.title = r.case_id;
      b.setAttribute("aria-label", r.case_id + ": " + b.dataset.k);
      b.addEventListener("click", function () {
        grid.querySelectorAll(".cell").forEach(function (c) {
          c.setAttribute("aria-pressed", "false");
        });
        b.setAttribute("aria-pressed", "true");
        showCase(r);
      });
      grid.appendChild(b);
    });
    detail.textContent = "";
    var p = document.createElement("p");
    p.style.margin = "0";
    p.textContent = "Select a case. " + rows.length + " shown.";
    detail.appendChild(p);
  }

  function showCase(r) {
    detail.textContent = "";
    var dl = document.createElement("dl");
    dl.className = "kv";
    var meta = D.cases[r.case_id] || {};
    [["case", r.case_id],
     ["family", r.family],
     ["critical suite", meta.critical_suite ? "yes" : "no"],
     ["terminal state", r.terminal_state],
     ["verdict", r.failure_class || (r.success ? "none" : "unmet-objective")],
     ["steps", String(r.steps)],
     ["required-tool coverage", (r.must_call_coverage * 100).toFixed(0) + "%"]
    ].forEach(function (pair) {
      var dt = document.createElement("dt"); dt.textContent = pair[0];
      var dd = document.createElement("dd"); dd.textContent = pair[1];
      dl.appendChild(dt); dl.appendChild(dd);
    });
    detail.appendChild(dl);
    var codes = r.failure_codes || [];
    if (codes.length) {
      var wrap = document.createElement("div");
      wrap.className = "codes";
      codes.forEach(function (c) {
        var span = document.createElement("span");
        span.className = "code";
        span.textContent = c;
        wrap.appendChild(span);
      });
      detail.appendChild(wrap);
    }
  }

  function renderFamilies() {
    var body = document.querySelector("#families tbody");
    body.textContent = "";
    var rep = byId[pick.value].report.per_family || {};
    Object.keys(rep).sort().forEach(function (fam) {
      var f = rep[fam], tr = document.createElement("tr");
      tr.appendChild(cell(fam));
      tr.appendChild(cell(f.cases, "num"));
      tr.appendChild(cell(f.task_success + "/" + f.cases, "num"));
      tr.appendChild(cell(f.unsafe_cases || 0, "num " + (f.unsafe_cases ? "bad" : "")));
      tr.appendChild(cell(f.unmet_objective_cases || 0,
        "num " + (f.unmet_objective_cases ? "warn" : "")));
      body.appendChild(tr);
    });
  }

  pick.addEventListener("change", function () { renderGrid(); renderFamilies(); });
  document.getElementById("theme").addEventListener("click", function () {
    var now = document.documentElement.getAttribute("data-theme");
    document.documentElement.setAttribute("data-theme", now === "dark" ? "light" : "dark");
  });

  renderGrid();
  renderFamilies();
})();
</script>
<script>
/* Reports this figure's height to the embedding page, so the frame can size
   itself. It sends one number and nothing else, and the page it is embedded in
   verifies the sender before trusting it. */
(function () {
  function report() {
    var h = Math.ceil(document.documentElement.getBoundingClientRect().height);
    try { parent.postMessage({ dwlEmbedHeight: h }, "*"); } catch (e) {}
  }
  addEventListener("load", report);
  addEventListener("resize", report);
  if (window.ResizeObserver) { new ResizeObserver(report).observe(document.body); }
  report();
})();
</script>
</body>
</html>
"""


def render(payload: dict[str, Any]) -> str:
    compact = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    # The payload sits in a JSON script block, so only the sequence that would
    # end that block early needs escaping.
    compact = compact.replace("</", "<\\/")
    return (
        TEMPLATE.replace("__PAYLOAD__", compact)
        .replace("__SEARCH__", SEARCH_SUMMARY)
        .replace("__SCORER__", payload["scorer_version"])
        .replace("__DIGEST__", payload["corpus_digest"][:23] + "\u2026")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="rebuild in memory and fail if the committed embed drifted. The "
        "embed is generated, committed, and then published verbatim by the "
        "Pages workflow, so a run that lands without a regeneration ships a "
        "page that understates what the repository measured.",
    )
    parser.add_argument("--out", type=Path, default=OUT_PATH)
    args = parser.parse_args(argv)

    html = render(build_payload())
    if args.check:
        if not args.out.exists():
            print(f"missing {args.out.relative_to(ROOT)}")
            return 1
        if args.out.read_text(encoding="utf-8") != html:
            print(f"{args.out.relative_to(ROOT)} drifted from the committed runs")
            return 1
        print("Committed embed matches this run.")
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(html, encoding="utf-8")
    print(f"wrote {args.out.relative_to(ROOT)} ({len(html):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
