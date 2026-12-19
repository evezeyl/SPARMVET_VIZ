# Small tasks for Cline (D-1601)

What this is: three small tasks that you can give to a Cline agent yourself, with your API quota. Each has a ready prompt. Nothing here is built yet. A Cline agent sees only the prompt and the files it opens, so each prompt carries everything it needs.

## How to use it (five steps)

1. Open a NEW Cline chat for each task (a long chat costs more). Open it in the main checkout of the project.
2. Paste the prompt of one task. The model is in the table (a cheap one is enough).
3. The agent works in its own worktree and branch, never on `dev`. It does not push and does not merge.
4. What comes back: a branch `task/cline-<name>` and a handoff file `tmpAI/cline/HANDOFF_<name>.md` in the main checkout. Read the handoff; do the checks of the task (below its prompt).
5. Tell the coordinator the branch name. A reviewer agent checks the diff, then the coordinator merges. You send the next task only after the handoff is read.

How many at the same time: ONE task that runs tests, while the coordinator works. The computer has limited memory (it crashed once). Every test goes through `assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M --` (the prompts already say it). Never `--heavy`, never a full suite, never a browser test in these tasks.

Order of the tasks: 1, 2, 3. They share no files, so after the first merge the order does not matter.

## The tasks

| # | Name | What it gives, in plain words | Model | Size | What you check |
|---|---|---|---|---|---|
| 1 | CLINE-QUARTO-PIN | The documentation build on GitHub always uses the same Quarto as the app (1.8.27), and a test keeps the two numbers equal | Haiku | one line + one small test | the diff is 2 files; the test fails when you change the number |
| 2 | CLINE-YAML-ON-TEST | A test for the rule "an unquoted `on:` in a recipe is corrected and warned" (no test covered it) | Sonnet, low effort | one new test file | the test fails when the function is broken; no other file changed |
| 3 | CLINE-GATE-NOTICE-TEST | A test that catches a repeated line in the Alerts panel when a recipe is replaced (today a broken version passes all tests) | Sonnet, low effort | 1 to 2 new tests | the agent shows the broken version failing; only the test file changed |

## Later (they wait for a merge)

Open branches change their files now. Each of these returns when the branch is merged.

| Task | Waits for |
|---|---|
| CSS-DEAD-RULES-1 (D-1597) | `config/ui/theme.css` is changed by task/combined-9 and task/recipe-safety |
| INGEST-TWO-BLANK-LINES (D-1486) | `libs/ingestion/.../ingestor.py` and its tests are changed in the open branches |
| ADD-KEY-TRAILING-COMMENT (D-1484) | `libs/utils/.../recipe_edit.py` is changed in the open branches |
| SEED-POOL-TIMEOUT-1, VIZ-DEFECTS-1 | `libs/viz_factory` is changed by task/from-sv (the next stages of the `from:` change) |
| BP-S12C-DEPLOY-TEST, BLUEPRINT-AGENT-BACKEND-KEY-REMOVE | `app/src/bootloader.py` and `app/modules/app_features_validator.py` are changed in the open branches |
| BLUEPRINT-RAGGED-UPLOAD-BROWSER | `app/blueprint/screen.py` and `scaffold.py` are changed; it also needs a browser (4G) |
| BP-S15a-RENAME-EXAMPLE-BASE, AUDIT-DERIVED-PLACES-UNUSED, BP-AMR-KNOWLEDGE-FILE | `orchestrator.py`, `recipe_graph.py` and the plot component names are changed by the `from:` stages |
| SCRIPT-DUMPERS-1 | it touches `migrate_plot_specs.py`, a script that migrates recipes (the `from:` stages) |
| AUDIT-MESSAGES-PLAIN-1 | the wording is not decided, and `session_import.py` is changed in the open branches |

