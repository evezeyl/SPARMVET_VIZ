---
trigger: always_on
deps:
  provides: [rule:app_features_flags, rule:feature_dependencies]
  documents: [config/app_features/, app/src/bootloader.py]
  consumed_by: [.claude/knowledge/dependency_index.md]
---

# App features Feature Flags — Authoritative Reference

This document is the single source of truth for all app features feature flags, their groupings, dependency chains, and the consequences of misconfiguration. It governs `config/app_features/*.yaml` and `app/src/bootloader.py`.

---

## Flag Groups and Dependency Chains

Flags are grouped by dependency. Enabling a flag in a group without its parent gate has **no effect** — the feature will not appear. This is enforced by `bootloader._load_app_features_config()` at bootload: it resolves effective flags after applying dependency rules, and logs a warning for any flag enabled without its dependency.

### Group A — Viewing (no dependencies)

These flags are always meaningful regardless of any other flag.

| Flag | Default (static) | Effect when true |
|---|---|---|
| `export_enabled` | `true` | Export accordion panel: bundle zip (all plots; no scope choice, D-0292). Gates the full panel. (`demo-vetinst`/`web-demo`: `false`) |

No dependencies. Safe to enable in any app features.

**The two imports of a finished result (D-1322, D-1334; EXPORT-IMPORT-SWITCH-PER-SETUP; words PROVISIONAL).** One flag per kind of import, set per setup in the app features file and lockable by the deployment (`app_features_override`); a flag that is not written counts as on (`Bootloader._FEATURES_DEFAULT_TRUE`):

| Flag | Control it creates | Also needs |
|---|---|---|
| `bundle_import_enabled` | "Import bundle" block of the Reproducibility bundle panel (`import_bundle_upload`) | `export_enabled` (the panel) |
| `session_zip_import_enabled` | "Import session (.zip)" of the Session panel (`session_import_upload`) | `session_management_enabled` (the panel) |

Off means the control is NOT created (positive inclusion, ADR-071) and the server refuses an import that reaches the handler anyway (`app/modules/import_switch.py`, asked by `session_handlers._start_import`; the kind is the control the file came from). `static`, `simple`, `web-demo` and `demo-vetinst` have both off; every other file has both on. `simple` has no Session panel, where the report of an imported bundle and the session zip control are (item 593). Data Import (`data_ingestion_enabled`, `metadata_ingestion_enabled`) has its own settings and is not touched. Export is switched by `export_enabled` alone (the panel, its handlers, its downloads and the ready script are all gated by it, `export_handlers.py`, `ui.py:96`). Tests: `app/tests/test_import_switch.py`, the control counts in `app/tests/test_every_app_features_starts.py`.

---

### Group B — T3 Sandbox

`interactivity_enabled` is the **master gate**. If it is `false`, all flags in this group are silently suppressed regardless of their individual values.

```
interactivity_enabled: true/false   ← MASTER GATE for all below
  │
  ├─ (header strip: "Table to view" Source/T1/T2/T3 + Exploration)  ← gated on interactivity_enabled alone
  ├─ t3_sandbox_enabled             ← the audit: "Mode: Exploration | Audit" switch, Try and "Confirm and add", right sidebar audit panel
  │                                    REQUIRES comparison_mode_enabled, session_management_enabled, export_enabled (FATAL, D-0018)
  ├─ comparison_mode_enabled        ← the Compare switch of Audit mode ("Original" | "Audited"); REQUIRES t3_sandbox_enabled (FATAL, D-0018)
  └─ session_management_enabled     ← Session Save/Import + ghost save
```

Design (Exploration and Audit, what each flag shows, D-0016, D-0019, D-0179, D-0310, D-0327): `.claude/design/spaces/HOME.md` sections 4, 5 and 22.

**Dependency rule:** `bootloader` ignores `t3_sandbox_enabled` and `session_management_enabled` when `interactivity_enabled: false`. Setting them to `true` in a static app features produces no UI effect and logs a warning. `comparison_mode_enabled: true` with `interactivity_enabled: false` is refused at start (cascade 1 below; D-1535).

**`export_enabled` is NOT in this group.** Export is independent of interactivity — even a static (read-only) app features can produce an export bundle. It belongs in Group A.

