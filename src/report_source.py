#!/usr/bin/env python3
"""C²oBra report: syntax-highlighted source page with per-line coverage."""

import os, re


def highlight_c_syntax(code):
    keywords = r'\b(int|char|float|double|void|return|if|else|for|while|do|switch|case|default|break|continue|struct|typedef|static|const|unsigned|signed|long|short|extern|include|define|endif|ifdef|ifndef|printf|NULL)\b'
    token_re = re.compile(
        r'(//[^\n]*'
        r'|/\*[\s\S]*?\*/'
        r'|"(?:\\.|[^"\\])*"'
        r"|'(?:\\.|[^'\\])*'"
        r'|#\s*\w+'
        r'|\b\d+\b'
        r'|[a-zA-Z_]\w*'
        r'|.)'
    )
    out = ""
    for m in token_re.finditer(code):
        tok = m.group(0)
        if tok.startswith("//") or tok.startswith("/*"):
            out += f'<span class="tk-c">{tok}</span>'
        elif tok.startswith('"') or tok.startswith("'"):
            out += f'<span class="tk-s">{tok}</span>'
        elif tok.startswith("#"):
            out += f'<span class="tk-p">{tok}</span>'
        elif re.fullmatch(r'\d+', tok):
            out += f'<span class="tk-n">{tok}</span>'
        elif re.fullmatch(keywords, tok):
            out += f'<span class="tk-k">{tok}</span>'
        else:
            out += tok
    return out


_RANK = {"none": 0, "partial": 1, "full": 2}


def _worst_status(branch_rows):
    """Status of a line that holds several branches: the weakest one wins."""
    return min((r["status"].lower() for r in branch_rows), key=_RANK.get)


def _side_badge(letter, count, is_edge, label, bid):
    """One side of a branch: T/F, tick if hit, cross if never taken, grey if not an edge."""
    name = label or ("true" if letter == "T" else "false")
    if not is_edge:
        return f'<span class="sd off" title="branch {bid}: {name} is not an edge (count {count})">{letter}\u00b7</span>'
    if count > 0:
        return f'<span class="sd hit" title="branch {bid}: {name} taken {count}x">{letter}\u2713</span>'
    return f'<span class="sd miss" title="branch {bid}: {name} never taken">{letter}\u2717</span>'


def _side_badges(r):
    return ('<span class="bd">'
            + _side_badge("T", r["true_count"],  r["true_edge"],  r.get("true_label", ""),  r["branch_id"])
            + _side_badge("F", r["false_count"], r["false_edge"], r.get("false_label", ""), r["branch_id"])
            + '</span>')


# No logo image used
LOGO_SVG = ''


def write_source_html(rows, branch_map_data, source_html_path, report_html_name):
    src_path = branch_map_data.get("source_file", "")
    if not src_path:
        return False
    if not os.path.exists(src_path):
        basename = os.path.basename(src_path)
        for candidate in [basename, os.path.join("output", basename), os.path.join("src", basename)]:
            if os.path.exists(candidate):
                src_path = candidate
                break
        else:
            print(f"⚠️  Source file not found: {src_path} — skipping source view")
            return False

    # Several branches can share one line (e.g. "if (a) {...} else if (b)"): keep all of them.
    line_rows = {}
    for r in rows:
        if r["line"] == "?":
            continue
        line_rows.setdefault(int(r["line"]), []).append(r)

    with open(src_path, errors="replace") as f:
        source_lines = f.readlines()

    lines_html = ""
    for i, raw_line in enumerate(source_lines, start=1):
        escaped     = (raw_line.rstrip()
                       .replace("&", "&amp;")
                       .replace("<", "&lt;")
                       .replace(">", "&gt;"))
        highlighted = highlight_c_syntax(escaped)
        branches    = line_rows.get(i)
        if branches:
            status = _worst_status(branches)
            border  = {"full": "#16a34a", "partial": "#d97706", "none": "#dc2626"}[status]
            badge_c = border
            badge_t = {"full": "●FULL",   "partial": "◐PART",   "none": "○NONE"}[status]
            sides   = "".join(_side_badges(r) for r in branches)
            badge   = (f'<span class="gutter">{sides}'
                       f'<span class="st" style="color:{badge_c}">{badge_t}</span></span>')
            lines_html += (
                f'<div id="line-{i}" class="src-line s-{status}" data-status="{status}">'
                f'<span class="ln">{i:4}</span>'
                f'<span class="cd">{highlighted}</span>'
                f'{badge}'
                f'</div>'
            )
        else:
            lines_html += (
                f'<div id="line-{i}" class="src-line">'
                f'<span class="ln">{i:4}</span>'
                f'<span class="cd">{highlighted}</span>'
                f'</div>'
            )

    n_gaps = sum(1 for b in line_rows.values() if _worst_status(b) != "full")

    report_html_basename = os.path.basename(report_html_name)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Source \u2014 {os.path.basename(src_path)}</title>
