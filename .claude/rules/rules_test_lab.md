# TEST_LAB Rules (rules_test_lab.md)

**Authority:** @dasharch
**Status:** ACTIVE — enforced immediately (2026-05-21, ADR-084).
**Companion ADR:** ADR-084 (architecture_decisions.md)
**Design spec:** `.claude/design/spaces/TEST_LAB.md`

---

## Absolute Prohibitions

1. **NEVER import Shiny in `libs/test_lab/` or `libs/id_reconciliation/`.** Headless libs only. Shiny wiring belongs in `app/handlers/` (Two-Category Law, ADR-045).
2. **NEVER load `synthetic_data_config.yaml` via `ConfigManager.load()`.** Synthetic configs use `AquaSynthesizer` reader only. Root key `synthetic_data_config:` is NOT a pipeline data analysis recipe.
3. **NEVER generate composite-key join logic from TEST_LAB.** Single-key only (`on: sample_id`). Composite keys (`on: [col1, col2]`) belong in BLUEPRINT Join Designer.
4. **NEVER generate `analysis_groups:`, plot specs, or analysis wrangling from DataAnalysisRecipeBootstrapper.** Boilerplate scope only: structure + inferred types + PK hints + single-key cleaning id transformations.
5. **NEVER import a peer domain lib inside `libs/id_reconciliation/`.** Only stdlib + polars + utils (Tier 1) + rapidfuzz. No transformer, blueprint_arch, viz_factory, ingestion, connector.
6. **NEVER persist T3-style ghost state in TEST_LAB.** Tools are stateless. Only named YAML files (id transformations, scenarios) explicitly saved by the user persist. No ghost saves, no `_autosave_*.json`.
7. **NEVER mount TEST_LAB UI without `test_lab_enabled: true`.** Positive inclusion (ADR-071) — TEST_LAB panel must not exist in the DOM unless the flag is active.
8. **NEVER use `sys.path.append/insert` in `libs/test_lab/` or `libs/id_reconciliation/` tests.** All imports resolve via `pip install -e` (ADR-011/016). Path hacking is unconditionally PROHIBITED.

---

## 1. Stateless Tool Principle (ADR-084 §1)

TEST_LAB is a **toolbox**, not a workspace with session continuity.

- Each tool (ID Reconciliation, Data Analysis Recipe Scaffolding, AquaSynthesizer, Anonymisation, Reformatter) runs to completion and returns a downloadable artifact.
- Between runs, tools hold no state. Closing a tool panel resets it to empty state.
- **Named files only persist** — id transformation and named scenario YAMLs saved explicitly by the user.
- Unsaved results (match tables, preview rows, progress messages) are in-memory and lost on panel close or browser refresh.

**Implementation rule:** TEST_LAB handlers MUST NOT create `reactive.Value` stores that accumulate state beyond the current tool interaction. A tool's reactive graph resolves from inputs to outputs with no side effects outside the panel.

---

## 2. Library Boundary: `libs/id_reconciliation/` (ADR-084 §2)

A Tier 1 domain library — independently installable, headless, Shiny-free.

### 2a. Allowed dependencies

```toml
[project.dependencies]
polars = ">=1.0"
utils = "*"      # Tier 1 base — package name, not path form
rapidfuzz = "*"  # fuzzy matching — token-set ratio for rearranged ID segments
```

Dev only: `pytest`, `pytest-cov`. No other runtime dependencies.

### 2b. Forbidden imports (unconditional)

| Module | Why forbidden |
|---|---|
| `shiny`, `htmltools`, `faicons` | UI layer — violates Two-Category Law |
| `transformer`, `blueprint_arch`, `viz_factory`, `ingestion`, `connector` | Peer domain — violates Clear Lines policy |

`TYPE_CHECKING` guards allowed per ADR-016 `consumes_typeonly:` pattern, but only for stdlib types. Do not annotate types from other domain libs even under `TYPE_CHECKING`.

### 2c. Pattern helper placement