Design (what the user sees with `interactivity_enabled` off: no strip, no Filters panel, no column chooser; the right sidebar and `workspaces.home.right_sidebar.visible`): `.claude/design/spaces/HOME.md` sections 2 and 22; `.claude/design/app_features_scoping_guide.md` section 4.

---

### Group C — Data Ingestion

`import_helper_enabled` is the **master gate** for general data ingestion. `metadata_ingestion_enabled` does not need it, but data upload needs metadata upload (Rule 9 below).

```
import_helper_enabled: true/false   ← MASTER GATE for data_ingestion
  │
  └─ data_ingestion_enabled         ← Multi-file upload and choosing the table of each file

metadata_ingestion_enabled: true/false   ← needs no master gate (see below)
```

**`metadata_ingestion_enabled`:** it may be on without the data upload, never off while the data upload is on: whoever may upload data may also upload metadata. The problem it solves: a user who uploads their own data could not give the metadata that describes it, and their data would be joined to somebody else's metadata. It protects: the result belongs to the data and metadata the user gave.
Design (where the metadata upload appears in the Data Import panel, by flag): `.claude/design/spaces/HOME.md` section 16.

**Deployment override:** The deployment can lock a flag in its `app_features_override:` block, for example `app_features_override: {data_ingestion_enabled: false}`, to suppress the entire data ingestion section regardless of app features flags. This is for automated-pipeline deployments where data is always pushed by the pipeline. `metadata_ingestion_enabled` is **not** overridden by the deployment — correcting metadata is always a legitimate user action.

---

### Group D — Developer Features

`test_lab_enabled` is the gate for the **Test Lab** (renamed from "Dev Studio" in Phase 25-A).

```
test_lab_enabled: true/false         ← GATE for Test Lab (brings its right panel)

gallery_enabled: true/false          ← INDEPENDENT (can enable without the Test Lab)

blueprint_enabled: true/false        ← GATE for Blueprint Architect
  │
  ├─ data_analysis_recipe_edit_enabled           ← YAML escape hatch in Blueprint IDE (editable mode)
  └─ blueprint_agent_enabled         ← BLUEPRINT AI Agent helper (ADR-076)
```

**TEST_LAB brings its right panel (D-1888).** Problem: with the flag alone the screen spoke of undoing a decision and the panel with the decisions and Undo was missing. Context: the panels of a user space are written per file, and the flag can come from the deployment's override alone. It protects: whoever has TEST_LAB can see and undo every decision. Rule: with `test_lab_enabled` on, a right panel that is not written or says `visible: false` is the standard one (the start text says when `visible: false` is not followed); no shipped file says TEST_LAB has no right panel.

Design (`gallery_enabled` independent; the escape hatch editable only with `data_analysis_recipe_edit_enabled`; the agent panel and the `blueprint_agent:` block): `.claude/design/app_features_scoping_guide.md` sections 3.1 and 7. The rules stay in the cascades 4 and 5 below.

---

## Full Flag Matrix (Authoritative Values)

Eight app features files exist (`config/app_features/`):
- **Six standard app features files:** static, simple, advanced, standalone, developer, qa.
- **Two demo app features files:** demo-vetinst (disabled reference), web-demo (minimal interaction).
- **Note:** `qa` is a CI/headless-test app features with the same gates as `developer` plus `automation.ghost_save.enabled: false` for deterministic Playwright runs.

| Flag | static | demo-vetinst | simple | web-demo | advanced | standalone | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `interactivity_enabled` | false | false | true | true | true | true | true | true |
| `t3_sandbox_enabled` | false | false | false | false | true | true | true | true |
| `comparison_mode_enabled` | false | false | false | false | true | true | true | true |
| `session_management_enabled` | false | false | false | false | true | true | true | true |
| `export_enabled` | true | false | true | false | true | true | true | true |
| `bundle_import_enabled` | false | false | false | false | true | true | true | true |
| `session_zip_import_enabled` | false | false | false | false | true | true | true | true |
| `metadata_ingestion_enabled` | false | false | false | false | true | true | true | true |
| `import_helper_enabled` | false | false | false | false | false | true | true | true |
| `data_ingestion_enabled` | false | false | false | false | false | true | true | true |
| `gallery_enabled` | false | false | false | false | false | **true** | true | true |
| `blueprint_enabled` | false | false | false | false | false | true | true | true |
| `test_lab_enabled` | false | false | false | false | false | false | true | true |
| `data_analysis_recipe_edit_enabled` | false | false | false | false | false | false | true | true |
| `blueprint_agent_enabled` | false | false | false | false | false | false | true | true |

