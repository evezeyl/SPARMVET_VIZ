This is the OLD wording of the rule and knowledge texts changed by RULES-TEXTS-UP-TO-DATE pass 1 (2026-12-19); the live files hold the new wording. An archive, never read as current rules (`.claude/outdated/README.md`).

## A1: .claude/rules/rules_agent_role_bioscientist.md
Old text:
```text
**Join key dtype mismatch**: If a join fails with a `SchemaError`, both sides of the join key must share the same dtype. The engine handles most cases automatically, but if the key is a numeric ID in one source and a string in another, add an explicit `polars_cast` step before the join on the side that needs normalisation.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A2: .claude/rules/rules_agent_role_bioscientist.md
Old text:
```text
| `SchemaError` on join | Join key dtype mismatch between ingredients | Add a `polars_cast` step before the join on the mismatched side |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A3: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
## 13. Join Key Dtype Normalisation

Polars requires join key columns to have **matching dtypes** across left and right frames. The most common mismatch is `Categorical` (cat) vs `String` (str) — both represent string data but Polars treats them as incompatible for joins.

### Problem

An assembly that joins 5 ingredients where 4 use `Categorical` for `sample_id` and 1 uses `String` will raise:

```
polars.exceptions.SchemaError: type mismatch: 'sample_id' on left is String, on right is Categorical(...)
```

This is silent at data analysis recipe-writing time and only surfaces during materialization.

### Solution (in orchestrator)

Before calling `DataAssembler`, scan all steps for join keys and cast them to `String` on the appropriate ingredient frames:

```python
per_ingredient_cast: dict[str, set] = {ds_id: set() for ds_id in assembly_ingredients}
base_cast: set = set()

for step in step list:
    right_id = step.get("right_ingredient")
    sym = step.get("on")         # symmetric key used on both sides
    left_on = step.get("left_on")   # asymmetric — left side only
    right_on = step.get("right_on") # asymmetric — right side only

    if sym:
        cols = [sym] if isinstance(sym, str) else sym
        base_cast.update(cols)
        if right_id and right_id in per_ingredient_cast:
            per_ingredient_cast[right_id].update(cols)
    if left_on:
        cols = [left_on] if isinstance(left_on, str) else left_on
        base_cast.update(cols)
    if right_on and right_id and right_id in per_ingredient_cast:
        cols = [right_on] if isinstance(right_on, str) else right_on
        per_ingredient_cast[right_id].update(cols)

# Apply casts — first ingredient also receives base_cast columns
for ds_id, lf in assembly_ingredients.items():
    schema_names = set(lf.collect_schema().names())
    cols_to_cast = per_ingredient_cast.get(ds_id, set())
    if ds_id == next(iter(assembly_ingredients)):
        cols_to_cast = cols_to_cast | base_cast
    cast_exprs = [pl.col(col).cast(pl.String) for col in cols_to_cast if col in schema_names]
    assembly_ingredients[ds_id] = lf.with_columns(cast_exprs) if cast_exprs else lf
```

This handles both symmetric (`on: sample_id`) and asymmetric (`left_on: VF_gene`, `right_on: Gene_name`) join keys across all steps. String is the safe common denominator — downstream consumers that need Categorical can re-cast.

---


```
Replaced by: the new text in the live file (see the git diff of this commit).

## A4a: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
The current resolution is `resolve_fields_for_schema` in `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py`: (1) the `input_fields` file, (2) a join's fields are those of its ingredients (the columns its steps add or drop are not computed), (3) inline `input_fields`.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A4b: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
the structure, the roles and the ctx_map are current (rewritten 2026-11-18 for the engine-keys change)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C10a: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
## 11. Orchestrator Materialization — Three Resolution Paths
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C10b: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
`collection_id` via three mutually exclusive paths:
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C10c: .claude/knowledge/data_analysis_recipe_data_contract_rules.md
Old text:
```text
### Path C — Fallback (legacy)

