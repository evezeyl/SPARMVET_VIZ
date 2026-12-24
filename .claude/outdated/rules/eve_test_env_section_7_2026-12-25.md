Replaced by D-1937 and D-1938 (2026-12-24); the live text is `.claude/rules/rules_verification_testing.md` section 8.

## 7. Browser tests before a merge and the full browser run (D-0798)

- Before each merge: the full headless suite (about 12 min) and the browser files that `select_browser_tests.py` selects for the change plus the fixed smoke set. The full browser list (about 2 h) may run on `dev` at any time of day (D-1011); at the end of a build the full suite runs once on `dev`. A failure found there stops new merges until it is fixed.

a selected browser run before a merge is heavy too (one process, never beside another browser run)
