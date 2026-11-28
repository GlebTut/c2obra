#!/usr/bin/env python3
"""C²oBra report: machine-readable JSON (totals, per-type totals and every branch).

The coverage counters written by run_tests.py (<base>_coverage.json) stay as they are;
this file is the finished report: the same numbers as the HTML and CSV, in one place.
No timestamp: the same run always gives the same file.
"""

import json, os, sys

FORMAT_VERSION = 1


def build_report(rows, totals, source_file, test_inputs=None):
    covered, total = totals
    by_type = {}
    for r in rows:
        t = by_type.setdefault(r["type"], {"edges_hit": 0, "edges_total": 0})
        t["edges_hit"]   += r["edges_hit"]
        t["edges_total"] += r["edges_total"]
    for t in by_type.values():
        t["pct"] = round(t["edges_hit"] / t["edges_total"] * 100, 1) if t["edges_total"] else 0.0

    runs = {}
    for t in test_inputs or []:
        st = t.get("status", "pass")
        runs[st] = runs.get(st, 0) + 1

    def side(r, name):
        return {"count": r[name + "_count"], "is_edge": r[name + "_edge"], "label": r.get(name + "_label", "")}

    return {
        "format_version": FORMAT_VERSION,
        "source_file": source_file,
        "summary": {
            "edges_total":   total,
            "edges_covered": covered,
            "edges_uncovered": total - covered,
            "coverage_pct":  round(covered / total * 100, 1) if total else 0.0,
            "branches":      len(rows),
            "full":    sum(r["status"] == "FULL"    for r in rows),
            "partial": sum(r["status"] == "PARTIAL" for r in rows),
            "none":    sum(r["status"] == "NONE"    for r in rows),
        },
        "by_type": by_type,
        "test_run_statuses": runs,
        "branches": [{
            "id": r["branch_id"], "line": r["line"], "type": r["type"], "label": r.get("label", ""),
            "status": r["status"], "edges_hit": r["edges_hit"], "edges_total": r["edges_total"],
            "true": side(r, "true"), "false": side(r, "false"),
        } for r in rows],
    }


def write_json(rows, totals, output_path, source_file, test_inputs=None):
    try:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(build_report(rows, totals, source_file, test_inputs), f, indent=2)
            f.write("\n")
    except OSError as e:
        print(f"❌ Error: could not write {output_path}: {e}")
        sys.exit(1)
    print(f"✓ Wrote JSON report to {output_path}")
