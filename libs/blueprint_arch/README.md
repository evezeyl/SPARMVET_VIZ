# Blueprint Architect Library (blueprint_arch)

**Authority:** ADR-045, ADR-067

Pure-Python data analysis recipe introspection and TubeMap rendering. Zero Shiny imports — fully headless-safe and importable by debug scripts, test suites, and CLI tools without side effects.

## Purpose

Provides the structural intelligence for the Blueprint Architect user space: parsing data analysis recipe lineages, building the dependency graph (TubeMap), and computing the Lineage Rail for the UI. Separated from `app/` under ADR-067 so this logic can be tested and invoked independently of the Shiny runtime.

## Key Components

- **DataAnalysisRecipeNavigator (data_analysis_recipe_navigator.py)**: Pure data analysis recipe introspection engine. Builds sibling maps, schema registries, lineage chains, and resolves `input_fields` contracts (there is no `output_fields` in data analysis recipe format 1). A tier file is a sibling with the role `wrangling` or `join` and the key `tier` (`tier1` or `tier2`); a plot entry is a node whose value is the whole entry. The sole source of structural truth for data analysis recipe topology.
- **BlueprintMapper (blueprint_mapper.py)**: Generates Cytoscape.js graph elements (nodes + edges) for the TubeMap visualisation. Maps data analysis recipe roles to colour-coded visual tiers (trunk, branch, ref, plot, etc.).

- **DraftStore, DraftSession (draft_session.py)** (slice S12, D-1144, D-1142): BLUEPRINT's draft sessions, headless. A session is a folder `<blueprint folder>/sessions/<session id>/` with its card (`session.yaml`), its recipe files (`recipe/`), the copies of its example data (`recipe/data/`, paths from the recipe's folder, D-1148), its edit journal (`journal/`) and the preview's tables (`preview/`, emptied when the session opens). Every change is written at once; undo and redo are byte-exact and work after the session is opened again; a file changed by hand is never overwritten by undo. The edits, their check and the journal are `utils.recipe_edit` (BP-S10); the recipe is read again with a `utils.recipe_loader.RecipeReadCache`, so only the changed file (and the main file) is parsed again.

## Draft sessions

```python
from blueprint_arch.draft_session import DraftStore, SessionRefused, OutsideIncludes
from utils.recipe_edit import SetValue, EditRefused

store = DraftStore(blueprint_folder)                      # handed in by the app (BlueprintSettings, slice S18)
session = store.new("my_recipe", "My recipe")             # or: store.import_recipe(path).session
session.apply(SetValue(("info", "ui_label"), "New name")) # computed, checked, written, journaled: one undo
session.undo(); session.redo()
raw, problems = session.recipe()                          # the recipe as it reads now, and the problems of reading it
store.rename(session.id, "Run of Monday"); store.list(); store.open(session.id)
store.export_session(session.id, "s.zip", include_data=False)   # no key, no absolute path in the zip
store.import_session("s.zip")                             # always a NEW session; a file that differs is told
store.delete(session.id)
```

Refusals are `SessionRefused` (plain sentence, nothing written); an include outside the recipe's folder at import is
`OutsideIncludes` (import again with `copy_outside=True`: the file is copied into `imported/` and the include reads the copy).
The cost of one change on the demo recipe: `tests/debug_cost_per_change.py` (design of BLUEPRINT round 2, 6.1).

## Public API

```python
from blueprint_arch.data_analysis_recipe_navigator import (
    build_sibling_map,         # rel_path → {role, schema_id, siblings, ingredients}
    build_schema_registry,     # schema_id → {schema_type, input_fields, tier1, tier2, ...}
    build_lineage_chain,       # ordered [{rel, schema_id, role, label, is_active}]
    load_fields_file,          # ADR-041 Rich Dict with ADR-014 unnesting
    resolve_fields_for_schema, # recursive, cycle-guarded
    get_plot_ids_in_group,     # str, str → list[str]   forward trace for scope resolution (ADR-074)
    generate_branch_plan,      # (master_path, schema_id, role, new_id) -> dict  branch plan for a lineage split (ADR-082)
)
from utils.recipe_structure import build_plot_lineage  # str, str → list[dict]: backward trace to T1 root (ADR-074); moved from here to utils (BP-S21a)
from blueprint_arch.blueprint_mapper import BlueprintMapper

# raw_config is the data analysis recipe's ConfigManager-resolved raw_config
# (!include tags resolved, analysis_groups plots flattened) — not yaml.safe_load.
mapper = BlueprintMapper(raw_config, active_node=schema_id)
cy_elements = mapper.generate_cy_elements()
```

## Design Constraints