All ID pattern primitives live in **`libs/utils/src/utils/id_patterns.py`**, not inside `libs/id_reconciliation/`. This includes `PatternSuggestion`, `detect_patterns`, `apply_pattern`, and `suggest_regex`. This allows `libs/blueprint_arch/` (Join Designer) to use the same helpers without a peer import. Any new shared primitive follows this rule: if two domain libs need it, it goes in `libs/utils/`.

`libs/id_reconciliation/src/id_reconciliation/pattern_detector.py` is a thin re-export shim — it re-exports all four names from `utils.id_patterns` so internal call sites within the library need not change.

### 2d. Public API surface

Only these names constitute the public API (exported from `__init__.py`):

- Classes: `IDReconciliationEngine`, `IDPair`, `MatchResult`, `IdTransformation`
- Classes (from `utils.id_patterns`, re-exported): `PatternSuggestion`
- Functions: `detect_many_to_many`, `format_match_table`, `apply_recode_step`

**Canonical import for `PatternSuggestion`:** `from utils.id_patterns import PatternSuggestion`
It is also available via `from id_reconciliation import PatternSuggestion` (re-exported for convenience), but code outside `libs/id_reconciliation/` should prefer the canonical utils path.

Internal sub-modules (`core.py`, `matcher.py`, `pattern_detector.py`, `steps.py`, `data_structures.py`) are implementation details. External callers MUST import from the public API only.

---

## 3. Synthetic Config YAML Firewall (ADR-084 §4)

### 3a. Root key discipline

A file is a **pipeline data analysis recipe** if and only if its root key is `id:` with a `data_schemas:` block. Synthetic data configs use root key `synthetic_data_config:`. These are mutually exclusive formats — a file cannot be both.

```yaml
# CORRECT — pipeline data analysis recipe
id: my_pipeline
data_schemas: ...

# CORRECT — synthetic data config (NOT a pipeline data analysis recipe)
synthetic_data_config:
  metadata: ...
  columns: ...
```

A file with both `synthetic_data_config:` and `id:` / `data_schemas:` keys is a hybrid that will cause ConfigManager errors. Protocol violation.

### 3b. Mandatory header comment

Every file generated by `AquaSynthesizer.generate()` MUST begin with:

```
# NOT a pipeline data analysis recipe. NOT processed by the SPARMVET data engine.
# Generated by AquaSynthesizer. Load with AquaSynthesizer.load_config() only.
synthetic_data_config:
```

These two comment lines must appear before any YAML content. Removing them is a protocol violation.

### 3c. Loader isolation

`AquaSynthesizer` uses its own YAML reader. It MUST NOT call `ConfigManager.load()`, `ingestion.IngestorFactory`, or any data pipeline component. The synthetic config schema is intentionally different from the data analysis recipe schema.

### 3d. Named scenarios

Named error scenarios (`libs/test_lab/scenarios/<name>.yaml`) use root key `synthetic_data_config:` with a `scenario:` sub-key. Loaded by `AquaSynthesizer.load_scenario()` only.

---

## 4. Data analysis recipe Bootstrapper Output Scope (ADR-084 §6)

The Data analysis recipe Bootstrapper generates **boilerplate only**.

### 4a. What the Bootstrapper generates

| Output element | Generated? | Notes |
|---|---|---|
| `id:` / `info:` block | Yes | `id:` equals the file name (ADR-092); no `type:` key |
| `data_schemas:` entries | Yes | One per uploaded file |
| `source: type:` | Yes | The recipe names no data file (W5, D-0967): the uploaded files are listed in the example-data file `<id>.data.yaml` next to the recipe (D-1022) |
| `input_fields:` with inferred types | Yes | From TSV headers + sampling |
| `tier1:` (an `!include` of a file that holds `steps`; a tier is its own key) | Yes | Empty `steps` stub only; no `tier2` (an absent tier 2 means T2 equals T1) (D-0250; built, `bootstrapper.py:93, 115`) |
| `output_fields` | No | Removed from the format (D-0034); the published columns are a last `polars_select` step |
| PK candidate hints as YAML comments | Yes | e.g. `# Candidate PK: sample_id (100% unique)` |
| Single-key cleaning steps | Yes | Only if `id_cleaning_steps` param provided |
| `joins: {}` stub | Yes | Empty stub |
| `metadata_schema:` stub | Conditional | Only if a metadata file was actually uploaded |
| `analysis_groups:` | No | User's responsibility |
| Analysis wrangling | No | User's responsibility |
| Plot specs | No | User's responsibility |
| `final_contract:` | No | Removed from the format (D-0034) |

