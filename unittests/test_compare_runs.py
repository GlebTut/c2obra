"""scripts/batch/compare_runs.py: pooled coverage rule and the command-line report."""
import csv, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'batch', 'compare_runs.py')
sys.path.insert(0, os.path.dirname(SCRIPT))
import compare_runs as C


def row(status, cov='', tot='', tests='', nondet=''):
    return {'id': 'x', 'status': status, 'edges_covered': cov, 'edges_total': tot,
            'sikraken_tests': tests, 'nondet': nondet}


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'status', 'edges_covered', 'edges_total'])
        w.writeheader()
        w.writerows({'id': i, 'status': s, 'edges_covered': c, 'edges_total': t} for i, s, c, t in rows)


class Pooled(unittest.TestCase):
    def test_only_ok_and_partial_count(self):
        rows = {'a': row('ok', 5, 10), 'b': row('partial', 1, 4), 'c': row('no_tests', 0, 6), 'd': row('failed')}
        self.assertEqual(C.pooled(rows), (2, 6, 14))

    def test_nondet_without_tests_is_left_out(self):
        rows = {'a': row('partial', 1, 4, tests='0', nondet='True'), 'b': row('ok', 2, 4, tests='3', nondet='True')}
        self.assertEqual(C.pooled(rows), (1, 2, 4))

    def test_missing_numbers_are_skipped(self):
        self.assertEqual(C.pooled({'a': row('ok', '', ''), 'b': row('ok', 1, 0)}), (0, 0, 0))


class CommandLine(unittest.TestCase):
    def test_report_and_files(self):
        with tempfile.TemporaryDirectory() as d:
            old, new, out = (os.path.join(d, n) for n in ('o.csv', 'n.csv', 'out'))
            write_csv(old, [('a', 'ok', 5, 10), ('b', 'failed', '', '')])
            write_csv(new, [('a', 'ok', 6, 10), ('b', 'ok', 2, 4)])
            r = subprocess.run([sys.executable, SCRIPT, old, new, '--out', out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('failed           -> ok', r.stdout)
            with open(os.path.join(out, 'status_changes.csv')) as f:
                self.assertEqual(list(csv.reader(f))[1], ['b', 'failed', 'ok'])
            with open(os.path.join(out, 'coverage_changes.csv')) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)   # only 'a' has coverage in both


if __name__ == '__main__':
    unittest.main()
