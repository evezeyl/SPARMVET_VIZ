---
trigger: always_on
deps:
  provides: [rule:verify_protocol, rule:tmpAI_tmp_segregation, rule:debug_script_mandate]
  documents: [libs/transformer/tests/debug_assembler.py, libs/viz_factory/tests/debug_gallery.py, tmpAI/, tmp/]
  consumed_by: [.claude/knowledge/dependency_index.md]
---

# Verification & Testing Protocols (rules_verification_testing.md)

**Authority:** Governs the testing patterns, naming standardization, and the @verify operational gate.

## 1. Standardized Test Naming & Architecture

To ensure automated test suites are logically homogenous, all libraries MUST strictly adopt the following naming schema in their `tests/` directories:

- **Component Debuggers (The Engines):** `libs/{lib}/tests/debug_{component}.py`
  - *Purpose:* Specialized runners for isolated logic (e.g., `debug_wrangler.py` for Layer 1 decorators).
- **Automatic tests (the gate):** `libs/{lib}/tests/test_*.py`, run by pytest. Everything that can be checked automatically is, and every component has a test that names it: a new action, plot component or public function without a test fails the suite (for the transformer: `test_action_recipe_pairs.py` checks that every registered action has its 1:1:1 pair, a behaviour test, and a run through the real path).
  - *What tests what (transformer, 2026-11-14):* `test_polars_actions_equal_polars.py` = every `polars_` action equals the direct Polars call and what it refuses; `test_modif_filter.py` = the filter; `test_top_n_other.py` = the composite action; `test_action_recipe_pairs.py` = the file pairs (recipe, data) of every action; `test_actions_must_act.py`, `test_deterministic_order.py` = no silent no-op, same rows in the same order; `test_action_schema_examples.py`, `test_ui_schemas.py` = the form and the `yaml_example` of every action.
  - *Every recipe follows the spec (2026-11-25):* `app/tests/test_every_recipe_follows_the_spec.py` = every recipe file of every recipe folder (the folders of `config/data_analysis_recipes/` and those the deployments name, found at run time) and every Gallery example passes the recipe check, the full validate and the data check, a copy of a recipe with the same plot ids passes like the original (a plot id is unique per recipe, D-0771, D-1168; there is no set check), and an empty or unreadable YAML file in a recipe folder fails; the known exceptions are one table in the file and an exception that starts to pass fails the test.
  - *Engine boundary (stage 0, D-0458):* `libs/utils/tests/test_engine_boundary.py` = every source file that imports an engine library is in the list and carries its `# engine:` mark; `libs/utils/tests/test_engine_map_table.py` = the table of the engine map page equals the generated one.
  - *Lint gate (stage 1, D-0736):* `app/tests/test_lint_gate.py` = `ruff check libs app` with the root `ruff.toml` reports nothing, and a sample file with B017 and F821 proves the gate can fail; a missing linter fails the test, never skips it.
  - *A test must be able to fail:* break the code once and see a test fail (section 9).
- **Library integrity suite (optional CLI report):** `libs/{lib}/tests/{lib}_integrity_suite.py` is a command-line runner that discovers the components of a library and writes a text report for a person to read (today: `ingestion`). It is not a pytest wrapper and it is not the gate. The transformer no longer has one: its integrity suite and four of its debug runners stopped working with recipe format 1 and were replaced by the pytest files above (ACTION-RECIPES-1, Eve 2026-11-14).

## 2. CLI Mandate (argparse Authority)

Every executable Python script within `./libs/` test folders and `./assets/scripts/` MUST be controllable via the command line interface.

- **Rule:** Scripts must use the `argparse` standard library.
- **Rule:** Scripts must provide an explicit docstring mapped to the `--help` argument, describing exactly what the script accomplishes.
- **Rule:** Hardcoding paths in the execution blocks is strictly FORBIDDEN. All paths (data, data analysis recipe, output) must receive CLI arguments (with optional transparent defaults).