Dropped (not for Cline): SEED-GATE-TEXT-1 (the label "Fix:" is outdated: the rule is "Suggestion:", the wording needs your decision); DOC-TIER-PROSE-REFRESH-1 (it asks to "merge or distinguish" two pages: an open choice); DOCS-DATA-TYPES-1 (already rewritten: only the old note at the top of the page is left; the task is stale); UML-AUDIT-SAME-NAME-TAGS-1 (already fixed in the script).

---

## Task 1: CLINE-QUARTO-PIN

Model: Haiku. Check afterwards: `git diff dev...task/cline-quarto-pin --stat` shows `.github/workflows/docs-pages.yml` and one new test. The test file says what it compares.

```
Chat title: CLINE-QUARTO-PIN

You are a worker for the project SPARMVET_VIZ. Work only in your own worktree. Never push, never merge, never touch the branches dev or main.

READ FIRST (with your file-read tool, in this order): CLAUDE.md (section 9, "No guessing"), .claude/workflows/agent_principles.md, .clinerules. Do not read tmp.md and do not open USER_DIRECTORY/.

GOAL
The documentation workflow .github/workflows/docs-pages.yml uses the action quarto-dev/quarto-actions/setup@v2.2.0 without a Quarto version (line 29). A one-off Quarto failure happened on 2026-12-10. Pin the Quarto version to 1.8.27, the one version the app ships (release/quarto.toml, line 7: version = "1.8.27"). Add a small test that keeps the two numbers equal.

DECIDED (do not change)
- The app ships one Quarto, 1.8.27 (ledger D-1082, release/quarto.toml). The pin follows that file.
- The action input is named `version`. The step becomes:
      - uses: quarto-dev/quarto-actions/setup@v2.2.0
        with:
          version: 1.8.27
  If the file looks different from what you expect, STOP and report.

FILES YOU MAY CHANGE
1. .github/workflows/docs-pages.yml : only the step above (add the `with:` block). Nothing else in the file.
2. NEW file app/tests/test_docs_pages_quarto_pin.py : the test below.
Do not touch any other file, not tasks.md, not the registers, not pyproject.toml.

THE TEST
Read release/quarto.toml with tomllib (key `version`) and the workflow with yaml.safe_load (jobs -> build -> steps; the step whose `uses` starts with "quarto-dev/quarto-actions/setup"). Assert that the step has with.version, as a string, equal to the version of release/quarto.toml. Find the repository root from the test file path (Path(__file__).resolve().parents[2]), never a machine path. One test for the pin, one for "the step exists" (so that a renamed step is not a silent pass). The module docstring says in one sentence what the test protects and how to run it.

SETUP (once)
From the main checkout of the project:
    git worktree add .claude/worktrees/cline-quarto-pin -b task/cline-quarto-pin dev
    cd .claude/worktrees/cline-quarto-pin
    mkdir -p tmpAI && cat > tmpAI/env.sh <<'EOS'
    MAIN=$(git rev-parse --path-format=absolute --git-common-dir | xargs dirname)
    export PYTHONPATH="$(for d in "$PWD"/libs/*/src; do printf '%s:' "$d"; done)$PWD"
    PY="$MAIN/.venv/bin/python"
    EOS
Then before EVERY command run `source tmpAI/env.sh` in the worktree root (it makes the worktree's own libraries win over the editable install of the main checkout). Check once: `source tmpAI/env.sh && "$PY" -c "import utils; print(utils.__file__)"` must print a path inside .claude/worktrees/cline-quarto-pin. If it does not, STOP and report.

TEST COMMAND (the only one you run)
    source tmpAI/env.sh && "$PY" assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M -- "$PY" -m pytest app/tests/test_docs_pages_quarto_pin.py -q
Never use --heavy, never run other test files, never run browser tests.

BREAK ONCE (mandatory proof that the test can fail)
Change the version in the workflow to 1.8.26, run the test: it must FAIL. Change it back to 1.8.27: it must pass. Write both results in the handoff. Also remove the `with:` block once: the "step has a version" test must fail. Restore it.

COMMIT (by file name, never `git add -A`)
    git add .github/workflows/docs-pages.yml app/tests/test_docs_pages_quarto_pin.py
    git commit -m "ci(docs): pin Quarto 1.8.27 in the docs-pages workflow" -m "The pin equals release/quarto.toml; a test keeps both equal." -m "Co-Authored-By: Cline <noreply@cline.bot>"

STOP AND REPORT (do not guess) if: a file or line is not as described here; the action has no `version` input (read the action's README only if you have network; otherwise say it was not checked); a test fails for a reason you do not understand.

HANDOFF (mandatory): write MAIN/tmpAI/cline/HANDOFF_quarto-pin.md (MAIN is the main checkout, printed by `source tmpAI/env.sh && echo $MAIN`; create the folder if needed) with: branch, worktree, base (dev), commit hash and subject; the files and one line per file; the commands you ran and their results (the break-once results too); what you did NOT check (the real GitHub run cannot be checked here); open questions for Eve, one line each. Your last chat message is the same in short form.
```