Design (the other keys of an app features file: `data_analysis_recipe_selector.visible`, `testing_mode`, the `blueprint_agent` block per file): `.claude/design/app_features_scoping_guide.md` sections 3.1 and 3.2. The vestigial `data_import_panel_visible` is in no file and no code now (page "Built differs").

---

## Cascade Enforcement (implemented in Phase 25-L)

`Bootloader._load_app_features_config` applies these resolution rules immediately after reading the YAML, before caching the config. `AppFeaturesValidator.validate()` warns about the same violations at startup (Rule 5). All call sites see already-resolved flags via `bootloader.is_enabled(flag)`.

1. If `interactivity_enabled == False`:
   - Force `t3_sandbox_enabled = False` (as built, the Group B loop of `Bootloader`)
   - Force `session_management_enabled = False`
   - Print `[Bootloader] WARNING: <flag>=True ignored — interactivity_enabled=False` for each overridden flag.
   - **`comparison_mode_enabled` is NOT forced: it is FATAL (D-1535; built, `AppFeaturesValidator` Rule 6b).** If `comparison_mode_enabled == True` and `interactivity_enabled == False`, judged on the flags of the file together with the deployment's `app_features_override`, the validator refuses the start with one plain line naming both flags (words PROVISIONAL: "comparison_mode_enabled is true but interactivity_enabled is false: comparison needs interactivity") and saying whether a value came from the override, as Rule 6 does. With the audit on as well, the one line is still this one, because of comparison. The Bootloader does not rewrite the value.
   - `export_enabled` is **NOT** forced — export is independent of interactivity (Group A).

2. If `import_helper_enabled == False`:
   - Force `data_ingestion_enabled = False`
   - Print `[Bootloader] WARNING: data_ingestion_enabled=True ignored — import_helper_enabled=False`.

3. If the deployment's `app_features_override` lists `data_ingestion_enabled: false` (explicit `False`, not absent):
   - Override app features `data_ingestion_enabled` to `False` unconditionally.
   - Do NOT override `metadata_ingestion_enabled`.

4. **FATAL — Group D cascade (ADR-077).** If `blueprint_enabled == False` and `data_analysis_recipe_edit_enabled == True`:
   - `AppFeaturesValidator` Rule 7 raises a fatal error: `'data_analysis_recipe_edit_enabled=True' requires 'blueprint_enabled=True'`.
   - **No silent suppression in the bootloader.** The flag passes through unchanged so the validator sees the user's actual intent.
   - App refuses to start until the template is corrected. Source: ADR-075 + ADR-077.

5. **FATAL — Group D cascade (ADR-077).** If `blueprint_enabled == False` and `blueprint_agent_enabled == True`:
   - `AppFeaturesValidator` Rule 7 raises a fatal error: `'blueprint_agent_enabled=True' requires 'blueprint_enabled=True'`.
   - **No silent suppression in the bootloader.** Source: ADR-076 §6 + ADR-077.

6. **FATAL — the audit and comparison (D-0018; built, `AppFeaturesValidator` Rule 6).** If `t3_sandbox_enabled == True` and any of `comparison_mode_enabled`, `session_management_enabled`, `export_enabled` is `False`, or if `comparison_mode_enabled == True` and `t3_sandbox_enabled == False`:
   - `AppFeaturesValidator` raises a fatal error naming the two flags ("the audit requires comparison, sessions and export" / "comparison requires the audit"). The flags checked are those of the file together with the deployment's `app_features_override`; the error says which came from the override.
   - **No silent suppression.** The app refuses to start until the template (or the override) is corrected.

6c. **FATAL: the audit needs the audit panel of HOME (Eve, 2026-12-23, item 331).** Purpose: every change of a result is recorded with its reason, so a user who can try an audit step must be able to add it. Context: the reason and the button "Confirm and add" are in the audit panel of the right panel. Rule: if `t3_sandbox_enabled` and `interactivity_enabled` are both on, and the right panel of HOME has no `audit_stack` slot, is set to `visible: false`, or the file has no `workspaces` block, the app refuses to start and the error names the flag and what is missing. A panel that is only folded is not refused. The flags are those of the file together with the deployment's `app_features_override`.

