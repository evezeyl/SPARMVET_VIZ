---
trigger: always_on
---

# SPARMVET_VIZ Workspace Standard (v1.20.0)

**Authority:** All Active Agents (@dasharch)
**Workspace ID:** SPARMVET_VIZ
**Persistence Level:** Mandatory Authority

## 0. Mandatory Dispatch (Read Order)

To prevent AI Drift and Quota Waste, the Agent MUST follow this sequence upon initialization:

1. **./CLAUDE.md**: Adopt the high-level App features and Onboarding Context (entry point, see `CLAUDE.md` section 3).
2. **./tree.txt**: Locate the physical file map.
3. **./.claude/knowledge/project_conventions.md**: Identify the "Who/Where/How" for every component.
4. **./.claude/rules/rules_runtime_environment.md**: Lock the `./.venv/bin/python` path.

## 1. The Master Index

This file is the **Sole Source of Authority** for agentic behavior in the SPARMVET_VIZ workspace. It is organized into modular rulebooks. Agents MUST read all referenced files before executing logic.

| Rulebook | Scope | File Reference |
| :--- | :--- | :--- |
| **Doc & Aesthetics** | Violet Law, Quarto/Mermaid, CSS Themes, Doc Sync | [rules_documentation_aesthetics.md](./.claude/rules/rules_documentation_aesthetics.md) |
| **CSS Style Spec** | Color palette, typography scale, button catalog, panel/tab patterns — agent reference before writing any CSS | [rules_css_style_spec.md](./.claude/rules/rules_css_style_spec.md) |
| **Data analysis recipe Standards** | Basename Mirroring, YAML Includes | [rules_data_analysis_recipe_structure.md](./.claude/rules/rules_data_analysis_recipe_structure.md) |
| **Data Engine** | 3-Tier Tree Lifecycle (ADR-024), Decorators, Data Analysis Recipes | [rules_data_engine.md](./.claude/rules/rules_data_engine.md) |
| **Validation & Test** | @verify Protocol, Global Wrappers, CLI Mandate | [rules_verification_testing.md](./.claude/rules/rules_verification_testing.md) |
| **Runtime & Env** | VENV, No-Discovery, Pinned Versions, Library Autonomy | [rules_runtime_environment.md](./.claude/rules/rules_runtime_environment.md) |
| **Asset Scripts** | Bootstrappers, Synthetic Data, Governance | [rules_asset_scripts.md](./.claude/rules/rules_asset_scripts.md) |
| **UI Rules** | UI Orchestration & Aesthetics | [rules_ui_dashboard.md](./.claude/rules/rules_ui_dashboard.md) |
| **Viz Factory** | Artist Pillar, Plotnine Parity, Core Geoms | [rules_viz_factory.md](./.claude/rules/rules_viz_factory.md) |
| **UI Contract** | Theater Layout, Tier Toggle, App features Masking, Audit Stack | [ui_implementation_contract.md](./.claude/rules/ui_implementation_contract.md) |
| **App Structure** | Server decomposition, Handler/Module boundary law | [rules_app_structure.md](./.claude/rules/rules_app_structure.md) |
| **Code Quality** | Emoji ban (active), comment philosophy, pre-deployment doc tiers (deferred) | [rules_code_quality.md](./.claude/rules/rules_code_quality.md) |
| **Legacy Management** | Deprecation markers, the archive of superseded content (`.claude/outdated/`), Tombstone expiry — read when marking anything as deprecated/removed | [rules_legacy_management.md](./.claude/rules/rules_legacy_management.md) |
| **Toolchain** | uv, `./.venv`, pytest, Playwright, Quarto, podman, git/gh, audit scripts, what is not installed | [rules_toolchain.md](./.claude/rules/rules_toolchain.md) |
| **TEST_LAB** | Stateless tool principle, `libs/id_reconciliation/` boundaries, synthetic config firewall, Bootstrapper scope, single-key boundary, app features gate — read when building any TEST_LAB feature | [rules_test_lab.md](./.claude/rules/rules_test_lab.md) |
| **Agent Channel** | Sessions that work at the same time: the shared note `tmpAI/agent_channel.md` (not in git), post/read/delete protocol, staging and commits by file name — read at the start of every session | [rules_agent_channel.md](./.claude/rules/rules_agent_channel.md) |