`collection_id` not found anywhere. Falls back to the first declared assembly. This is a compatibility path only — if `joins` is empty, raises `ValueError`.

**Critical:** Path C should never be reached in a well-formed data analysis recipe. If it fires, the data analysis recipe has a `target_dataset` pointing to a non-existent collection.


```
Replaced by: the new text in the live file (see the git diff of this commit).

## A5a: .claude/knowledge/project_conventions.md
Old text:
```text
| `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` | **Pure data analysis recipe introspection engine** (ADR-045/ADR-067/ADR-074) | Data analysis recipe path → Structural dicts | `build_sibling_map`, `build_schema_registry`, `build_lineage_chain`, `load_fields_file`, `resolve_fields_for_schema`, `get_plot_ids_in_group`, `generate_branch_plan` — importable anywhere, zero Shiny dependency |
```
Replaced by: (removed)

## A5b: .claude/knowledge/project_conventions.md
Old text:
```text
| `libs/blueprint_arch/src/blueprint_arch/schema_registry.py` | **BLUEPRINT form catalog** (ADR-075, to be created) | `@register_action` + `@register_plot_component` `ui_schema` dicts → widget catalog | Reads `ui_schema` kwarg from registries at startup; builds action/component picker for BLUEPRINT IDE. Headless-safe — zero Shiny imports. |
```
Replaced by: (removed)

## A5c: .claude/knowledge/project_conventions.md
Old text:
```text
| `app/handlers/blueprint_handlers.py` | Blueprint Architect Shiny wiring (ADR-039/045) | Reactive hooks → Architect UI | `_handle_data_analysis_recipe_import`, `_do_load_component`, `sync_blueprint_mapper`, `_handle_upload_*` |
```
Replaced by: (removed)

## A5d: .claude/knowledge/project_conventions.md
Old text:
```text
`audit_nodes_tier2`, `audit_nodes_tier3`, `handle_apply`, `track_audit_step_changes` |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A5e: .claude/knowledge/project_conventions.md
Old text:
```text
## 8. Blueprint Architect — Lineage Index (ADR-040 / ADR-045)

Eight pure functions in `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` provide the data analysis recipe structural index powering the Blueprint Architect (moved to `libs/blueprint_arch/` in Phase 29, ADR-067):

| Function | Keyed by | Value summary |
| :--- | :--- | :--- |
| `build_sibling_map(data_analysis_recipe_path_str)` | `rel_path` (str) | `{role, schema_id, schema_type, siblings, ingredients}` and, for a tier file, `tier` (`tier1` or `tier2`); `siblings` holds `input_fields`, `tier1`, `tier2`. Role values: `input_fields`, `wrangling`, `join`, `plot_spec`. |
| `build_schema_registry(data_analysis_recipe_path_str, includes_map)` | `schema_id` (str) | Full slot map: each slot is `str` (rel_path), `{"inline": val}`, or `None`. |
| `build_lineage_chain(selected_rel, ctx_map)` | — | Ordered `list[node_dict]` for the Rail; `is_active` marks the selected node. |
| `load_fields_file(abs_path)` | — | Reads standalone fields YAML with ADR-014 unnesting. |
| `resolve_fields_for_schema(schema_id, ctx_map, inc_map)` | — | Recursive field resolution with cycle guard; returns ADR-041 Rich Dict. |
| `utils.recipe_structure.build_plot_lineage(plot_id, data_analysis_recipe_path)` | — | **ADR-074** (moved from `blueprint_arch`, BP-S21a). Backward trace from a named plot ID to its T1 root. Returns ordered `list[node_dict]`. Used by the export bundle lineage graph generator. |
| `get_plot_ids_in_group(group_id, data_analysis_recipe_path)` | — | **ADR-074.** Forward trace — returns all `plot_id` strings declared under the given `analysis_group`. |
| `generate_branch_plan(master_path, schema_id, role, new_id)` | — | **BP-BRANCH-NODE-1 (ADR-082 Q3).** Plans a node-level lineage bifurcation: shared upstream reused by `!include`, divergent downstream written as new empty fragment files wired into the master via text-level insertion (preserves existing `!include` tags). Roles: `wrangling`/`input_fields` (→ `data_schemas`: share source, `null_values`, `strip` and input_fields, new empty tier 1 file), `join` (→ `joins`: share ingredients, new empty tier 1 file), `plot_spec` (→ `analysis_groups`: share target_dataset, copy the whole plot entry under `ui_label` — a leaf must render). Returns `{ok, error, summary, new_master_text, fragments}`. Replaces the legacy append-only `generate_fork_yaml`. Consumed by `blueprint_handlers.py` (gated: `data_analysis_recipe_edit_enabled`). |

**Key constraint**: Only `str` rel-paths are used as ctx dict keys. Inline YAML content (`{"inline": val}`) is stored in the `siblings` dict only — never as a dict key (unhashable).

**Join ingredient resolution**: Join wrangling files have `role="join"` and `ingredients=[schema_ids]`. To load ingredient fields in the upstream accordion, resolve `schema_id → input_fields rel_path` by scanning `ctx_map` for matching `schema_id` + `role="input_fields"`. (Renamed from "assembly" — ADR-066, 2026-05-04)

**Plot spec `target_dataset` resolution**: `target_dataset` names a data schema (e.g. `"FastP"`), not necessarily a join. Upstream lookup calls `resolve_fields_for_schema(target_dataset, ctx_map, inc_map)` (an input_fields file, a join's fields, or inline input_fields).

**Sidebar display labels**: `_update_dataset_pipelines` shows `"{schema_id} — {role}"` labels. Option value stays as `rel_path` for `inc_map` lookup.

**Rail / TubeMap click → full load**: Both `handle_lineage_node_click` and `_sync_selector_from_node_click` call `ui.update_select(...)` then `ui.js_eval("document.getElementById('btn_import_data_analysis_recipe').click();")`.

**Live View plot preview**: `architect_active_plot` uses `ConfigManager(active_data_analysis_recipe_path.get()).raw_config` (full data analysis recipe). `active_viz_id` is set only when `role=="plot_spec"`. `active_raw_yaml` holds only the component fragment — do not use it for rendering.

**Temporary workspace**: `./tmpAI/` is agent-exclusive scratch space (headless tests, debug artifacts). `./tmp/` is for user-review outputs only (`@verify` evidence). Both are git-ignored. See `rules_verification_testing.md` §6

---


```
Replaced by: the new text in the live file (see the git diff of this commit).