### 4b. Known bugs — fix in TL-BOOTSTRAP-FIX-1 before any TEST_LAB integration

1. Writes `"plotting"` key instead of `"analysis_groups"` — produces silently broken data analysis recipes.
2. Hardcodes `metadata_schema:` entry regardless of what was uploaded.
3. Missing `joins: {}` stub — BLUEPRINT validation fails without it.

Do not add new Bootstrapper features until TL-BOOTSTRAP-FIX-1 is complete.

### 4c. ID cleaning id transformation injection

When called with `id_cleaning_steps` param, the Bootstrapper may inject steps into `tier1:` wrangling. Valid actions (written by `id_reconciliation.recipe_steps`, with the prefixed names of D-0036): `polars_str_strip_chars`, `polars_cast` (String only), `polars_str_replace_all`, and `polars_with_columns` for lower case. No other wrangling is injected by the Bootstrapper.

---

## 5. Single-Key Reconciliation Boundary (ADR-084 §5)

TEST_LAB's ID Reconciliation tool handles **one key column per pairwise matching run**. This is the scope boundary between TEST_LAB and BLUEPRINT.

**What TEST_LAB handles:** two files, one key column each; exact match detection; pattern-based transformation suggestion (prefix/suffix removal, case normalization, delimiter extraction); fuzzy matching for remaining unmatched IDs; `IdTransformation` YAML generation.

**What TEST_LAB does NOT handle:**

| Out of scope | Belongs in |
|---|---|
| Composite join keys (`on: [col1, col2]`) | BLUEPRINT Join Designer |
| Three-way or n-way matching | Run pairwise in TEST_LAB, combine in BLUEPRINT |
| Join strategy (inner/left/outer) | BLUEPRINT Join Designer |
| Post-join wrangling | BLUEPRINT / data analysis recipe `tier2:` |

Adding composite-key support to `IDReconciliationEngine` or the TEST_LAB UI is a scope violation. File an Enhancement Request task instead.

---

## 6. Two-Category Law for TEST_LAB (ADR-045 applied)

| Category | Where it lives | Rule |
|---|---|---|
| Pure logic | `libs/test_lab/`, `libs/id_reconciliation/`, `libs/utils/src/utils/id_patterns.py` | Zero Shiny imports. Importable from headless scripts and tests. |
| Shiny reactive wiring | `app/handlers/test_lab_handlers.py` | `@render.*`, `@reactive.Effect`, `@reactive.Calc` only. |

`test_lab_studio.py` (under `app/modules/`) is a module-level orchestrator class analogous to `WrangleStudio`. It may hold Python state but MUST NOT import `shiny.reactive` or register `@render.*` functions. Those belong in `test_lab_handlers.py`.

`libs/test_lab/` classes (`DataAnalysisRecipeBootstrapper`, `AquaSynthesizer`, `Anonymiser`, `DataReformatter`, `DataAnalysisRecipeScaffolder`, `XlsxExtractor`) must not reference Shiny types, including in `TYPE_CHECKING` blocks. There is no `TestLabSession` class in the library — `TestLabStudio` (`app/modules/test_lab_studio.py`, Tier 3) plays that per-interaction coordinator role, outside the library and outside the Two-Category Law boundary by design.

---

## 7. App features Gate: `test_lab_enabled` (ADR-071, ADR-084 §7)

TEST_LAB is a developer-app features feature gated by `test_lab_enabled`.

**Flag values:** pipeline-static=false, pipeline-exploration-simple=false, pipeline-exploration-advanced=false, standalone=false, **developer=true**, **qa=true**.

The TEST_LAB nav pill and all panel DOM nodes MUST be conditionally created:

```python
# Correct
if bootloader.is_enabled("test_lab_enabled"):
    yield ui.nav_panel("Test Lab", ...)

# Wrong — CSS-hiding an always-created element
yield ui.nav_panel("Test Lab", ..., style="display:none")
```