## 2. Primary Technical Bible

- **Roadmap:** `implementation_plan_master.md (./.claude/plans/)`
- **Execution:** `tasks.md (./.claude/tasks/)`
- **Architecture:** `architecture_decisions.md (./.claude/knowledge/)`
- **Dependency Map:** `.claude/knowledge/dependency_index.md` — **Read before modifying any engine/library/rule file.** Lists which files consume each component (forward links) and which components each file depends on (backward links). Includes a Sync Risk Register for historically-diverging pairs.
- **Audit Automation:** `audit_routine_registry.md (./.claude/workflows/)` — Scheduled audit routines for hygiene verification. Status matrix, routine definitions, how to add new audits. Read before implementing automated checks.
- **Audit Triage:** `audit_triage_protocol.md (./.claude/workflows/)` — **Mandatory at session start.** Run `grep -rL "^Status: PROCESSED" .claude/logs/audits/*.md 2>/dev/null` and triage any returned files before other work. Protocol defines how to convert audit findings to tasks and mark reports done.

## 3. Operational Mandate

- **Emoji Scope Rule:** Emojis are FORBIDDEN in Python docstrings, inline comments, exception messages, and decorator arguments. ALLOWED in `print()` terminal output of debug/test scripts (status icons serve a functional role), YAML `label:` values, `.md` files, and `.qmd` docs. See `rules_code_quality.md §1` for the full table.
- **@deps Session Law:** At session end, verify/add/update `@deps` blocks for every file touched, then run `build_dep_graph.py`. See §5-E for the full protocol. This is non-negotiable.
- **UML & ADR Sync Law (Eve, 2026-11-08):** Whenever a change is relevant to the UML model (UI panel layout/placement, a new component, a reactive wiring change, a data model change) or to an architectural decision, check `docs/UML/app.mdj` (via the `staruml` MCP, tool `execute_script`; the bridge is retired) and `.claude/knowledge/architecture_decisions.md` for whether they need updating — do not assume a code-level fix is "done" until this check happened. Found this session because UI-HOME's own wireframe still showed "Alerts" in the right sidebar after that panel had already been moved to the left in code earlier the same session — the UML had silently drifted from a change made minutes earlier. Run `./.venv/bin/python assets/scripts/audit_uml_model.py --project-root .` after any UML edit to confirm tags/references still resolve.
- **Mandatory Halt:** Every significant transformation or rule change requires an explicit `@verify` from the user.
- **Violet Law:** All component references in documentation must follow `ClassName (filename.py)` standard.
- **Single Source of Truth:** Local workspace files (`./.claude/`) are the authoritative source over global IDE state.
- **`.claude/outdated/` is an archive, not a source:** agents never read it as current rules, decisions or design; what is there was replaced, and the live file wins (Eve, 2026-11-29, ledger D-0769, D-0770; `.claude/outdated/README.md`).
- **Relative Path Authority (changed 2026-12-11, D-1225):** code must run on every machine; a data listing describes one machine or setup. So the rule is about WHERE an absolute path may appear:

  | Where | Absolute path (a machine path, a symbolic link inside the project) | Why |
  |---|---|---|
  | Code: Python in `libs/`, `app/`, `assets/scripts/`, `scripts/`, and tests | FORBIDDEN: no hard-coded machine path; paths are relative to the project root or built from a folder the caller names | the code runs on every machine |
  | Recipes and their fragments (`!include` targets; the `source` block names no data file, D-0967) | FORBIDDEN (an `!include` target must be relative and inside the project, check T11) | the recipe is method only and travels |
  | Rule, design and documentation files (`.claude/`, `docs/`, README) | FORBIDDEN: no hard-coded machine path | the text is read on other machines |
  | The example-data file of a template (`<template id>.data.yaml`, D-1022) | ALLOWED (D-1225): a path is relative to the template's OWN folder (D-1148), may go up with `..`, may be absolute, or start with `~` (the user's home folder, PROVISIONAL); a web address is refused (the app does not download files, PROVISIONAL); the file must END, after `..` and links are followed, in the project folder, in a folder the deployment file names under `locations`, or in the folder that holds the pipeline data file; a path that ends elsewhere is refused with one plain line that names it; a list or a recipe cannot widen these folders | a data listing says where the data is on this machine |
  | A pipeline's data file (W6, `pipeline_data`) | ALLOWED, same form and the same limit; its relative paths start at the project root (D-1148 does not name it); the folder that holds this file is itself an allowed folder | same |
  | The deployment file: `project_root`, `locations.*` (as built, `libs/connector/src/connector/filesystem.py` `resolve_paths`, `testing/deployments/`, `docs/deployment/deployment_guide.qmd`) | ALLOWED as built: a relative `locations` path gets `project_root` put in front; an absolute `locations` path is used as it is; `project_root` is written absolute in the deployment examples; `SPARMVET_DEPLOYMENT` may be an absolute path (stated as it is, not changed here; the guide's sentence "all paths under `locations` are relative to `project_root`" is the usual case, not a refusal) | a deployment describes one setup |

  Symbolic links inside the project structure stay forbidden.

  The project folder is the folder of the app itself and the deployment's `project_root`; the folder the app is started from is not allowed. A caller may name more folders (the recipes folder of a view, a BLUEPRINT draft's own folder, the upload folder of a new recipe); a list or a recipe never does. Sessions, imported bundles and BLUEPRINT sessions read their own copies. (Her yes to these sentences, 2026-12-20, D-1664; follows D-1596, a limit and not a warning. Purpose: not recorded by her in the ledger; marked ?why until she names it, rule of D-1666.)