## A6: .claude/knowledge/project_conventions.md
Old text:
```text
## 17. BLUEPRINT AI Agent Adapter Pattern (ADR-076)

**Entry point:** `bootloader.get_agent_adapter()` — returns a cached adapter instance.

```python
adapter = bootloader.get_agent_adapter()          # ClaudeCliAdapter or DisabledAdapter
if adapter.is_disabled:
    # show banner; do not render chat panel
    ...
else:
    from blueprint_arch.agent_context import build_system_prompt, build_turn_context
    system_prompt = build_system_prompt(
        data_analysis_recipe_path=active_data_analysis_recipe_path,
        instructions_file=bootloader.get_agent_config().get("instructions_file"),
        project_root=bootloader.project_root,
    )
    context = build_turn_context(active_workspace="blueprint")
    session_id = adapter.start_session(system_prompt, context)
    response = adapter.send_message(session_id, user_message)
    # response.content contains the text (fenced tool calls embedded for claude_cli)
    # use agent_tool_parser.py to extract tool calls from content
```

**Module locations** (all headless-safe, zero Shiny imports):
- `libs/blueprint_arch/src/blueprint_arch/agent_adapter.py` — `AgentAdapter` protocol, `ClaudeCliAdapter`, `DisabledAdapter`, `make_adapter()`
- `libs/blueprint_arch/src/blueprint_arch/agent_context.py` — `build_system_prompt()`, `build_turn_context()`
- `libs/blueprint_arch/src/blueprint_arch/agent_tool_parser.py` — (BP-AGENT-PARSER-1, pending) fenced-block extractor
- `libs/blueprint_arch/src/blueprint_arch/agent_tools.py` — (BP-AGENT-TOOLS-1, pending) 7 MVP tools

**Session directory isolation (ADR-076 §11):** Each session runs in `{project_root}/agent_sessions/{uuid}/` with a `.cwd-marker` so Claude Code scopes its conversation history to that dir — isolated from the user's main terminal session. Lock file (`lock`) enforces single-flight within a session.

**Fenced-block tool-call protocol (ADR-076 §10.1):** `ClaudeCliAdapter` instructs the model (via system prompt) to emit tool calls as:
```
<!-- AGENT_TOOL_CALL -->
```json
{"tool": "propose_data_analysis_recipe_diff", "arguments": {...}}
```
<!-- /AGENT_TOOL_CALL -->
```
Parser extracts these; any text outside the markers is conversation.

**`--output-format text` note:** The implementation uses `--output-format text` (not `json`) for simplicity — `result.stdout.strip()` is the full response content. ADR-076 uses `json` format in the spec; implementation deviation is harmless and simplifies content extraction.

**Bootloader config accessor:**
```python
cfg = bootloader.get_agent_config()
# {'backend': 'claude_cli', 'instructions_file': '...', 'gallery_awareness': False, ...}
```

**Fallback discipline:** `make_adapter()` catches all `RuntimeError` from `ClaudeCliAdapter.__init__` (missing binary, not logged in) and returns `DisabledAdapter(reason)`. App startup is never blocked by an agent misconfiguration.



```
Replaced by: the new text in the live file (see the git diff of this commit).

