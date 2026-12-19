Replaced on 2026-12-19 by the runner `assets/scripts/run_capped.py` and its lock (task CAPPED-TEST-RUNS; live file: `.claude/rules/rules_verification_testing.md` section 8). Old wording of the check before a heavy run:

Headless baseline (everything but the browser tests; `-n 4` at most, and only while the 1-minute load is below 10). Before a heavy run, look ONCE for a real run: `pgrep -af "python.*-m pytest"` and ignore your own shell; never wait in a loop on `pgrep -f pytest`, which matches its own command line and never ends (2026-12-03); if a heavy run is going, wait with a bounded loop (at most 30 minutes), then run anyway and say so in the report.

```bash
PYTHONPATH=. ./.venv/bin/python -m pytest libs app/tests \
  $(./.venv/bin/python assets/scripts/list_browser_tests.py --headless-ignores) -n 4 -q
```

```bash
PYTHONPATH=. ./.venv/bin/python -m pytest libs app/tests \
  $(./.venv/bin/python assets/scripts/list_browser_tests.py --headless-ignores) -n 4 -q
```
