#!/usr/bin/env python3
"""C²oBra report: main HTML page. CSS and JavaScript live in src/report_assets/."""

import os
from datetime import datetime

from assets import read_asset


def _color(pct):
    return "#16a34a" if pct >= 80 else "#d97706" if pct >= 50 else "#dc2626"


def _donut_svg(full, partial, none):
    """Ring of FULL / PARTIAL / NONE decisions as inline SVG (works offline, no chart library).
    The circle's circumference is 100, so each arc length is the share in percent."""
    total = full + partial + none
    arcs, offset = "", 25          # 25 = start at 12 o'clock
    for n, color in ((full, "#16a34a"), (partial, "#d97706"), (none, "#dc2626")):
        if total and n:
            share = n / total * 100
            arcs += (f'<circle r="15.9155" cx="21" cy="21" fill="none" stroke="{color}" stroke-width="5" '
                     f'stroke-dasharray="{share:.3f} {100 - share:.3f}" stroke-dashoffset="{offset:.3f}"/>')
            offset -= share
    return (f'<svg class="donut" viewBox="0 0 42 42" role="img" aria-label="{full} full, {partial} partial, {none} not covered">'
            f'<circle r="15.9155" cx="21" cy="21" fill="none" stroke="var(--border)" stroke-width="5"/>{arcs}'
            f'<text x="21" y="20.5" class="donut-num">{total}</text><text x="21" y="26" class="donut-sub">decisions</text></svg>')


def _hbars(items):
    """items: [(label, value text, percent 0-100, color)] -> rows of label | bar | value."""
    return "".join(
        f'<div class="hbar-row"><span class="hbar-label">{label}</span>'
        f'<span class="hbar-track"><span class="hbar-fill" style="width:{p:.1f}%;background:{color}"></span></span>'
        f'<span class="hbar-val">{val}</span></div>'
        for label, val, p, color in items)


def _type_items(rows):
    by = {}
    for r in rows:
        t = by.setdefault(r["type"].replace("_statement", "").replace("_", "-"), [0, 0])
        t[0] += r["edges_hit"]; t[1] += r["edges_total"]
    items = []
    for name in sorted(by):
        hit, tot = by[name]
        p = hit / tot * 100 if tot else 0
        items.append((f"<code>{name}</code>", f"{hit}/{tot} &middot; {p:.0f}%", p, _color(p)))
    return items


def _status_items(test_inputs):
    colors = {"pass": "#16a34a", "partial": "#d97706", "timeout": "#dc2626", "crash": "#78909c"}
    cnt = {k: 0 for k in colors}
    for t in test_inputs or []:
        s = str(t.get("status", "pass")).lower()
        cnt[s if s in cnt else "pass"] += 1
    tot = sum(cnt.values())
    return tot, [(k.capitalize(), str(v), v / tot * 100 if tot else 0, colors[k]) for k, v in cnt.items()]


def _missing_list(rows, src_basename):
    """One line per decision that still misses a branch, naming the side that was never taken."""
    items = ""
    for r in sorted((r for r in rows if r["status"] != "FULL"),
                    key=lambda r: (r["line"] == "?", int(r["line"]) if r["line"] != "?" else 0)):
        sides = []
        if r["true_edge"] and r["true_count"] == 0:
            sides.append(r.get("true_label") or "true")
        if r["false_edge"] and r["false_count"] == 0:
            sides.append(r.get("false_label") or "false")
        btype = r["type"].replace("_statement", "").replace("_", "-")
        line = f'line {r["line"]}'
        if src_basename and r["line"] != "?":
            line = f'<a href="{src_basename}#line-{r["line"]}" target="c2obra-source">line {r["line"]}</a>'
        cls = "partial" if r["status"] == "PARTIAL" else "none"
        items += (f'<li class="{cls}"><span class="miss-line">{line}</span><code>{btype}</code>'
                  f'<span class="miss-why">never taken: <strong>{", ".join(sides)}</strong></span>'
                  f'<span class="status {cls}">{r["status"]}</span></li>')
    return items


