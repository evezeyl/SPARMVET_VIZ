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

> **REMOVED (LEGACY-AUDIT-FLAG-1, Phase 34, 2026-05-22):** `audit_report_enabled` flag has been deleted from all app features files, `AppFeaturesValidator`, and `Bootloader`. The T3 audit trail is auto-included in `report.qmd` with no flag gating. Templates that still declare this key should remove it.
> **Tombstone expires:** Phase 36 (delete this block after two phases)

No dependencies. Safe to enable in any app features.

---

### Group B — T3 Sandbox

`interactivity_enabled` is the **master gate**. If it is `false`, all flags in this group are silently suppressed regardless of their individual values.

```
interactivity_enabled: true/false   ← MASTER GATE for all below
  │
  ├─ (header strip: "Table to view" Source/T1/T2/T3 + Exploration)  ← gated on interactivity_enabled alone
  ├─ t3_sandbox_enabled             ← the audit: "Mode: Exploration | Audit" switch, Try and Add to audit pipeline, right sidebar audit panel
  │                                    REQUIRES comparison_mode_enabled, session_management_enabled, export_enabled (FATAL, D-0018)
  ├─ comparison_mode_enabled        ← the Compare switch of Audit mode ("Original" | "Audited"); REQUIRES t3_sandbox_enabled (FATAL, D-0018)
  └─ session_management_enabled     ← Session Save/Import + ghost save
```

**Exploration and Audit (D-0016, D-0019, D-0179, D-0310, D-0327; built 2026-11-20, slice B).** There is no "My view" any more. With `interactivity_enabled` the header strip shows the data choice "Table to view: Source | T1 | T2 | T3" and the Filters panel: this is Exploration, one plot (the Result), filters that change only the table viewed and never a plot. `t3_sandbox_enabled` adds the mode switch "Mode: Exploration | Audit": Audit mode holds Try and "Add to audit pipeline" (FLOW-3), the right sidebar Pipeline Audit panel and the audited plot; `comparison_mode_enabled` adds its Compare switch. Without `t3_sandbox_enabled` the app is always in Exploration and nothing can be written to an audit trail. Source, T1 and T2 always show the originals: neither exploration filters on another view nor audit-committed filters/drops ever render there (`home_theater._applied_for_view`, `_in_audit`).

**Dependency rule:** `bootloader` ignores `t3_sandbox_enabled`, `comparison_mode_enabled` and `session_management_enabled` when `interactivity_enabled: false` (`bootloader.py:760-769`). Setting them to `true` in a static app features produces no UI effect and logs a warning.

**`export_enabled` is NOT in this group.** Export is independent of interactivity — even a static (read-only) app features can produce an export bundle. It belongs in Group A.

**Structural consequence:** When `interactivity_enabled: false`, the header strip is absent entirely (no mode switch, no "Table to view"); the plots show the Result and the table shows T3. When `interactivity_enabled: true` and `t3_sandbox_enabled: false` (the simple and web-demo setups), the strip has the data choice but no mode switch (built 2026-11-20).

**Filters accordion absent:** When `interactivity_enabled: false`, the Filters accordion panel is **not created** in the left sidebar — it is absent entirely. Previously it showed a static message; as of 2026-05-02 `home_theater.py` gates the accordion on `bootloader.is_enabled("interactivity_enabled")`.

**Column selector absent:** When `interactivity_enabled: false`, `home_col_selector_ui` returns an empty `ui.div()` immediately — the "Visible columns (preview only)" and "Columns (drop unselected via audit)" controls are not rendered.

**Right sidebar:** Controlled by `workspaces.home.right_sidebar.visible` in the app features file (ADR-073). Set to `false` for `pipeline-static` and `pipeline-exploration-simple`; `true` for all others. Resolved at layout build time via `bootloader.get_sidebar_config("home", "right").visible` — not by app features name comparison (that ADR-053 violation is fixed by SIDEBAR-REGISTRY-1). The `audit_stack` panel within the right sidebar is separately gated by `t3_sandbox_enabled`.

---

### Group C — Data Ingestion

`import_helper_enabled` is the **master gate** for general data ingestion. `metadata_ingestion_enabled` is **semi-independent** (see note).

```
import_helper_enabled: true/false   ← MASTER GATE for data_ingestion
  │
  └─ data_ingestion_enabled         ← Multi-file upload, Excel converter, schema association

metadata_ingestion_enabled: true/false   ← SEMI-INDEPENDENT (see below)
```

**`metadata_ingestion_enabled` semi-independence:**
- When `import_helper_enabled: false` AND `metadata_ingestion_enabled: true`: metadata upload appears as a **standalone control** in the **Data Import** panel (Phase 25-E split).
- When `import_helper_enabled: true` AND `metadata_ingestion_enabled: true`: metadata upload is nested above the multi-file ingestion control inside the Data Import panel.
- When both are `false`: no ingestion controls shown.

