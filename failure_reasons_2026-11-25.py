#!/usr/bin/env python3
"""Group the failed tasks of a batch run by status and reason.

  python3 failure_reasons_2026-11-25.py ~/benchmarks/runs/2026-11-25_final_it2
For every task whose status is not ok/partial/no_tests it prints the status, the stage,
a short reason (from result detail, else the last error line of log.txt) and the category.
"""
import csv, json, os, sys
from collections import Counter, defaultdict

SKIP = {'input_bytes', 'input_sha256', 'instrument_timing', 'step_seconds', 'cleaned', 'run_signals'}
run = os.path.expanduser(sys.argv[1])
groups = defaultdict(list)
for r in csv.DictReader(open(f'{run}/results.csv', newline='')):
    if r['status'] in ('ok', 'partial', 'no_tests'):
        continue
    try:
        d = json.loads(r.get('detail') or '{}')
    except ValueError:
        d = {}
    reason = '; '.join(f'{k}={str(v)[:90]}' for k, v in d.items() if k not in SKIP and v)
    if not reason:                       # fall back to the last line of the task log that mentions an error
        try:
            lines = [l.strip() for l in open(f"{run}/tasks/{r['id']}/log.txt", errors='replace')
                     if 'rror' in l or 'ERROR' in l or 'Killed' in l or 'timeout' in l.lower()]
            reason = lines[-1][:120] if lines else '(no detail)'
        except OSError:
            reason = '(no log)'
    groups[(r['status'], r['stage'], reason)].append(r['category'])
for (st, stage, reason), cats in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
    top = ', '.join(f'{c} {n}' for c, n in Counter(cats).most_common(3))
    print(f'{len(cats):3d}  {st:<16} {stage:<10} {reason}\n       categories: {top}')