def write_html(rows, totals, output_path, source_file, source_html_name=None, test_inputs=None, no_summary=False):
    """totals: (covered edges, total edges) from edges.edge_coverage()."""
    covered_edges, total_edges = totals
    pct      = (covered_edges / total_edges * 100) if total_edges > 0 else 0
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    bar_color = _color(pct)

    back_button = "" if no_summary else '<a href="summary_report.html" class="nav-btn">\u2190 Back to Summary</a>'

    source_btn = ""
    if source_html_name:
        src_basename = os.path.basename(source_html_name)
        source_btn = f'<a href="{src_basename}" class="nav-btn">&#128196; View Source</a>'

    # ── Test inputs section (collapsible) ────────────────────────────────────
    if test_inputs is None:
        inputs_html = """
<div class="info-banner">
  <span class="info-icon">&#8505;&#65039;</span>
  <span>No test inputs available \u2014 Sikraken was not run (CI mode or no <code>__VERIFIER_nondet</code> calls). Binary was executed once with no inputs.</span>
</div>"""
    elif len(test_inputs) == 0:
        inputs_html = """
<div class="info-banner">
  <span class="info-icon">&#8505;&#65039;</span>
  <span>Test inputs log is empty.</span>
</div>"""
    else:
        input_rows = "".join(
            f'<tr>'
            f'<td class="tc-cell">{t["test_case"]}</td>'
            f'<td><code class="input-code">{ ", ".join(t["inputs"]) if t["inputs"] else "(no inputs)" }</code></td>'
            f'<td><span class="run-status run-status-{t.get("status","pass")}">{t.get("status","pass").upper()}</span></td>'
            f'</tr>'
            for t in test_inputs
        )
        inputs_html = f"""
<div class="collapsible-section{" open" if len(test_inputs) <= 20 else ""}" id="inputs-section">
  <button class="section-toggle" onclick="toggleSection('inputs-section')" aria-expanded="true">
    <span class="toggle-icon">&#9660;</span>
    <span class="section-toggle-title">&#128203; Test Inputs</span>
    <span class="section-badge">{len(test_inputs)} test case{"s" if len(test_inputs) != 1 else ""}</span>
  </button>
  <div class="section-body">
    <table class="inputs-table">
      <thead><tr>
        <th>Test Case</th><th>Inputs</th><th>Status</th>
      </tr></thead>
      <tbody>{input_rows}</tbody>
    </table>
  </div>
</div>"""

    has_labels  = any(r.get("label") for r in rows)
    status_col  = 6 if has_labels else 5
    label_th    = '<th onclick="sortTable(3)">Case</th>' if has_labels else ""
    tc_idx      = 4 if has_labels else 3
    fc_idx      = 5 if has_labels else 4
    headers_js  = '["ID","Line","Type","Case","True hits","False hits","Status"]' if has_labels else '["ID","Line","Type","True hits","False hits","Status"]'

    table_rows = ""
    for r in rows:
        row_class = {"FULL": "full", "PARTIAL": "partial"}.get(r["status"], "none")

        btype  = r["type"].replace("_statement", "").replace("_", "-")
        status = r["status"]
        t_label = r.get("true_label",  "")
        f_label = r.get("false_label", "")

        t_badge = f'<span class="badge hit"  title="{t_label}">{r["true_count"]}</span>'  if r["true_count"]  > 0 else f'<span class="badge miss" title="{t_label}">0</span>'
        f_badge = f'<span class="badge hit"  title="{f_label}">{r["false_count"]}</span>' if r["false_count"] > 0 else f'<span class="badge miss" title="{f_label}">0</span>'
        # A counter side that is not an edge (a switch label's false side): show its count, greyed out
        if not r["true_edge"]:
            t_badge = f'<span class="badge" style="opacity:0.45" title="not an edge">{r["true_count"]}</span>'
        if not r["false_edge"]:
            f_badge = f'<span class="badge" style="opacity:0.45" title="not an edge (switch label: only its true edge counts)">{r["false_count"]}</span>'

        edge_label_html = ""
        if t_label and f_label:
            t_color = "#16a34a" if r["true_count"]  > 0 else "#ef9a9a"
            f_color = "#16a34a" if r["false_count"] > 0 else "#ef9a9a"
            edge_label_html = (
                f'<div style="font-size:0.73em;margin-top:0.3em;opacity:0.85;line-height:1.4">'
                f'<span style="color:{t_color}">T: {t_label}</span>'
                f'<span style="margin:0 0.4em;opacity:0.4">|</span>'
                f'<span style="color:{f_color}">F: {f_label}</span>'
                f'</div>'
            )

        label_td = f'<td><code>{r.get("label","")}</code></td>' if has_labels else ""

        src_basename_for_link = os.path.basename(source_html_name) if source_html_name else ""
        src_link = f'{src_basename_for_link}#line-{r["line"]}' if src_basename_for_link and r["line"] != "?" else ""
        onclick  = f"onclick=\"window.open('{src_link}','c2obra-source')\"" if src_link else ""
        cursor   = 'style="cursor:pointer"' if src_link else ""

        table_rows += (
            f'<tr class="{row_class}" data-status="{status}" {onclick} {cursor}>'
            f'<td>{r["branch_id"]}</td>'
            f'<td>{r["line"]}</td>'
            f'<td><code>{btype}</code>{edge_label_html}</td>'
            f'{label_td}'
            f'<td>{t_badge}</td>'
            f'<td>{f_badge}</td>'
            f'<td><span class="status {row_class}">{status}</span></td>'
            f'</tr>'
        )

    n_full    = sum(r["status"] == "FULL"    for r in rows)
    n_partial = sum(r["status"] == "PARTIAL" for r in rows)
    n_none    = sum(r["status"] == "NONE"    for r in rows)
    n_runs, status_items = _status_items(test_inputs)
    missing_items = _missing_list(rows, os.path.basename(source_html_name) if source_html_name else "")
    if missing_items:
        n_miss = n_partial + n_none
        missing_html = f"""<div class="collapsible-section open" id="missing-section">
  <button class="section-toggle" onclick="toggleSection('missing-section')" aria-expanded="true">
    <span class="toggle-icon">&#9660;</span>
    <span class="section-toggle-title">&#127919; Uncovered branches</span>
    <span class="section-badge">{n_miss} decision{"s" if n_miss != 1 else ""} &middot; {total_edges - covered_edges} branch{"es" if total_edges - covered_edges != 1 else ""}</span>
  </button>
  <div class="section-body"><ul class="miss-list">{missing_items}</ul></div>
</div>"""
    else:
        missing_html = '<div class="info-banner"><span class="info-icon">&#9989;</span><span>Every branch is covered.</span></div>'

    CSS = read_asset("report_assets", "report.css", bar_color=bar_color, pct=f"{pct:.1f}")
    JS  = read_asset("report_assets", "report.js", status_col=status_col, headers_js=headers_js,
                 tc_idx=tc_idx, fc_idx=fc_idx)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>C\u00b2oBra \u2014 {os.path.basename(source_file)}</title>