## 3. The @verify Protocol & Phase-Gating (Evidence Loop)

No task is considered [DONE] without passing the @verify gate, which creates a standalone proof-of-concept limit for operations.
**Phase-Gating Mandate:** UI testing (`app/src/main.py`) is STRICTLY PROHIBITED until the corresponding Headless Audit has passed.

1. **The Contract:** For a new function `[name]`, pre-define its dataset (`name_test.tsv`) and data analysis recipe (`name_data_analysis_recipe.yaml`).
2. **CLI Execution:** Execute test logic via the standard `argparse` CLI runner depending on the operational engine.

   The engine scripts (all have `--help`):

   | Part | Script |
   |---|---|
   | Ingestion | `libs/ingestion/tests/debug_ingestor.py` |
   | Tier 1 and Tier 2 steps of one table | `libs/transformer/tests/debug_wrangler.py` |
   | Joins and the published table | `libs/transformer/tests/debug_assembler.py` |
   | Plots (run the assembler first) | `libs/viz_factory/tests/debug_gallery.py` |

3. **Evidence Generation & Path Standard:**
   - **For Automatic Library Testing (e.g. implementation of new decorator):** Results MUST be saved in `tmp/{lib}/`.
   - **For Data analysis recipe Testing:** Headless results MUST be strictly routed to `tmp/data_analysis_recipe_test/{data_analysis_recipe_basename}/`.
   - Resulting tables are saved as `USER_debug_view.tsv` (via `.collect()`) and Plots to `USER_debug_{plot}.png`.
4. **Console Glimpse (Proof of Life):** Output `df.glimpse()` to standard output, and present the plot PNG path.
5. **The Halt:** Agents MUST halt autonomous execution and declare: "Data/Plot ready in tmp/... Waiting for @verify."
6. **Transparency Mandate:** Every @verify result MUST list the exact file paths used for Data, Data Analysis Recipes, and Resulting Artifacts.

## 4. Active Visibility Protocol (Skeletal-Archive)

To prevent context-window saturation and maintain a clean active roadmap, the following protocol is mandatory:

- **100% DONE Gate**: Only 100% completed [x] items may be moved to archives. ANY task that is either in-progress [ ] or [DEFERRED] MUST remain in the main tasks.md under its original logical header to ensure immediate visibility.
- **Skeleton Retention**: The main `tasks.md` MUST retain the original Header but replace the completed checklist items with a skeletal pointer: `> Status: COMPLETED. Detailed history moved to: [Archive Path]`.
- **Naming Standard**: Archive files use the `tasks_archive_[unit_name].md` convention.

## 5. Conflict Guardrails (Sync-or-Stop)

- **@sync**: If the Agent detects a discrepancy between the user's intent (chat) and the physical codebase structure, it must halt and ask to `@sync`.
- Project Rules and Architecture Decisions (ADRs) unconditionally overrule generic conversational prompts. Modify them only through Double-Confirmation with the user.

## 6. Dual-Directory Output Segregation (Agent vs User)

Two distinct temporary directories exist at the project root. Their purposes are **strictly non-interchangeable**:

| Directory | Owner | Purpose | Consent required? |
| --- | --- | --- | --- |
| `./tmpAI/` | Agent | Agent-internal testing, scratch scripts, intermediate logs, debug runs that the agent initiates autonomously. | **No** — agent may read and write freely without halting for user approval. |
| `./tmp/` | User | Outputs the user must review: `@verify` evidence, `USER_debug_*.tsv/png` artifacts, Data analysis recipe test results. | **Yes** — agent must halt and declare paths per the `@verify` protocol before the user proceeds. |

**Rules:**