<script>
  (function(){{
    const t=(function(){{try{{return localStorage.getItem("theme")}}catch(e){{return null}}}}())||"dark";
    document.documentElement.setAttribute("data-theme",t);
  }})();
</script>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  :root{{
    --bg:#0e1518;--text:#e8f0ef;--border:#1f2a2e;
    --ln:#546e7a;--subtext:#94a3b8;--surface:#0b1214;
    --line-full:#0d2226;--line-partial:#2d1f00;--line-none:#2d0d0d;
    --tk-k:#4ade80;--tk-c:#6b7f86;--tk-s:#ce9178;--tk-p:#c586c0;--tk-n:#b5cea8;
    --logo-text:#1a1a2e;
  }}
  [data-theme="light"]{{
    --bg:#f5f7fa;--text:#1a1a2e;--border:#e5e7eb;
    --ln:#94a3b8;--subtext:#555555;--surface:#ffffff;
    --line-full:#dcfce7;--line-partial:#fef3c7;--line-none:#fee2e2;
    --tk-k:#15803d;--tk-c:#6b7280;--tk-s:#b45309;--tk-p:#9333ea;--tk-n:#0369a1;
    --logo-text:#0d2226;
  }}
  body{{background:var(--bg);color:var(--text);font-family:'Cascadia Code','Fira Code',Consolas,'DejaVu Sans Mono',monospace;font-size:0.9rem;padding:0;transition:background 0.2s,color 0.2s}}
  .topbar{{display:flex;justify-content:space-between;align-items:center;padding:0.75rem 1.5rem;background:#0f172a;border-bottom:2px solid #16a34a}}
  .topbar-left{{display:flex;align-items:center;gap:1rem}}
  .topbar a.back{{color:#94a3b8;text-decoration:none;font-size:0.82rem;padding:0.3em 0.8em;border:1px solid rgba(38,166,154,0.3);border-radius:6px;transition:background 0.15s}}
  .topbar a.back:hover{{background:rgba(38,166,154,0.15)}}
  .topbar-right{{display:flex;align-items:center;gap:0.8rem}}
  .legend{{font-size:0.75rem;color:#94a3b8;display:flex;gap:0.8rem;align-items:center}}
  .toggle-btn{{background:rgba(38,166,154,0.15);border:1px solid rgba(38,166,154,0.3);color:#e8f0ef;padding:0.3em 0.8em;border-radius:6px;cursor:pointer;font-size:0.8rem}}
  .content{{padding:1rem 2rem}}
  .file-label{{font-size:0.78rem;color:var(--subtext);margin-bottom:0.8rem;padding:0.4rem 0.8rem;background:var(--surface);border:1px solid var(--border);border-radius:6px;display:inline-block}}
  pre{{background:var(--bg);border-radius:8px;overflow-x:auto;padding:0.5rem 0;border:1px solid var(--border)}}
  .src-line{{display:block;white-space:pre;line-height:1.5;padding:0 0.5rem;border-left:3px solid transparent;transition:background 0.1s}}
  .src-line:hover{{box-shadow:inset 0 0 0 999px rgba(127,127,127,0.10)}}
  .src-line:target{{outline:2px solid #16a34a;border-radius:2px;animation:pulse 1.2s ease}}
  @keyframes pulse{{0%{{background:#0f172a!important}}100%{{background:inherit}}}}
  .ln{{color:var(--ln);user-select:none;margin-right:1.5rem;display:inline-block;min-width:2.5rem;text-align:right}}
  .cd{{color:var(--text)}}
  .src-line.s-full{{background:var(--line-full);border-left-color:#16a34a}}
  .src-line.s-partial{{background:var(--line-partial);border-left-color:#d97706}}
  .src-line.s-none{{background:var(--line-none);border-left-color:#dc2626}}
  .tk-k{{color:var(--tk-k)}} .tk-c{{color:var(--tk-c);font-style:italic}} .tk-s{{color:var(--tk-s)}} .tk-p{{color:var(--tk-p)}} .tk-n{{color:var(--tk-n)}}
  .gutter{{float:right;padding-right:1rem;font-size:0.78rem;white-space:nowrap}}
  .bd{{margin-right:0.6rem}}
  .sd{{margin-left:0.35rem;cursor:help}}
  .sd.hit{{color:#16a34a}} .sd.miss{{color:#dc2626;font-weight:bold}} .sd.off{{color:#546e7a}}
  .nav-group{{display:flex;align-items:center;gap:0.4rem;font-size:0.8rem;color:#94a3b8}}
  .nav-group button{{background:rgba(38,166,154,0.15);border:1px solid rgba(38,166,154,0.3);color:#e8f0ef;padding:0.25em 0.6em;border-radius:6px;cursor:pointer;font-size:0.78rem}}
  .nav-group label{{cursor:pointer;display:flex;align-items:center;gap:0.3rem}}
  .dim-full .src-line[data-status="full"]{{opacity:0.35}}
  .src-line.current{{outline:2px solid #d97706}}
</style>
</head>
<body>
<div class="topbar">
  <div class="topbar-left">
    <a class="back" href="{report_html_basename}">\u2190 Back to Report</a>
  </div>
  <div class="topbar-right">
    <div class="nav-group">
      <span id="gapCount">{n_gaps} line{"" if n_gaps == 1 else "s"} to cover</span>
      <button onclick="gotoGap(-1)" title="Previous uncovered line (p)">&#9650;</button>
      <button onclick="gotoGap(1)" title="Next uncovered line (n)">&#9660;</button>
      <label><input type="checkbox" id="dimFull" onchange="toggleDim()"> dim covered</label>
    </div>
    <div class="legend">
      <span style="color:#16a34a">&#9679; FULL</span>
      <span style="color:#d97706">&#9680; PARTIAL</span>
      <span style="color:#dc2626">&#9675; NONE</span>
    </div>
    <span style="color:#546e7a;font-size:0.8rem">{os.path.basename(src_path)}</span>
    <button class="toggle-btn" id="themeBtn" onclick="toggleTheme()">&#9728;&#65039; Light</button>
  </div>
</div>
<div class="content">
<div class="file-label">&#128196; {src_path}</div>
<pre>{lines_html}</pre>
</div>
<script>
  (function(){{
    const t=(function(){{try{{return localStorage.getItem("theme")}}catch(e){{return null}}}}())||"dark";
    document.getElementById("themeBtn").textContent=t==="dark"?"\u2600\ufe0f Light":"\U0001f319 Dark";
  }})();
  const gaps=Array.from(document.querySelectorAll('.src-line[data-status="none"],.src-line[data-status="partial"]'));
  let gapIdx=-1;
  function gotoGap(d){{
    if(!gaps.length)return;
    gapIdx=gapIdx<0?(d>0?0:gaps.length-1):(gapIdx+d+gaps.length)%gaps.length;
    document.querySelectorAll(".src-line.current").forEach(e=>e.classList.remove("current"));
    gaps[gapIdx].classList.add("current");
    gaps[gapIdx].scrollIntoView({{block:"center"}});
  }}
  function toggleDim(){{document.querySelector("pre").classList.toggle("dim-full",document.getElementById("dimFull").checked);}}
  document.addEventListener("keydown",e=>{{
    if(e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.key==="n")gotoGap(1);else if(e.key==="p")gotoGap(-1);
  }});
  function toggleTheme(){{
    const curr=document.documentElement.getAttribute("data-theme")||"dark";
    const next=curr==="dark"?"light":"dark";
    document.documentElement.setAttribute("data-theme",next);
    try{{localStorage.setItem("theme",next);}}catch(e){{}}
    document.getElementById("themeBtn").textContent=next==="dark"?"\u2600\ufe0f Light":"\U0001f319 Dark";
  }}
</script>
</body>
</html>"""

    with open(source_html_path, "w") as f:
        f.write(html)
    print(f"✓ Wrote source view to {source_html_path}")
    return True
