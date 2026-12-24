> Replaced on 2026-12-24 (D-1892) by the live text of `docs/workflows/audit_scripts.qmd`. Below is the old wording of the sections that changed; it is not a rule.

## Quick Start — Run All Audits

```bash
DATE=$(date +%Y-%m-%d)
.venv/bin/python scripts/audit_cross_lib.py          --output .claude/logs/audits/audit_cross_lib_${DATE}.md
.venv/bin/python scripts/audit_deps_verify.py        --output .claude/logs/audits/audit_deps_${DATE}.md
PYTHONPATH=. .venv/bin/python scripts/audit_recipe_check.py --output .claude/logs/audits/audit_recipe_check_${DATE}.md
.venv/bin/python scripts/audit_task_drift.py         --output .claude/logs/audits/audit_task_drift_${DATE}.md
.venv/bin/python scripts/audit_app_features_flags.py     --output .claude/logs/audits/audit_templates_${DATE}.md
.venv/bin/python scripts/audit_phase_order.py        --output .claude/logs/audits/audit_phase_order_${DATE}.md
.venv/bin/python scripts/audit_changelog_sync.py     --output .claude/logs/audits/audit_changelog_${DATE}.md
.venv/bin/python scripts/audit_docs_sync.py          --output .claude/logs/audits/audit_docs_sync_${DATE}.md
# On-demand only (slow — runs full test suite):
.venv/bin/python scripts/audit_library_tests.py      --output .claude/logs/audits/audit_library_tests_${DATE}.md
.venv/bin/python scripts/audit_package_deps.py       --output .claude/logs/audits/audit_package_deps_${DATE}.md
```

Reports are written to `.claude/logs/audits/` (append-only audit log). To print to stdout without writing a file, omit `--output`.

---

### `audit_phase_order.py` — Phase Ordering in implementation_plan_master.md

Verifies that active (non-completed) Phase N headers in `.claude/plans/implementation_plan_master.md` appear in ascending numeric order within each `## ` section. Completed/archived phases are skipped. Catches cases where a new phase block is inserted at the wrong position.

```bash
.venv/bin/python scripts/audit_phase_order.py
.venv/bin/python scripts/audit_phase_order.py --output .claude/logs/audits/audit_phase_order_2026-05-12.md
```

**Why this exists:** The P0 audit (2026-05-09) found Phase 23 appearing after Phase 27 in the roadmap file. This routine prevents recurrence.

**Design note:** Phase ordering is checked per `## ` section, not globally. The plan contains a historical archive section (Phase A/B/3–18, all DONE) under a separate heading — those phases are excluded from the order check so they do not create false positives.

**Fixing violations:**

1. Note the line number and phase label from the report.
2. Open `implementation_plan_master.md`.
3. Cut the entire phase block (from the heading down to the next same-level heading).
4. Paste it at the correct chronological position.

---

### `audit_changelog_sync.py` — Changelog Completeness

Cross-checks `.claude/plans/implementation_plan_master.md` against `.claude/knowledge/changelog.md`. Every phase header marked COMPLETED/DONE/✅ in the plan must have a corresponding mention in the changelog.

```bash
.venv/bin/python scripts/audit_changelog_sync.py
.venv/bin/python scripts/audit_changelog_sync.py --output .claude/logs/audits/audit_changelog_2026-05-12.md
```

**Why this exists:** The P1 audit (2026-05-09) found Phases 28–32 missing from the changelog. This routine surfaces documentation drift before it compounds.

**Fixing missing entries:**

```bash
# Find commits that belong to a phase
git log --oneline --grep="Phase 28"
```

Then append to `.claude/knowledge/changelog.md` (append-only — never edit existing entries):

```markdown
## Phase 28 — [Brief description]
- [Breaking changes, renamed exports, removed APIs, new required fields]
```

If the phase had no breaking changes: `## Phase 28 — No breaking changes or renames.`

---

### `audit_docs_sync.py` — Documentation & README Sync

Verifies that human-facing documentation stays in sync with the codebase across four dimensions:

1. **README coverage** — every `libs/<name>/` has a `README.md`
2. **`@deps documents:` links** — rule and knowledge files that declare `documents: [path]` in their `@deps` block point to files that still exist
3. **Doc backtick paths** — file paths in backticks inside `docs/**/*.qmd` and library READMEs exist on disk
4. **Violet Law references** — `ClassName (filename.py)` patterns in `.qmd` files name `.py` files that still exist under `libs/` or `app/`

```bash
# Full check
.venv/bin/python scripts/audit_docs_sync.py

# Skip the Violet Law check (faster for large doc trees)
.venv/bin/python scripts/audit_docs_sync.py --skip-violet

# Write report
.venv/bin/python scripts/audit_docs_sync.py \
    --output .claude/logs/audits/audit_docs_sync_2026-05-12.md
```

**When to run:** After significant refactors, before a release, or after a period of inactivity. Not suited to weekly automation because it takes longer and requires human judgment to fix — the violations need context that an automated agent may not have.

**Violation types:**