- Background Mandate: for any script execution (unless specified otherwise) you MUST use background execution flags to ensure the UI remains responsive.
- **@sync Guardrail:** If the agent detects a discrepancy between what was discussed in chat and the actual state of files on disk (e.g., a rule says X but the code does Y, or a file referenced in chat no longer exists), the agent MUST stop and surface the discrepancy explicitly before continuing. Do not silently resolve ambiguity by choosing one side. The correct response is: "HALT: @sync required — [description of discrepancy]. Please confirm which is authoritative: the chat intent or the disk state."

## 5. Dependency Tracking System (`@deps`)

Every significant file in the project carries a `@deps` annotation block. This is the **primary tool for impact analysis** — before modifying any file, read its `@deps` block to know what else must change and why.

### 5-A. How agents use `@deps`

**Before modifying a file:**
```bash
# 1. Read the file's own @deps block — see what it provides and what mirrors it
grep -A 10 "@deps" path/to/file.py

# 2. Find everything that consumes what this file provides
grep -r "consumes:.*action:cast" . --include="*.py" --include="*.yaml" --include="*.md"

# 3. Find everything that mirrors this file (must stay behaviourally in sync)
grep -r "mirrors:.*orchestrator.py" . --include="*.py" --include="*.yaml" --include="*.md"
```

**To regenerate the full dependency graph:**
```bash
.venv/bin/python assets/scripts/build_dep_graph.py
# Outputs: tmp/dep_graph.json  (machine-readable Cytoscape elements)
# Opens:   assets/dep_graph.html in browser for interactive exploration
```

**`dependency_index.md` is auto-generated** from `@deps` blocks by `build_dep_graph.py`. Do not edit it by hand.

### 5-B. Annotation format by file type

**Python files** — block at module top, after imports:
```
# @deps
# provides: action:cast, action:coalesce        ← registration names others consume by string
# mirrors: app/modules/orchestrator.py           ← must stay behaviourally in sync
# documents: —
# consumes: libs/transformer/src/transformer/actions/base.py
# consumed_by: app/modules/orchestrator.py, libs/transformer/tests/debug_assembler.py
# doc: .claude/rules/rules_agent_role_bioscientist.md#8
# @end_deps
```

**YAML files** — block at file top:
```
# @deps
# provides: assembly:AMR_Profile_Joint
# consumes: action:mutate, action:join, action:cast, dataset:metadata_schema
# include_parent: testing/recipes/1_test_data_ST22_dummy.yaml
# consumed_by: testing/recipes/1_test_data_ST22_dummy.yaml
# @end_deps
```