## C8a: .claude/knowledge/project_conventions.md
Old text:
```text
L5 (T3 `aesthetic_override`) itself is the remaining gap — see `project_conventions.md §E` and `rules_viz_factory.md §7`.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C8b: .claude/knowledge/project_conventions.md
Old text:
```text
L5(T3 `aesthetic_override`) > L4(the plot entry)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C8c: .claude/knowledge/project_conventions.md
Old text:
```text
L5 (T3 `aesthetic_override`) is still the gap this cascade was meant to close — `VIZFAC-T3-OVERRIDE-1` (render wiring), `VIZFAC-T3-EXPORT-1` (export wiring) and `VIZFAC-BLUEPRINT-FORM-1` (BLUEPRINT form) remain open (see `rules_viz_factory.md §7` for the authoritative ✓/open status per task).
```
Replaced by: the new text in the live file (see the git diff of this commit).

## C8d: .claude/knowledge/project_conventions.md
Old text:
```text
L1-L4 implemented, checked 2026-11-07
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A10a: .claude/knowledge/protocol_tiered_data.md
Old text:
```text
Because this is a fundamental architectural decision, we physically split the codebase logic into `persistence/` (for Tier 1) and `performance/` (for Tier 2) subpackages within the `transformer` library.


```
Replaced by: (removed)

## A10b: .claude/knowledge/protocol_tiered_data.md
Old text:
```text
Tier 3 is the data that is actually viewed by the user. It is a branch of data in Tier 1 where Tier 2 steps have been pre-implemented. In the UI, the user must have a toogle to switch data view of Tier 3 with or without Tier 2 steps activated. Default Tier step 2 is deactivated.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A10c: .claude/knowledge/protocol_tiered_data.md
Old text:
```text
manage disk state (`session_anchor.parquet`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A7: .claude/rules/rules_asset_scripts.md
Old text:
```text
2. **Data analysis recipe Key**: Secondary priority (e.g., retrieving the location through `parse(data_analysis_recipe_yaml)['source']`).
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A7b: .claude/rules/rules_asset_scripts.md
Old text:
```text
 or apply standards (`debug_apply_data_analysis_recipe_standards.py`)
```
Replaced by: (removed)

