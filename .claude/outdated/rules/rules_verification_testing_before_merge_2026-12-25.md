Replaced by D-1937 and D-1938 (2026-12-24); the live text is `.claude/rules/rules_verification_testing.md` section 8.

**Browser tests before a merge and the full browser run (Eve, 2026-11-29, ledger `D-0798`).** During a build only the tests of the changed files run. Before each merge the `reviewer` runs (1) the full headless suite above and (2) the browser files that a script selects for the change plus a fixed smoke set, in the checkout of the branch, one process at a time, under the `qa` app features:

```bash
PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest \
  $(./.venv/bin/python assets/scripts/select_browser_tests.py --affected-by dev..HEAD 2>/dev/null) -q --durations=10
```

The full browser list (`list_browser_tests.py --browser`, about 2 hours) may run on `dev` at any time of day, with no day or night difference (D-1011); at the end of a build the full suite runs once on `dev`: all headless tests and the whole browser list (D-1011). A failure found in that run stops new merges until it is fixed. The aim is to find errors sooner, not to lower the final quality: when the script is in doubt it selects more. [ADDED by an agent, not Eve's words: everything below is the way the script selects, built for `D-0798`; PROVISIONAL until Eve has seen the first map of the full run.]