| Code | Meaning | Fix |
|---|---|---|
| `README_MISSING` | `libs/<name>/` has no `README.md` | Add one — describe the library's purpose and key components using the Violet Law format |
| `DEPS_DOC_BROKEN` | `documents:` in a `@deps` block points to a missing file | Update the path, or remove the entry if the file was deleted |
| `DOC_PATH_BROKEN` | A backtick file path in a doc doesn't exist | Update to the current name, or rewrite the paragraph |
| `VIOLET_STALE` | `ClassName (filename.py)` names a `.py` file that no longer exists | Update `filename.py` to the current module name |

**Tracing renames** (for `DOC_PATH_BROKEN` and `VIOLET_STALE` fixes):

```bash
git log --diff-filter=R --name-status HEAD~30..HEAD
```

---

### `audit_library_tests.py` — Library Test Coverage and Testability

Runs the complete test suite for every library in `libs/` and reports whether each one is fully testable. Designed to catch libraries that exist but lack proper test infrastructure — a gap that only becomes visible when something breaks.

```bash
# Full run — pytest + integrity suites for all libraries (~5-15 min)
.venv/bin/python scripts/audit_library_tests.py

# Infrastructure check only — no test execution (~5 sec)
.venv/bin/python scripts/audit_library_tests.py --skip-pytest --skip-suites

# Single library — runs pytest + suite for transformer only
.venv/bin/python scripts/audit_library_tests.py --lib transformer

# pytest only — skips integrity suites (faster)
.venv/bin/python scripts/audit_library_tests.py --skip-suites

# Write report
.venv/bin/python scripts/audit_library_tests.py \
    --output .claude/logs/audits/audit_library_tests_2026-05-12.md
```

**Infrastructure levels:**

| Level | Meaning |
|---|---|
| ✅ FULL | Has pytest files AND (integrity suite OR debug scripts) — all present and passing |
| ⚠️ PARTIAL | Has some layers but not all — functional but incomplete |
| ❌ MISSING | No test files at all — production risk |

Current state (2026-05-09): 3 libraries are FULL (`transformer`, `viz_factory`, `ingestion`), 5 are PARTIAL. PARTIAL libraries are tracked as tech debt and require a `@dasharch` handoff to add the missing layer.

**What each test layer covers:**

| Layer | File pattern | What it tests |
|---|---|---|
| pytest | `test_*.py` | Unit logic — individual functions, edge cases |
| Integrity suite | `*_integrity_suite.py` | End-to-end pipeline using 1:1:1 test triplets |
| Debug scripts | `debug_*.py` | Headless execution of specific components against real data |

---

## For Contributors

If you are adding a new domain library, wrangling action, data analysis recipe, or app features file, run the relevant subset of audits before opening a PR:

| Change | Recommended audits |
|---|---|
| New `libs/<name>/` | `audit_cross_lib.py`, `audit_deps_verify.py` |
| New `@register_action` | `audit_deps_verify.py`, `audit_recipe_check.py` |
| New pipeline data analysis recipe | `audit_recipe_check.py` |
| New / modified app features file | `audit_app_features_flags.py` |
| New phase in the roadmap | `audit_phase_order.py` |
| Closing a major phase | `audit_changelog_sync.py` |
| Renaming / deleting a file | `audit_task_drift.py`, `audit_docs_sync.py` |
| Significant refactor / pre-release | `audit_docs_sync.py`, `audit_library_tests.py` |
| Adding a new library to `libs/` | `audit_library_tests.py --skip-pytest` |
| Monthly maintenance window | `audit_package_deps.py` |

**Adding a new audit script:**

1. Place the script in `scripts/audit_<name>.py`.
2. Follow the pattern: `argparse` CLI with `--project-root` (auto-detect) and `--output` (optional), exit `0` / `1`.
3. Write the report to `.claude/logs/audits/audit_<name>_YYYY-MM-DD.md`.
4. Register it in `.claude/workflows/audit_routine_registry.md` (status matrix + definition section).
5. Add the `/schedule` prompt to `.claude/workflows/schedule_commands.md`.
6. Update the "Quick Start" block at the top of this page.

---

## Automated Scheduling

These scripts back the cloud-hosted audit routines managed at [claude.ai/code/routines](https://claude.ai/code/routines). The schedule is:

| Script | Frequency | Day/Time |
|---|---|---|
| `audit_deps_verify.py` | Weekly | Sundays 23:00 |
| `audit_cross_lib.py` | Weekly | Sundays 23:00 |
| `audit_recipe_check.py` | Weekly | Wednesdays 22:00 |
| `audit_task_drift.py` | Weekly | Fridays 20:00 |
| `audit_app_features_flags.py` | Weekly | Thursdays 21:00 |
| `audit_phase_order.py` | Weekly | Thursdays 21:00 |
| `audit_changelog_sync.py` | Weekly | Thursdays 21:00 |
| `audit_docs_sync.py` | On-demand | Before releases / after refactors |
| `audit_library_tests.py` | On-demand | Before releases / after adding a library |
| `audit_package_deps.py` | On-demand | Monthly / before dependency freeze |

Full routine definitions, Routine IDs, and last-run dates: `.claude/workflows/audit_routine_registry.md`.
`/schedule` CLI prompts for creating or recreating each routine: `.claude/workflows/schedule_commands.md`.