## A7c: .claude/rules/rules_asset_scripts.md
Old text:
```text
(`create_test_data.py`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A8: .claude/rules/rules_test_lab.md
Old text:
```text
### 4b. Known bugs — fix in TL-BOOTSTRAP-FIX-1 before any TEST_LAB integration

1. Writes `"plotting"` key instead of `"analysis_groups"` — produces silently broken data analysis recipes.
2. Hardcodes `metadata_schema:` entry regardless of what was uploaded.
3. Missing `joins: {}` stub — BLUEPRINT validation fails without it.

Do not add new Bootstrapper features until TL-BOOTSTRAP-FIX-1 is complete.


```
Replaced by: the new text in the live file (see the git diff of this commit).

## A11d: .claude/rules/rules_test_lab.md
Old text:
```text
is a module-level orchestrator class analogous to `WrangleStudio`.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A11a: .claude/rules/rules_css_style_spec.md
Old text:
```text
| Theater / WrangleStudio main | `#f8f9fa` | `#ffffff` | `#1a1a1a` | `none !important` |
```
Replaced by: (removed)

## A11b: .claude/rules/rules_css_style_spec.md
Old text:
```text
| Blueprint TubeMap | `#f8f9fa` | `#ffffff` | `#345beb` | `none !important` |
```
Replaced by: (removed)

## A11c: .claude/rules/rules_css_style_spec.md
Old text:
```text
### 10c. Navset Card Tab (Blueprint / WrangleStudio)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A11e: .claude/rules/rules_css_style_spec.md
Old text:
```text
in the Blueprint IDE:
```
Replaced by: the new text in the live file (see the git diff of this commit).

## CSS1: .claude/rules/rules_css_style_spec.md
Old text:
```text
| Primary action buttons | `32px` | `#trial_add`, `#filter_add_row`, export buttons, etc. |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## CSS2: .claude/rules/rules_css_style_spec.md
Old text:
```text
- **IDs:** `#trial_add` (Add to audit pipeline), `#filter_try`, `#col_drop_try`, `#btn_revert_sync`, `#btn_ingest`, `#restore_session`, `#btn_save_internal`, `#btn_autofill_meta`, `#btn_generate_data`, `#btn_apply_gallery_filters`
```
Replaced by: the new text in the live file (see the git diff of this commit).

## CSS3: .claude/rules/rules_css_style_spec.md
Old text:
```text
- **IDs:** `#export_bundle_download`, `#filter_add_row`, `#btn_export`, `#btn_upload_replace`, `#btn_upload_append`, `#btn_import_data_analysis_recipe`, `#session_export_active`
```
Replaced by: the new text in the live file (see the git diff of this commit).

## CSS4: .claude/rules/rules_css_style_spec.md
Old text:
```text
(e.g. `#trial_add` with no reason typed)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A12: .claude/rules/rules_ui_dashboard.md
Old text:
```text
Coordinator: `_safe_id`, `_collect_all_group_plot_ids`
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A13: .claude/rules/rules_ui_dashboard.md
Old text:
```text
| `app/tests/test_shiny_smoke.py` | 12 smoke tests across 4 tiers (T1–T4) |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A14a: .claude/rules/rules_ui_dashboard.md
Old text:
```text
sets `automation.ghost_save: false`
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A15: .claude/rules/rules_ui_dashboard.md
Old text:
```text
utility located in the library assets.
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A14b: .claude/rules/rules_app_features_flags.md
Old text:
```text
plus `automation.ghost_save: false` for deterministic
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A18a: .claude/rules/rules_app_features_flags.md
Old text:
```text
when `interactivity_enabled: false` (`bootloader.py:760-769`).
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A18b: .claude/rules/rules_app_features_flags.md
Old text:
```text
(as built, `bootloader.py:760-769`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A18c: .claude/rules/rules_app_features_flags.md
Old text:
```text
add a flag to all six templates and use that flag
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A18d: .claude/rules/rules_runtime_environment.md
Old text:
```text
the code still requires it (`bootloader.py:1143-1149`;
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A18e: .claude/rules/rules_verification_testing.md
Old text:
```text
(`app/tests/test_shiny_smoke.py:326-333`, class `TestAuditGate`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A19a: .claude/rules/ui_implementation_contract.md
Old text:
```text
(`result_lines.combine`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A19b: .claude/rules/ui_implementation_contract.md
Old text:
```text
PROVISIONAL words and names; built on branch `task/cgmlst-walk`)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A16a: .claude/rules/rules_data_analysis_recipe_structure.md
Old text:
```text
`DataAssembler` (`data_assembler.py:249-252`) recovers
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A16b: .claude/rules/rules_data_analysis_recipe_structure.md
Old text:
```text
`ConfigManager` uses `yaml.SafeLoader` with **no custom resolver** for the boolean trap — prevention is not handled at load time. The fallback in the assembler catches the most common failure mode, but:
- `parse_join_step` in `join_designer.py` (Blueprint save path) applies the same guard: `step.get("on", step.get(True))`.
- The **serialization path** (writing a dict back to YAML via `yaml.dump`) will emit `'on': value` correctly only if the key is already the string `"on"` — `yaml.dump` does NOT automatically quote YAML reserved words when the key comes from a Python string. Safe as long as `build_join_step` is used (it emits the string key `"on"`).
- **Risk for the join Save path** (`_serialise_component_for_save`, not yet implemented): the serializer MUST explicitly quote the `on` key in the output YAML (e.g., via a custom representer or manual string quoting). Failure to do so will produce a data analysis recipe that reloads with `True` as the key; the assembler fallback will recover, but the data analysis recipe will be non-human-readable and flagged as malformed.


