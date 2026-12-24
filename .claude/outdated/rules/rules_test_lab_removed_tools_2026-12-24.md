> Replaced on 2026-12-24 (D-1890, with D-1887 and D-1889) by `.claude/rules/rules_test_lab.md`. The text below is the whole file as it was; it is not a rule.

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
4. (Removed 2026-12-23 with the recipe scaffolding of TEST_LAB.)
5. **NEVER import a peer domain lib inside `libs/id_reconciliation/`.** Only stdlib + polars + utils (Tier 1) + rapidfuzz. No transformer, blueprint_arch, viz_factory, ingestion, connector.
6. **NEVER persist T3-style ghost state in TEST_LAB.** Tools are stateless. Only named YAML files (id transformations, scenarios) explicitly saved by the user persist. No ghost saves, no `_autosave_*.json`.
7. **NEVER mount TEST_LAB UI without `test_lab_enabled: true`.** Positive inclusion (ADR-071) — TEST_LAB panel must not exist in the DOM unless the flag is active.
8. **NEVER use `sys.path.append/insert` in `libs/test_lab/` or `libs/id_reconciliation/` tests.** All imports resolve via `pip install -e` (ADR-011/016). Path hacking is unconditionally PROHIBITED.

---

## 1. Stateless Tool Principle (ADR-084 §1)

TEST_LAB is a **toolbox**, not a workspace with session continuity.

- Each tool (ID Reconciliation, AquaSynthesizer, Anonymisation) runs to completion and returns a downloadable artifact.
- Between runs, tools hold no state. Closing a tool panel resets it to empty state.
- **Named files only persist** — id transformation and named scenario YAMLs saved explicitly by the user.
- Unsaved results (match tables, preview rows, progress messages) are in-memory and lost on panel close or browser refresh.

**Implementation rule:** TEST_LAB handlers MUST NOT create `reactive.Value` stores that accumulate state beyond the current tool interaction. A tool's reactive graph resolves from inputs to outputs with no side effects outside the panel.

---

## 2. Library Boundary: `libs/id_reconciliation/` (ADR-084 §2)

A Tier 1 domain library — independently installable, headless, Shiny-free.

*Until D-1187's retirement is built (TL10) this part is live: the code exists. Successors: `.claude/design/spaces/TEST_LAB.md` sections 3 and 12.*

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

*Until D-1187's retirement is built (TL10) this part is live: the code exists. Successors: `.claude/design/spaces/TEST_LAB.md` sections 3 and 12.*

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

*Until D-1187's retirement is built (TL10) this part is live: the code exists. Successors: `.claude/design/spaces/TEST_LAB.md` sections 3 and 12.*

### 3d. Named scenarios

Named error scenarios (`libs/test_lab/scenarios/<name>.yaml`) use root key `synthetic_data_config:` with a `scenario:` sub-key. Loaded by `AquaSynthesizer.load_config()` only (the earlier text of this rule said `load_scenario()`; the code has `save_config`, `load_config` and a list method, `aqua_synthesizer.py:107` and following, so the rule names the real method).

Replacement: `dummy_data.yaml`, a file the user holds (D-1187): `.claude/design/spaces/TEST_LAB.md` section 12.2.

---

## 4. (Removed 2026-12-23)

TEST_LAB has no recipe scaffolding. A recipe from data files is made in BLUEPRINT: `.claude/design/spaces/TEST_LAB.md` section 12.4.

---

## 5. Single-Key Reconciliation Boundary (ADR-084 §5)

TEST_LAB's ID Reconciliation tool handles **one key column per pairwise matching run**. This is the scope boundary between TEST_LAB and BLUEPRINT.

Design (what TEST_LAB handles in one run and what belongs to BLUEPRINT): `.claude/design/spaces/TEST_LAB.md` section 6.8; a set of files with one id column per file (D-1147, D-1160). Old wording: `.claude/outdated/rules/rules_test_lab_old_design_2026-12-12.md`.

Adding composite-key support to `IDReconciliationEngine` or the TEST_LAB UI is a scope violation. File an Enhancement Request task instead.

---

## 6. Two-Category Law for TEST_LAB (ADR-045 applied)

| Category | Where it lives | Rule |
|---|---|---|
| Pure logic | `libs/test_lab/`, `libs/id_reconciliation/`, `libs/utils/src/utils/id_patterns.py` | Zero Shiny imports. Importable from headless scripts and tests. |
| Shiny reactive wiring | `app/handlers/test_lab_handlers.py` | `@render.*`, `@reactive.Effect`, `@reactive.Calc` only. |

`test_lab_studio.py` (under `app/modules/`) is a module-level orchestrator class. It may hold Python state but MUST NOT import `shiny.reactive` or register `@render.*` functions. Those belong in `test_lab_handlers.py`.

`libs/test_lab/` classes (`AquaSynthesizer`, `Anonymiser`, `XlsxExtractor`) must not reference Shiny types, including in `TYPE_CHECKING` blocks. There is no `TestLabSession` class in the library — `TestLabStudio` (`app/modules/test_lab_studio.py`, Tier 3) plays that per-interaction coordinator role, outside the library and outside the Two-Category Law boundary by design.

---

## 7. App features Gate: `test_lab_enabled` (ADR-071, ADR-084 §7)

TEST_LAB is a developer-app features feature gated by `test_lab_enabled`.

**Flag values:** the values per app features file are in `.claude/rules/rules_app_features_flags.md`; the decided state of the gate (on in the release for scientists and developers, off in web-demo and the pipeline deployments) is `.claude/design/spaces/TEST_LAB.md` section 14 (D-1158, D-1185).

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

Design: the layers, where each piece lives and the names of the new libraries: `.claude/design/spaces/TEST_LAB.md` section 3.1 and 3.2. The old layout of `libs/id_reconciliation/` and `libs/test_lab/` (retires with the cleaning assistant, D-1175, D-1187) is archived in `.claude/outdated/rules/rules_test_lab_old_design_2026-12-12.md`.

---

## 9. Debug and Testing Protocol

TEST_LAB libraries follow the standard protocol (rules_verification_testing.md §1-3). Additions:

- Synthetic data test outputs go to `tmpAI/test_lab/` (agent scratch), never `tmp/test_lab/` (reserved for @verify).
- Id transformation persistence tests use system `/tmp/` for intermediate files — not project tmp directories.
- **Named scenario roundtrip test** is mandatory before TL-SYNTH-1 is marked done: save a scenario YAML, reload it, assert all fields match. Until D-1187's retirement is built (TL10) it is still required for the live code (section 3d; `AquaSynthesizer.save_config` and `load_config` exist, and `libs/test_lab/tests/test_synthesizer.py:165-181` tests the save, load and list workflow); with TL10 it goes: the same round trip is then asked of `dummy_data.yaml` (`.claude/design/spaces/TEST_LAB.md` section 15, dummy data row).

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