- **Zero Shiny imports** — Two-Category Law (ADR-045). Any file in this lib is safe to import from headless contexts.
- **No `sys.path` hacks** — must be installed editable (`pip install -e libs/blueprint_arch`).
- **Writes only in BLUEPRINT's own folder** — the navigator and the mapper only read. `DraftSession (draft_session.py)` writes the files of a draft session in the BLUEPRINT folder it is handed (D-1144) and never the file a recipe was imported from (D-0495, D-0847). The old screen (`app/handlers/blueprint_handlers.py`) still writes its own drafts until it is retired (slice S21).

## Installation

```bash
pip install -e libs/blueprint_arch
```

## Schema Registry (ADR-075)

`schema_registry.py` is the headless-safe catalog that surfaces the `ui_schema` dicts registered in `transformer` and `viz_factory` to the Blueprint Architect IDE. It uses deferred imports to avoid pulling Shiny or domain-library side effects into headless contexts.

### Public API

```python
from blueprint_arch.schema_registry import (
    get_action_catalog,           # -> dict[str, dict]  all annotated transformer actions
    get_component_catalog,        # -> dict[str, dict]  all annotated viz_factory components
    get_combined_catalog,         # -> {"actions": ..., "components": ...}
    get_actions_for_context,      # (context: str) -> dict  filter by "t1" | "t2" | "assembly"
    get_actions_by_category,      # (category: str) -> dict  filter by "cleaning" | "derivation" | ...
    get_components_for_context,   # (context: str) -> dict  filter by "plot"
    search_actions,               # (query: str) -> dict  case-insensitive search on name + tags
    search_components,            # (query: str) -> dict  case-insensitive search on component name + tags
)
```

### Usage example

```python
import transformer.actions   # populates ACTION_SCHEMAS
import viz_factory            # populates COMPONENT_SCHEMAS

from blueprint_arch.schema_registry import (
    get_actions_for_context,
    get_component_catalog,
    search_actions,
)

# All actions valid in a Tier-1 wrangling block
t1_actions = get_actions_for_context("t1")

# Search for null-handling actions by tag
null_actions = search_actions("null")   # returns fill_nulls, drop_nulls

# All annotated plot components
plot_components = get_component_catalog()
```

### Schema entry shape

Every entry in the catalog follows the same structure regardless of whether it came from `@register_action` or `@register_plot_component`:

| Field | Required | Description |
|---|---|---|
| `label` | Yes | Human-readable name shown in the IDE picker |
| `category` | Yes | Semantic grouping (e.g. `cleaning`, `derivation`, `distribution`) |
| `context` | Yes | List of valid positions: `t1`, `t2`, `assembly` (actions) or `plot` (components) |
| `tags` | Yes | Free-text search keywords |
| `params` | Yes | Dict of param definitions — see param schema below |
| `wraps` | Components only | Link to the underlying plotnine function (`lib`, `attr_path`) |
| `allow_extra_params` | Components only | Must be `True` — passes unknown kwargs through to plotnine |

Each entry in `params` is a dict:

| Field | Required | Description |
|---|---|---|
| `widget` | Yes | Widget type (see vocabulary below) |
| `label` | Yes | Human-readable param label |
| `required` | Yes | `true` / `false` |
| `options` | `enum` / `dtype_picker` | List of allowed values |
| `multi` | `column_selector` | `true` allows multi-column selection |
| `default` | No | Default value pre-filled in the form |

### Widget type vocabulary

| Widget | UI element | Use for |
|---|---|---|
| `column_selector` | Multi/single select from frame schema | Column names |
| `expression` | Code editor with Polars syntax highlighting | Polars expressions |
| `enum` | Dropdown from fixed list (`options: [...]`) | Categorical choices |
| `dtype_picker` | Dropdown of Polars dtype strings | `cast` dtype |
| `number` | Numeric input (int or float) | Counts, thresholds |
| `string` | Plain text input | New column names, patterns |
| `color` | Colour picker (hex or named) | Fill / colour overrides |
| `column_or_literal` | Column select OR literal value | Fill values, join keys |
| `bool` | Checkbox | Flags, on/off options |
| `list` | A YAML list typed as one line, `[a, b]`; `items: mapping` when each item is a mapping | Values to replace, new column names, recode rules |
| `mapping` | A YAML mapping typed as one line, `{old: new}` | Rename mapping |

### Registration is triggered by importing the source library

`schema_registry.py` uses deferred imports: the catalogs are empty until you import the libraries that register entries. Always import before calling catalog functions:

```python
import transformer.actions   # triggers all @register_action decorators → populates ACTION_SCHEMAS
import viz_factory            # triggers all @register_plot_component decorators → populates COMPONENT_SCHEMAS
```

In test files, place these imports at module level so all test functions see a populated catalog.

---

## Group & Plot Manager (ADR-082)

