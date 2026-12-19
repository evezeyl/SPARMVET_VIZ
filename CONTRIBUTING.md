# Contributing to SPARMVET_VIZ

Thank you for helping. This guide is short on purpose. The project home is
<https://github.com/evezeyl/SPARMVET_VIZ>. The maintainer (Eve) is the contact for everything
below, and the way to reach her is an issue in that repository.

You do not need to write code to help. Reporting a problem, asking a question or proposing a
Gallery example are all welcome.

## 1. Report a problem or ask a question

1. Search the existing issues first, in case someone already wrote it:
   <https://github.com/evezeyl/SPARMVET_VIZ/issues>
2. If you do not find it, open a new issue and choose a template:
   - **Bug report**: something does not work, or a result looks wrong.
   - **Request or question**: you want something new, or you do not know how to do something.
3. One problem per issue. Two problems are two issues.
4. Give a specific title. Bad: "Plot problem". Good: "Year filter resets after the recipe is chosen again".
5. For a bug, say what you expected and what happened, and give the steps so that someone else can repeat it.

A wrong or doubtful scientific result is a bug even when the app shows no error. Say which
figure or table, which recipe and which data, and what you expected.

Please do not paste data that is not public (patient, farm or sample data from colleagues).
Describe it, or use the synthetic demo data (`assets/scripts/generate_demo_data.py`).

## 2. Propose a Gallery example or a recipe

Open a **Request or question** issue first, before you send any file. Say:

- what the example or recipe shows, and for which kind of data;
- whether you can share data that may be public (or that invented data is needed);
- how we can contact you for the Gallery information (the contact is shown with the example).

We agree on the idea in the issue. Only then do we look at files. This avoids work that cannot be used.

## 3. Contribute code

Skip this part if you only report or propose.

### Set up

You need Python 3.14, `uv` and `git`. From the repository folder:

```bash
uv venv .venv --python 3.14
uv pip install -e ".[test]"
./scripts/install_libs.sh
```

Always run Python as `./.venv/bin/python` (never the system Python). Browser tests need Chromium once:

```bash
./.venv/bin/playwright install chromium
```

The full list of tools is in `.claude/rules/rules_toolchain.md`.

### Run the tests

The headless tests (no browser), which every change must pass:

```bash
PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest libs app/tests \
  $(./.venv/bin/python assets/scripts/list_browser_tests.py --headless-ignores) -n 3 -q
```

`run_capped.py` runs the tests with a memory limit (8 GB by default) so that a runaway test cannot take the whole computer, and
`--heavy` lets only one big run go at a time on the machine. On a system without `systemd` (for example macOS, Windows or a
container) it says so and runs the command without the limit; the tests are the same. For one or a few test files leave out `--heavy`
and `-n 3`.
Browser tests are slower and need a running app; the exact commands are in
`.claude/rules/rules_verification_testing.md` (section 8). Run only the files of the area you changed.
A new behaviour needs a test that fails without it.

### Branch, commit, pull request

1. Start from `dev`, not `main`: `git switch dev`, then `git switch -c fix/short-name`.
2. Commit in small steps with [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):
   `type(scope): description`, for example `fix(filter): keep the year filter after reload`.
   Common types: `feat`, `fix`, `docs`, `test`, `refactor`. Write the reason in the body.
3. Stage files by name (`git add path/to/file`), not with `git add -A`.
4. Mention the issue in the commit footer: `Refs: #12`.
5. Open a pull request **into `dev`**. Say what changed, why, and how you tested it.

The project rules for code (names, the three tiers, no hidden choices for the user) are in
`CLAUDE.md` and `.claude/rules/`. Read the part that concerns the files you change.
If a rule seems wrong, say so in an issue; do not work around it.
