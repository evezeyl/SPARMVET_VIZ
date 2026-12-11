Replaced on 2026-12-11 by the live files named in each line (decisions D-0994, D-0997, D-1015, D-0982, D-0983, D-0978, D-1024, D-0993, D-0935, D-1011). Archive, not a rule.

- current_limits.md (growth row): "The limits (1 GB and 5 GB of app folder, 30 and 100 sessions, 6 months idle) and the words are PROVISIONAL."
- current_limits.md (format row): "Session files of any format number other than 8, and"
- current_limits.md (logs row): "A deleted session leaves its id log behind and the per-recipe id logs of before are not read: not decided (`session_register.md` section 9h)."
- session_workspace.md: "`session_growth.py:23-34`: 1 GB notice, 3 GB strong" and "the growth warning tells (1 GB, 3 GB);"
- ui_implementation_contract.md (return state): "NOT kept (not decided, said in plain words): a value being typed in that form and not yet added;"
- eve-test-env.md section 5: "Confirm rules 1 to 6 of section 4. / Confirm the thresholds: load 6, and 2 GiB of swap or 8 GiB of RAM free. / Decide whether to tighten the "load below 10" of `rules_verification_testing.md` section 8 to the same value (6). This file does not change that rule."
- eve-test-env.md section 6 and rules_verification_testing.md section 8: "runs on `dev` once a night and before the demo; a failure found at night stops new merges"
- Second pass, same date (D-1011, no day/night difference): headings "Browser tests before a merge and at night"; "and before the demo"; "PROVISIONAL until Eve has seen the first nightly map"; "made by the nightly run"; "The nightly run and the map"; "Who starts it every night (a timer on the machine, or the coordinator as its first act of the day) is not decided"; "caught by the nightly full run"; "The nightly run also runs the full recipe-edit gate"; eve-test-env.md: "the nightly run (`build_browser_map.py`)", "the nightly is the only run that pays it", "A browser file that fails at night and passes alone ... the first night's run is also the first map"