Code MUST NOT check `app features in ("developer", "qa")`. Standard anti-pattern prohibition from `rules_app_features_flags.md`.

---

## 8. File Layout

```
libs/utils/
  src/utils/
    id_patterns.py            # PatternSuggestion, detect_patterns, apply_pattern, suggest_regex

libs/id_reconciliation/
  pyproject.toml              # polars, utils, rapidfuzz
  README.md
  src/id_reconciliation/
    __init__.py               # public API exports
    core.py                   # IDReconciliationEngine orchestrator
    matcher.py                # exact / fuzzy / pattern matching engines
    pattern_detector.py       # thin re-export shim → utils.id_patterns
    id_transformation.py      # IdTransformation YAML persistence
    data_structures.py        # IDPair, MatchResult, IdTransformation
  tests/
    conftest.py
    test_core.py
    test_matcher.py
    test_pattern_detector.py
    test_transformation.py
    id_reconciliation_integrity_suite.py

libs/test_lab/
  pyproject.toml              # polars, numpy, openpyxl, pyyaml (id_reconciliation/ingestion permitted, rules_runtime_environment.md Tier 2 exception — not currently used)
  README.md
  scenarios/                  # named scenario YAMLs (user-created, git-ignored)
  src/test_lab/
    __init__.py
    bootstrapper.py           # DataAnalysisRecipeBootstrapper
    aqua_synthesizer.py       # AquaSynthesizer
    anonymiser.py             # Anonymiser
    reformatter.py            # DataReformatter
    scaffolder.py             # DataAnalysisRecipeScaffolder
    extractor.py               # XlsxExtractor
  tests/
    test_bootstrapper.py
    test_synthesizer.py
    test_anonymiser.py
    test_reformatter.py
    test_scaffolder.py
    test_extractor.py
```

There is no `TestLabSession` class and no `conftest.py` in `libs/test_lab/tests/` today — see §6 for the coordinator role actually in place (`TestLabStudio`, Tier 3).

`libs/test_lab/` may depend on `libs/id_reconciliation/` and `libs/ingestion/` (named exception to the Clear Lines policy, `rules_runtime_environment.md` Tier 2) but as of 2026-11-07 uses neither at runtime. MUST NOT depend on transformer, viz_factory, blueprint_arch, or connector.

---

## 9. Debug and Testing Protocol

TEST_LAB libraries follow the standard protocol (rules_verification_testing.md §1-3). Additions:

- Synthetic data test outputs go to `tmpAI/test_lab/` (agent scratch), never `tmp/test_lab/` (reserved for @verify).
- Id transformation persistence tests use system `/tmp/` for intermediate files — not project tmp directories.
- **Named scenario roundtrip test** is mandatory before TL-SYNTH-1 is marked done: save a scenario YAML, reload it, assert all fields match.
- **Bootstrapper correctness gate:** generated boilerplate MUST pass `ConfigManager.load()` without errors. Required for TL-SCAFFOLD-1 to be done.

---

## 10. Audit Checklist

Run at session end when any TEST_LAB file was modified:

```bash
# No Shiny imports in libs/
grep -rn "from shiny\|import shiny" libs/test_lab/ libs/id_reconciliation/ --include="*.py"

# No peer domain imports in libs/id_reconciliation/
grep -rn "from transformer\|from blueprint_arch\|from viz_factory\|from ingestion\|from connector" \
  libs/id_reconciliation/src/ --include="*.py"

# No ConfigManager in synthesizer
grep -rn "ConfigManager" libs/test_lab/src/ --include="*.py"

# All synthetic config files have mandatory header
grep -rL "NOT a pipeline data analysis recipe" libs/test_lab/scenarios/ 2>/dev/null

# No app features name checks in test_lab_handlers
grep -rn "app features.*developer\|app features.*qa" app/handlers/test_lab_handlers.py 2>/dev/null

# No sys.path in test files
grep -rn "sys\.path" libs/test_lab/tests/ libs/id_reconciliation/tests/ 2>/dev/null
```

All commands must return zero output. Any hit is a protocol violation — fix before ending the session.
