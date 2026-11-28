#!/usr/bin/env python3
"""Build the Iteration 1 baseline: full874 results.csv with the fix28 re-run rows replacing the same ids.

  python3 merge_it1_baseline_2026-11-20.py     (paths below are relative to ~/benchmarks/runs)
Writes it1_full874_fix28/results.csv and prints the status counts (expected: ok 326, partial 198,
no_tests 267, failed 83, where failed = all other statuses).
"""
import csv, os
from collections import Counter

runs = os.path.expanduser('~/benchmarks/runs')
base = list(csv.DictReader(open(f'{runs}/2026-10-20_full874/results.csv', newline='')))
fix = {r['id']: r for r in csv.DictReader(open(f'{runs}/2026-10-21_fix28/results.csv', newline=''))}
rows = [fix.get(r['id'], r) for r in base]
cols = list(dict.fromkeys(k for r in rows for k in r))
out = f'{runs}/it1_full874_fix28'
os.makedirs(out, exist_ok=True)
with open(f'{out}/results.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, restval='')
    w.writeheader()
    w.writerows(rows)
c = Counter(r['status'] for r in rows)
print(len(rows), 'rows;', {s: c[s] for s in ('ok', 'partial', 'no_tests')},
      'failed', sum(v for s, v in c.items() if s not in ('ok', 'partial', 'no_tests')))
print('written', f'{out}/results.csv')
