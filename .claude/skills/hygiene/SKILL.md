---
name: hygiene
description: Find the same thing written in several places and old text beside new in this repository (broken references, stale statements, leftovers, contradictions; paths, commands, flags, agent, skill and hook names and removed things named in rules, workflows, agent files, skills, settings, start pages and the memory folder). Use when the user types /hygiene, /hygiene full or /hygiene delete, or before and after a clean-up of rules, design pages or documentation.
---

# Repository hygiene

Purpose: an agent that reads the wrong copy builds the wrong thing, and the contradiction comes back to the user.

Every level presents its findings first. Nothing is edited or deleted before the findings were shown.

**Never read, at any level** (by the script, a reviewer, or a search for a name): `tmp.md`, `USER_DIRECTORY/`,
`EVE_WORK`, `.claude/worktrees/`, `tmp/`, `tmpAI/`.

**Untracked files are not read:** in a git repository only tracked files count, so a new page that is not
added yet is invisible. Add it first (`git add`), then run. The one exception, each with its own switch of level 1:
places that are never tracked but steer the sessions. `--local`: `.claude/settings.local.json`, the start pages in
`tmpAI/start/` and the MCP configuration (`.mcp.json`, the user's). `--memory`: the memory folder of this project.
The reason: a stale path or name there sends every new session to the wrong place. They are only read. From a
settings or memory file only paths and names are printed, never a value or a line; nothing of them goes into a report
beyond those lines.

**Kept pages** (`KEPT` in `check.py`): possible future features. No level retires, moves, merges or shortens them;
the only finding inside them is a path that does not exist. Moving one needs the user's yes.

**In a coordinator session the coordinator does not run the script:** the `reviewer` runs the check and reports; a `scribe`
or a builder makes the edits.

## `/hygiene` (level 1, seconds, reads text only)

```bash
./.venv/bin/python .claude/skills/hygiene/check.py            # --all: every finding; --fail: exit 1 on findings; --local, --memory: see above
```

Report in the chat, at most 15 lines: findings by kind, the ones that matter most, what you propose. No report file
unless a brief asks for one.

A finding is a place to look at, not a verdict. A false positive: tune the lists at the top of `check.py`, and keep a
test in `app/tests/test_hygiene_check.py` that shows the real case is still found.

What level 1 looks at for the sessions themselves: paths that do not exist (documents and `.claude/settings.json`),
a script, flag or run word that the script does not have (the script is read, not run), names of removed files
(`REMOVED_NAMES` in `check.py`), agent, skill and hook event names that nothing defines, and the same instruction line
in two agent places.

Files that pile up: a tracked file under `.claude/logs/audits/`, `.claude/outdated/`, `tmp/` or `tmpAI/`, and a second
file named `CLAUDE.md` (the rule: `rules_legacy_management.md` section 8).

Section numbers: a pointer of a rule file to sections of a design page ("`page.md`, section(s) N", after the file name) finds each
number in the page; a page with the line `Section numbers of: <rule file>` finds each of its numbers in that rule file, in a section
that points back to the page. A pointer written the other way round ("section N of `page.md`") is not seen.

What level 1 cannot see:
- Commands of other programs, flags added to a parser through a variable, and flags of a command written over two
  lines without a backslash.
- Skills and agents installed outside this repository (only those listed in `check.py` are known).
- Settings: only file paths of the usual repository folders, folders, hook events and MCP server names; a permission
  line that is too wide is not judged.
- "Written twice" finds only the same words (a paragraph, or a long heading). A rule said again in other words is not found.
- A broken reference on a line that says removed, retired, planned or the like is not reported, also when the word
  is about something else.
- A second tombstone without a date within a few lines of a dated one is not reported.
- The findings listed as exemptions at the top of `check.py` are not reported.
- Built and not built are compared only where a task ID stands close to the words, or in the first cell of the table row. A task closed as "will not build"
  looks the same as a built one.
- A file named only in a record (log, study, archive) counts as named by nothing.
- Contradictions of meaning. That is level 2.

## `/hygiene full` (level 2, review by reading)

1. Run level 1.
2. Read in these clusters, each by one read-only `reviewer`, at most 3 at once:
   - rules, `CLAUDE.md`, workflows, agents, skills;
   - the HOME design pages;
   - the BLUEPRINT, TEST_LAB and GALLERY design pages;
   - the shared design pages;
   - the knowledge pages (`.claude/knowledge/`, without the ledger and the ADR log);
   - user documentation (`docs/`) and READMEs.
   The decision ledger and the ADR log are sources to check against, not text to review.
3. Brief of each reviewer: give it the "never read" list above and the tracked files of its cluster; find contradictions, statements that are no longer true, a rule written in two places, "decided"
   said of something that no ledger line decides, "built" said of something that is not. **Every finding quotes both
   places** (file and line). No quote, no finding.
4. Old studies and design pages (the standing step). Purpose: a dropped idea that reads like the design makes an agent
   build the wrong thing. Level 1 lists the places nothing current names; they are candidates to read, not to remove.
   - Judge each page or group of a study folder against the code and the ledger, not against what it says of itself:
     what was built, dropped, still planned or open; what is still true and stands only there; who points to it
     (a test or script that reads it is marked). Verdict: stay, move (which sentences, to which page) or remove.
     When in doubt: stay, with the question in one line.
   - A study that an open task or an open question rests on stays. Working records that open tasks name stay until
     the tasks are done; then check that what is still current is documented, and remove them.
   - The user sees the list (one line each, plain words) before anything is removed. Then the moves, one commit per
     target page; then one removal commit that names what goes and where its content went; every mention corrected.
   - The kept pages are not judged.
5. For a contradiction, trace its history first (ledger, `FOR_EVE/QUESTIONS.md`, git) and give the chain of changes:
   when each side was decided, what was asked, what replaced it. Only what the trace does not settle goes to the user.
6. Present the findings by importance, each with a proposed fix. Edits follow after the answer.

## `/hygiene delete` (level 3, what can leave git)

1. Run level 1 with `--all`; add the files that no other file names, the dated names and the biggest files.
2. For each proposal say: the file, why it can leave, and what refers to it (search for its name).
3. Delete nothing before the list was presented: what the user already decided (retired design pages leave) is shown to
   the coordinator; everything else is shown to the user.
4. The commit message names each removed file and what replaced it. Git keeps the history.

## What the automatic checks look for

Each check looks for a place where the work has moved away from the rules, or where code and documents disagree. Old
reports are removed, so the list is kept here; a report name of the past that is not in the first column was a session
log or a one-off review, not a check. How to run the checks and handle a report: `.claude/workflows/audits.md`.

| Report name | What it wanted to detect | Done by |
|---|---|---|
| `audit_deps` | a load-bearing Python file with no `@deps` block | `scripts/audit_deps_verify.py` |
| `audit_cross_lib` | a domain library that imports another one | `scripts/audit_cross_lib.py` |
| `audit_recipe_check` | a shipped recipe that does not assemble, or breaks the recipe format (actions, components, join keys, columns) | `scripts/audit_recipe_check.py` |
| `audit_templates_weekly` | an app features file that lacks a flag or breaks a cascade rule | `scripts/audit_app_features_flags.py` |
| `audit_css_style` | a colour, font size or corner outside the style rule | `scripts/audit_css_style.py` |
| `audit_hardcoded_config` | a machine path, a read of a location past the bootloader, a decision on an app features name | `scripts/audit_hardcoded_config.py` |
| `audit_palette` | a palette registry that cannot be read, or that hides a built-in palette | `scripts/audit_palette_registry.py` |
| `audit_task_drift` | an open task that names a file which is gone | `scripts/audit_task_drift.py` |
| `audit_package_deps` | outdated or conflicting packages; a new Polars or plotnine release to look at | `scripts/audit_package_deps.py` |
| `audit_docs_sync` | a library without a README; a documented path or file name that is gone | `scripts/audit_docs_sync.py` |
| `audit_uml_model` | a tag of the model that no longer resolves in the repository | `assets/scripts/audit_uml_model.py` |
| `audit_doc_sync`, `audit_adr_compliance`, app features consistency, documents consistency | what a script cannot judge: documents against behaviour, behaviour against the ADRs, design against setups | no script: a review by an agent, `audits.md` section 5 |
| `audit_library_tests` | a library without tests, or with failing tests | no script: pytest runs the tests |
| `audit_parity_coverage` | Polars or plotnine names with no registered action or component | no script: the registry tests of `libs/` cover it |
| `audit_documentation` | a module or public function without a docstring, an emoji in Python | no script (planned: `rules_code_quality.md` sections 4 and 5) |
| `audit_changelog` | a finished phase of the plan with no changelog entry | no script any more |
| `audit_phase_order` | phases of the plan out of order | no script any more |

## After a run

A new rule found in a finding is written in one place only, the narrowest one. A finding that is not fixed now becomes a
task in `.claude/tasks/tasks.md` (PROVISIONAL).