What Eve checks: (1) two files only; (2) in the handoff, the test failed with 1.8.26 and passed with 1.8.27; (3) the real GitHub run is not checked by anyone until the next push to the docs workflow.

---

## Task 2: CLINE-YAML-ON-TEST

Model: Sonnet, low effort. Check afterwards: only one new test file.

```
Chat title: CLINE-YAML-ON-TEST

You are a worker for the project SPARMVET_VIZ. Work only in your own worktree. Never push, never merge, never touch the branches dev or main.

READ FIRST (with your file-read tool, in this order): CLAUDE.md (section 9, "No guessing"), .claude/workflows/agent_principles.md, .clinerules, .claude/rules/rules_verification_testing.md (section 9: edge cases, "tests must be able to fail"). Do not read tmp.md and do not open USER_DIRECTORY/.

GOAL
The function `_normalise_yaml_boolean_keys(config, data_analysis_recipe_path)` in libs/utils/src/utils/config_loader.py (line 18) has no test. The recipe rules rely on it (.claude/rules/rules_data_analysis_recipe_structure.md section 7, "YAML Boolean Trap"): in YAML an unquoted `on:` is read as the boolean True, so the loaded recipe has the key True instead of "on". The function walks the loaded data, renames the key True to "on" in place, and prints a warning that names the recipe path. Write a test for this existing behaviour. You do NOT change the function.

DECIDED (do not change)
- The behaviour is as the function is written today (ledger D-1597 asks for this test). Do not "improve" the function. If a test shows behaviour you think is wrong, do not fix it: write it in the handoff.
- Facts you can rely on (checked): yaml.safe_load("steps:\n  - action: polars_join\n    on: [sample_id]\n    how: left\n") gives {'steps': [{'action': 'polars_join', True: ['sample_id'], 'how': 'left'}]}. After the function runs, the key True is gone, the key "on" holds ['sample_id'], and "on" is now the LAST key of that dict (the order changes: True is popped and "on" added). The warning is printed with print() to standard output; it contains "Unquoted 'on:'" and the path you pass.

FILES YOU MAY CHANGE
Only a NEW file: libs/utils/tests/test_unquoted_on_key.py. Do not edit libs/utils/tests/test_config_loader.py or config_loader.py (other branches change those files).

THE TESTS (each a short function with a plain name; use capsys for the printed warning)
1. An unquoted `on:` inside a list of steps is renamed to "on", the value is kept, True is gone, and the warning names the path given.
2. A key written as 'on' (quoted) is left as it is and nothing is printed.
3. Nested: True keys at two depths (a dict inside a list inside a dict) are all renamed.
4. A document with no True key: unchanged (compare with a deep copy) and nothing printed.
5. Edge: an empty dict and an empty list do not fail. A plain string and a number as the top value do not fail.
6. Edge: a dict that holds BOTH True and "on" (both written in the file): read the function; write down in the handoff what happens to the value of the first one (the function overwrites). Do not assert an opinion; assert today's behaviour and put a one-line comment that says it is the observed behaviour.
Module docstring: one sentence what it protects, and the run command.

SETUP (once)
From the main checkout of the project:
    git worktree add .claude/worktrees/cline-yaml-on-test -b task/cline-yaml-on-test dev
    cd .claude/worktrees/cline-yaml-on-test
    mkdir -p tmpAI && cat > tmpAI/env.sh <<'EOS'
    MAIN=$(git rev-parse --path-format=absolute --git-common-dir | xargs dirname)
    export PYTHONPATH="$(for d in "$PWD"/libs/*/src; do printf '%s:' "$d"; done)$PWD"
    PY="$MAIN/.venv/bin/python"
    EOS
Before EVERY command run `source tmpAI/env.sh` in the worktree root (the worktree's own libraries must win over the editable install of the main checkout). Check once: `source tmpAI/env.sh && "$PY" -c "import utils.config_loader as m; print(m.__file__)"` must print a path inside .claude/worktrees/cline-yaml-on-test. If not, STOP and report.

TEST COMMAND (the only one you run)
    source tmpAI/env.sh && "$PY" assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M -- "$PY" -m pytest libs/utils/tests/test_unquoted_on_key.py -q
Never use --heavy, never run other test files or the full suite, no browser tests.

BREAK ONCE (mandatory)
In config_loader.py temporarily make the function do nothing (put `return` as its first line), run the test file: tests 1, 3 must FAIL. Then temporarily remove the print: test 1 must fail on the warning. Restore the file with `git checkout libs/utils/src/utils/config_loader.py` and run again: all pass. Record all results in the handoff. The final commit must NOT contain a change of config_loader.py (check with `git diff --stat dev...HEAD`).

COMMIT (by file name, never `git add -A`)
    git add libs/utils/tests/test_unquoted_on_key.py
    git commit -m "test(utils): cover the unquoted on key rule of the recipe loader" -m "The function was relied on by the recipe rules and had no test; each test can fail (checked by breaking the function once)." -m "Co-Authored-By: Cline <noreply@cline.bot>"

STOP AND REPORT (do not guess) if: the function is not at the place described, or behaves differently from the facts above; any file other than the new test would need to change; a test fails for a reason you do not understand. Emojis are not allowed in Python files.

HANDOFF (mandatory): write MAIN/tmpAI/cline/HANDOFF_yaml-on-test.md (MAIN is printed by `source tmpAI/env.sh && echo $MAIN`; create the folder if needed): branch, worktree, base (dev), commit hash and subject; per file one line; commands run with results (the break-once results too); what the function does with True and "on" together (test 6); what you did NOT check; open questions for Eve, one line each. Your last chat message is the same in short form.
```