```
Replaced by: the new text in the live file (see the git diff of this commit).

## C9a: .claude/rules/rules_data_analysis_recipe_structure.md
Old text:
```text
> **REMOVED (LEGACY-FLAT-PLOTS-1, Phase 34, 2026-05-22):** Root-level `plots:` is now a `ConfigurationError`.
> ConfigManager raises a fatal error if a data analysis recipe contains `plots:` at the root. Declare all plots inside `analysis_groups:` exclusively.
> Migration: move all plot specs from root `plots:` into an `analysis_groups:` block.
> **Tombstone expires:** Phase 36 (delete this block after two phases)


```
Replaced by: the new text in the live file (see the git diff of this commit).

## C9b: .claude/rules/rules_data_analysis_recipe_structure.md
Old text:
```text
> **DEPRECATED (ADR-083, 2026-05-20):** `factory_id` shorthand (e.g. `factory_id: bar_logic`) is removed.
> Use explicit `geom_*` layers in `layers:` and all aesthetics under `mapping:` (see canonical format below).
> Engine raises `PipelineError` when `factory_id` is present. Migration: `assets/scripts/migrate_plot_specs.py --apply`.
> **Removal task:** BP-PLOT-LEGACY-REMOVE-1


```
Replaced by: the new text in the live file (see the git diff of this commit).

## C9c: .claude/rules/rules_agent_role_bioscientist.md
Old text:
```text
> **DEPRECATED (ADR-083, 2026-05-20):** `factory_id` shorthand (e.g. `factory_id: bar_logic`) is removed.
> Use explicit `geom_*` layers in `layers:` and aesthetics under `mapping:` (see canonical format below).
> Engine raises `PipelineError` when `factory_id` is present. Migration: `assets/scripts/migrate_plot_specs.py --apply`.
> **Removal task:** BP-PLOT-LEGACY-REMOVE-1


