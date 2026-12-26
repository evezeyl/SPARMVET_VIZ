---
trigger: always_on
deps:
  provides: [rule:legacy_management, rule:deprecation_markers, rule:removal_of_replaced_wording]
  documents: []
  consumed_by: [.claude/rules/workspace_standard.md]
---

# Legacy & Deprecation Management (rules_legacy_management.md)

**Authority:** @dasharch
**Status:** ACTIVE — enforced immediately (2026-05-20); replaced wording is deleted and git history is the only archive (D-2001).

**The core principle:** History is valuable. Confusion is not. Content that is no longer active does not stay
in the repository: it is either marked as deprecated (still in the code, scheduled for removal) or deleted
(git history keeps it), so that no agent or author mistakes old practice for current practice (D-2001).

**The quality standard:** This project promotes clarity, maintainability, and clean feature
development above all else. Fuzzy shortcuts and half-finished deprecations are explicitly
forbidden — they accumulate silently and become the hardest maintenance problems to fix later.
The rule is: **do it properly or do not do it at all.**

- One authoritative way to do each thing — not two with one "for backwards compat".
- Every deprecated item has a removal task. No orphaned deprecations.
- No silent disappearances: the commit that removes something says what replaces it. A tombstone notice (section 2c) is written as well only when what was removed can still be met in a recipe, a script or a setting that somebody has; replaced wording gets none.
- A section number of a rule file is never reused or renumbered, because code, tests and the ledger name it.
- A rule text that describes something that no longer exists is removed, or rewritten where part of it still applies, because an agent that follows a rule about removed code builds the wrong thing. Agents check this themselves against the code and bring the owner only what is ambiguous (D-1892).
- Compatibility shims that have no removal plan are tech debt in disguise — name them and schedule them.

---

## 1. The Document States

Every piece of live content in rules, knowledge, docs, and code belongs to exactly one state.
If the state is not obvious from context, it must be declared explicitly.

| State | In code? | Enforced? | Keep? | Marker required |
|---|---|---|---|---|
| **Active** | Yes | Yes | Yes | None — unmarked = active |
| **Deprecated** | Yes | No (warns) | Yes, until task ships | `> DEPRECATED` banner + task ID |
| **Replaced** | No | No | In git history only | None: it is deleted (section 2b) |
| **Tombstone** | No | No | Temporarily, one week after its date (D-1038) | `> REMOVED` banner + expiry date |

**Unmarked = Active.** If content has no marker, agents treat it as current and enforced.
This means every deprecated or tombstoned item MUST carry its marker, and every item that is not active any more MUST be deleted — no exceptions.

---

## 2. Standard Markers

### 2a. Deprecated

Content still present in code or rules but scheduled for removal. The item works but is
being phased out. Agents should warn when it is used.

**In rule/knowledge `.md` files** — blockquote banner at the top of the affected section:

```markdown
> **DEPRECATED (ADR-083, 2026-05-20):** `factory_id` shorthand is removed in Phase 33.
> Use explicit `geom_*` layers in `layers:` and aesthetics in `mapping:`.
> Engine raises `PipelineError` when encountered. Migration: `assets/scripts/migrate_plot_specs.py`.
> **Removal task:** BP-PLOT-LEGACY-REMOVE-1
```

**In Python** — comment immediately before the deprecated block:

```python
# DEPRECATED (ADR-083): factory_id expansion — raises PipelineError. Removal: BP-PLOT-LEGACY-REMOVE-1
```

**In YAML** — comment on the deprecated key:

<!-- example: not a recipe -->
```yaml
# DEPRECATED (ADR-083): factory_id — use explicit geom layer. Removal: BP-PLOT-LEGACY-REMOVE-1
factory_id: bar_logic
```

**Required fields in every `DEPRECATED` marker:**
- The ADR or decision that deprecated it
- The date deprecated
- What to use instead
- The tasks.md entry that will remove it (`BP-*`, `ACTION-*`, etc.)

A deprecation with no removal task is **forbidden** — it becomes invisible debt.

---

### 2b. Replaced wording is deleted (D-2001)

Problem: kept copies of old wording were read as current, and they grew without end. It protects: one source of
truth, and a repository a person can read.

When a decision overwrites a rule, write the **new rule where the old one was** and delete the old text. Git history
is the only archive; there is no archive folder.
The old folder of old wording, `.claude/outdated/`, was deleted in commit `407199bec`; read a file of it with
`git show 1582817ac:.claude/outdated/<path>`.

- **Rule, knowledge, design and documentation files:** write the new text in place. No `> HISTORICAL` banner and no
  copy of the old wording is left. A commit that removes a whole file or section names what it removes and what
  replaces it (D-1794).