- Any test script, log, or artifact that is **agent-internal** (exploratory run, import check, intermediate debug, CI-style headless validation not yet ready for user review) MUST be written to `./tmpAI/`. Sub-directory structure mirrors `./tmp/`: `tmpAI/{lib}/` for library tests, `tmpAI/data_analysis_recipe_test/{data_analysis_recipe_basename}/` for data analysis recipe tests.
- `./tmp/` is **reserved exclusively for `@verify` outputs** — results the agent declares to the user as ready for inspection. Writing agent-internal scratch to `./tmp/` is a protocol violation.
- Both directories are persistent and git-ignored. Neither is scanned by the embedding engine.
- When promoting an agent-internal result to user-review status (i.e., the test passed headlessly and is ready for `@verify`), the agent MUST copy the artifact from `./tmpAI/` to `./tmp/` and then declare the `./tmp/` path per section 3.
- **No permanent document stays only in `tmpAI/` or `tmp/`** (Eve, 2026-11-21, ledger `D-0419`; her words: "no document that is permanent should be left in tmp"). Both folders are scratch and are not in git. A study lives in `.claude/design/studies/`, and a study whose result becomes definitive design is moved to `.claude/design/` (Eve, 2026-11-21, ledger `D-0421`; her words: ".claude/design/studies/ its good because the definitive ones can be moved to .claude/design"). [ADDED by an agent, not Eve's words: a document is permanent when a decision rests on it or when a task or a ledger line names it as its source; which documents move, and how the subfolders are named, is being listed for her; nothing is moved before she has seen the list.]

## 7. Failure Test Mandate (ADR-034)

To ensure the Diagnostic Layer remains robust, every significant component (Ingestion, Transformer, VizFactory) MUST include at least one "Automated Failure Test" in its integrity suite.

- **Rule**: Developers must provide a "Malformed Data analysis recipe" that intentionally triggers a `SPARMVET_Error`.
- **Validation**: The test passes only if the system catches the specific error and returns the appropriate `tip` suggested in the diagnostic registry.

## 8. Shiny App Headless Testing (Playwright)

### When to use Playwright vs unit tests

| Concern | Use |
|---|---|
| Pure logic (filter operators, connectors, decorators) | pytest unit tests (`app/tests/test_filter_operators.py`, `libs/*/tests/`) |
| App startup, reactive rendering, UI navigation, widget interaction | Playwright smoke tests (`app/tests/test_shiny_smoke.py`) |

Playwright tests are slower (~35 s for the full smoke suite) and require a running app process. Reserve them for integration-level checks: does the app boot, does the filter form render after a column change, do dynamic tabs appear.

### Infrastructure

- **conftest.py**: `app/tests/conftest.py` uses `shiny.pytest.create_app_fixture(app_path, scope="module")` to start the app once per test module. Import this fixture in any new test file.
- **Playwright packages**: the versions come from `uv.lock` (playwright 1.65.3, pytest-playwright 0.10.0 at the time of writing); the minimums in `pyproject.toml` are `>=1.50.0` and `>=0.7.0`. Chromium is installed with `playwright install chromium` (it is where that command puts it).
- **pyproject.toml** (root): test extras declared under `[project.optional-dependencies] test`.

### How to add new smoke tests

1. Import the module-scoped app fixture `shiny_app` as `app/tests/test_shiny_smoke.py:29` does:
   ```python
   from app.tests.conftest import shiny_app
   ```
2. Always call `_wait_shiny(page)` after any navigation or reactive trigger before asserting on rendered output. It waits for `document.documentElement.classList.contains('shiny-busy')` to clear.
3. Set app features via env var at test-collection time, NOT via a UI selector — no `#app_features_selector` element exists in the rendered app. Use `SPARMVET_APP_FEATURES=qa` (see below).
4. After changing `fb_col` (filter column selector), call `_wait_shiny(page)` before interacting with `fb_op` or `fb_value` — `filter_form_ui` re-renders reactively after every column change.

### App features requirement for deterministic tests

All Playwright smoke tests MUST run under `SPARMVET_APP_FEATURES=qa`. The smoke file itself defaults to `developer` when the variable is unset (`app/tests/test_shiny_smoke.py:31`), so the command must set `SPARMVET_APP_FEATURES=qa`.

- `qa` app features: all feature flags ON, `ghost_save` OFF — prevents session persistence side-effects between test runs.
- Tests that require Gallery (`developer` or `qa` only) are automatically skipped for other app features files; this is expected and tracked as 2 app features skipped in the baseline.

```bash
PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_shiny_smoke.py -v
```

### Common pitfalls

- **Emoji tab labels**: use `.nav-link:has-text('AMR')` style selectors, not role-based Playwright selectors. The tab text contains emoji (e.g., "💊 AMR and ☠️ Virulence") so partial text matching is more robust.
- **Dynamic tabs signal**: wait for `.nav-link:has-text('Quality Control')` as the sentinel that `dynamic_tabs` has fully rendered before navigating to a specific tab.
- **fb_op reset**: if `fb_op` shows the wrong operator after changing `fb_col`, it means `_wait_shiny()` was not called after the column change. Always wait before inspecting operator or value widgets.
- **No runtime app features selector**: `#app_features_selector` does not exist as a rendered UI element. Setting `SPARMVET_APP_FEATURES` at launch is the only mechanism.

### Test baseline (checked 2026-11-06)

There are no known broken tests or libs. Removed on 2026-11-06 because they were broken and superseded:
`app/tests/test_reactive_shell.py` (app features switching is gone, ADR-053), the app features
benchmark scripts, and the `libs/test_lab/tests` demos that imported the old `test_lab.reconciler` and the
old `AquaSynthesizer` API (the current tests are the files of `libs/test_lab/tests/`). The UI-level Apply gate test, AUDIT-GATE-UI-1, exists
(`app/tests/test_shiny_smoke.py`, class `TestAuditGate`).

**The list of browser test files is decided by one script, never by hand** (2026-11-26: three builders guessed it differently and their headless totals differed by dozens of tests). `assets/scripts/list_browser_tests.py` reads every `test_*.py` with `ast` and calls a file a browser file when a test or fixture of it takes `page`, `shiny_app`, `browser` or `context`, when it imports `playwright` or calls `create_app_fixture`, or when it uses a helper (one level: `browser_view`, `gate_stage`, `conftest`, another test file) that does. `--browser` prints the browser files, `--headless-ignores` prints the `--ignore=` arguments; the counts go to standard error. `app/tests/test_list_browser_tests.py` tests the rules.

Headless baseline (everything but the browser tests; `-n 3` at most (PROVISIONAL: it was `-n 4` until 2026-12-19, Eve has not been asked about the change), and only while the 1-minute load is below 10). **Every test run goes through the runner `assets/scripts/run_capped.py`** (2026-12-18: two heavy runs at the same time used all 30 GB of memory and swap, the kernel killed a process of VS Code, and every editor and Claude session stopped with it). The runner puts the command in a memory-limited group of its own (default 8 GB memory, 1 GB swap, outside VS Code's), and refuses to start when less than the limit plus 3 GB of memory is free. A heavy run (the headless suite, the browser files of a merge, the full browser run, the recipe-edit gate) is started with `--heavy`: there is ONE heavy run at a time on the machine, over all worktrees and sessions, held by a lock; a second one waits (at most `--wait-minutes`, default 120) and says who holds the lock, then exits with code 75. Do not look for another run with `pgrep` (it matches its own command line). Every other test run (one file, a few files) goes through the runner without `--heavy`. Never put a worktree or a large file in /tmp: it is memory.

```bash
PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest libs app/tests \
  $(./.venv/bin/python assets/scripts/list_browser_tests.py --headless-ignores) -n 3 -q
```

**/tmp is a RAM disk on the dev machine (D-1249).** Pytest keeps only the temporary folders of failed tests of the last run (`tmp_path_retention_policy = "failed"`, `tmp_path_retention_count = 1` in `pyproject.toml`; `app/tests/test_tmp_retention_config.py` checks them). Before a heavy run (the headless suite or the full browser list) the runner checks `df -h /tmp`; if /tmp is above 50% used, it removes the old `/tmp/pytest-of-<user>/pytest-NNN` folders, except those of a run still going (the status line of `assets/scripts/machine_monitor.py` gives the number of pytest processes and who holds the heavy lock; a folder younger than the oldest running pytest process belongs to a run still going; pytest removes the `pytest-current` link with a passing run's folder, so do not rely on it). Test code never leaves temporary files outside `tmp_path`.

**The 30-minute timer of the coordinator (Eve, 2026-12-06).** While several tests, reviews or builders are running, the coordinator session turns ON a recurring check-in every 30 minutes (Claude Code `CronCreate`, a minute that is not :00 or :30): it reads its progress note, runs `assets/scripts/machine_monitor.py` (the status line: level, memory, /tmp, load, heavy lock; steps and limits: `.claude/workflows/eve-test-env.md` section 1), checks which agents still run and which reports wait to be acted on, takes the next step, and gives Eve a two-line status. It turns the timer OFF (`CronDelete`) as soon as nothing runs and nothing is queued. The timer lives only in the session: a new session starts it again when it has tests to follow. To reach Eve on her phone (Eve, 2026-12-06; tested, it works): the coordinator creates a Google Calendar event on her primary calendar (the claude.ai Google Calendar connector, `create_event`) that starts 1 minute after it is sent and lasts 1 minute, with a popup reminder at 0 minutes, availability free, no email notification; the title starts with "Claude needs you:" and says in a few words what is needed (for example "Claude needs you: OK to merge X"; Eve's wording, 2026-12-06). Only for a blocking question, an OK the work waits for, or something urgent near a deadline; never for routine progress. Use both (Eve, 2026-12-06): the direct push of Claude Code (PushNotification, same 'Claude needs you:' words; it reaches her phone through Remote Control, which she keeps connected) and the calendar event as the fall-back. Since Eve changed her phone settings (2026-12-06) the push reaches her phone when she is not looking at the Claude app (it is skipped while she is in it); if a push may not arrive (anthropics/claude-code issue 57758), send the calendar event too.

**Browser tests before a merge and the full browser run (Eve, 2026-11-29, ledger `D-0798`).** During a build only the tests of the changed files run. Before each merge the `reviewer` runs (1) the full headless suite above and (2) the browser files that a script selects for the change plus a fixed smoke set, in the checkout of the branch, one process at a time, under the `qa` app features:

```bash
PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest \
  $(./.venv/bin/python assets/scripts/select_browser_tests.py --affected-by dev..HEAD 2>/dev/null) -q --durations=10
```

The full browser list (`list_browser_tests.py --browser`, about 2 hours) may run on `dev` at any time of day, with no day or night difference (D-1011); at the end of a build the full suite runs once on `dev`: all headless tests and the whole browser list (D-1011). A failure found in that run stops new merges until it is fixed. The aim is to find errors sooner, not to lower the final quality: when the script is in doubt it selects more. [ADDED by an agent, not Eve's words: everything below is the way the script selects, built for `D-0798`; PROVISIONAL until Eve has seen the first map of the full run.]

- **How it selects** (`assets/scripts/select_browser_tests.py`; the rules are its module docstring and `app/tests/test_select_browser_tests.py`). A coverage MAP, made by the full browser run (`assets/scripts/build_browser_map.py`), says for each browser test file which lines of each source file its test process and the app process it started executed, and which data files they opened. The script reads the old side of the diff `BASE..HEAD`: a change inside a function body (or in the signature of an undecorated function) selects the tests that ran that function; a changed module-level constant selects the tests that ran a function that names it; a new function, constant or import selects nothing by itself; a change in a class body, at a decorator or elsewhere at module level, or a deleted file, selects the tests that ran the file at all; a comment-only change selects nothing; a file the map does not know selects the tests that ran its folder; a data file selects the tests that opened it or that name it, and the WHOLE list when nothing is known about it; documents select nothing.
- **Always the whole list:** no map, a map made from a dirty checkout, a map older than 7 days, a map whose commit is not an ancestor of `BASE`; and a change of `app/tests/conftest.py`, `app/tests/subprocess_env.py`, `pyproject.toml`, `config/ui/theme.css`, a file of `app/src/www/`, or `app/src/ui.py`, `server.py`, `bootloader.py` outside a function body. Always selected: a browser test file that changed, one that is not in the map, one that was not clean in the map run. The smoke set is always run: `test_shiny_smoke.py`, `test_every_app_features_starts.py`, `test_demo_walk_audit.py` (named by Eve) and `test_export_download.py`, `test_opening_browser.py` (proposed).
- **The full browser run and the map** (any time of day, D-1011; on `dev`, in a clean checkout, nothing else heavy running; it needs the `coverage` package, a test extra of `pyproject.toml`: `uv pip install -e ".[test]"`). The main checkout is rarely clean, so the run uses a detached worktree of `dev`: `git worktree add --detach .claude/worktrees/nightly dev` (later: `git -C .claude/worktrees/nightly checkout --detach dev`), then, from that folder, `PYTHONPATH=. ../../../.venv/bin/python assets/scripts/run_capped.py --heavy --wait-minutes 600 -- ../../../.venv/bin/python assets/scripts/build_browser_map.py` (the default memory limit of 8 GB is enough: the biggest browser file peaked at 0.9 GB when measured 2026-12-19, and a higher limit would need more free memory to start; the map script starts one pytest process per file inside that one group; the 2-hour run must be able to wait for a heavy run in front of it). Who starts it (a timer on the machine, or the coordinator) and how often is not decided. It runs every browser file in a process of its own, writes the map to `tmpAI/test_selection/browser_map.json` of the main checkout (git-ignored; a worktree finds it there), prints the failed files and exits with 1 when any failed. What the script cannot see (code no browser test runs, an effect through a file it does not know) is caught by the full browser run, not by the selection.
- **The full browser run also runs the full recipe-edit gate** (D-1197): `SPARMVET_FULL_RECIPE_EDIT_GATE=1 ... run_capped.py --heavy -- ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_edit_property.py -n 3` (about 2.5 minutes of work); every other run uses its fixed sample. Required in full too, before a merge that changes `utils/recipe_edit.py`, `utils/recipe_factory.py`, `utils/recipe_spec*` or a recipe file.

## 9. Edge Cases and Clean-up (added 2026-11-06, Eve)

Science must be correct: what the user sees and does is what the export contains.

- **Edge cases in every test set.** A test file is not complete with the normal path only. Add the
  cases around it: empty input, nothing to do, the thing removed (not only added), a corrupt or
  missing stored file, a change that touches only one stage, two items that must stay separate.
- **Tests must be able to fail.** Break the code once (disable the new behaviour) and see a test
  fail; restore it.
- **Do not leave things that should be gone.** When a change makes a stored artifact invalid (a cache
  file, a stored stage, a generated file), remove it at the moment the change is detected, not only
  when it is next read. A leftover that cannot be served today can be served by a later bug.
- **The export holds what the user validated.** The export is the Result plus the steps the user sent to audit (with a reason); exploration (filters tried in Exploration on Source, T1, T2 or T3) is a sandbox, never changes a plot and is never exported (D-0327). Any new view of the data needs the same source in the export bundle, and the keys/hashes used must be recorded in it.
- **A shared component is tested once** (D-1014). A component shared by HOME and GALLERY has one test of the shared renderer, not one per user space. Per-recipe and per-example content rules go in `app/tests/test_every_recipe_follows_the_spec.py`, not in individual tests.

