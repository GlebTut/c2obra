# Unit tests

These are the automated tests of C²oBra (Python `unittest`). They check that the scanner,
the instrumenter, the test runner and the reports give the expected results.

The C programs they use as input are in [`../tests/`](../tests/); this folder holds only test code.

## Run

```bash
source venv/bin/activate
export C2OBRA_CLANG=clang-18
python3 -m unittest discover -s unittests -p "test_*.py"
```

## What is tested

| File | What it checks |
|------|----------------|
| `test_definition.py` | Edges counted per construct, against `tests/definition/expected.csv` |
| `test_clang_scan.py` | Which decisions the libclang scan finds and which it skips |
| `test_pairing.py`, `test_rewrite.py`, `test_stmt_expr.py` | Instrumentation: condition ranges and the rewritten code |
| `test_preprocessed_input.py` | `.i` (preprocessed) input files |
| `test_id_sync.py` | Branch IDs stay unique and in sync across files |
| `test_run_tests.py`, `test_auto_jobs.py` | Test runner, run status classification, parallel jobs |
| `test_runtime_header.py` | Runtime header and coverage counters |
| `test_verifier_stubs.py`, `test_verifier_boilerplate.py` | `__VERIFIER_*` stubs |
| `test_testcov_mode.py` | `--mode testcov` |
| `test_c2obra_sh.py` | The `c2obra.sh` pipeline end to end |
| `test_behaviour.py` | Instrumented programs behave like the originals |
| `test_failure_repro.py` | Small reproductions of earlier bugs (all fixed) |