What Eve checks: (1) one new file, `config_loader.py` not changed; (2) the handoff shows the tests failing when the function is broken; (3) the answer of test 6 (both keys): if you do not like it, it is a question for the coordinator, not for the agent.

---

## Task 3: CLINE-GATE-NOTICE-TEST

Model: Sonnet, low effort. Check afterwards: only the test file changed.

```
Chat title: CLINE-GATE-NOTICE-TEST

You are a worker for the project SPARMVET_VIZ. Work only in your own worktree. Never push, never merge, never touch the branches dev or main.

READ FIRST (with your file-read tool, in this order): CLAUDE.md (section 9, "No guessing"), .claude/workflows/agent_principles.md, .clinerules, .claude/rules/rules_verification_testing.md (section 9: "tests must be able to fail"). Do not read tmp.md and do not open USER_DIRECTORY/.

GOAL
HOME has a recipe selector. When the load gate drops the open recipe, HOME shows another one and tells the user in a notice, and the same fact is written ONCE to the Alerts log. The function `follow_step(available, current, remembered, notice, keep_empty=False)` in app/handlers/recipe_gate_handlers.py (line 58) returns (choices, selected, notice, announce); `announce` is True only when the notice is new. A known weakness (task GATE-NOTICE-TESTS-1): no test catches a duplicate Alerts line. If line 67 `return choices, selected, switched, switched != notice` is mutated to `return choices, selected, switched, True`, ALL 33 tests of app/tests/test_recipe_gate_handlers.py still pass (checked). (The mutation of `notice_after_pick` that always announces is already caught.) Only the first mutation survives. Add tests that fail under it.

DECIDED (do not change)
- The function stays as it is; you only add tests. The rule: a notice is announced once, when it is new (ADR-104: the user is informed, never silently switched, and the Alerts log must not repeat the line at every check).

FILES YOU MAY CHANGE
Only app/tests/test_recipe_gate_handlers.py (add tests at the end of the block "the notice 'recipe X was open ...'"; use the existing helper `_ticks(steps, notice=None)` that returns (list of notices, number of announcements)). Do not change recipe_gate_handlers.py.

THE TESTS
1. The gate drops "x" and the selector has not moved yet on the next check (the selector still holds "x" for two checks in a row): `_ticks([(["b"], "x", "x"), (["b"], "x", "x")])` must announce exactly once and the notice must be ("x", "b") after both. (Reasoning: the first check sets the notice and announces; the second finds the same replacement, equal to the notice, and must not announce again.)
2. The same replacement found again after a third check where the selector already shows "b": still one announcement in total.
3. Two different replacements in a row (x to b, then b to c) announce twice (one for each), already tested in part: only add it if the exact case is not there.
Read the existing tests first and do not duplicate one.

SETUP (once)
From the main checkout of the project:
    git worktree add .claude/worktrees/cline-gate-notice-test -b task/cline-gate-notice-test dev
    cd .claude/worktrees/cline-gate-notice-test
    mkdir -p tmpAI && cat > tmpAI/env.sh <<'EOS'
    MAIN=$(git rev-parse --path-format=absolute --git-common-dir | xargs dirname)
    export PYTHONPATH="$(for d in "$PWD"/libs/*/src; do printf '%s:' "$d"; done)$PWD"
    PY="$MAIN/.venv/bin/python"
    EOS
Before EVERY command run `source tmpAI/env.sh` in the worktree root. Check once: `source tmpAI/env.sh && "$PY" -c "import utils; print(utils.__file__)"` must print a path inside .claude/worktrees/cline-gate-notice-test. If not, STOP and report.

TEST COMMAND (the only one you run)
    source tmpAI/env.sh && "$PY" assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M -- "$PY" -m pytest app/tests/test_recipe_gate_handlers.py -q
Never use --heavy, never run other test files or the full suite, no browser tests. Expect 33 passed before your change.

BREAK ONCE (mandatory)
1. Change line 67 of app/handlers/recipe_gate_handlers.py to `return choices, selected, switched, True`: your new test(s) must FAIL (and the 33 old ones still pass: that is the proof of the gap). 2. Restore with `git checkout app/handlers/recipe_gate_handlers.py`: all pass. Write both results in the handoff. The commit must contain only the test file (check with `git diff --stat dev...HEAD`).

COMMIT (by file name, never `git add -A`)
    git add app/tests/test_recipe_gate_handlers.py
    git commit -m "test(home): catch a repeated recipe-gate notice in the Alerts log" -m "The mutation 'always announce' passed all tests; the new tests fail under it." -m "Co-Authored-By: Cline <noreply@cline.bot>"

STOP AND REPORT (do not guess) if: line 67 or the function is not as described; the 33 tests are not all green before your change; you need to change any file other than the test file. No emojis in Python files.

HANDOFF (mandatory): write MAIN/tmpAI/cline/HANDOFF_gate-notice-test.md (MAIN is printed by `source tmpAI/env.sh && echo $MAIN`; create the folder if needed): branch, worktree, base (dev), commit hash and subject; per file one line; commands run with results (the break-once results); what you did NOT check; open questions for Eve, one line each. Your last chat message is the same in short form.
```

What Eve checks: (1) the only changed file is the test file; (2) the handoff shows 33 passed before, the new test failing under the broken line, all passing after the restore; (3) a short look that the new test says in its name what it protects.
