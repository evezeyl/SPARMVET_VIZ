Replaced by D-1163, D-1175, D-1187, D-1158, D-1185 and the page `.claude/design/spaces/TEST_LAB.md` sections 3, 6.8, 12 and 14 (CONSOL-RULES-SPLIT, D-1260, 2026-12-12). Old wording of `.claude/rules/rules_test_lab.md`, not a rule; the code of these parts exists until the retirement is built.

## Section 8: file layout (old lines 212-263 of the file)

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


## Section 7: flag values line (old lines 195-195 of the file)

**Flag values:** pipeline-static=false, pipeline-exploration-simple=false, pipeline-exploration-advanced=false, standalone=false, **developer=true**, **qa=true**.

## Section 5: what TEST_LAB handles and does not handle (old lines 163-173 of the file)

**What TEST_LAB handles:** two files, one key column each; exact match detection; pattern-based transformation suggestion (prefix/suffix removal, case normalization, delimiter extraction); fuzzy matching for remaining unmatched IDs; `IdTransformation` YAML generation.

**What TEST_LAB does NOT handle:**

| Out of scope | Belongs in |
|---|---|
| Composite join keys (`on: [col1, col2]`) | BLUEPRINT Join Designer |
| Three-way or n-way matching | Run pairwise in TEST_LAB, combine in BLUEPRINT |
| Join strategy (inner/left/outer) | BLUEPRINT Join Designer |
| Post-join wrangling | BLUEPRINT / data analysis recipe `tier2:` |


## Section 4: what the bootstrapper generates, known bugs, id cleaning injection (old lines 126-156 of the file)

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


## Section 3d: named scenarios (old lines 116-119 of the file)

### 3d. Named scenarios

Named error scenarios (`libs/test_lab/scenarios/<name>.yaml`) use root key `synthetic_data_config:` with a `scenario:` sub-key. Loaded by `AquaSynthesizer.load_scenario()` only.


## Sections 2c and 2d: pattern helper placement, public API (old lines 60-78 of the file)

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


## Section 2a: allowed dependencies (old lines 40-50 of the file)

### 2a. Allowed dependencies

```toml
[project.dependencies]
polars = ">=1.0"
utils = "*"      # Tier 1 base — package name, not path form
rapidfuzz = "*"  # fuzzy matching — token-set ratio for rearranged ID segments
```

Dev only: `pytest`, `pytest-cov`. No other runtime dependencies.


