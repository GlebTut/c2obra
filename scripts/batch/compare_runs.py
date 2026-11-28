#!/usr/bin/env python3
"""Compare two batch runs (results.csv of scripts/batch/mass_test.py), e.g. Iteration 1 vs final.

  python3 scripts/batch/compare_runs.py OLD/results.csv NEW/results.csv [--out DIR]

Prints: status counts side by side, a status-change table (old -> new), pooled edge coverage
of each run (ok+partial tasks), and per-task changes. With --out it also writes
status_changes.csv (every task whose status changed) and coverage_changes.csv (tasks that
have coverage in both runs, with the differences). Only the columns id, status, edges_covered,
edges_total (and optionally sikraken_tests, nondet) are needed.
Sikraken's output varies between runs, so small coverage differences on single tasks are
expected even with the same C²oBra; edges_total differences come from C²oBra changes.
"""
import argparse
import csv
import os
import sys
from collections import Counter

COVERED = ('ok', 'partial')


def load(path):
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    if not rows or not {'id', 'status'} <= set(rows[0]):
        sys.exit(f"❌ {path}: needs columns id and status")
    return {r['id']: r for r in rows}


def num(r, key):
    try:
        return int(float(r.get(key) or ''))
    except ValueError:
        return None


def pooled(rows):
    """(tasks, covered, total) over ok+partial tasks with a branch map; same rule as summary.txt
    when the columns exist (at least one Sikraken test, or the file has no nondet call)."""
    n = cov = tot = 0
    for r in rows.values():
        if r['status'] not in COVERED:
            continue
        c, t = num(r, 'edges_covered'), num(r, 'edges_total')
        if c is None or not t:
            continue
        st = num(r, 'sikraken_tests')
        nondet = (r.get('nondet') or '').strip().lower() in ('1', 'true', 'yes')
        if st is not None and nondet and st == 0:
            continue
        n, cov, tot = n + 1, cov + c, tot + t
    return n, cov, tot


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('--out', help='directory for status_changes.csv and coverage_changes.csv')
    a = ap.parse_args()
    old, new = load(a.old), load(a.new)
    common = sorted(set(old) & set(new))
    print(f"old: {len(old)} tasks   new: {len(new)} tasks   in both: {len(common)}")
    print(f"only in old: {len(set(old) - set(new))}   only in new: {len(set(new) - set(old))}\n")

    co, cn = Counter(r['status'] for r in old.values()), Counter(r['status'] for r in new.values())
    print(f"{'status':<18}{'old':>7}{'new':>7}{'diff':>7}")
    for s in sorted(set(co) | set(cn), key=lambda s: -(co[s] + cn[s])):
        print(f"{s:<18}{co[s]:>7}{cn[s]:>7}{cn[s] - co[s]:>+7}")

    moves = Counter((old[i]['status'], new[i]['status']) for i in common if old[i]['status'] != new[i]['status'])
    print(f"\nstatus changes (old -> new), {sum(moves.values())} of {len(common)} common tasks:")
    for (o, n), k in moves.most_common():
        print(f"  {o:<16} -> {n:<16}{k:>5}")

    print("\npooled edge coverage (ok+partial tasks with a branch map):")
    for name, rows in (('old', old), ('new', new)):
        n, c, t = pooled(rows)
        print(f"  {name}: {n} tasks, {c}/{t} = {100 * c / t:.1f}%" if t else f"  {name}: no data")
    both = {i: (old[i], new[i]) for i in common
            if old[i]['status'] in COVERED and new[i]['status'] in COVERED}
    po, pn = pooled({i: p[0] for i, p in both.items()}), pooled({i: p[1] for i, p in both.items()})
    if po[2] and pn[2]:
        print(f"  same tasks only ({len(both)} ok/partial in both): "
              f"old {100 * po[1] / po[2]:.1f}% ({po[1]}/{po[2]}), new {100 * pn[1] / pn[2]:.1f}% ({pn[1]}/{pn[2]})")

    cov_rows = []
    for i, (o, n) in both.items():
        oc, ot, nc, nt = num(o, 'edges_covered'), num(o, 'edges_total'), num(n, 'edges_covered'), num(n, 'edges_total')
        if None in (oc, ot, nc, nt):
            continue
        cov_rows.append({'id': i, 'old_covered': oc, 'old_total': ot, 'new_covered': nc, 'new_total': nt,
                         'total_diff': nt - ot, 'covered_diff': nc - oc})
    same_total = [r for r in cov_rows if r['total_diff'] == 0]
    print(f"\ntasks with coverage in both: {len(cov_rows)}; edges_total unchanged: {len(same_total)}, "
          f"changed: {len(cov_rows) - len(same_total)}")
    print(f"  of the unchanged-total tasks: covered up {sum(r['covered_diff'] > 0 for r in same_total)}, "
          f"same {sum(r['covered_diff'] == 0 for r in same_total)}, "
          f"down {sum(r['covered_diff'] < 0 for r in same_total)}")

    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, 'status_changes.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['id', 'old_status', 'new_status'])
            for i in common:
                if old[i]['status'] != new[i]['status']:
                    w.writerow([i, old[i]['status'], new[i]['status']])
        with open(os.path.join(a.out, 'coverage_changes.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['id', 'old_covered', 'old_total', 'new_covered', 'new_total',
                                              'total_diff', 'covered_diff'])
            w.writeheader()
            w.writerows(sorted(cov_rows, key=lambda r: (-abs(r['total_diff']), -abs(r['covered_diff']))))
        print(f"\nwritten to {a.out}/status_changes.csv, coverage_changes.csv")


if __name__ == '__main__':
    main()