9. **FATAL: data upload needs metadata upload (Eve, 2026-12-24, item 466, D-1880; built, `AppFeaturesValidator` Rule 9; words PROVISIONAL).** Purpose: whoever may upload data may also upload the metadata that goes with it. Context: with data upload on and metadata upload off, the user's own data is joined to metadata they cannot replace. Rule: if `import_helper_enabled` and `data_ingestion_enabled` are on and `metadata_ingestion_enabled` is off, judged on the flags of the file together with the deployment's `app_features_override`, the app refuses to start and names both flags (and says when a value came from the override). Metadata upload without data upload stays allowed. With `import_helper_enabled` off the data upload is ignored already (cascade 2), so the start is not refused (the builder's reading).

8. **Claude helper deployment keys: wrong values FATAL at start, the command line without `users: one` only switches the helper off (BP-S16c, D-1157, D-1152, D-1300).** `AppFeaturesValidator` (`validate(..., deployment_config=)`) refuses with one plain line naming the key: a `users` value other than `one` or `many` (a missing line counts as `many`); `blueprint_agent.backends` that is not a list, is empty, names an unknown backend or names one twice. A file that still has `blueprint_agent.key` or `blueprint_agent.api_key_env` is refused too (D-1857; `app/modules/renamed_keys.py`): a deployment never gives an API key that others use, each person gives their own (typed in the panel, or remembered in the keyring of a single-user computer), and no key is read from the environment of the app. Problem it solves: one key of the deployment, set or left in its environment, was used for everybody. It protects the money and the account of the person who sets up the app. NOT fatal (D-1300, Eve's answer b of 2026-12-13; it replaces the refusal of this rule as first built): with the helper on (the flag as resolved with `app_features_override`, and `blueprint_agent.enabled` not `false`) and the command line (`claude_cli`, by `backends`) allowed while `users` is missing or `many`, the app STARTS with the helper off for the run and says why: one warning line of the validator in the start text, the flag `blueprint_agent_enabled` switched off by the Bootloader (`helper_off_reason`, `app/shared/helper_deployment.py`), and the same sentence in the Claude tab of BLUEPRINT where the helper would be (D-1390) (the message: the Claude login belongs to the account that runs the app and would be shared by every user; fix: write `users: one` on a single-user computer, or allow only `claude_api`). Words PROVISIONAL. Test: `app/tests/test_helper_deployment_keys.py`.

7a. **FATAL, at start: BLUEPRINT folder inside HOME's recipe folder (BP-S12c, D-1144; built, words PROVISIONAL).** If the BLUEPRINT folder (`<locations.user_data>/SPARMVET-VIZ_APP/blueprint/sessions`) is the folder HOME reads recipes from (`locations.data_analysis_recipes`) or inside it (paths resolved first, so a link cannot hide it), the Bootloader stops with one plain line that names both folders (`app_root.blueprint_folder_inside_home`, checked before the app folder is built). Beside it, or the recipe folder inside the user directory, the app starts. Test: `app/tests/test_blueprint_folder_start_check.py`.

7. Right sidebar suppression: enforced structurally via `bootloader.get_sidebar_config("home", "right").visible` (ADR-073, see Group B above) — not by an app features name/level string comparison. The earlier ADR-053 violation (a string comparison in `ui.py`) was fixed by SIDEBAR-REGISTRY-1; `grep -rn 'app features\s*==\|app features\s+in\s*\('` over `app/src/ui.py` and `app/src/server.py` returns zero hits.

**Soft cascades vs fatal cascades.** §1–3 above are **soft cascades**: the bootloader silently forces the child flag to false and prints a warning. They cover Group B (interactivity) and Group C (import_helper) where many existing templates have inherited inconsistencies; converting them to fatal would break legacy configurations. §4–6 are **fatal cascades**: §4–5 for Group D (advanced/IDE features added in Phase 31): the principle "if off it's off, if on it's on" is enforced at validation time so the YAML state and runtime state never diverge silently; §6 for the audit of Group B (D-0018). See ADR-077 for the full rationale and the migration path for converting more cascades to fatal in future.

Design (the Claude helper of BLUEPRINT and the users of a deployment, D-1146, D-1151, D-1152, D-1157; TEST_LAB one switch, D-1185, D-1158): `.claude/design/app_features_scoping_guide.md` section 7.

The comment beside each flag in the app features files and the deployment template says what that flag requires of other flags. The problem it solves: a person who writes a file could not see the rules without reading this document, and a hand-written comment would drift from the code. The comments are generated from the tables of AppFeaturesValidator, which the validator and the Bootloader also use to enforce the rules, so they cannot say something the app does not enforce; after a change of a rule run assets/scripts/flag_comments.py --apply, and a test fails until the files equal the generated lines. Test: app/tests/test_flag_comments.py.

**All effective (resolved) flags are accessible via `bootloader.is_enabled(flag_name: str) -> bool`.**

---

## Anti-Pattern: App features Name String Comparisons (PROHIBITED)

**Rule:** Runtime application code MUST NOT compare `bootloader.app features` against app features name strings to make UI or logic decisions. All such decisions must use `bootloader.is_enabled(flag)`.

**Why:** An app features is an abstract named preset — a convenient bundle of feature flags. What drives behavior is the flag state, not the label. An operator may create a custom template with any combination of flags. Hardcoding app features names makes those custom combinations invisible to the app and creates silent failures.

**Correct pattern:**
```python
# ✓ flag-driven — works for any app features file
if bootloader.is_enabled("t3_sandbox_enabled"):
    tier_choices["T3"] = "My adjustments"

# ✗ name-driven — breaks for any custom app features
if app features in ("pipeline-exploration-advanced", "standalone", "developer"):
    tier_choices["T3"] = "My adjustments"
```

**Corollary:** If a behavior needs gating but no flag exists, add a flag to every app features file and use that flag. Do not add an app features name check.

**Verification Status:** Verified clean 2026-05-09 by manual grep of `app/handlers/ app/src/`. No runtime `app features ==` or `app features in (...)` comparisons found in control flow. All app features gating now uses `bootloader.is_enabled(flag)`. Task 25-O is **complete**. To catch future regressions, re-run at next release:
```bash
grep -E 'app features\s*==|app features\s+in\s*\(' app/handlers/ app/src/ app/modules/
```
Should return zero hits (only docstrings/comments allowed).

---

Design (the table of misconfigurations, symptom and fix): `.claude/design/app_features_scoping_guide.md` sections 2.2, 3.1, 5 and 7. The fatal cascades are the rules 4 to 6 above.

---

## Files Governed by This Rule

| File | Governed aspect |
|---|---|
| `config/app_features/*.yaml` | Flag values per app features |
| `app/src/bootloader.py` | Flag resolution logic (dependency enforcement, cascade, `is_enabled()`) |
| `app/src/bootloader.py` | App features loading, deployment resolution |
| `app/handlers/home_theater.py` | Must use `bootloader.is_enabled()` — app features name checks are prohibited |
| `app/handlers/gallery_handlers.py` | Must use `bootloader.is_enabled()` for feature gating |
| `app/handlers/export_handlers.py` | Must use `bootloader.is_enabled()` for feature gating |
| `app/src/ui.py` | Must use `bootloader.is_enabled()` for feature gating |
| `app/src/server.py` (hands `BlueprintSettings` to `app/blueprint/screen.py`) | Must gate the editable "Recipe text" tab on `bootloader.is_enabled("data_analysis_recipe_edit_enabled")` and mount the screen only with `blueprint_enabled` |
| `app/blueprint/helper_tab.py` (`HelperPanel.from_bootloader`) | The Claude helper tab exists only when the deployment offers the helper (`blueprint_agent_enabled` and the deployment keys); the old chat panel and its `DisabledAdapter` are removed (BP-S21) |
| `config/ui/agents/*.md` | The recipe agent's instructions (BP-S16a, design of BLUEPRINT round 2, section 7.1): `recipe_agent.md` is the curated text (the helper reads it by its own constant, `helper_request.APP_INSTRUCTIONS_FILE`; the key `blueprint_agent.instructions_file` was removed from the app features files and from the code, BLUEPRINT-AFTER-S21); `recipe_agent.generated.md` is generated by `assets/scripts/build_recipe_agent_instructions.py` and tested against the specification, the registries and the checker's rule; `amr_knowledge.md` is an optional addition of a deployment, not wired yet. |