**Deployment override:** The deployment can lock a flag in its `app_features_override:` block, for example `app_features_override: {data_ingestion_enabled: false}`, to suppress the entire data ingestion section regardless of app features flags. This is for automated-pipeline deployments where data is always pushed by the pipeline. `metadata_ingestion_enabled` is **not** overridden by the deployment — correcting metadata is always a legitimate user action.

---

### Group D — Developer Features

`test_lab_enabled` is the gate for the **Test Lab** (renamed from "Dev Studio" in Phase 25-A).

> **REMOVED (issue evezeyl/SPARMVET_VIZ#29, 2026-11-07):** the flags `developer_mode_enabled` and `wrangle_studio_enabled` are retired. They duplicated `blueprint_enabled` (the Blueprint Architect tab, panels and state) or were read by nothing. The loader refuses them with a message that names the replacement.
> **Tombstone expires:** Phase 38 (delete this block after two phases)

```
test_lab_enabled: true/false         ← GATE for Test Lab

gallery_enabled: true/false          ← INDEPENDENT (can enable without the Test Lab)

blueprint_enabled: true/false        ← GATE for Blueprint Architect
  │
  ├─ data_analysis_recipe_edit_enabled           ← YAML escape hatch in Blueprint IDE (editable mode)
  └─ blueprint_agent_enabled         ← BLUEPRINT AI Agent helper (ADR-076)
```

`gallery_enabled` can be set independently — a `standalone` app features has Gallery access without the Test Lab (Phase 25-A flipped this to `true` for standalone). It remains a policy choice rather than a technical constraint, so other app features files can enable Gallery without enabling `test_lab_enabled`.

`data_analysis_recipe_edit_enabled` (ADR-075): enables the YAML escape hatch in the BLUEPRINT IDE in **editable** mode. When `false` (all non-developer app features files), the escape hatch is **read-only** (visible but not editable, so the user can inspect the data analysis recipe fragment). When `true`, the YAML panel becomes an editable textarea; on save it updates the BLUEPRINT recipe (`BP-ESCAPE-1`), and writes no audit step (`developer_raw_yaml` is removed). **Dependency:** `data_analysis_recipe_edit_enabled: true` with `blueprint_enabled: false` is a **fatal** cascade (ADR-077) — the validator refuses to start, it is never silently rewritten to `false`. See Cascade Enforcement §4 below.

`blueprint_agent_enabled` (ADR-076): enables the conversational AI agent panel in the BLUEPRINT right sidebar. The app features file also declares a `blueprint_agent:` config block (`backend`, `model`, `instructions_file`, etc.) which is read by the bootloader to instantiate the appropriate `AgentAdapter`. **Dependency:** `blueprint_agent_enabled: true` with `blueprint_enabled: false` is a **fatal** cascade (ADR-077) — the validator refuses to start, it is never silently rewritten to `false`. See Cascade Enforcement §5 below. Default is `false` for all scientist app features files (static, simple, advanced, standalone, demo-vetinst, web-demo) and `true` for `developer` and `qa` — Phase 1 rollout per ADR-076 §6.

---

## Full Flag Matrix (Authoritative Values)

Eight app features files exist (`config/app_features/`):
- **Six standard app features files:** static, simple, advanced, standalone, developer, qa.
- **Two demo app features files:** demo-vetinst (disabled reference), web-demo (minimal interaction).
- **Note:** `qa` is a CI/headless-test app features with the same gates as `developer` plus `automation.ghost_save: false` for deterministic Playwright runs.

| Flag | static | demo-vetinst | simple | web-demo | advanced | standalone | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `interactivity_enabled` | false | false | true | true | true | true | true | true |
| `t3_sandbox_enabled` | false | false | false | false | true | true | true | true |
| `comparison_mode_enabled` | false | false | false | false | true | true | true | true |
| `session_management_enabled` | false | false | false | false | true | true | true | true |
| `export_enabled` | true | false | true | false | true | true | true | true |
| `metadata_ingestion_enabled` | false | false | false | false | true | true | true | true |
| `import_helper_enabled` | false | false | false | false | false | true | true | true |
| `data_ingestion_enabled` | false | false | false | false | false | true | true | true |
| `gallery_enabled` | false | false | false | false | false | **true** | true | true |
| `blueprint_enabled` | false | false | false | false | false | true | true | true |
| `test_lab_enabled` | false | false | false | false | false | false | true | true |
| `data_analysis_recipe_edit_enabled` | false | false | false | false | false | false | true | true |
| `blueprint_agent_enabled` | false | false | false | false | false | false | true | true |

**Phase 25 additions** (per ADR-052; not feature flags but app features template fields):

| Field | static | demo-vetinst | simple | web-demo | advanced | standalone | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `data_analysis_recipe_selector.visible` | false | false | false | false | true | true | true | true |
| `testing_mode` | false | false | false | false | true | true | true | true |

**Phase 31 additions** (per ADR-075):

| Field | static | demo-vetinst | simple | web-demo | advanced | standalone | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `data_analysis_recipe_edit_enabled` | false | false | false | false | false | false | true | true |

**Phase 31 additions** (per ADR-076 — BLUEPRINT AI Agent Helper):

| Field | static | demo-vetinst | simple | web-demo | advanced | standalone | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `blueprint_agent_enabled` | false | false | false | false | false | false | true | true |
| `blueprint_agent.backend` | — | — | — | — | — | — | `claude_cli` | `disabled` |

The full `blueprint_agent:` block (`backend`, `model`, `api_key_env`, `endpoint`, `instructions_file`, `gallery_awareness`) is present in `developer.yaml` and `qa.yaml` only. Other templates omit the block entirely; the bootloader treats this as `backend: disabled`.

**Vestigial template field — `data_import_panel_visible` (superseded by ADR-073):**

All 8 app features files declare `data_import_panel_visible: true` (6 app features files) or `false` (demo-vetinst, web-demo). The bootloader lists it in `_FEATURES_DEFAULT_TRUE` so `is_enabled("data_import_panel_visible")` does not raise. However, **no app code calls `is_enabled("data_import_panel_visible")`** — panel visibility for the Data Import panel is controlled entirely by the ADR-073 sidebar slot registry (`workspaces.home.left_sidebar.panels` in each app features file). The flag is vestigial. Do not add new code that reads it; the slot registry is the authoritative gate. Removal is tracked in task **LEGACY-DATAIMPORT-FLAG-1** (file when ready to prune all 8 templates + bootloader `_FEATURES_DEFAULT_TRUE`).

---

## Cascade Enforcement (implemented in Phase 25-L)

`Bootloader._load_app_features_config` applies these resolution rules immediately after reading the YAML, before caching the config. `AppFeaturesValidator.validate()` warns about the same violations at startup (Rule 5). All call sites see already-resolved flags via `bootloader.is_enabled(flag)`.

1. If `interactivity_enabled == False`:
   - Force `t3_sandbox_enabled = False` (as built, `bootloader.py:760-769`)
   - Force `comparison_mode_enabled = False`
   - Force `session_management_enabled = False`
   - Print `[Bootloader] WARNING: <flag>=True ignored — interactivity_enabled=False` for each overridden flag.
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

7a. **FATAL, at start: BLUEPRINT folder inside HOME's recipe folder (BP-S12c, D-1144; built, words PROVISIONAL).** If the BLUEPRINT folder (`<locations.user_data>/SPARMVET-VIZ_APP/blueprint/sessions`) is the folder HOME reads recipes from (`locations.data_analysis_recipes`) or inside it (paths resolved first, so a link cannot hide it), the Bootloader stops with one plain line that names both folders (`app_root.blueprint_folder_inside_home`, checked before the app folder is built). Beside it, or the recipe folder inside the user directory, the app starts. Test: `app/tests/test_blueprint_folder_start_check.py`.

7. Right sidebar suppression: enforced structurally via `bootloader.get_sidebar_config("home", "right").visible` (ADR-073, see Group B above) — not by an app features name/level string comparison. The earlier ADR-053 violation (a string comparison in `ui.py`) was fixed by SIDEBAR-REGISTRY-1; `grep -rn 'app features\s*==\|app features\s+in\s*\('` over `app/src/ui.py` and `app/src/server.py` returns zero hits.

**Soft cascades vs fatal cascades.** §1–3 above are **soft cascades**: the bootloader silently forces the child flag to false and prints a warning. They cover Group B (interactivity) and Group C (import_helper) where many existing templates have inherited inconsistencies; converting them to fatal would break legacy configurations. §4–6 are **fatal cascades**: §4–5 for Group D (advanced/IDE features added in Phase 31): the principle "if off it's off, if on it's on" is enforced at validation time so the YAML state and runtime state never diverge silently; §6 for the audit of Group B (D-0018). See ADR-077 for the full rationale and the migration path for converting more cascades to fatal in future.

**The Claude helper of BLUEPRINT and the users of a deployment (D-1146, D-1151, D-1152, D-1157; DECIDED 2026-12-10, whether each is built is not checked).** The deployment and its app features decide whether the helper exists at all and which backends (API or CLI) are allowed; when the deployment turns it off, nothing of the helper is created (ADR-071, ADR-076); inside a deployment that allows it, the user's own on/off and the API/CLI toggle apply (D-1143); off at either level never affects building recipes through the screens (D-1146). A deployment declares `users: one` or `users: many`; a missing line counts as `many`; the allowed backends are listed in `backends`; the `keyring` package for the helper's key is offered only on one-user deployments (D-1152). A study of multi-user deployments starts when there is capacity (D-1157). **TEST_LAB:** one switch, `test_lab_enabled`, covers all TEST_LAB tools: on in the release for scientists and developers, off in web-demo and in the pipeline deployments (D-1185, D-1158); a deployment may decide not to offer TEST_LAB.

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

**Corollary:** If a behavior needs gating but no flag exists, add a flag to all six templates and use that flag. Do not add an app features name check.

**Verification Status:** Verified clean 2026-05-09 by manual grep of `app/handlers/ app/src/`. No runtime `app features ==` or `app features in (...)` comparisons found in control flow. All app features gating now uses `bootloader.is_enabled(flag)`. Task 25-O is **complete**. To catch future regressions, re-run at next release:
```bash
grep -E 'app features\s*==|app features\s+in\s*\(' app/handlers/ app/src/ app/modules/
```
Should return zero hits (only docstrings/comments allowed).

---

## Consequences of Misconfiguration

| Misconfiguration | Symptom | Fix |
|---|---|---|
| `comparison_mode_enabled: true` with `interactivity_enabled: false` | **FATAL** when `t3_sandbox_enabled` is false (comparison requires the audit, D-0018); otherwise the Compare switch is absent (silently suppressed) and the bootloader logs a warning. | Fix the template. |
| `t3_sandbox_enabled: true` with `comparison_mode_enabled`, `session_management_enabled` or `export_enabled` false | **FATAL** — startup blocked; `AppFeaturesValidator` Rule 6 names the two flags (D-0018). | Set the companion flag true, or the audit flag false. |
| `data_ingestion_enabled: true` with `import_helper_enabled: false` | Data ingestion UI absent. No Excel converter. | Bootloader resolves and logs warning. Fix the template. |
| `blueprint_agent_enabled: true` with `blueprint_enabled: false` | **FATAL** — startup blocked. `AppFeaturesValidator` Rule 7 raises a clear error. The flag is NOT silently rewritten. | Fix the template — set `blueprint_agent_enabled: false` or enable `blueprint_enabled`. (ADR-077.) |
| `data_analysis_recipe_edit_enabled: true` with `blueprint_enabled: false` | **FATAL** — startup blocked. Same as above. | Fix the template. (ADR-077.) |
| `blueprint_agent_enabled: true` but `blueprint_agent.backend` absent or `disabled` | Chat panel renders an "agent unavailable" banner (or hides entirely). | Add a `blueprint_agent:` block to the template, or accept that the app features is intentionally agent-free. |
| `blueprint_agent.backend: claude_cli` with `claude` not installed / not logged in | Adapter init fails; bootloader falls back to `DisabledAdapter` and logs the cause. | Install Claude Code CLI and run `claude --status` to verify auth. |
| `blueprint_agent.backend: claude_api` with `ANTHROPIC_API_KEY` env var unset | Adapter init fails; fall back to `DisabledAdapter`. | Set the env var, or switch backend to `claude_cli`. |
| `default_data_analysis_recipe` absent in deployment AND app features hides selector | App fails to start with ConfigurationError: "No data analysis recipe source available." | Add `default_data_analysis_recipe` to deployment, or use an app features that shows the selector. |
| `app_features_override: {data_ingestion_enabled: false}` in deployment with `standalone` app features | Multi-file ingestion section suppressed inside the Data Import panel. Metadata upload still available (not overridden). | Expected behaviour for auto-pipeline deployments. |
| `SPARMVET_IRIDA_TOKEN` not set with `deployment_type: irida` | IridaConnector raises AuthenticationError at startup. | Ensure IRIDA injects the token at container launch. |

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
| `app/handlers/blueprint_handlers.py` | Must gate YAML escape hatch writability on `bootloader.is_enabled("data_analysis_recipe_edit_enabled")` |
| `app/handlers/blueprint_handlers.py` | Must gate the AI Agent chat panel on `bootloader.is_enabled("blueprint_agent_enabled")` AND a non-`DisabledAdapter` backend (ADR-076) |
| `config/ui/agents/*.md` | The recipe agent's instructions (BP-S16a, design of BLUEPRINT round 2, section 7.1): `recipe_agent.md` is the curated text (referenced by `blueprint_agent.instructions_file`; the old chat panel reads the key until BP-S21); `recipe_agent.generated.md` is generated by `assets/scripts/build_recipe_agent_instructions.py` and tested against the specification, the registries and the checker's rule; `amr_knowledge.md` is an optional addition of a deployment, not wired yet. |