- **The ADR log** (`architecture_decisions.md`) is a record of decisions, not a rule file: an entry stays where it is and is marked
  `Superseded by ADR-N` on the entry and on the points that changed. The new decision is a new ADR.
- **Code, YAML and scripts:** nothing is kept in the file; git history is the archive.
- **Propagate** (D-0769): when a rule is overwritten, search for what still says the old thing (code comments, other rules, scripts, tests, documents) and fix
  or report each one, so that contradictions are found and clarified.
- Removed content is never copied back into new work.

---

### 2c. Tombstone (post-removal migration notice)

Content that existed, was removed, and whose tombstone exists only to help authors who
encounter old data analysis recipes, scripts, or specs that reference the removed feature.

```markdown
> **REMOVED (ADR-083, Phase 33, 2026-05-20):**
> `factory_id` has been removed from the engine. Data analysis recipes using it will receive a
> `PipelineError` with migration instructions.
> **Migration tool:** `assets/scripts/migrate_plot_specs.py --apply`
> **Tombstone expires:** 2026-05-27 (one week after it was written; delete this block then)
```

**Tombstone expiry (D-1038, 2026-12-03):** a tombstone is deleted one week after its date. Its marker
gives that date ("Tombstone expires: <date one week after>"). This holds while development is active:
everything is in git and can be recovered. It will change when development is less active; after the
planned refactoring (demo condition lifted, D-1293), all old notices are deleted. Tombstones are not permanent
documentation — that role belongs to the ADR log and git history. No per-tombstone task is added: the
weekly sweep `TOMBSTONE-SWEEP-WEEKLY` in `tasks.md` deletes the expired notices.

---

## 3. Where Each State Appears

| Location | Active | Deprecated | Replaced wording | Tombstone |
|---|---|---|---|---|
| `.claude/rules/*.md` | Yes | Yes (banner) | No — deleted | Yes (banner + expiry) |
| `.claude/knowledge/architecture_decisions.md` | ADR context | ADR notes | No — the entry stays, marked `Superseded by ADR-N` | Rare |
| `.claude/knowledge/*.md` | Yes | Yes (banner) | No — deleted | Yes (banner + expiry) |
| `docs/appendix/*.yaml` | Yes | Yes (comment) | No — deleted | Yes (comment + expiry) |
| `libs/**/*.py` | Yes | Yes (comment + warning) | No — delete, git history | No — delete |
| `config/data_analysis_recipes/**/*.yaml` | Yes | No — migrate or delete | No — delete, git history | No — delete |
| `assets/scripts/*.py` | Yes | Yes (comment) | No — delete, git history | No — delete |
| `tasks.md` | Current tasks | Task for removal | No — archive files | No |

**Python and YAML files keep no old wording.** For code, git history is the archive; the reasons
for a past decision belong in the ADR log, not in source.

---

## 4. Mandatory Removal Task Rule

Every `DEPRECATED` marker MUST be paired with an open task in `tasks.md`:

```
- [ ] **[TASK-ID]** `[model/effort]`: Remove deprecated `factory_id` from `normalise_plot_spec`.
  Replace with PipelineError. Gate: BP-PLOT-DOCS-1 done.
```

**An agent that adds a `DEPRECATED` marker without a linked tasks.md entry is in violation.**

If the removal is gated on another task, document the gate in both places:
- In the deprecated marker: `Removal gated on: BP-PLOT-DOCS-1`
- In the tasks.md entry: `Depends: BP-PLOT-DOCS-1`

---

## 5. Audit Checklist (run at session end when rules/knowledge files were modified)

```bash
# 1. Find "not supported" without a deprecation banner (likely unmarked deprecated)
grep -rn "not supported\|no longer\|removed\|legacy" \
  .claude/rules/ .claude/knowledge/ docs/appendix/ \
  | grep -v "DEPRECATED\|Superseded by\|REMOVED\|architecture_decisions"

# 2. Find DEPRECATED markers with no task ID
grep -rn "DEPRECATED" .claude/rules/ .claude/knowledge/ docs/ \
  | grep -v "BP-\|ACTION-\|TASK-\|SIDEBAR-\|VIZFAC-"

# 3. Find tombstones whose expiry date has passed (one week after their date, D-1038; the weekly sweep deletes them)
grep -rn "Tombstone expires" .claude/rules/ .claude/knowledge/ docs/
```

Any hits from check 1 or 2 are protocol violations — fix before ending the session.
Check 3 is a reminder, not a blocker.

---

## 6. The Full Deprecation Protocol (mandatory when creating any DEPRECATED marker)

Adding a `DEPRECATED` marker is not the end — it is the beginning of a tracked removal
process. Every deprecation MUST produce a tasks.md entry that covers all seven steps below.
Steps 1–3 happen when the marker is added. Steps 4–7 happen in the removal task.