<script>
  (function(){{
    const t=(function(){{try{{return localStorage.getItem("theme")}}catch(e){{return null}}}}())||"dark";
    document.documentElement.setAttribute("data-theme",t);
  }})();
</script>
<style>
{CSS}
</style>
</head>
<body>

<!-- ── Topbar ────────────────────────────────────────────── -->
<div class="topbar">
  <div class="topbar-left">
    {back_button}
    {source_btn}
  </div>
  <div class="topbar-right">
    <button class="toggle-btn" id="themeBtn" onclick="toggleTheme()">\u2600\ufe0f Light</button>
  </div>
</div>

<div class="page">

<!-- ── File meta ─────────────────────────────────────────── -->
<div class="file-meta">
  <strong>{source_file}</strong>
  <span class="sep">&nbsp;|&nbsp;</span>
  Generated: {date_str}
</div>

<!-- ── Progress bar ──────────────────────────────────────── -->
<div class="bar-wrap">
  <div class="bar-label">
    <span><strong>Branch Coverage</strong></span>
    <span>{covered_edges}/{total_edges} branches &nbsp;&middot;&nbsp; {total_edges - covered_edges} uncovered &nbsp;&mdash;&nbsp; <strong style="color:{bar_color}">{pct:.1f}%</strong></span>
  </div>
  <div class="bar-bg"><div class="bar-fg"></div></div>