`group_plot_manager.py` provides headless-safe CRUD operations for `analysis_groups` and their `plots` entries in a data analysis recipe. All functions read and write the data analysis recipe file directly — no Shiny state.

### Public API

```python
from blueprint_arch.group_plot_manager import (
    list_groups_plots,  # (data_analysis_recipe_path) -> the full analysis_groups dict
                         # (group_id -> {ui_label, plots: {plot_id: {...}}})
    create_group,       # (data_analysis_recipe_path, group_id, label) -> tuple[bool, str]
    delete_group,       # (data_analysis_recipe_path, group_id) -> tuple[bool, str]
    create_plot,        # (data_analysis_recipe_path, group_id, plot_id, label) -> tuple[bool, str]
    delete_plot,        # (data_analysis_recipe_path, group_id, plot_id) -> tuple[bool, str]
    assign_plot,        # (data_analysis_recipe_path, plot_id, from_group, to_group) -> tuple[bool, str]
                         # — moves an existing plot entry from one group to another
)
```

All mutation functions return `(success: bool, message: str)`. On duplicate IDs or missing groups/plots, they return `(False, reason)` — they do not raise exceptions.

---

## Agent Tools (ADR-076)

`agent_tools.py` exposes a narrow headless-safe tool catalog used by the BLUEPRINT AI Agent to query the data analysis recipe structure and component registry.

### Public API

```python
from blueprint_arch.agent_tools import get_tool_definitions, call_tool

definitions = get_tool_definitions()   # list[dict] — Claude-compatible tool schemas
result = call_tool("get_available_actions", {"context": "t1"})
```

**Registered tools:**

| Tool name | Description |
|---|---|
| `get_available_actions` | Returns actions valid for a given context (`t1`, `t2`, `assembly`) |
| `get_available_components` | Returns plot components valid for the `plot` context |
| `get_field_contract` | Returns the `input_fields` contract of a named schema in the active data analysis recipe (data analysis recipe format 1 has no `output_fields`) |

---

## Agent Tool Parser

`agent_tool_parser.py` parses raw model text for embedded tool calls and manages the tool schema registry used by the agent adapter.

### Public API

```python
from blueprint_arch.agent_tool_parser import (
    extract_tool_calls,      # (text, *, strict_unknown=False) -> ParseResult
    register_tool_schema,    # (tool_name, *, required, properties) -> None
    get_registered_tools,    # () -> list[str]
    ParsedToolCall,          # dataclass: name, args, raw
    ParseResult,             # dataclass: calls, leftovers, errors
)
```

`extract_tool_calls` parses XML-style `<tool_call>` blocks from agent response text. `strict_unknown=True` raises on any tool name not registered via `register_tool_schema`.

---

## Join Designer (ADR-082, BP-JOINT-1)

`join_designer.py` provides the headless logic for the Joint Designer pane — real-data key-match preview, canonical step construction, and step parsing.

### Public API

```python
from blueprint_arch.join_designer import (
    check_join_keys,    # (left_schema, right_schema, left_keys, right_keys, right_id) -> verdict dict (same rule as the build)
    compute_key_match,  # (left_rows, right_rows, sample_n) -> dict
    build_join_step,    # (right_ingredient, left_keys, right_keys, how, comment) -> dict
    parse_join_step,    # (step: dict) -> dict  normalises unquoted-'on' boolean trap
)
```

`check_join_keys` gives the same verdict as the build (JOIN-KEY-TYPES-1): `{ok, kind (length | missing | type), problem, fix, type_pairs}`; keys keep their types, nothing is cast. Call `compute_key_match` only when `ok`: it returns `{left_total, right_total, matched, left_only, right_only, match_rate, left_only_sample, right_only_sample}`, computed on the keys as they are — the data that drives the overlap preview in the IDE. `build_join_step` always emits the string key `"on"` (quoted) for symmetric joins, avoiding the YAML boolean trap. `parse_join_step` applies the same `step.get(True)` fallback as the assembler for loading existing data analysis recipes that contain unquoted `on:`.

---

## Tests

```bash
PYTHONPATH=. .venv/bin/python -m pytest libs/blueprint_arch/tests/ -v
```

| Test file | Covers |
|---|---|
| `test_schema_registry.py` | Catalog loading (floor checks: at least 19 transformer actions and 7 viz components present — the real catalog is larger and grows as more actions/components gain a `ui_schema`), structural field validation, filtering and search correctness |
| `test_lineage_nav.py` | `build_sibling_map`, `build_lineage_chain`, `build_schema_registry`, `generate_branch_plan` against fixture data analysis recipes |
| `test_join_designer.py` | `compute_key_match` overlap logic, `build_join_step` output shape, `parse_join_step` boolean-trap handling |
| `test_group_plot_manager.py` | CRUD round-trips for groups and plots, error cases for duplicates and missing IDs |