```
Replaced by: the new text in the live file (see the git diff of this commit).

## A17a: .claude/rules/rules_app_structure.md
Old text:
```text
│   ├── exporter.py             # SubmissionExporter — gallery submission (imported only by tests today, F-20).
```
Replaced by: (removed)

## A17b: .claude/rules/rules_app_structure.md
Old text:
```text
    └── normalize_data_analysis_recipe_fields.py   # (the export's report.qmd is written by `app/handlers/export_handlers.py`; the template file was removed in ES-6)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A17c: .claude/rules/rules_app_structure.md
Old text:
```text
`_safe_input`, `_apply_tier2_transforms`. These
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A17d: .claude/rules/rules_app_structure.md
Old text:
```text
`filter_controls_ui`, `filter_t3_btn_ui`: independent
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20a: .claude/rules/dasharch.md
Old text:
```text
./agents/workflows/verification_protocol.md
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20b: .claude/rules/rules_code_quality.md
Old text:
```text
Scripts like `debug_wrangler.py` and
`transformer_integrity_suite.py` produce terminal tables
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20c: CLAUDE.md
Old text:
```text
| `data_analysis_recipe_data_contract_rules.md` | `input_fields` / `output_fields` validation rules |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20d: CLAUDE.md
Old text:
```text
the full browser list runs on dev every night (D-0798)
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20e: .claude/rules/rules_toolchain.md
Old text:
```text
reads the coverage map of the nightly run
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20f: .claude/rules/rules_toolchain.md
Old text:
```text
The NIGHTLY browser run on `dev`
```
Replaced by: the new text in the live file (see the git diff of this commit).

## A20g: .claude/rules/rules_toolchain.md
Old text:
```text
| every night on `dev` |
```
Replaced by: the new text in the live file (see the git diff of this commit).

## TC1: .claude/rules/rules_toolchain.md
Old text:
```text
| Playwright 1.5x with Chromium |
```
Replaced by: the new text in the live file (see the git diff of this commit).


# Pass 2 (2026-12-19, Eve's answer 273: D-1597): server.py size rule, IDE line, workspace title

## B1: .claude/rules/rules_app_structure.md
Old text:
```text
# Thin orchestrator only (242 lines; hard limit ~250, see §3).
```
Replaced by: the new text in the live file (D-1597).

## B2: .claude/rules/rules_app_structure.md
Old text:
```text
6. **Five `define_server(...)` delegation calls** — one per handler module, in dependency order.

**Hard limit:** `server.py` MUST NOT grow beyond ~250 lines. Any new reactive output/effect belongs in a handler.
```
Replaced by: the new text in the live file (D-1597).

## B3: .claude/rules/rules_runtime_environment.md
Old text:
```text
- **IDE Version:** Antigravity v1.19.6 (STABLE/PINNED).

```
Replaced by: the new text in the live file (D-1597).

## B4: .claude/rules/workspace_standard.md
Old text:
```text
# Antigravity Workspace Standard (v1.20.0)
```
Replaced by: the new text in the live file (D-1597).

## B5: .claude/INDEX.md
Old text:
```text
Antigravity Workspace Standard (v1.20.0)
```
Replaced by: the new text in the live file (D-1597).

## B6: app/README.md
Old text:
```text
`server.py` ≤ 250 lines. No reactive outputs there
```
Replaced by: the new text in the live file (D-1597).

## B7: .claude/knowledge/project_conventions.md
Old text:
```text
(ADR-045, 237 lines, limit ~250) | Shared state/calcs → Handler delegation | `active_cfg`, `tier1_anchor`, 5× `define_server()` calls
```
Replaced by: the new text in the live file (D-1597).

## B8: app/src/server.py
Old text:
```text
# ~250 lines at most (rules_app_structure.md section 3): shared state, shared calcs, shared utils,
# five define_server() delegations.
```
Replaced by: the new text in the live file (D-1597).

## B9: app/modules/orchestrator_helpers.py
Old text:
```text
They live here rather than in server.py to keep that file within the 250-line cap.
```
Replaced by: the new text in the live file (D-1597).