</div>

<!-- ── Analytics (collapsible) ───────────────────────────── -->
<div class="section-heading">Analytics</div>
<div class="collapsible-section open" id="analytics-section">
  <button class="section-toggle" onclick="toggleSection('analytics-section')" aria-expanded="true">
    <span class="toggle-icon">&#9660;</span>
    <span class="section-toggle-title">&#128202; Coverage Charts</span>
    <span class="section-badge">3 charts</span>
  </button>
  <div class="section-body">
    <div class="charts-grid">
      <div class="chart-card">
        <div class="chart-title">Decision Breakdown</div>
        <div class="chart-subtitle">Full / Partial / Not covered</div>
        <div class="donut-wrap">{_donut_svg(n_full, n_partial, n_none)}
          <div class="chart-legend">
            <div class="chart-legend-item"><div class="chart-legend-dot" style="background:#16a34a"></div><span>Full: <strong>{n_full}</strong></span></div>
            <div class="chart-legend-item"><div class="chart-legend-dot" style="background:#d97706"></div><span>Partial: <strong>{n_partial}</strong></span></div>
            <div class="chart-legend-item"><div class="chart-legend-dot" style="background:#dc2626"></div><span>Not covered: <strong>{n_none}</strong></span></div>
          </div>
        </div>
      </div>
      <div class="chart-card">
        <div class="chart-title">Coverage by Branch Type</div>
        <div class="chart-subtitle">% branches covered per construct</div>
        <div class="hbars">{_hbars(_type_items(rows))}</div>
      </div>
      <div class="chart-card">
        <div class="chart-title">Test Run Statuses</div>
        <div class="chart-subtitle">Outcome of each test case</div>
        {f'<div class="hbars">{_hbars(status_items)}</div>' if n_runs else '<p class="chart-empty">No test run data</p>'}
      </div>
    </div>
  </div>
</div>

<!-- ── Still missing (collapsible) ───────────────────────── -->
<div class="section-heading">Still Missing</div>
{missing_html}

<!-- ── Test Inputs (collapsible) ─────────────────────────── -->
<div class="section-heading">Test Inputs</div>
{inputs_html}

<!-- ── Branch Details (collapsible) ──────────────────────── -->
<div class="section-heading">Branch Details</div>
<div class="collapsible-section open" id="branches-section">
  <button class="section-toggle" onclick="toggleSection('branches-section')" aria-expanded="true">
    <span class="toggle-icon">&#9660;</span>
    <span class="section-toggle-title">&#128336; Branch Table</span>
    <span class="section-badge">{len(rows)} decisions &middot; {total_edges} branches</span>
  </button>
  <div class="section-body">
    <div class="controls">
      <input type="text" id="search" placeholder="&#128269; Search by line or type\u2026" oninput="applyFilters()">
      <select id="filter" onchange="applyFilters()">
        <option value="all">All statuses</option>
        <option value="FULL">FULL only</option>
        <option value="PARTIAL">PARTIAL only</option>
        <option value="NONE">NONE only</option>
        <option value="uncovered">Hide fully covered</option>
      </select>
      <button class="export-btn" onclick="exportCSV()">&#8595; Download CSV</button>
    </div>
    <div class="row-count" id="rowCount"></div>
    <div class="table-wrap">
      <table id="covTable">
        <thead>
        <tr>
          <th onclick="sortTable(0)">ID</th>
          <th onclick="sortTable(1)">Line</th>
          <th onclick="sortTable(2)">Type</th>
          {label_th}
          <th onclick="sortTable({tc_idx})">True hits</th>
          <th onclick="sortTable({fc_idx})">False hits</th>
          <th onclick="sortTable({status_col})">Status</th>
        </tr>
        </thead>
        <tbody id="tableBody">
{table_rows}
        </tbody>
      </table>
    </div>
  </div>
</div>

</div><!-- /.page -->

<script>
{JS}
</script>
</body>
</html>"""

    with open(output_path, "w") as f:
        f.write(html)
    print(f"✓ Wrote HTML report to {output_path}")