**Do not declare a deprecation "done" until all seven steps are complete or explicitly
scheduled as sub-tasks with their own task IDs.**

### Step 1 — Dependency sweep (do this first, before the marker)

```bash
# What directly references the deprecated item by name?
grep -rn "<deprecated_name>" \
  libs/ app/ config/ assets/scripts/ docs/ .claude/rules/ .claude/knowledge/ \
  --include="*.py" --include="*.yaml" --include="*.md" --include="*.qmd"

# What does the @deps graph say consumes it?
grep -rn "consumes:.*<deprecated_name>" \
  libs/ app/ config/ .claude/ --include="*.py" --include="*.yaml" --include="*.md"
```

Produce a list: **who consumes this, and what breaks if it is removed today?**
This list drives the scope of the removal task.

### Step 2 — Impact assessment

For each consumer found in Step 1, classify:

| Consumer type | Action required |
|---|---|
| Rule / knowledge doc | Update to canonical form, or add DEPRECATED marker if it too is deprecated |
| Python code (engine) | Update to use replacement, or gate on removal task |
| YAML data analysis recipe / config | Migrate to canonical form (use migration script if one exists) |
| Test | Update or remove test; add test for the replacement behaviour |
| User doc (README, .qmd) | Update to canonical form |
| ADR | Mark the entry (and the points that changed) `Superseded by ADR-N` |

### Step 3 — Migration path

Before marking anything DEPRECATED, confirm the replacement exists and is documented:
- The canonical replacement is named in the DEPRECATED banner
- A migration script or guide exists if the change is non-trivial
- The replacement is tested and verified before the deprecated path is removed

### Step 4 — Code removal (in the removal task)

Remove the deprecated code path. Replace with a `PipelineError` or `ConfigurationError`
that names the deprecated item, links to the replacement, and (if applicable) names
the migration tool. No silent failures — the error must be actionable.

### Step 5 — Test sweep (in the removal task)

- Remove all tests that tested the deprecated behaviour
- Add at least one test that verifies the error is raised correctly
- Run the full test suite and confirm it passes

### Step 6 — Documentation consistency sweep (in the removal task)

Run this checklist across every location that referenced the deprecated item:

- [ ] All `.claude/rules/*.md` files — no authoring examples, no active instructions
- [ ] All `.claude/knowledge/*.md` files — old wording deleted
- [ ] All `docs/appendix/*.yaml` and `docs/appendix/*.qmd` files — canonical examples only
- [ ] All `docs/**/*.qmd` user documentation — no deprecated patterns in tutorials
- [ ] All `libs/*/README.md` files — function/class names up to date
- [ ] All recipes that ship (`config/data_analysis_recipes/`, `testing/recipes/`, `assets/gallery_data/`) — canonical format only
- [ ] `CLAUDE.md` if it referenced the deprecated item

### Step 7 — ADR and architecture record

If the deprecation represents a significant architectural decision:
- Add or update an ADR entry confirming the removal is complete
- Update the DEPRECATED marker in the relevant rule file to a REMOVED marker, and delete the old wording of the rule (section 2b)
- Convert the tombstone text: explain what was removed and where to find the replacement

---

## 7. Applying This Rule to Existing Content

This rule takes effect immediately (2026-05-20). Existing violations are not retroactively
blocking — they are tracked as the audit routine surfaces them. Priority order for cleanup:

1. **Agent rule files** (`.claude/rules/`) — highest priority, agents read these every session
2. **Knowledge files** (`.claude/knowledge/`) — high priority
3. **Appendix docs** (`docs/appendix/`) — medium priority
4. **Library README files** — low priority, batch during documentation sprint

When an audit surfaces a violation during any session, fix it immediately (it is a small
change) rather than scheduling it. Do not let violations accumulate.

---

## 8. Files do not pile up (D-2004)

Problem: reports, studies and reference files were added and never removed, and a reader could not tell which were
current. It protects: the repository holds what is current, and every stored file has a reason to be there.

- **A report of an agent** stays in the scratch folder (`tmpAI/reports/`); it is not committed.
- **A study ends in a design page.** While it is ongoing it lives in `.claude/design/studies/`, a subfolder per study
  (D-0421). That a decision rests on it is no reason to keep it. First write there what was used from the study, with the reasons and the evidence
  of the choices; then check that the page is complete and right; only then remove the study, in a commit that names it.
- **A stored report or reference file has an owner and an end:** a script or a test that reads it, and the moment at
  which it is removed. A file with neither is not stored.
- **A check keeps one report,** on the computer, not in git (`.claude/workflows/audits.md`).

The hygiene check reports a tracked file in a folder that is never committed, and a second file named `CLAUDE.md`
(Claude Code reads such a file as instructions for its folder).