**Markdown rule/knowledge files** — in YAML frontmatter:
```yaml
---
trigger: always_on
deps:
  provides: [rule:canonical_steps_syntax, rule:analysis_groups_structure]
  documents: [libs/transformer/src/transformer/data_assembler.py]
  consumed_by: [.claude/rules/rules_agent_role_bioscientist.md, docs/appendix/data_analysis_recipe_structure.yaml]
---
```

### 5-C. Coupling-type keywords (what action is required)

| Keyword | Meaning | Required co-update action |
|---|---|---|
| `provides:` | Names/contracts exported by this file | Update all `consumes:` references if renamed |
| `consumes:` | Names/contracts this file depends on | Must be updated if the provider renames/removes |
| `consumes_typeonly:` | A type from another domain lib used **only for static analysis** (`TYPE_CHECKING` guard). Never imported at runtime — instance injected by the Tier 3 caller. This is NOT a Clear Lines violation. | No runtime co-update needed; note if the annotated type's signature changes |
| `mirrors:` | Must stay behaviourally in sync with this file | Read both files together; any logic change in one must be reflected in the other |
| `documents:` | This file is the human description of that file's contract | Update when the documented file's interface changes |
| `doc:` | The rule/doc file that governs this file's interface | Read before changing; update after if the interface changed |
| `include_parent:` | This file is `!include`-d by that data analysis recipe | Moving/renaming this file breaks that data analysis recipe |
| `consumed_by:` | Files that depend on this one (the backlink) | Grep these files when changing this one's interface |

### 5-E. Mandatory Maintenance Protocol (SESSION LAW)

**This is a hard session-end obligation, not optional housekeeping.**

At the end of every session in which code, rule files, or data analysis recipes were modified:

1. **Verify** — for every file you touched, check that its `@deps` block is present and accurate.
2. **Add** — if a qualifying file has no `@deps` block, add one before closing.
3. **Update** — if you changed a file's interface (renamed a method, added an action, changed a key), update its `@deps` block and the `consumed_by:` entries in its dependencies.
4. **Regenerate** — run `build_dep_graph.py` as the final step of any session that touched annotated files:
   ```bash
   .venv/bin/python assets/scripts/build_dep_graph.py
   ```
5. **Log** — note in the session audit log (`audit_YYYY-MM-DD.md`) that deps were verified/updated.

**Trigger conditions** (either is sufficient to require the full protocol):
- Any `.py` file in `libs/` or `app/` was modified
- Any `.yaml` file in `config/data_analysis_recipes/` was modified
- Any `.md` file in `.claude/rules/` or `.claude/knowledge/` was modified

**An agent that ends a session without completing this protocol is in violation of workspace standards.**

### 5-D. Scope — what gets annotated

Annotate files where a change has non-obvious ripple effects:
- All Python modules that register actions or components (`@register_action`, `@register_plot_component`)
- All core library modules (`data_assembler.py`, `data_wrangler.py`, `ingestor.py`, `orchestrator.py`)
- All debug scripts that mirror production logic
- All rule files (`.claude/rules/*.md`)
- All assembly steps files (`assembly/*.yaml`)
- Plot spec files only if they have special structural dependencies

Do NOT annotate: test data files, simple TSV/CSV data, one-off utility scripts, generated files.

## 4. Temporary Workspace Execution

Two segregated temporary directories exist at the project root. Their use is **strictly non-interchangeable** (see `rules_verification_testing.md` §6 for full protocol):

- **`./tmpAI/`** — Agent-exclusive scratch space. Agents read and write here freely, without halting for user consent. Used for exploratory runs, import checks, intermediate debug artifacts, and headless CI-style validation not yet ready for user review.
- **`./tmp/`** — User-review outputs only. Reserved exclusively for `@verify` evidence that the agent declares to the user as ready for inspection. Writing agent-internal scratch here is a protocol violation.

Both directories are persistent and ignored by the embedding engine. When an agent-internal result is promoted to `@verify` status, the artifact is copied from `./tmpAI/` to `./tmp/` before the halt declaration.

---
