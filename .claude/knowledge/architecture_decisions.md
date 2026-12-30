# Architecture Decisions (SPARMVET_VIZ)

> **Vocabulary note (ADR-088, 2026-11-05):** in older entries below, "persona" means what is now called the **app features template** (the file in `config/ui/templates/` that switches features on or off), and "connector" or "profile" means the **deployment profile**. These entries are history and keep their original wording. "Persona" for an AI agent role (`@dasharch`, `@bioscientist`) is unchanged and is called "AI agent persona" where it could be confused.

> **Vocabulary note (ADR-091, 2026-11-07):** the final names replace those of ADR-088. Old word -> new word: persona / app features template / `SPARMVET_PERSONA` -> **app features** / `SPARMVET_APP_FEATURES` (files in `config/app_features/`, switches called flags); deployment profile / connector config / `SPARMVET_PROFILE` -> **deployment** / `SPARMVET_DEPLOYMENT`; manifest -> **data analysis recipe** / `SPARMVET_DATA_ANALYSIS_RECIPE` (folder `config/data_analysis_recipes/`, `join_manifests` -> `joins`, `recipe:` step list -> `steps:`); recipe in its other meanings -> audit steps (T3), example (gallery), id transformation (id reconciliation). Entries below keep the words of their time.

# Last Updated: 2026-04-23 (Session 3) by @dasharch
>
> all paths must be provided relative to the project root. Absolute paths or symlinks are not allowed.

## ADR-001: Decorator-Based Action Registry

> **Partly stale (2026-11-14, ADR-SYNC-1):** the rule "all registered actions MUST support a `columns` argument" no longer holds: a `polars_` action takes the Polars parameter names (ADR-100, DEC32), `modif_` and `step_` actions take one name per role, ~~`column` for one input column~~ **[corrected 2026-11-14 after review: `column` or `columns` for one input column is OPEN, see ADR-100 point 8; the code uses `column`]** (ADR-100 point 8, DEC15, DEC39); column-name aliases are removed (DEC14). The decorator registry stays.

**Status:** IMPLEMENTED
**Context:** The Transformer module required a way to execute declarative YAML-based wrangling rules without a monolithic `registry.py`.
**Decision:** Implement a **Decorator Pattern** (`@register_action`).

- **Registry Heart:** `libs/transformer/src/actions/base.py` defines the decorator and the `AVAILABLE_WRANGLING_ACTIONS` dictionary.
- **Auto-Load Strategy:** `libs/transformer/src/actions/__init__.py` imports `core` and `advanced` sub-packages to trigger the registration of all actions at system startup.
- **Benefits:** Decouples core logic from the execution engine, simplifies adding new bio-math functions, and enables automated introspection for the "In-App Help" pillar.
- **Multi-Column Support:** All registered actions MUST support a `columns` argument that accepts either a single string or a List[str].
- **Polars Implementation:** Actions must use `pl.col(columns)` to enable parallel execution across the target list.

## ADR-002: Tidy Data Contract (Long Format)

> **Partly stale (2026-11-14, ADR-SYNC-1):** `derive_categories` is removed **[from the code only; Eve has not confirmed the removal, OPEN, see ADR-100 point 7; corrected 2026-11-14 after review]** and `split_and_explode` is replaced by Polars actions (ADR-100 point 7, 2026-11-13). The tidy-data rule stays.

**Status:** ENFORCED
**Context:** Multi-species dashboards with variable gene counts (AMR) require a data format that remains stable even if species columns change.
**Decision:** All pipelines **MUST** produce Tidy (Long Format) CSV/TSV data (e.g., `Sample | Gene_Name | Result`).

- **Transformer Implementation:** Actions like `split_and_explode` and `derive_categories` are designed specifically to operate on or produce long-format Polars LazyFrames.

## ADR-003: "Thin" Shiny Frontend & Project-Agnostic Mandate

**Status:** IMPLEMENTED (April 9, 2026)
**Context:** Heavy data processing (Polars) should not slow down the UI rendering, and the system must be applicable to any project schema.
**Decision:** The Shiny App (`app/src/ui.py` and `server.py`) acts solely as an **Orchestrator**.

- **Rule:** No raw data wrangling or complex plotting logic allowed inside the `server.py` reactive blocks; all logic must be deferred to `libs/`.
- **Agnostic Mandate:** The system MUST NOT assume domain-specific column names (e.g., 'species', 'sample_id'). All UI elements and logic chains must derive their structure from manifest introspection (**ADR-004**) or Polars schema discovery (**ADR-029b**).

## ADR-004: YAML-Only Configuration & Registry Recognition

> **Partly stale (2026-11-14, ADR-SYNC-1):** "prefer the key `columns: []`" is replaced by the parameter rules of ADR-100 (DEC14, DEC15, DEC32, DEC39; `column` or `columns` for one input column is OPEN, ADR-100 point 8). YAML-only configuration and registry recognition stay.

**Status:** ENFORCED
**Context:** The "Four-Pillar Strategy" originally mentioned JSON Schema, but the current code architecture is strictly **YAML-driven**.
**Decision:** All metadata schemas, wrangling rules, and data contracts will be managed via **YAML manifests**.

- **Registry Recognition**: The system 'recognizes' novel wrangling functions via the `@register_action(name)` decorator. These functions are automatically discovered by the `DataWrangler` at runtime through the centralized Python registry.
- **Mapping**: The YAML `action` key acts as the look-up token. There is no intermediate JSON schema; the YAML is parsed directly into Python dictionaries for processing.
- **Manifest Schema:** The YAML `wrangling` block for any action should prefer the key `columns: []` to allow batch processing.

## ADR-005: Universal Wrangler Runner

- **Agnostic Logic:** `libs/transformer/tests/debug_wrangler.py` must not contain decorator-specific hardcoding.
- **Dynamic Dispatch:** It must initialize the `DataWrangler`, parse the provided `--manifest`, and apply whatever rules are defined therein to the `--data` TSV.
- **CLI Standard:** It must always support `--data`, `--manifest`, and `--output` arguments via `argparse` to ensure manual reproducibility.

## ADR-006: Asset-Driven Prototyping Strategy

**Status:** DEPRECATED (Moved to ADR-032)
**Context:** For the "Walking Skeleton" to be interactive without real Galaxy data, we required a robust synthetic data layer.
**Decision:** Use the `./assets/` layer to drive the prototype lifecycle.
**Note:** This strategy has been superseded by the "Library Autonomy" logic in ADR-032.

## ADR-007: Minimal Dataset & Manual UI Deferral

**Status:** ENFORCED
**Context:** To achieve a functional prototype by March 21st, we must reduce implementation debt.
**Decision:** Adopt a **'Minimal Dataset'** strategy and defer automated UI complexity.

- **Minimal Dataset**: We assume input TSVs follow the YAML contract perfectly for Phase A/B. Malformed data handling is moved to Phase C.
- **Manual UI Deferral**: The dashboard will initially support manual file loading and sidebar selection of synthetic assets, avoiding the immediate need for the BioBlend/Galaxy API Mode B.
- **Pillar 4 Shift**: Formal JSON Schema validation is deferred in favor of direct YAML manifest interpretation.

## ADR-008: Visualisation Library - Plotnine Primary

**Status:** ENFORCED
**Context:** Previous ADR prioritized Plotly. After re-evaluating the "Artist" pillar, Plotnine is chosen for consistency with the Tidy data logic.
**Decision:** **Plotnine** is the primary visualization engine for the Prototype.

- **Plotly Status**: Moved to **[DEFERRED]** list.
- **Implementation**: Factory functions will return `ggplot` objects. Interactivity is sacrificed for Phase 1 to ensure standard "walking skeleton" data-visual flow.

## ADR-009: Multi-Source Ingestion

> **Partly stale (2026-11-14, ADR-SYNC-1):** never accepted; `join_on` is now `on` or `left_on`/`right_on`, `is_primary_key` is now `is_entity_id` (first `is_entity_key` in ADR-100, DEC13; renamed `is_entity_id` on 2026-11-23, D-0562, and the old name is refused with the new one), and an undeclared join key is refused (ADR-102, J10).

**Status:** PROPOSED
**Context:** Multi-species dashboards require combining core analytical data (e.g., ResFinder, MLST) with metadata and other additional datasets.
**Decision:** Implement a **Multi-Source Ingestion** strategy.

- **Rule:** Additional datasets MUST share the same 'wrangling' decorator logic as core data and metadata to ensure consistency across the pipeline.
- **Rule:** Joins between datasets MUST be explicitly defined by a `join_on` key in the manifest.
- **Primary Key Rule:** The field referenced by `join_on` MUST be defined in the fields manifest with `is_primary_key: true`.
- **Implementation:** The `DataWrangler` or an Orchestrator must loop through all defined sources, apply respective wrangling rules, and perform Polars-based joins before handing off to the visualization factory.

## ADR-010: Polars as the Universal Engine

**Status:** ENFORCED
**Context:** To maintain scalability, the entire transformation chain must remain in **Polars**.
**Decision:** **Polars** is the mandatory library for all Wrangling, Ingestion, and Selection logic.

- **Legacy Rule**: No Pandas calls allowed in `libs/transformer/` or `libs/ingestion/`.
- **Hand-off Rule**: Conversion to Pandas is only permitted at the final moment inside the `viz_factory` for Plotnine compatibility.

## ADR-011: Modular Monorepo & Independent Package Management

**Status:** ENFORCED
**Context:** The project is a monorepo where each subdirectory in `libs/` and the main `app/` are designed to be independent Python packages.
**Decision:** Each library MUST maintain its own `pyproject.toml`.

- **Path Mapping:**
  - `./libs/transformer`
  - `./libs/viz_factory`
  - `./app`
  - `./libs/utils`
- **Installation Rule:** The global `.venv` at the root will install these libraries in 'editable mode' (`pip install -e ./libs/transformer`).
- **Integrity Rule:** No symlinks. Each module must define its own dependencies, ensuring that if extracted, it could function as a standalone library.
- **Dependency Rule:** Legacy requirements (`requirements.txt`, `requires.txt`) are strictly **FORBIDDEN**; the `pyproject.toml` file is the sole source of truth for module dependencies.
- **Two-Tier Model (clarified 2026-05-09):** `libs/utils/` is the **base layer** — may be imported by any domain lib, but must be declared explicitly in that lib's `pyproject.toml`. All other `libs/` are **domain layers** — zero peer-to-peer cross-lib imports permitted. `app/` and `assets/scripts/` are the **orchestration layer** — the only place that imports from multiple libs. Goal: each domain lib is usable standalone; if you want a different UI (CLI, API, Galaxy), import only the layers you need. See `rules_runtime_environment.md §4`.
- **pyproject.toml naming standard (resolved 2026-05-11):** Use the package name in dependencies — `"utils"`, not `"libs/utils"`. The path form is not a valid PEP 508 specifier and pip cannot resolve it. Four libs corrected: `blueprint_arch`, `connector`, `transformer`, `viz_factory`. Reference: `ingestion/pyproject.toml` as the canonical correct example.
- **TYPE_CHECKING guard (clarified 2026-05-11):** A domain lib may reference another domain lib's type **for static analysis only** if guarded by `if TYPE_CHECKING:`. The annotated type must never be instantiated at runtime in the domain lib — the instance is injected by the Tier 3 orchestration layer (caller). Documented in `@deps` with `consumes_typeonly:` keyword. This is NOT a violation of the Clear Lines policy.
- **Compliance status (2026-05-11):** All previously tracked violations resolved. `transformer→ingestion` was TYPE_CHECKING-only (not a runtime violation). All `"libs/utils"` pyproject entries corrected to `"utils"`.

## ADR-012: Staged Data Assembly

> **Partly stale (2026-11-14, ADR-SYNC-1):** never accepted as written; `join_on` is now `on` or `left_on`/`right_on` (ADR-102).

**Status:** PROPOSED
**Context:** Multi-source data ingestion and complex joins can lead to monolithic, hard-to-maintain code if handled within a single class.
**Decision:** Adopt a **Staged Pipeline** approach.

- **Layer 1: Atomic Cleaning (The Wrangler):** The `DataWrangler` remains atomic. Its sole responsibility is "One Input -> One Cleaned Output". It follows declarative rules for a single dataset and MUST NOT contain join logic.
- **Layer 2: Orchestrated Assembly (The Assembler):** A dedicated `DataAssembler` or Orchestrator component is responsible for coordinating multiple Wrangler instances.
- **Responsibilities of Layer 2:**
  - Looping through defined datasets in the manifest.
  - Executing Layer 1 cleaning for each.
  - Performing Polars-based joins across cleaned datasets using `join_on`.
  - Applying final cross-dataset wrangling rules (e.g., calculated fields across joined tables).
- **Benefit:** Decouples cleaning logic from assembly logic, enabling independent testing and reuse of atomic wrangling actions.

## ADR-013: Dual-Validation Manifests

> **SUPERSEDED (ADR-100, decided 2026-11-13, DEC23 and DEC24, `recipe_format_spec.md` section 2.1):** `input_fields` is now the typed list of the columns that are read (strict import); `output_fields` and `final_contract` are removed and refused; the published columns are the last tier-1 step (`polars_select` or `polars_drop`). The text below is history.

**Status:** ENFORCED
**Context:** To maintain robust data lineage between raw ingestion and final presentation, we must track schema state at two distinct points.
**Decision:** Manifests MUST explicitly define two schema states:

- **`input_fields`**: Defines the raw incoming schema (Raw/Ingestion). Used for validation before any wrangling occurs.
- **`output_fields`**: Defines the final consumed schema post-wrangling. This acts as the "Published Contract" for the Viz Factory and Orchestrator.
**Wrangling Rule:** The `wrangling` block remains the operational bridge between these two states.
- **`input_fields`** -> **`wrangling`** -> **`output_fields`**.

## ADR-014: Identity Logic for Wrangling

> **SUPERSEDED (ADR-100, decided 2026-11-13, DEC23 and DEC45; `recipe_format_spec.md` 7.3 and 7.5):** a missing `wrangling`, `wrangling: []` and a flat list are refused (check S06); an empty tier list (`tier1: []`) means "equal to the previous node"; `input_fields: {}` means every column of the file is read; `output_fields` is gone, so its identity rule is gone. The text below is history.

**Status:** ENFORCED
**Context:** Some reference datasets (e.g., APEC Virulence) should be imported "as-is" without transformations or column filtering.
**Decision:** The `DataWrangler` and Universal Runner MUST support **Identity Transformations**.

- **Rule:** If the `wrangling` block is missing or an empty list `[]`, the pipeline bypasses all atomic actions.
- **Rule:** If the `output_fields` block is missing or an empty list `[]`, the pipeline retains all columns from the `input_fields`.
- **Benefit:** Reduces manifest boilerplate for reference data and ensures the system remains robust when dealing with "straight-through" data ingestion.

- **Implementation:** Codified in [Data Engine Protocol — §4 "The Manifest Data Contract"](./.claude/rules/rules_data_engine.md) (Identity Transformations section).
- **The Contract Guard:** The `output_fields` block is a strict Polars `.select()` contract, protecting the `DataAssembler` from Column Drift.

## ADR-015: Flexible Source Resolution (Manifest-First)

**Status:** IMPLEMENTED
**Context:** Multi-source ingestion required explicit path resolution.
**Decision:** Mandatory use of `source` blocks in yaml manifests.

- **Rule:** Every dataset entry must contain a `source` dictionary with `type` and `path`.
- **Implementation:** Prototyped in `DataIngestor` and finalized via `wrangle_debug.py`.
- **Reference:** See Section 3 (Manifest Data Contract) of the [Data Engine Protocol](./.claude/rules/rules_data_engine.md).

## ADR-016: Package-First Authority (Editable Mode)

**Status:** IMPLEMENTED
**Context:** Fragmented library imports required a standard, reusable interface.
**Decision:** Core libraries are installed in **Editable Mode** to enable clean package communication.

- **Enforcement:** The **"Clear Lines" Policy** ([Runtime Environment — §4](./.claude/rules/rules_runtime_environment.md)) prohibits cross-library imports (e.g., `transformer` → `ingestion`).
- **Standard:** All execution locked to root `.venv` ([Runtime Environment — §1 & §5](./.claude/rules/rules_runtime_environment.md)).
- **Execution:** Validated via `assets/scripts/wrangle_debug.py` acting as an orchestration layer.

## ADR-018: Unified Transformer Model (Shared Registry)

> **Partly stale (2026-11-14, ADR-SYNC-1):** the example actions `strip_whitespace` and `split_column` no longer exist (ADR-100 points 6 and 7, DEC35, 2026-11-13). One shared registry stays.

**Status:** IMPLEMENTED
**Context:** The expansion from atomic cleaning (Layer 1) to multi-source assembly (Layer 2) required consistent transformation logic across both stages without code duplication.
**Decision:** The `DataWrangler` and `DataAssembler` must share the same central registry for actions.

- **Standard:** Both classes pull from `AVAILABLE_WRANGLING_ACTIONS` populated via the `@register_action` decorator.
- **Homogeneity:** Any atomic decorator (e.g., `strip_whitespace`, `split_column`) is natively available as an operation within an assembly recipe.
- **Benefit:** Simplifies library maintenance and ensures that "Wrangling" is treated as a single unified discipline across all pipeline layers.

## ADR-019: Decorator-Based Plot Component Registry

**Status:** PROPOSED
**Context:** The Viz Factory requires a modular way to build plots without a monolithic plotting script.
**Decision:** Implement a **Decorator Pattern** (`@register_plot_component`).

- **Registry Heart:** `libs/viz_factory/src/registry.py`.
- **Categories:** Components are registered by type: `geoms`, `scales`, `themes`, `facets`, and `coords`.
- **Benefits:** Allows the UI to dynamically list available "Plot Layers" for user selection.

## ADR-020: Data-Agnostic Plotting Manifest

**Status:** PROPOSED
**Context:** Plots must be reusable across different datasets (e.g., boxplots for different species).
**Decision:** Use a **Dictionary-of-Plots** where each plot contains a **List-of-Layers**.

- **Mapping Block:** Defines data-agnostic aesthetics (`x`, `y`, `fill`, `color`).
- **Layers Block:** An ordered list of dictionaries defining the plot construction.
- **Example:** A `geom_boxplot` layer is a dictionary of parameters passed to the registered function.

## ADR-021: Reactive State Management (Anchor vs. Filter)

> **SUPERSEDED (ADR-098, 2026-11-11; ADR-099 and ADR-105, decided 2026-11-11 to 2026-11-14):** the "filtered view" is replaced by Exploration (a temporary filter on the table of the stage viewed, never saved) and audit mode (recorded steps in a copy of the recipe). The original tables stay unchanged, as this entry intended. Never accepted; the text below is history.

**Status:** PROPOSED
**Context:** Users need to explore data by filtering without losing the "Master" view.
**Decision:** Implement a dual-state hand-off between the Transformer and the Viz Factory.

- **The Anchor:** The `Master Tidy Table` remains the unmodified source of truth.
- **The Filtered View:** A temporary LazyFrame created by the Transformer for exploration.
- **Reactivity:** The Viz Factory re-renders the *same* manifest against whichever state is active (Unmodified vs. Filtered).

## ADR-022: The Violet Law (Documentation Standard)

**Status:** ENFORCED
**Context:** Consistent verbal and written communication is necessary when identifying core architectural classes and files.
**Decision:** All human-facing documentation (.qmd files) and library READMEs ("Key Components" lists) MUST format component references as `ComponentName (file_name.py)`.

- **Purpose:** Decouples technical context ambiguity by enforcing a "Who and Where" standard simultaneously for readers.
- **Strict Boundary:** This format is strictly DOCUMENTATION-ONLY. It MUST NOT be used for functional class names, variables, filenames, or high-level docstrings in the actual codebase logic.
- **Reference:** Workspace Rules `rules_aesthetic.md` (The Violet Law).

## ADR-023: Statistical Transformations (Stats) Delegation

**Status:** ENFORCED
**Context:** The `stat_*` layer logic in Plotnine often mimics or operates directly on geometric layers. Creating an entirely separate complex abstract registry mechanism for `stats` components would needlessly complicate the declarative YAML manifest structure.
**Decision:** All important standard statistical transformations (Stats) MUST be implemented and registered directly within the `geoms/` directory.

- **Benefit:** Simplifies the manifest structure by injecting stats logic as parameter arguments into existing geom factories (e.g. `geom_bar` handling `stat="count"`).
- **Compliance:** This explicitly preserves the ggplot2 (R) "Grammar of Graphics" while eliminating overhead from maintaining disjointed duplicate state.

## ADR-024: Tiered Wrangling & Data Lifecycle (ADR-024 Refinement)

> **Partly stale (2026-11-14, ADR-SYNC-1):** Tier 3 is no longer a transient leaf: T1, T2 and T3 are defined alike, an ordered step list with a key, and the plot entry holds an optional `steps: {tier3: [...]}` (`home_audit_steps.md` 5a point 15, 2026-11-12; ADR-100 point 9; keys ADR-101). Not built. The banner below still holds.

> **To be amended by ADR-099 (not yet built):** audit mode adds audit stages (audit T1, audit T2) as derived, cached stages next to the original T1/T2. The original tiers and their rules are unchanged.

**Status:** IMPLEMENTED (April 10, 2026)
**Context:** Plotnine's 22-minute render time for >200k rows necessitates a data reduction strategy. Users require "instant" UI filtering without re-running heavy Layer 1/2 joins.
**Decision:** Implement a three-tier tree lifecycle and a two-tier nested wrangling structure within the `DataWrangler (data_wrangler.py)`.

### 1. The 3-Tier Tree Lifecycle

- **Tier 1 (The Trunk):** Relational Anchor. The fully assembled Tidy Table (Layer 1 + Layer 2). Persisted as `tmp/session_anchor.parquet`.
- **Tier 2 (The Branch):** Plot-Specific Anchor. A filtered, summarized, or reshaped branch optimized for a functional group of plots. Persisted as `tmp/branch_*.parquet`.
- **Tier 3 (The Leaf):** Interactive UI View. Transient LazyFrames derived from Tier 1 or Tier 2 via Predicate Pushdown.

### 2. Nested Wrangling Structure (YAML)

All `wrangling` blocks in YAML manifests MUST use nested tier keys to separate logic:

- **`tier1` (Tidy/Relational):** Logic applied to wide data (Join, Clean, Rename, Filter). This produces the "Filterable Trunk".
- **`tier2` (Plot-Prep):** Visual-specific transformations (Unpivot/Long-format, Summarize, Aggregate).

**Identity Logic (Missing Keys):**

- If a manifest is missing `tier2`, it is treated as an **Identity Transformation** for that tier (Tier 1 output is passed through unchanged).
- The `DataWrangler` uses `_resolve_tier()` to extract the correct sequence, ensuring structural homogeneity.
- **Enforcement (LEGACY-FLAT-WRANGLING-1, Phase 34, 2026-05-22):** Flat list `wrangling: [...]` is now **rejected** by `_resolve_tier()` with a `ManifestError`. All manifests must use the tiered structure. Two legacy manifests were migrated (`demo_abromics.yaml`, `1_Abromics_general_pipeline.yaml`). Test coverage added: `libs/transformer/tests/test_data_wrangler.py`.

## ADR-025: The Gallery & Recipe Pattern (Visual Cookbook)

**Status:** PROPOSED --- Target: Next Session
**Context:** Users without deep ggplot2 knowledge need a way to discover, understand, and adapt plot manifests for their own AMR datasets. Static documentation is insufficient --- examples must be executable and inspectable.
**Decision:** Implement a **Visual Gallery** where each registered VizFactory component is documented as a 3-part **Recipe**:

1. **Representative Data Header** --- A TSV snippet (first N rows) showing the expected data shape.
2. **YAML Manifest** --- The exact manifest used to produce the plot (copy-paste ready).
3. **Resulting Image** --- The rendered plot PNG.

**Implementation Rules:**

- **Gallery Flag**: The `bulk_debug_viz_factory_layers.py` runner SHALL support a `--gallery` flag. When set, it writes a `gallery_report.md` to the output dir containing all three recipe parts per component.
- **Premiere Example**: The Triple-Source Integration (Metadata/Phenotypes/Genotypes) plots from Phase 9 serve as the premier end-to-end gallery entry, demonstrating real AMR data.
- **Data Safety**: Gallery data headers are generated from test TSV files only. Real patient data MUST NOT appear in gallery output.
- **Documentation Target**: `docs/appendix/viz_factory_rationale.qmd` hosts the User-as-Artist philosophy linking to the gallery.

**Benefit:** Enables a self-service "copy, modify, render" workflow for end users, directly supporting the SPARMVET_VIZ mission of accessible AMR data visualisation.

**Low-Level Coding Design Note:** This pattern is explicitly designed to support **Low-Level Coding** --- a practice where domain scientists (veterinary epidemiologists, microbiologists) interact with the system at the YAML abstraction layer rather than the Python layer. The YAML manifest *is* the code. A user who can edit a text file can produce a custom AMR visualisation. The Gallery provides the examples needed to make this self-teaching.

## ADR-026: Reactive State, Persona Logic & Reporting

> **Partly stale (2026-11-14, ADR-SYNC-1):** "sidebar filters modify the Leaf view" is replaced by Exploration (the table of the stage viewed only) and audit mode (ADR-098, ADR-099, ADR-105). The persona wording is history (ADR-091).

**Status:** ENFORCED (April 7, 2026)
**Context:** Decoupling production rigidity from developer flexibility while maintaining sub-5s responsiveness for 200k+ rows.
**Decision:**

- **Persona Isolation**: Use `config/ui/templates/ui_persona_template.yaml` to toggle feature visibility (e.g., masking 'Developer Mode', 'Interactability', 'Gallery'). UI Personas MUST ONLY control functional masking and rendering, NOT system paths.
- **The Identity Rule**: Tier 3 (Leaf) is initialized as an identity of Tier 2 (Branch). Sidebar filters modify the Leaf view via Predicate Pushdown ONLY.
- **Immutable Audit**: "No Trace, No Export" rule. Manual exclusions require a mandatory 'User Note'.
- **Persistence**: YAML is the authoritative format for all saved 'Recipes' to ensure human-readability and Git compatibility.

## ADR-027: Multi-Module UI Orchestration & Aesthetics

**Status:** PROPOSED (April 8, 2026)
**Context:** Need a scalable UI supporting different Personas (User/Developer) while adhering to the "Thin Frontend" rule.
**Decision:** Implement a 5-module UI stack where the frontend acts strictly as an **Orchestrator**.

- **Module Integration:**
  - **DataConnector**: Ingests via `libs/ingestion`.
  - **WrangleStudio**: Chains decorators from `libs/transformer`.
  - **VizViewer**: Renders side-by-side Tier 2/3 plots via `libs/viz_factory`.
  - **AuditEngine**: Immutable logging and "Recipe Pre-filling" logic.
  - **GalleryViewer**: Browser for `assets/gallery_data/`.
- **Aesthetic Constraints:** - **Sidebars**: Light Grey (#f8f9fa).
  - **Tooltips/Help**: Light Yellow (#fff9c4) or Light Green (#e8f5e9).
  - **Prohibition**: No "Deep Violet" themes in the UI (Documentation only).

## ADR-028: Gallery Content & Logic Separation

**Status:** PROPOSED (April 8, 2026)
**Context:** Need an expandable gallery with proper attribution and licensing.
**Decision:** Separate logic from data assets.

- **Logic Layer:** `libs/viz_gallery` (Standalone Python package).
- **Content Layer:** `assets/gallery_data/`.
- **Mandatory Assets:** Each example folder MUST contain: `example_data.tsv`, `recipe_manifest.yaml`, `preview_plot.png`, `LICENSE.md`, and `README.md` (for author credits).

### ADR 029a: Dashboard Theater & Panel Layout Specs

**Status:** SUPERSEDED by ADR-043 (2026-04-30). Historical reference only.
> State variables `ref_tier_switch`, `view_toggle`, and `is_comparison` described below were removed in Phase 21-A/C. The `is_triple` / `theater_state` flag system was replaced. See ADR-043 for the current Unified Home Theater model.

**Original status:** PROPOSED (April 8, 2026)
**Context:** Need a high-density, interactive workspace for data exploration with specific "Theater" states.
**Decision:** Implement a Three-Column Shell with a multi-state Central Theater.
Implement a manifest-driven UI that discovers its own structure at runtime.

- **Dynamic Tab Discovery:** The `VizViewer (viz_factory.py)` MUST scan the active YAML manifest for all defined plot IDs and programmatically generate a corresponding tab for each.
- **Automatic Column Discovery:** The UI MUST introspect the incoming Polars LazyFrame (Tier 1/2) to identify all available columns.

- **Navigation Panel (Left):**  - Nested hierarchy: `Group (e.g., QC)` > `Plot Selection`. - Must include a `Global Export` toggle and a `Persona Selector`. It must be possible to deactivate Persona selector by UI configuration file `config/ui/<template_persona>_template.yaml`)

- **Central Theater (Center):** Vertical Layout: Top 60% Plot / Bottom 40% Data Table (adjustable). Maximize/Minimize controls for each component.
- **Comparison Theater (APPROVED — Phase 12-A):** Optional dual-column layout activated by a `comparison_mode` toggle. Gated by `comparison_mode_enabled` in `config/ui/<persona>_template.yaml`.

  **Left Column — Reference Sandbox (`#f8f9fa` recessed):**
  - `plot_reference`: Tier 2 reference plot — **immutable**, never affected by user filters.
  - `ref_tier_switch` toggle: `Tier 1 (wide)` ↔ `Tier 2 (viz-transformed)` — affects reference table only.
  - `table_reference`: Read-only exploration table. User may filter/column-pick for visual inspection (e.g., "which samples are from France, 2002?") but NO writes are persisted. Label: `"⚠️ Inspection only — changes here are not saved"`.

  **Right Column — Active Pane (theater white `#ffffff`):**
  - `plot_leaf`: Tier 3 plot, recalculated only on explicit **▶ Apply** click.
  - `view_toggle`: `Wide (Tier 1)` ↔ `Long/Aggregated (Tier 3')` — switches the interactive table view; hints at filter stage.
  - `table_leaf`: Wide-format Tier 1 data with column picker and interactive row filters.
  - **▶ Apply Button**: Explicit trigger for `tier3_leaf()` recalculation. Prevents constant UI re-rendering on large datasets.

  **Position-Aware Recipe Pipeline (The Core Rule):**
  Tier 3 = Tier 1 fork with Tier 2 steps pre-filled in the right Audit Panel.
  The **position** of each step relative to inherited Tier 2 nodes determines its transform stage:
  - Steps placed **ABOVE** Tier 2 nodes → applied to wide Tier 1 data (pre-transform filtering).
  - Steps placed **BELOW** Tier 2 nodes → applied after viz transforms (post-transform selection).
  - Removing an inherited Tier 2 step triggers a `ui.modal` warning: "This may break the plot render."

- **Right Sidebar (Audit Stack):** Logic Color-Coding differentiates Inherited Tier 2 steps (Light violet background `#f3e5f5`) from User-added Tier 3 steps (Light Yellow background `#fffde7`). User steps must include a mandatory comment field. Each step has a trash icon (Remove). Removing Tier 2 steps requires warning + confirmation. Restore button (**Reset Sync**) is blue (`#0d6efd`) and resets Tier 3 state to match Tier 2. Centered header alignment is mandatory for all sidebar categories.

## ADR-029b: Dynamic Discovery & Interaction Logic

**Status:** PROPOSED (April 8, 2026)
**Decision:** Implement manifest-driven discovery and standardized interactivity.

- **Dynamic Tabs:** `VizViewer` MUST programmatically generate tabs by scanning plot IDs in the active YAML manifest. It must be possible to specify plot tittle and subtitle in The active YAML manifest (but optional).
- **Auto-Discovery:** UI MUST introspect the Polars schema to identify all columns; all columns (except Primary Keys) must be hideable via a picker and include top-level filter boxes.
- **Persistence:** Sidebars are open by default but must be collapsible to allow 100% theater width.

## ADR-029c: Interaction & Visibility Logic

**Status:** PROPOSED (April 8, 2026)
**Decision:** Standardize how users hide/show data and outliers.

- **Table Interactivity:** - Every column (except the Primary Key) must be "Hideable" via a column-picker. Affect the Tier 3 (Leaf) view.
  - Search/Filter boxes at the top of every column directly affect the Tier 3 (Leaf) view.
- **Sidebar Persistence:** Sidebars must be "Collapsible" (Open by default on Desktop) to allow the Theater to occupy 100% of the width during visualization.

## ADR-030: Manifest & External Data Ingestion

**Status:** PROPOSED (April 8, 2026)
**Decision:** Expand `DataConnector (ingestor.py)` to handle custom user inputs beyond standard pipelines.

- **Manifest Upload:** Support uploading predefined YAML manifests to override default pipeline logic.
- **External Data Joins:** Allow adding "Additional Data" files. The UI MUST provide a joining helper that uses `libs/transformer` relational logic to verify Primary Key matching before merging. (eg.can reuse parts of scripts in .assets/scripts)

## ADR-031: Data Tier, Session Persistence & Path Authority

> **Partly stale (2026-11-14, ADR-SYNC-1):** Location 5 no longer receives cloned recipes (the Gallery clone was removed, ADR-093, 2026-11-08). The `decision_hash` that later ADRs attach to this entry is retired in the design (ADR-101, 2026-11-12; D-0025) and no longer in the code (checked 2026-12-29: no hit in `libs`, `app`, `assets`, `scripts`, tests; DECISION-HASH-REMOVE-1 is closed).
> **DEPRECATED (ADR-101, 2026-11-12; D-0025, D-0345; marker added 2026-11-26):** `decision_hash` / `sparmvet_decision_hash`. Use the key of the stored table (`tier1_key`, `tier2_key`, the plot's tier-3 key; `libs/utils/src/utils/table_keys.py`). **Removal task:** DECISION-HASH-REMOVE-1 (closed, `.claude/tasks/tasks_archive_2026_12.md`).

**Status:** IMPLEMENTED (April 9, 2026)
**Context:** Need a configurable, reliable way to handle session recovery and multi-location data storage.
**Decision:** Implement a **Path Authority Strategy** strictly managed via `config/connectors/`.

- **Connector Authority Rule:** System connection paths (Locations 1-5), Script Agency paths, and Runtime Environments MUST be defined in dedicated connector configurations (e.g., `config/connectors/local/local_connector.yaml`), entirely decoupled from UI logic.
- **Location 1 (Raw/Ingestion):** Path to raw external data assets.
- **Location 2 (Manifests):** Path to pipeline definitions.
- **Location 3 (Tiers 1 & 2):** Curated Parquet Anchors & Views (`session_anchor.parquet`).
- **Location 4 (User & Tiers 3):** User-accessible directory for session states, active UI leaf interaction, and ghost saves.
- **Location 5 (Gallery):** Assets gallery for cloned/submitted recipes (`assets/gallery_data/`).

## ADR-032: Library Autonomy & Script Internalization

**Status:** IMPLEMENTED (April 9, 2026) — scope clarified 2026-04-24
**Decision:** All core utility scripts (Synthetic Data Generation, Excel Parsing) MUST reside within their respective library `src/` directories to ensure package self-sufficiency (**ADR-011**).

- **Migration**: Deprecated `assets/scripts/` in favor of library-internal modules (e.g., `generator_utils.aqua_synthesizer`).
- **Discovery**: The UI consumes these scripts via `bootloader.get_script_path()`, ensuring path autonomy.
- **Rule**: Deletion of the `assets/scripts/` directory is mandatory once migration is verified to prevent logic fragmentation.

**Scope clarification (2026-04-24):** The deletion mandate applies only to scripts that duplicated library-internal logic during early prototyping. `assets/scripts/` is **not deprecated** as a location — it is the designated home for **user-facing workspace helper scripts** (manifest creation, manifest validation, data verification, deployment debugging). These are not library functions and must not be moved into `libs/`. Library-internal test/debug runners belong inside their respective `libs/` packages. Cross-library dev utilities with no clear library owner may go in `libs/utils/`.

## ADR-033: Educational Gallery & Structured Metadata

**Status:** IMPLEMENTED (April 18, 2026)
**Context:** Users need more than just technical recipes; they need context on *how* and *why* to use specific visualizations.
**Decision:** Implement an "Educational Gallery" extension that pairs technical manifests with structured markdown metadata.

- **Split-Pane Viewer:** The Gallery Browser MUST utilize a 50/50 split layout.
  - **Left Pane (Technical):** Displays the plot, Tier 1/2 data samples, and the raw YAML recipe.
  - **Right Pane (Educational):** Displays a nicely formatted (shiny::markdown) description derived from an associated `.md` file.
- **Mandatory Metadata Template:** Every submission to the public gallery MUST include a description file with the following mandatory sections:
  1. **Suitability:** When most suited for use.
  2. **Data Schema (Tier 1):** Required data types (categorical vs numeric).
  3. **Transformation Logic (Tier 2):** Description of essential reshapes.
  4. **Interpretations:** Assumptions, known limitations, and comments.
- **Governance:** High-density analysis "Theaters" focus on discovery, while the Gallery focuses on "Visual Literacy."
- **Visual Polish**: Centering of the Guidance pane content using `mx-auto` and `text-center` is required for all recipes.

## ADR-034: Unified Diagnostic Layer & Aesthetic Error Handling

**Status:** IMPLEMENTED (April 10, 2026)
**Context:** Silent failures in large Polars pipelines lead to user frustration and "Black Box" analytical profiles.
**Decision:** Implement a system-wide diagnostic layer that traps common failures and suggests human-readable fixes.

- **The SPARMVET_Error Pattern**: Implement a central `SPARMVET_Error` class in `libs/utils`. Libraries (Ingestion, Transformer, VizFactory) MUST raise specific subclasses containing a `tip` attribute.
- **Visual Feedback**: The UI catches these errors and renders them inside a **Soft Note Modal** (`#fff9c4`).
- **Heuristic Suggestions**: When a 'Missing Column' error occurs, the Transformer must use string similarity (e.g. Levenshtein) to suggest the closest match from the existing schema to help catch typos immediately.
- **Fail-Fast Viz**: The VizFactory must pre-validate manifest aesthetics against the incoming dataset columns before attempting (ggplot) plotnine construction to prevent crashing the render reactive.

## ADR-035: Gallery Taxonomy & Visual Discovery System

> **Note (2026-11-14, ADR-SYNC-1):** `rules_data_engine.md` section 5 and several docs cite "ADR-035" for the Polars parity mandate. That citation is wrong: this ADR is the gallery taxonomy. See ADR-106. **Partly stale:** the taxonomy now lives in `taxonomy` on the plot entry, five axes, `geom` derived, the tag strip generated (ADR-100 point 9; DEC21, DEC47, DEC48, 2026-11-13), not in `recipe_meta.md`.

**Status:** IMPLEMENTED (April 18, 2026)
**Context:**  As the Gallery grows, users require a structured way to discover recipes beyond simple folder browsing. ADR-033 established the split-pane view, but not the classification of plots.
**Decision:**  Implement a formal taxonomy based on "Families" and "Difficulty":

- **Families**: Distribution, Correlation, Comparison, Ranking, Evolution, Part-to-Whole.
- **Difficulty**: [Simple], [Intermediate], [Advanced].
- **Data Pattern**: Explicit labeling of numeric and categorical dimensions.
- **Metadata Integration**: These fields are mandatory in `recipe_meta.md` and drive the real-time UI filtering.
**Aesthetic Constraint**: Taxonomy sidebar headers must be bold, underlined, and scaled (1.2rem) for hierarchical clarity.

## ADR-036: Persistent UI Integrity (ID Sanitation Pivot)

> **Note (2026-11-14, ADR-SYNC-1):** `rules_viz_factory.md` section 1, ADR-083 and several docs cite "ADR-036" for the plotnine "Artist Parity Mandate". That citation is wrong: this ADR is the ID sanitation pivot and is CURRENT. The parity rule is replaced by ADR-106 (V9).

**Status:** IMPLEMENTED (April 18, 2026)
**Context:** Switching between heavy-state modules (e.g., Wrangle Studio vs. Theater) can lead to 'ghost' elements (stale headers or metrics) if the DOM is not forcefully cleared by the reactive engine.
**Decision:** Implement a **Dynamic ID Pivot** for main orchestration containers.

- **Rule**: The ID of the primary `navset_card_tab` MUST be derived from the active sidebar selection (e.g., `id=f"central_theater_tabs_{sidebar_name}"`).
- **Effect**: This forces Shiny to treat each module's theater as a distinct DOM entity, ensuring all previous module artifacts are flushed upon context switch.

## ADR-037: Gallery Taxonomy & Indexing — Pivot-Index Strategy (April 19, 2026)

**Status:** IMPLEMENTED (April 19, 2026). Written 2026-11-07 (issue evezeyl/SPARMVET_VIZ#29 follow-up,
finding F-21 of `.claude/tasks/uml_findings.md`): the decision was made and cited by number across 4
files on 2026-04-19, but no `## ADR-037` heading was ever added here — this entry reconstructs it
from the rule text, the task log and the code it has governed since, which all agree.

**Context:** As the Gallery grows, scanning the filesystem or parsing YAML on every filter change does
not scale, and the Gallery is required to be a static reference browser with no runtime computation
(`rules_ui_dashboard.md` section 5, Gallery Isolation Boundary TBD-03).

**Decision:** The Gallery UI MUST NOT perform direct filesystem scans or YAML parsing for filtering.

- Filtering relies exclusively on a pre-computed `gallery_index.json` (the Pivot-Index).
- The UI performs set-intersections against the pivot IDs for zero-latency responses.
- The index is maintained by `libs/viz_gallery/assets/refresh_gallery.py` (`GalleryIndexer`,
  integrated in `GalleryManager`), which also runs the Scientific Triplet integrity audit.
- Taxonomy fields (Family, Pattern, Difficulty, and the rest of the 6-axis taxonomy of ADR-063)
  live in each bundle's `info:` block and are what the index is built from.

> **Note (2026-11-14, ADR-SYNC-1):** the last point is stale: the taxonomy is the `taxonomy` key on the plot entry, five axes, `geom` derived (ADR-100 point 9, DEC21, DEC47, 2026-11-13). The Pivot-Index rule stays.

## ADR-038: Contextual Sidebar Masking (Focus Mode)

**Status:** PROPOSED (April 19, 2026)
**Context:** Global UI controls (Project Loader, Session management) clutter the interface during specialized tasks like Gallery browsing where those controls are redundant.

- **Decision**: Implement a **Focus Mode** pattern via server-side reactive reification.
- **Reactive Masking**: Global Sidebar tools (Project Navigator, Filters, Session) are moved from a static `ui.py` definition to a reactive `@render.ui` in `server.py`.
- **Benefit**: This physically removes the headers and accordion panels from the DOM when the "Gallery" tab is active, ensuring zero visual clutter.
- **Natural Interface**: The UI is reconfigured to provide a persistent Global Navigation header (Home/Gallery) while task-specific tools exist as transient reactive overlays.

## ADR-039: The Blueprint Architect Workflow & TubeMap

> **Partly superseded by ADR-109 (2026-12-17):** the right sidebar as the "Active Blueprint Stack", the stacked live preview (plot over data) and the Mermaid/SVG map are replaced (forms in the right panel; tabs Table, Plot, Recipe text; the shared lineage map as a foldable block of the centre, D-1385). The map-first idea and the focus by a click stand.

**Status:** PROPOSED (April 19, 2026)
**Context:** Manifest-driven development requires a "multiscale" environment—switching between project-wide lineage (Macro) and component-level transformations (Micro). Fragmented UI tabs prevent a cohesive "Design → Verify" loop.
**Decision:** Implement the **Blueprint Architect** as a Tri-Pane "Flight Deck" with a DAG-driven project context.

- **The TubeMap Navigation (Map-First):** The central theater features a top-aligned, collapsible **Interactive Map** (Mermaid/SVG). This graph visualizes the entire manifest lineage (Tier 1 → Tier 2 → Assembly → Plot).
- **Contextual Focus:** Clicking a node (station) in the map dynamically focuses the entire UI on that component's state.
- **The Architectural Stack (Right Sidebar):** The Right Sidebar is reconfigured as the **Active Blueprint Stack**. It displays the atomic logic steps (Wrangling) for the station currently selected in the Map.
- **Stacked Live Preview (The Live Viewer):** The primary theater panel displays a **Vertical Stack** (Plot over Data Table). This provides a single-view verification of how logic changes affect the visual and data outcomes simultaneously.
- **Branching & Forking:** The Map View enables "Visual Forking"—selecting a node and initiating a new branch directly in the DAG, producing corresponding YAML additions to the manifest.

**Benefit:** Creates a unified development environment that minimizes context switching and provides immediate visual feedback on architectural changes.

## ADR-041: Unified Manifest Standard (Keyed-Schema & Ordered-Logic)

> **Partly stale (2026-11-14, ADR-SYNC-1):** point 1 names `output_fields`, which is removed (ADR-100 point 5, DEC23). Points 1 (for `input_fields`) to 3 are confirmed by DEC08 (2026-11-13).

**Status:** ENFORCED (April 20, 2026)
**Context:** Ambiguity between List-of-Dicts and Dictionary formats for manifest components led to inconsistent structural integrity and potential backend performance penalties.
**Decision:** Standardize on a hybrid model that respects the functional requirements of each manifest layer:

1. **Field Definitions (`input_fields`, `output_fields`):**
   - **Format:** Mandatory **Rich Dictionary** (`slug: {original_name, type, label}`).
   - **Rationale:** High-performance $O(1)$ lookup is essential for Ingestion and Column Mapping. Dictionary format aligns natively with Polars `.schema()`.
   - **Constraint:** Key names (slugs) must be unique within the manifest context.

2. **Wrangling Blocks (`tier1`, `tier2`):**
   - **Format:** Mandatory **Sequential List** of action dictionaries.
   - **Rationale:** Order of operations is foundational to data pipelining. Actions must be processed deterministically in the user-defined sequence.

3. **Fragment Packaging:**
   - **Standard:** Included YAML fragments (`!include`) MUST be "Flat". Redundant top-level anchoring keys (e.g., repeating `input_fields:` inside the included file) are strictly prohibited.
   - **Rationale:** Supports the `ConfigManager` auto-unnesting logic and prevents deep-key nesting in memory.

**Benefit:** Resolves the architectural disconnect between the UI contract viewer and the Backend data engines, ensuring both high performance and high integrity.

---

## ADR-040: Bidirectional Lineage Navigation & Blueprint Interface Fields

> **Partly superseded by ADR-109 (2026-12-17):** core concepts 1 (two TubeMap levels), 2 (the 3-column contract viewer) and 4 (`pre_plot_wrangling`) are replaced by one map and the tree, generated forms, and a plot's own tier 3 (D-0063, D-0306). Concept 3 (the two-way workflow) is not marked.

> **Partly stale (2026-11-14, ADR-SYNC-1):** the right column shows `output_fields` and `final_contract`, both removed (ADR-100 point 5, DEC23, 2026-11-13); the published columns are the last tier-1 step. `mutate` and `pre_plot_wrangling` are old names (ADR-100 point 6).

**Status:** PARTIALLY IMPLEMENTED (April 20, 2026 — Phases 18-A through 18-D, 18-B-fixes, 18-C, 18-F complete; 18-E pending)
**Context:** Phase 18 work on the Blueprint Architect Interface (Fields) tab revealed that a flat "view one component's fields" model cannot represent the real manifest topology: multi-ingredient assemblies (many Tier 1 → one Tier 2), per-plot wrangling steps, and branching outputs. More importantly, the most natural scientific workflow is **reverse lineage** — starting from a desired plot output and tracing backwards to find where a missing field must be added or computed.

**Decision:** Extend the Blueprint Architect with a **Bidirectional Lineage Rail** and a **3-column contract viewer** replacing the current flat Interface (Fields) tab.

### Core Concepts

**1. Two TubeMap levels (tabs within the existing accordion):** [Superseded by ADR-109]

- **Tab A — Project Overview (existing):** Full project DAG showing all Tier 1 datasets, assemblies, and plots. Provides macro context.
- **Tab B — Component Lineage Rail (new):** When a node is selected in Tab A, this renders only the linear chain for that node — from raw source to the terminal plot, showing the exact path that data travels. If the project branches (one assembly → N plots), the Rail shows one branch at a time, with a branch selector.

**2. 3-column Interface panel (replaces flat tab-3 Fields):** [Superseded by ADR-109]
When any node on the Lineage Rail is selected:

- **Left — Upstream Contract:** Fields arriving at this node. For Tier 1 wrangling: input_fields. For assembly: one collapsible accordion per ingredient showing each dataset's output_fields. For a plot: the parent assembly's final_contract.
- **Center — Active Component:** The component's own definition (wrangling recipe, plot spec, or field schema). Editable. The logic stack / raw YAML lives here.
- **Right — Downstream Contract:** Fields leaving this node. For Tier 1 wrangling: output_fields. For assembly: final_contract. For a plot: "Plot terminal — no output schema."

**3. Bidirectional workflow:**

- **Forward (build):** Source → wrangle → assemble → plot. Select a component, see what comes in, edit the recipe, see what goes out.
- **Reverse (design):** Start at a plot node. The left panel shows what fields are available from the assembly. If a needed field is missing, click backwards along the Rail to the assembly → then to the relevant Tier 1 wrangling → add the `mutate` step there → the field propagates forward. The Rail makes the gap immediately visible.

**4. Per-plot wrangling (new manifest concept):** [Superseded by ADR-109]
Some plots require dataset-specific transformations after the assembly (wide/long format pivots, aggregations, filters). These are represented as an optional `pre_plot_wrangling` key in the plot block:

```yaml
plots:
  mlst_bar:
    target_dataset: MLST_with_metadata
    pre_plot_wrangling: !include 'plots/mlst_bar_wrangling.yaml'  # optional
    spec: !include 'plots/mlst_bar.yaml'
```

This keeps plot-specific transformations explicit and traceable. In the Lineage Rail, this appears as an intermediate node between the assembly output and the plot spec. If absent, the slot shows an "➕ Add plot wrangling" affordance.

**5. Assembly branching representation:**
When an assembly recipe joins N ingredients, the Upstream Contract panel shows an accordion — one section per ingredient — each displaying that dataset's output_fields. This is honest: there is no single unified input schema; the inputs are the individual outputs of N Tier 1 pipelines. The final_contract represents the merged, curated output that all downstream plots consume.

### Technical Foundation (IMPLEMENTED as of 2026-04-20)

#### Module-level helpers in `server.py`

| Helper | Key | Value | Purpose |
| :--- | :--- | :--- | :--- |
| `_build_sibling_map(manifest_path_str)` | `rel_path` (str) | `{role, schema_id, schema_type, siblings, ingredients}` | File-path index. Assembly wrangling files get `role="assembly"`. Only file-path strings registered as keys (inline dicts are unhashable). |
| `_build_schema_registry(manifest_path_str, includes_map)` | `schema_id` (str) | `{schema_type, input_fields, wrangling, output_fields, recipe, ingredients, target_dataset, group_id, source, info}` | Schema-ID index capturing both `!include` rel-paths (str) and inline YAML content (`{"inline": val}`). |
| `_build_lineage_chain(selected_rel, ctx_map)` | — | `list[{rel, schema_id, role, label, is_active}]` | Walks backward then forward from selected node to produce an ordered chain for the Rail. |
| `_load_fields_file(abs_path)` | — | `list` | Reads field files; unwraps ADR-014 single-key wrapper if present. |
| `_slot(block, key)` | — | `str \| {"inline": val} \| None` | Distinguishes `!include` marker, inline content, and absent/empty. |

#### Reactive values in `server.py`

- `_includes_map: reactive.Value` — `{rel_path: abs_path_str}` for all `!include` files in active manifest.
- `_component_ctx_map: reactive.Value` — `{rel_path: {...}}` built by `_build_sibling_map` on manifest selection.
- `_schema_registry: reactive.Value` — `{schema_id: {...}}` built by `_build_schema_registry` on manifest selection.

#### Reactive state in `WrangleStudio.__init__`

```python
self.active_component_info  = reactive.Value({})   # {role, schema_id, schema_type, ingredients, wrangling}
self.active_upstream        = reactive.Value([])    # [] | list[fields] | list[{id, fields}] (assembly)
self.active_downstream      = reactive.Value([])    # [] | list[fields]
self.active_lineage_chain   = reactive.Value([])    # ordered Rail nodes
self.active_manifest_path   = reactive.Value("")    # master manifest path — set on every import
self.active_viz_id          = reactive.Value(None)  # plot schema_id — set only when role=="plot_spec"
```

#### Role dispatch in `_handle_manifest_import` Mode A

| `role` | `active_upstream` | `active_downstream` |
| :--- | :--- | :--- |
| `input_fields` | `[]` | fields from file |
| `output_fields` | fields from file | `[]` |
| `wrangling` | sibling `input_fields` file | sibling `output_fields` file |
| `assembly` | per-ingredient accordion (schema_id → output_fields via ctx_map) | assembly `output_fields` |
| `plot_spec` | parent `output_fields` resolved via `target_dataset` — searches assembly first, then data_schemas | `[]` (terminal) |

**Key constraint on `plot_spec` upstream resolution:** `target_dataset` in plot spec files typically names a **data schema** (e.g. `"FastP"`), not an assembly. The lookup in `_handle_manifest_import` tries three passes: (1) assembly `output_fields`, (2) any `output_fields` for matching `schema_id`, (3) `input_fields` fallback.

#### Lineage Rail UI (`lineage_rail_ui` output)

Renders a `<button>` per chain node with role icon, label, role tag. Active node: bold border + filled background. JS `onclick` sets a hidden `<input id="lineage_node_rel">` and dispatches a `change` event → `handle_lineage_node_click` effect → `ui.update_select` + `ui.js_eval` to click `btn_import_manifest` programmatically. TubeMap node clicks (`_sync_selector_from_node_click`) use the same JS pattern.

#### Sidebar display labels

`_update_dataset_pipelines` builds display labels as `"{schema_id} — {role}"` (from `_component_ctx_map`) instead of raw filenames. Fallback to `abs_path.name` when the rel_path is not in the sibling map.

#### Live View plot preview

`architect_active_plot` uses `ConfigManager(active_manifest_path.get()).raw_config` for the full resolved manifest config, not `yaml.safe_load(active_raw_yaml)` (which is the component file fragment). `active_viz_id` is set to `schema_id` when a `plot_spec` is loaded.

### Implementation Phases

- **Phase 18-A:** ✅ Field materialization, context map, role-aware loading, normalize button, `_build_sibling_map`, `_build_schema_registry`. *(COMPLETED 2026-04-20)*
- **Phase 18-B:** ✅ `_build_lineage_chain`, Rail UI rendering, chain populated on component load, Rail click → full component load via `ui.js_eval`. *(COMPLETED 2026-04-20)*
- **Phase 18-B-fixes:** ✅ Sidebar labels, plot_spec upstream resolution, Live View wiring, TubeMap click wiring. *(COMPLETED 2026-04-20 Session 2)*
- **Phase 18-C:** ✅ 3-column panel with `lineage_rail_ui`, upstream/component/downstream cards, dynamic headers. *(COMPLETED 2026-04-20)*
- **Phase 18-D:** ✅ `pre_plot_wrangling` support — optional key in plot block; Rail node between assembly and plot. *(COMPLETED 2026-04-20)*
- **Phase 18-E:** Reverse navigation — Field Gap Analysis tool. *(PENDING)*
- **Phase 18-F:** ✅ Full clickable TubeMap driving Rail navigation. *(COMPLETED 2026-04-20)*
  - `BlueprintMapper.generate_mermaid()`: plot nodes (in subgraphs) now tracked in `_clickable` and get `click` directives — they were previously missed.
  - `_sync_selector_from_node_click`: TubeMap node ID (`safe_schema_id`) resolved to best `rel_path` via `_component_ctx_map`, using role priority (assembly > wrangling > plot_spec > plot_wrangling > output_fields > input_fields). Previously tried to use schema_id directly as selector value → nothing loaded.
- **Phase 18-G:** ✅ Full inline manifest reactivity + Assembly Live Data + TubeMap zoom/pan. *(COMPLETED 2026-04-20 Session 5)*
  - See ADR-040-G below.

### Phase 18-G Detail (Session 5, 2026-04-20)

#### Bug: Join node "unable to find column 'category'" error

**Root cause:** `processed_data_surgical` in `wrangle_studio.py` called `apply_logic(lf)` unconditionally on the materialized parquet. For an `assembly` node, the parquet IS the final assembled output; re-running the assembly recipe (which starts with `filter_eq column: category` on the pre-unpivot data) against the already-assembled columns caused the column-not-found error.

**Fix:** `processed_data_surgical` now only calls `apply_logic` when `active_component_info.role` ∈ `{"wrangling", "plot_wrangling"}`. For all other roles (`assembly`, `plot_spec`, `output_fields`, `input_fields`) the parquet is served as-is.

#### Bug: Join node never materialised / Live Data Glimpse empty

**Root cause:** The `assembly` role handler in Mode A (`_handle_manifest_import`) set `active_upstream`/`active_downstream` but never called `orchestrator.materialize_tier1` or set `active_anchor_path`.

**Fix:** Added the same materialise-and-set-anchor block to the `assembly` handler that `plot_spec` already had.

#### Bug: Mode B (inline manifests) missing all reactive state

**Root cause:** Mode B (fallback path for inline manifests — no `!include` files) only set `logic_stack` and `active_fields`. All other reactive values (`active_component_info`, `active_upstream`, `active_downstream`, lineage chain, TubeMap highlight, `active_manifest_path`, assembly materialisation) were never set. This made clicking TubeMap nodes partially update the UI (logic stack changed) but left fields/contracts/TubeMap highlight blank.

**Fix:** Mode B now mirrors Mode A fully:
- Detects role from `_component_ctx_map` (which has inline entries since Phase 18-F)
- For `assembly` role: builds `ing_items` from inline `output_fields` dicts of each ingredient; materialises via `orchestrator.materialize_tier1`; sets `active_anchor_path`
- For all other roles: passes rich field dicts (not just key lists) to `active_upstream`/`active_downstream` so `_fields_table` renders type info
- Sets `active_component_info`, lineage chain, TubeMap highlight for all roles

#### Enhancement: TubeMap zoom/pan (`app/src/ui.py`, `app/modules/wrangle_studio.py`)

**Library added:** `svg-pan-zoom@3.6.1` (CDN).

**Integration:**
- `initTubeMapPanZoom()` defined globally in `ui.py`; called via `shiny:visualchange` event (300ms after mermaid re-render) and via inline `<script>` tag injected with each `blueprint_tubemap_ui` render
- Pan/zoom initialised on the `<svg>` produced by Mermaid; instance stored in `svg._panZoomInstance` to avoid double-init
- Toolbar: `＋ Zoom In` / `－ Zoom Out` / `⊡ Fit` buttons above viewport; each calls `_panZoomInstance.zoomIn/Out/fit/center()` inline
- Viewport: 300 px fixed height, `overflow: hidden` (pan replaces scroll)

**Known limitation:** `svg-pan-zoom` + Mermaid's `securityLevel:'loose'` both manipulate the SVG. Click handlers survive because they are on `<g>` nodes that pan-zoom does not replace — only the viewport transform changes. However, if the accordion is expanded after first render and the SVG dimensions were 0×0 at init time, `fit()` may need the 100ms settle timeout. The `setTimeout(pz.fit, 100)` handles this.

#### Open issue: TubeMap library replacement (tracked separately)

The current Mermaid.js + svg-pan-zoom stack works but has limitations:
- Graph is generated as a flat LR DAG; no hierarchical lane-based layout
- Compact "GitHub-style" commit graph is not achievable with Mermaid
- Re-render on every Shiny reactive change causes visible flicker
- Node shapes are limited; no swimlane or layered grouping without subgraphs

**Desired properties for a replacement library:**
1. **Compact, lane-based DAG** — GitHub-style commit graph where each schema type (Source / Wrangling / Assembly / Plot) occupies a horizontal lane
2. **Interactive** — click events surfaced to JS, programmatic node highlight
3. **Pan + zoom built-in** — no secondary library needed
4. **Works inside Shiny** — can be initialised from a JS string (not file-based), re-rendered reactively without full page reload
5. **Lightweight** — no heavy framework dependency (React, Vue, etc.)

**Candidate libraries to evaluate:**
- **`vis-network`** (visjs.org) — force-directed + hierarchical layout, full click API, CDN-available, ~1MB. Best fit for hierarchical DAG. `hierarchical: {direction: "LR", sortMethod: "directed"}`
- **`d3-dag`** (github.com/erikbrinkman/d3-dag) — proper DAG layout algorithms (Sugiyama), renders as SVG via D3. Most control, most work.
- **`ELK.js`** (Eclipse Layout Kernel JS) — industry-grade DAG layouter; Mermaid 10 can use it as a layout backend (`layout: elk`) which keeps click callbacks. May be the lowest-effort upgrade.
- **`Cytoscape.js`** — full graph library, pan/zoom/click built-in, `dagre` layout plugin for DAG. CDN-available.

**Recommended path:** Try `mermaid + elk` first (config change only: `layout: elk`, `elk.algorithm: 'layered'`). If layout quality is still insufficient, migrate to `vis-network` with `hierarchical` mode — it requires wrapping the Mermaid DSL in a JS node/edge array but the `BlueprintMapper` already has that data structure internally.

**Benefit:** The Blueprint Architect becomes a full bidirectional manifest development environment. A scientist can start from a visualization goal and work backwards to the data transformation needed, or build forward from raw source to plot — both workflows using the same graph, the same contracts, and the same editing tools.

## ADR-042: YAML 'on' Resilience & Key Purging (bool/startswith)

**Status:** IMPLEMENTED (2026-03-07)
**Context:** YAML's reserved word `on` automatically parses to boolean `True` in many loaders. This caused attribute errors (`'bool' object has no attribute 'startswith'`) in the `DataAssembler` and `DataWrangler` when iterating over rule keys or purging internal metadata (`__` prefixed keys).
**Decision:** Implement defensive type checks and explicit boolean-key handling in all key-iteration loops.

- **Resilience:** The `DataAssembler` now uses `isinstance(k, str)` before calling `startswith("__")`.
- **Selector Handling:** Both `DataAssembler` and `DataWrangler` now explicitly check for `rule.get(True)` when resolving column selectors like `on`, `source`, or `columns`.
- **Hygiene:** Manifests SHOULD quote `"on"`, but the codebase MUST handle unquoted variants to ensure stability across diverse YAML loaders and human error.

> **SUPERSEDED for the point above (ADR-100, decided 2026-11-13, DEC02 "unknown keys fail, no compatibility default"; check T07, `recipe_format_spec.md`:590):** an unquoted `on` is refused by the checker with the fix; the code no longer has to accept it. Not fully built: `ConfigManager` still repairs it (`config_loader.py`, ADR-100 point 3). The defensive `isinstance` checks above stay.

---

## ADR-043: Unified Home Theater — Elimination of Redundant "Analysis Theater" Nav Mode

> **Note 2026-11-26 (records pass; ledger D-0657, DECIDED, not built):** the tabs that come from the plot groups of the recipe stay in Exploration. In Audit mode there are no tabs for all the plots: one item at a time (a plot with its Compare, or a table at a place), chosen from the lineage; whether this replaces the tab rule of this ADR for Audit mode is to be confirmed by the owner. The tabs are still built in Audit mode today (slice 3b of the demo plan).

> **Partly stale (2026-11-14, ADR-SYNC-1):** the tier toggle and comparison model below were replaced by ADR-086 (2026-11-05), whose target is in turn replaced by ADR-099 and ADR-105 (Exploration and audit mode). Collapsible plot and data panels stay.

**Status:** IMPLEMENTED (2026-04-30) — Phase 21-A through 21-H complete. All sub-phases verified (21-H headless: 76/76 PASS).
**Context:** The dashboard had two top-level navigation modes — "Home" and "Analysis Theater (Viz)" — that shared the same `dynamic_tabs()` render function and differed only in their header text. The `analysis_groups` manifest-driven tabs (QC, AMR, etc.) were appended identically to both modes. The "Viz" nav item was a stub falling through to Home logic. This created dead weight in the navigation, user confusion over the distinction, and a maintenance surface with no benefit.
**Decision:** **Eliminate the "Analysis Theater" / "Viz" nav item entirely.** Merge all content into a single **Home** mode. The `analysis_groups` manifest tabs become the primary tab structure of Home.

### Navigation Structure (Post-ADR-043)

```
Home
├── [Tab] <analysis_group_1>   ← e.g. "Quality Control"
│   ├── [Sub-Tab] <plot_1>    ← e.g. "QC Reads Horizontal Barplot"  [collapsible section]
│   └── [Sub-Tab] <plot_2>    ← e.g. "Assembly Quality Dotplot"     [collapsible section]
├── [Tab] <analysis_group_N>   ← from manifest analysis_groups
└── [Tab] Inspector             ← retained: flat full-data view
```

### Tier Toggle (replaces ref_tier_switch + view_toggle)

A unified **radio-button strip** above the theater content area controls which data tier is active. (Superseded on this point by D-0851/D-0852 (2026-11-30): the strip "Table to view" now sits below the plots area and above the Data Preview; the mode control is centred in the banner.) The available states are **persona-gated**:

| State | Plot Pane Shows | Data Pane Shows | Persona Gate |
|---|---|---|---|
| **T1 Raw** | T2 Reference Plot (blueprint, read-only) | T1 Anchor data (read-only) | All |
| **T2 Reference** | T2 Reference Plot (blueprint, read-only) | T2 Branch data (read-only) | All |
| **T3 Wrangling** | T3 Active Plot (live, Apply-gated) | T3 post-wrangling data (sandbox) | ≥ `pipeline_exploration_advanced` |
| **T3 Plot** | T3 Active Plot (live, Apply-gated) | T3 post-plot data slice | ≥ `pipeline_exploration_advanced` |

- T1 and T2 states are **read-only reference panes** — no Apply gate, no audit nodes generated.
- T3 states activate the **`btn_apply` gatekeeper** and the T3 sandbox section of the audit stack.
- For personas that cannot access T3 (`pipeline_static`, `pipeline_exploration_simple`): the T3 recipe silently pre-fills from T2 and the rendered output is **functionally identical to T2**. The Tier Toggle shows only T1/T2 options — T3 buttons are hidden entirely. There is no visual distinction between T2 and T3 for these personas because there is no functional distinction.
- Toggling between T1/T2 and T3 does NOT reset the T3 recipe; it merely changes what is displayed.

### Comparison Mode (Option A — Separate Toggle, Persona-Gated)

- Comparison Mode is a **distinct, persona-gated toggle** (≥ `pipeline_exploration_advanced`), independent of the Tier Toggle.
- When **ON**: the theater splits into a 2-column layout — left = current T1/T2 reference (driven by Tier Toggle state), right = T3 Active.
- When **OFF**: single-pane view driven solely by the Tier Toggle.
- This replaces the previous `is_comparison` + `is_triple` flag system.

### Context-Reactive Left Sidebar Filters

- The active **sub-tab** (individual plot) is the reactive context driver for left sidebar filter widgets.
- Reactive chain: `active_sub_tab_id → plot_spec (from manifest analysis_groups) → aesthetics (x, y, color, facet, grouping columns) → left panel filter widgets`.
- When the user navigates between sub-tabs, the left panel **regenerates** to show only columns declared in that plot's `plot_spec` aesthetics.
- Filters are always scoped to the currently active plot's data contract — never to the full schema.
- This applies to ALL personas; the left panel always reflects the active sub-tab context.

### Layout & Collapsibility

- **Plot sub-tabs** (`navset_underline` within each analysis group tab) are wrapped in a **collapsible `ui.accordion` panel**, allowing the user to collapse all plots to focus on data.
- **Data preview panes** (T1/T2 table or T3 sandbox table) are rendered in a **separate collapsible `ui.accordion` panel** positioned **below** the plot section.
- Column picker (for T3 data sandbox) MUST span full available width — `width: 100%`, `flex: 1 1 100%` — and MUST NOT wrap to multiple rows.
- Both plot and data accordion panels default to **expanded**; collapse state is user-driven and MUST NOT reset on sub-tab navigation.

**Supersedes:** The "Analysis Theater (Viz)" nav mode described in `rules_ui_dashboard.md` §2 and `ui_implementation_contract.md` §2.
**Affects:** `app/src/server.py` (`dynamic_tabs`, `sidebar_nav_ui`, filter generation), `app/src/ui.py` (CSS), `rules_ui_dashboard.md`, `ui_implementation_contract.md`.

---

## ADR-044: Persona-Gated Audit Stack & Right Sidebar Visibility

> **Partly stale (2026-11-14, ADR-SYNC-1):** the content of the audit stack (T2 Violet nodes, Yellow nodes, `btn_revert`, "T3 recipe pre-filled from T2") is replaced by ADR-099 and ADR-105 (step list, lineage, affected list); not built. The visibility gate stays.

> **To be amended by ADR-099 (not yet built):** the content of the right Pipeline Audit panel changes (step list, lineage chain, affected list). Its gate (the sandbox flag) and the visibility rule stay.

**Status:** IMPLEMENTED (2026-04-30) — Phase 21-G verified. Right sidebar suppression live in `home_theater.py:right_sidebar_content_ui`. `btn_revert` superseded by per-node 🗑 delete (Phase 22-I).
**Context:** The Pipeline Audit (right sidebar) previously displayed T2 Blueprint nodes (Violet) as a persistent reference for all personas. For lower-privilege personas (`pipeline_static`, `pipeline_exploration_simple`), the T3 sandbox is inaccessible and the T3 recipe silently mirrors T2. The right sidebar therefore contains no actionable information for these personas — it adds visual noise, consumes screen real estate, and misrepresents the interaction model by implying the user has an audit trail to manage.
**Decision:** Apply a two-level persona gate to the right sidebar.

### Right Sidebar Visibility Gate

| Persona | Right Sidebar (Audit Stack) | Rationale |
|---|---|---|
| `pipeline_static` | **Hidden entirely** | No sandbox, T3 = T2 silently. Nothing to audit. Theater expands to full width. |
| `pipeline_exploration_simple` | **Hidden entirely** | T3 silently mirrors T2; no actionable audit trail. Theater expands to full width. |
| ≥ `pipeline_exploration_advanced` | **Visible** | Full sandbox access; scientific audit trail is meaningful and required. |

- When the right sidebar is hidden, the theater center column MUST expand to fill the full available width. The `layout_sidebar` structure MUST programmatically suppress the right sidebar element — not merely set `display: none` — so that no residual gap or dead space appears in the layout.

### Audit Stack Section Visibility (when sidebar is visible, i.e. ≥ advanced persona)

| Section | Content | Visibility |
|---|---|---|
| **T2 Blueprint (Violet nodes)** | Inherited read-only recipe steps from the T2 manifest | Always shown (for advanced+ personas) |
| **T3 Wrangling nodes (Yellow)** | User-added pre/post-transform steps (filters, selects, mutations) | Shown; user can add/disable/delete |
| **T3 Plot override nodes (Yellow)** | User-added plot-parameter overrides scoped to the active `plot_spec` | Shown; user can add/disable/delete |
| **`btn_apply` gatekeeper** | Apply button + pending badge | Active only when T3 changes are pending |
| **`btn_revert`** | Full wipe back to T2 blueprint state | Always available while T3 sidebar is open |

### T3 Pre-fill Behaviour (All Personas — Silent)

- The T3 recipe ALWAYS initializes as a silent copy of the T2 blueprint for all personas, ensuring plot formatting is never broken by persona transitions.
- For `pipeline_static` and `pipeline_exploration_simple`: this pre-fill is invisible. T3 ≡ T2 functionally. The right sidebar is hidden.
- For ≥ `pipeline_exploration_advanced`: Violet nodes (the T2 blueprint) are displayed in the audit stack. The user may add Yellow nodes above (pre-transform, wide data) or below (post-transform, long data) the Violet block.

**Supersedes:** The Audit Stack and Persona Reactivity Matrix descriptions in `ui_implementation_contract.md` §1 and `rules_ui_dashboard.md` §3.
**Affects:** `app/src/server.py` (`right_sidebar_content_ui`, persona masking), `app/src/ui.py` (sidebar layout suppression), `ui_implementation_contract.md`, `rules_ui_dashboard.md`.

---

## ADR-045: Server Decomposition — Handlers Directory & Manifest Navigator Module

> **Partly stale (2026-11-14, ADR-SYNC-1):** the navigator moved to `blueprint_arch` (ADR-067) and is to be rebuilt on the shared `utils.recipe_graph` (ADR-099 point 16(d), 2026-11-12; not built). `tier_reference` and `tier3_leaf` were removed on 2026-11-06 (`rules_app_structure.md` section 3).

**Status:** IMPLEMENTED (2026-04-23) — Phase 22 complete. UI smoke test passed; no regressions.
**Context:** `app/src/server.py` had grown to ~2,362 lines containing five functionally distinct concerns: manifest introspection helpers, Home Theater UI wiring, Blueprint Architect UI wiring, Gallery UI wiring, and shared reactive state/calcs. This monolith made targeted development difficult, slowed orientation for new work, and violated the principle of modular separation already established by `WrangleStudio`, `GalleryViewer`, and `DataOrchestrator`. As Phase 21 adds further Home Theater logic, the file would grow further without decomposition.

**Decision:** Split `server.py` into a **thin orchestrator** (228 lines) plus a `app/handlers/` directory of Shiny-wiring modules, and extract the manifest introspection engine into `app/modules/manifest_navigator.py`.

### The Boundary Rule

Two categories of code are permanently separated:

| Category | Location | Characteristics |
|---|---|---|
| **Manifest introspection** (pure functions) | `app/modules/manifest_navigator.py` | No Shiny imports. No `input`/`output`/`session`. Pure Python — importable from headless scripts, test suites, and DevStudio without side effects. |
| **Shiny wiring** (reactive handlers) | `app/handlers/<concern>.py` | Contains `@render.*`, `@reactive.Effect`, `@reactive.Calc`. Receives shared state via explicit `define_server(...)` arguments. Never imported by non-Shiny contexts. |

This boundary is **architectural law** — not a convention. Mixing them is a protocol violation.

### `app/modules/manifest_navigator.py` (New)

Contains all five pure manifest introspection helpers currently at module level in `server.py`:

| Function | Purpose |
|---|---|
| `build_sibling_map(manifest_path_str)` | Parses master manifest without resolving `!include`; maps `rel_path → {role, schema_id, schema_type, siblings, ingredients}` |
| `build_schema_registry(manifest_path_str, includes_map)` | Full schema-level structural index: `schema_id → {schema_type, input_fields, wrangling, output_fields, ingredients, target_dataset, …}` |
| `build_lineage_chain(selected_rel, ctx_map)` | Walks sibling map bidirectionally; returns ordered `list[node_dict]` for the Lineage Rail |
| `load_fields_file(abs_path)` | Reads a standalone fields YAML with ADR-014 unnesting |
| `resolve_fields_for_schema(schema_id, ctx_map, inc_map)` | Recursive field resolution with cycle guard; returns ADR-041 Rich Dict |

**Why a module, not a handler:** These functions are pure data transformations with zero Shiny dependency. They are already being considered for the Field Gap Analysis tool (Phase 20), future headless test scripts, and DevStudio dev utilities. Placing them in a handler file would make them accidentally private and create import hazards (handler files contain Shiny registration side-effects).

**Public API convention:** Functions are exported without leading underscore (drop the `_` prefix from current private names). Internal helpers within the functions remain private.

### `app/handlers/` Directory (New)

Five handler modules, each exposing exactly one `define_server(input, output, session, *, ...)` function that registers its `@render.*` and `@reactive.*` blocks:

| File | Owns |
|---|---|
| `home_theater.py` | `dynamic_tabs`, `sidebar_nav_ui`, `sidebar_tools_ui`, `sidebar_filters`, `system_tools_ui`, `right_sidebar_content_ui` (Home branch), `recipe_pending_badge_ui`, `plot_reference`, `plot_leaf`, `table_reference`, `table_leaf`, `handle_plot_brush`, `comparison_mode_toggle_ui` |
| `audit_stack.py` | `audit_nodes_tier2`, `audit_nodes_tier3`, `audit_stack_tools_ui`, `handle_apply`, `track_recipe_changes` |
| `blueprint_handlers.py` | All Phase 18 Shiny wiring: `_init_wrangle_manifests`, `_update_dataset_pipelines`, `_sync_selector_from_node_click`, `_do_load_component`, `_handle_manifest_import`, `_handle_normalize_fields`, `_handle_upload_replace`, `_handle_upload_append`, `_handle_manifest_save_internal`, `btn_download_manifest`, `sync_blueprint_mapper`, `right_sidebar_content_ui` (Architect/Gallery/Dev branches) |
| `gallery_handlers.py` | All gallery effects/renders currently in `server.py`: `_sync_*_all`, `_init_gallery_selector`, `handle_gallery_clone`, `_gallery_active_metadata`, `gallery_preview_img`, `gallery_static_data`, `gallery_yaml_preview`, `gallery_md_content`, `_update_gallery_options`, `gallery_browser_anchor` |
| `ingestion_handlers.py` | `handle_ingest`, `update_persona_context` |

### `app/src/server.py` After Decomposition (~120 lines)

Retains only:
1. Imports and module initialisation (`WrangleStudio`, `DevStudio`, `DataOrchestrator`, `VizFactory`, `bootloader`)
2. Shared reactive state (`anchor_path`, `recipe_pending`, `snapshot_recipe`, `gallery_refresh_trigger`, `current_persona`)
3. Shared reactive calcs (`active_collection_id`, `active_cfg`, `tier1_anchor`, `tier_reference`, `tier3_leaf`)
4. Shared utility functions (`_safe_input`, `show_sparmvet_error`, `_apply_tier2_transforms`, `primary_keys`)
5. Five `define_server(...)` delegation calls

### The `define_server(...)` Contract

Each handler module function signature declares its dependencies explicitly:

```python
def define_server(input, output, session, *, active_cfg, tier1_anchor,
                  tier_reference, tier3_leaf, current_persona,
                  anchor_path, recipe_pending, snapshot_recipe,
                  wrangle_studio, orchestrator, viz_factory, bootloader):
    # All @render.*, @reactive.* registrations for this concern
```

Only keyword-only arguments (`*`) are permitted after `input, output, session` to prevent positional errors when adding new dependencies.

### Violet Law Compliance

Per the documentation standard: `ManifestNavigator (manifest_navigator.py)` for any doc/README reference.

**Affects:** `app/src/server.py`, `app/modules/`, `app/handlers/` (new), `workspace_standard.md`, `project_conventions.md`, `rules_ui_dashboard.md` (§4 Coding Standards).

---

## ADR-046: Scientific Audit Protocol & Manifest Precision

> **Partly stale (2026-11-14, ADR-SYNC-1):** `final_contract` as a strict projection guard is removed (ADR-100 point 5, DEC23, 2026-11-13): column selection is a visible `polars_select` or `polars_drop` step at the end of tier 1.

**Status:** PROPOSED (2026-04-23)
**Context:** Development of complexity-heavy AMR lineages (e.g. ST22) requires fine-grained scientific auditability. Initial builds revealed friction from "silently dropped" columns, imprecise naming (phenotype), and continuous-scale plot errors (float years).

### 1. The Audit Mandate (Tier 1 Visibility)
- **Decision:** During the development phase, agents MUST materialize Tier 1 (Atomic Wrangling) artifacts alongside Tier 2 (Assembled) results.
- **Protocol:** `debug_wrangler.py` MUST be executed for each ingredient to generate audit tables (e.g. `amr_data_debug.tsv`) showing the raw cleaning results (identity/overlap filters).

### 2. The Column Retention Policy
- **Decision:** "Identity" columns (sample_id, gene, accession) SHOULD be retained in Tier 1 and Tier 2 wrangling to facilitate row-level audit. 
- **Filtering Rule:** Dropping unnecessary columns is deferred to the **final_contract** of the Join manifest, ensuring they are only pruned after all biological plots are finalized.

### 3. Precision Renaming Standard
- **Decision:** Use biologically precise and source-aware column names. 
- **Standard:** Favor `predicted_phenotype` (ResFinder) or `observed_phenotype` (Lab) over generic `phenotype`. Use underscores to avoid collision in joined datasets.

### 4. Manifest Whitelisting (The Final Contract)
- **Decision:** The `final_contract` block is explicitly defined as a **Strict Projection Guard**. 
- **Effect:** Any column not listed in the contract is dropped from the final materialization. This ensures the output data matches the downstream dashboard requirements exactly.

### 5. Biological Typing Standard
- **Decision:** Categorical variables stored as numbers (e.g. Year, Sequence Type) MUST be explicitly cast to `int` or `string` in the Tier 2 assembly recipe.
- **Rationale:** Prevents Plotnine/ggplot from treating them as continuous scales, which causes "stretched" x-axes and incorrect legend rendering.

## ADR-047: Tier-Aware Export Bundle

> **Partly stale (2026-11-14, ADR-SYNC-1):** the target bundle in audit mode is described in ADR-099 point 8 and `home_audit_steps.md` section 11 (original and audit data, `exclusions.tsv`, attrition, the forked recipe; 2026-11-12); not built. ADR-097 holds the two export modes.

> **Superseded by ADR-108 (2026-12-13, D-1292, D-1315) on the bundle structure:** the recipe travels as the session's copy of the original recipe inside the session part of one whole bundle, not as `recipes/<proj>/`; the two export modes of ADR-097 are gone.

**Status:** IMPLEMENTED (2026-04-23) — **Extended 2026-05-04** (EXPORT-REDESIGN-1/2)
**Context:** Users require a reproducible, self-contained output package from the Home Theater — plots, data, recipes, and a Quarto report — that can be used for publication and archiving without re-running the full pipeline.

**Decision:**

### 1. Export Bundle Structure
A zip archive `YYYYMMDD_HHMMSS_<user_name>_results.zip` containing:
- `plots/` — SVG (web preset) or PNG ≥600 DPI (publication preset) for every plot defined in the active manifest.
- `data/` — T1 and T2 TSVs always; T3 TSV only for advanced+ persona when T3 tier is active. Named `<dataset>_T1.tsv`, `<dataset>_T2.tsv`, `<dataset>_T3.tsv`.
- `recipes/<proj>/` — all YAML wrangling/assembly/plot files from the project manifest directory.
- `FILTERS.txt` — embedded when `applied_filters` is non-empty ("No Trace No Export" protocol).
- `report.qmd` — Quarto source report with YAML front-matter, optional filter table, figure includes, and data section listing tiers exported.
- `README.txt` — bundle manifest (timestamp, project, persona, preset, tiers, counts).

### 2. No Trace No Export Protocol

> **AMENDED (2026-11-06, issue #25, Eve):** exploration filters (not sent to audit) are a sandbox and are never exported, so `FILTERS.txt` is no longer written. "No Trace" is now met by the audit trail: only audited steps (with a reason) are exported, and they are recorded in `recipes/t3_steps.yaml` and the T3 Audit Trail of `report.qmd`. The text below is the earlier design.

If any row filters are applied at the time of export, their full trace (column / operator / value) is embedded in `FILTERS.txt`. The bundle is never silently "clean" — the user note is mandatory. This matches the spirit of ADR-021 (reproducibility obligation).

### 3. Tier-Aware Data Policy
| Tier | Exported when |
|------|--------------|
| T1 (Assembled) | Always |
| T2 (Analysis-ready) | Always — via `tier_reference()` reactive |
| T3 (User-adjusted) | Advanced+ persona only (`pipeline_exploration_advanced`, `project_independent`, `developer`), AND `tier_toggle == "T3"` at export time |

### 4. Preset Policy
- `web`: SVG output (vector, scalable, small file); 300 DPI for raster elements.
- `publication`: PNG output, ≥600 DPI, suitable for journal submission.

### 5. Deferred Elements
- Ghost save to `user_sessions` location — deferred.
- Per-plot checkbox selection — all plots always exported for now.
- ~~T3 recipe serialization~~ — **implemented 2026-05-04** (see §7 below).

### 6. Implementation Location
`app/handlers/export_handlers.py`: `system_tools_ui` (UI), `export_bundle_download` (`@render.download` async generator), `_export_bundle_filename()` (helper).

### 7. Extensions (2026-05-04 — EXPORT-REDESIGN-1/2)

**Scope toggle (3-way):** `[Global project | Active group | Active plot]`
- Shown only when persona has both `export_enabled`.
- Active group = group the active plot tab belongs to; lineage backtraced per plot.
- Active plot = current plot tab (`active_home_subtab`).
- "Active group" hidden when manifest has no `analysis_groups` or active plot has no group.
- Falls back to Global at download time if no active plot tab.
- Spec: `.claude/design/export_specification.md`

**T3 audit trail in report.qmd:**
- Section `## T3 Audit Trail` appended when `t3_sandbox_enabled` AND any plot in scope has committed active T3 nodes.
- Per-plot table: Step / Action / Details / Justification. Deactivated nodes excluded.
- Keys in `t3_recipe_by_plot` are subtab IDs (`subtab_{plot_id}`).

**`recipes/t3_steps.yaml`:**
- Written when T3 has committed active nodes. Scoped to export scope.
- Structure: `generated`, `export_scope`, `t3_steps: {plot_id: [{action, params…, reason, committed_at}]}`.

**Single Graph Export accordion removed** from sidebar — superseded by scope toggle.
**`export_audit_report_ui/download` deleted** — audit trail now lives inside `report.qmd`.

### 8. Extensions (2026-05-09 — EXPORT-2, EXPORT-3, EXPORT-4)

**EXPORT-4 — Per-plot size control:**
- Two numeric inputs (`export_plot_width`, `export_plot_height`, in inches, default 8×5) added to Export panel.
- Both `fig.save()` calls in the download handler pass `width=plot_width, height=plot_height`.
- Provenance dict records `"plot_width"` and `"plot_height"`; README.txt shows `(DPI=N, W×H in)`.

**EXPORT-2 — T3 data inclusion checkbox:**
- T3 data inclusion was previously auto-detected from `tier_toggle == "T3"` state. Now exposed as an explicit `export_include_t3` checkbox in the Export panel, gated on `bootloader.is_enabled("t3_sandbox_enabled")`.
- Checkbox pre-checked when `tier_toggle == "T3"` at render time. Non-advanced personas never see the checkbox; they fall back to the auto-detect path via `safe_input(..., None)`.

**EXPORT-3 — report.qmd improvements:**
- Front-matter expanded: `toc: true`, `toc-depth: 3`, `number-sections: true`, `theme: cosmo`, `fontsize: 11pt` for HTML and PDF output; `toc: true` / `number-sections: true` for DOCX.
- Plot images now use Quarto cross-reference syntax: `![caption](path){#fig-<plot_id> width=95%}`.
- `_build_methods_section()` module-level helper added to `export_handlers.py`: generates a `## Methods` section with bulleted prose from `applied_filters` and all active T3 nodes across in-scope plots. Returns `[]` when nothing to report (no empty section generated). Node reason text appended inline ("reason: …").

---

## ADR-048: Multi-System Deployment Architecture — Deployment Profile & Connector Abstraction

**Status:** DECIDED (2026-04-24) — Implementation Phase 23
**Last Updated:** 2026-04-24 (Session 4) by @dasharch

**Context:** SPARMVET_VIZ must run in at least four distinct deployment contexts — Galaxy (GxIT), IRIDA (REST API), institutional/general server, and local developer PC — using a single Docker image. Each context delivers configuration differently, accesses data differently, and may lock different UI personas and manifests. The existing `config/connectors/local/local_connector.yaml` handles only the local filesystem case. No mechanism exists to communicate deployment context to the Bootloader at runtime, and there is no abstraction for the two fundamentally different data access paradigms (filesystem vs. API-fetched).

---

### 1. Naming Decision: `connectors/` → `deployment/`

The directory `config/connectors/` will be renamed to `config/deployment/`. This better reflects the purpose of these files: they define how SPARMVET is deployed into a specific environment, not merely how it connects to a data source. The schema of the YAML files is extended (see §3).

**Impact on code:** `bootloader.py` path reference changes. No other code references the directory directly — all paths are resolved through the Bootloader. This is a low-risk rename. Code migration is Phase 23.

Until Phase 23, `config/connectors/` remains in use. The template is extended in place to document the future schema.

---

### 2. The Four Deployment Contexts

| Context | Who launches the app | How config is communicated | Data access paradigm |
|---|---|---|---|
| **Galaxy** | Galaxy GxIT XML wrapper | Env var `SPARMVET_PROFILE` set in XML `<environment_variables>` block | Filesystem — Galaxy mounts datasets into job directory |
| **IRIDA** | IRIDA plugin / iframe at launch | Env var `SPARMVET_PROFILE` + `SPARMVET_IRIDA_TOKEN` | REST API — files fetched via OAuth2 to local cache, then filesystem |
| **General server** | Sysadmin (Docker Compose / systemd) | Config file placed at `/etc/sparmvet/profile.yaml` by admin | Filesystem — NFS, local disk, or object storage mount |
| **Local PC** | Admin or developer | Config file at `~/.sparmvet/profile.yaml`, or project fallback | Filesystem — local disk |

All contexts **MUST** run the same Docker image. Only the deployment profile YAML differs.

---

### 3. Deployment Profile Schema (YAML)

A deployment profile is a single YAML file that declares the full deployment context. It replaces and extends the current connector YAML.

```yaml
# ─── Identity ────────────────────────────────────────────────────────────────
deployment_type: filesystem          # "filesystem" | "irida" | "galaxy"
deployment_name: "AMR Pipeline — Galaxy EU"   # human-readable label (shown in UI footer)

# ─── Default startup state ───────────────────────────────────────────────────
default_manifest: "manifests/amr/master.yaml"   # relative to project_root; OPTIONAL
                                                 # if absent → manifest selector shown (persona-gated)
default_persona: pipeline-static                 # OPTIONAL; overrides persona selector

# ─── Filesystem locations (all relative to project_root) ─────────────────────
project_root: "/data/pipeline/amr/"             # absolute base; all sub-paths resolve under this

locations:
  raw_data:      "inputs/"          # Location 1: raw external data
  manifests:     "manifests/"       # Location 2: pipeline manifest definitions
  curated_data:  "parquet/"         # Location 3: Tier 1 & 2 Parquet caches
  user_sessions: "sessions/"        # Location 4: user exports, T3 artifacts, session saves
  gallery:       "gallery/"         # Location 5: gallery assets

# ─── IRIDA block (only when deployment_type: irida) ──────────────────────────
irida:
  base_url: "https://irida.myinstitution.ca"
  project_id: 42
  auth: oauth2                      # token read from env var SPARMVET_IRIDA_TOKEN at runtime
  local_cache: "/tmp/sparmvet_cache/"   # where API-fetched files land; then treated as filesystem

# ─── Runtime ─────────────────────────────────────────────────────────────────
runtime:
  python_interpreter: "./.venv/bin/python"
```

**Required fields:** `deployment_type`, `locations` (all five sub-keys), `project_root`.
**Optional fields:** `default_manifest`, `default_persona`, `irida` block, `deployment_name`.

---

### 4. Bootloader Resolution Chain

`bootloader.py` resolves the active deployment profile through a four-level priority chain. The first match wins:

```
Priority 1 — Environment variable:
    SPARMVET_PROFILE=/path/to/profile.yaml
    Used by: Galaxy (XML wrapper), IRIDA (container launch), Docker Compose, systemd unit.

Priority 2 — User-level config file:
    ~/.sparmvet/profile.yaml
    Used by: local PC (scientist or admin places this once at setup).

Priority 3 — System-level config file:
    /etc/sparmvet/profile.yaml
    Used by: institutional server (sysadmin places at deploy time, no env var needed).

Priority 4 — Project dev fallback:
    config/connectors/local/local_connector.yaml   (current)
    → config/deployment/local/local_profile.yaml   (Phase 23 rename)
    Used by: developer running the app directly from the repo.
```

No manual configuration is needed if a higher-priority level is already set. The Bootloader logs which level was resolved at startup (INFO level).

---

### 5. Data Access Abstraction — The Connector Library

Different `deployment_type` values require different data acquisition logic. A new `libs/connectors/` library (Phase 23) implements an adapter pattern:

```
libs/connectors/
  src/connectors/
    base.py            # Abstract interface: resolve_paths(), fetch_data(), get_manifest_path()
    filesystem.py      # FilesystemConnector — reads profile locations directly
    irida.py           # IridaConnector — OAuth2 fetch → local cache → paths like filesystem
    galaxy.py          # GalaxyConnector — env var path overrides (thin wrapper over filesystem)
```

All connectors expose the **same interface** to the rest of the app. After `fetch_data()` completes (instantaneous for filesystem, async download for IRIDA), every path returned is a local filesystem path. The `DataOrchestrator`, `DataIngestor`, and `Bootloader` never need to know the source system — they always see local paths.

**Interface contract (abstract):**
```python
class BaseConnector:
    def resolve_paths(self) -> dict[str, Path]: ...   # returns the five location paths
    def fetch_data(self) -> None: ...                  # no-op for filesystem; downloads for IRIDA
    def get_manifest_path(self) -> Path | None: ...    # returns default_manifest path or None
    def get_default_persona(self) -> str | None: ...   # returns default_persona or None
```

---

### 6. Multiple Pipelines — One Image

The same Docker image is deployed multiple times for different pipelines (e.g., AMR, Plasmid, Virulence) by varying only the `SPARMVET_PROFILE` env var (or placing different profile files). Each pipeline deployment is fully isolated:

- **Galaxy**: One XML tool wrapper per pipeline. Each wrapper sets `SPARMVET_PROFILE` to a different profile YAML bundled in the image (or mounted from a Galaxy data library).
- **Institutional server**: Multiple Docker Compose services, each with a different `SPARMVET_PROFILE` env var.
- **Shared server (manifest selector)**: A single deployment with `default_manifest` absent from the profile. The persona-gated manifest selector allows scientists to pick their pipeline from the `manifests/` directory.

---

### 7. Manifest Selection — Who Controls It

| Scenario | default_manifest in profile | Manifest selector shown |
|---|---|---|
| Dedicated pipeline deployment (Galaxy, IRIDA, specific server) | Present — locked | No (hidden by persona gate or absent from UI) |
| General server, multiple pipelines | Absent | Yes (persona-gated: developer/project-independent only) |
| Local developer PC | Absent (or present for testing) | Yes (developer persona) |

Lower personas (`pipeline_static`, `pipeline_exploration_simple`) never see the manifest selector regardless of whether `default_manifest` is set — their UI template has the selector disabled. If `default_manifest` is absent AND the persona would hide the selector, the Bootloader raises a configuration error at startup.

---

### 8. IRIDA-Specific Considerations

IRIDA integrates via REST API only — no env var injection, no mounted volumes (unlike Galaxy). The integration pattern:

1. IRIDA launches the app container with `SPARMVET_PROFILE` pointing to an IRIDA profile.
2. `SPARMVET_IRIDA_TOKEN` env var carries the OAuth2 bearer token (injected by IRIDA at launch, never stored in the profile YAML).
3. `IridaConnector.fetch_data()` calls the IRIDA REST API to download project samples, metadata, and analysis results to `irida.local_cache`.
4. All subsequent app logic reads from `local_cache` — identical to a filesystem deployment.
5. Optionally, results can be POSTed back to IRIDA via the same OAuth2 token (Phase 23+ feature).

---

### 9. Deferred / Phase 23 Scope

- Rename `config/connectors/` → `config/deployment/` with code migration in Bootloader.
- Implement `libs/connectors/` with `FilesystemConnector`, `IridaConnector`, `GalaxyConnector`.
- Write Galaxy XML tool wrapper templates (one per pipeline).
- IRIDA OAuth2 fetch integration and result POST-back.
- Extend connector template YAML with new schema fields.
- Document admin setup steps per deployment context in `docs/deployment/`.

---

### 10. Relationship to Existing ADRs

- **ADR-031** (Path Authority): Extended. ADR-031 defined the five location keys; ADR-048 defines how those keys are populated across deployment contexts.
- **ADR-004** (YAML-Only Config): Deployment profiles are YAML — compliant.
- **ADR-003** (Thin Frontend): The connector abstraction lives in `libs/connectors/`, not in the UI — compliant.
- **Persona templates** (`config/ui/templates/`): Unchanged. Persona = who the user is. Deployment profile = where the system runs. These remain orthogonal.

---

### ADR-048 §11 Amendment — Connector Lifecycle (Option B, 2026-05-02)

**Previously:** `bootloader.get_location()` read paths directly from the raw profile YAML dict. The connector was never called at startup.

**Decision (Option B):** At `Bootloader()` instantiation, the bootloader now wires the full connector lifecycle:

1. `get_connector(profile)` — factory selects the connector class for this `deployment_type`.
2. `connector.fetch_data()` — runs data acquisition (no-op for filesystem; OAuth2 download for IRIDA). Startup print: `[Bootloader] Connector: FilesystemConnector — fetch_data()`.
3. `connector.resolve_paths()` — returns the five named location paths. These become the authoritative source for all location resolution.

`bootloader.get_location(key)` now reads from `self._resolved_locations` (output of `resolve_paths()`), not from the raw profile dict.

**Caching:** The connector is cached per profile path at the class level (`_resolved_locations_cache`). `fetch_data()` runs at most once per process even if `Bootloader()` is re-instantiated.

---

### ADR-048 §12 Amendment — `prefer_discovery` Profile Field (2026-05-02)

**New optional field in deployment profile YAML:**

```yaml
# Default: false (not set). When true, orchestrator strips source blocks before ingest.
prefer_discovery: true
```

**Behaviour when `true`:**
- `DataOrchestrator.materialize_tier1()` strips the `source` block from each manifest schema entry before passing it to the ingestor.
- The ingestor falls back to filename discovery in `raw_data_dir`, finding `*{schema_id}*.tsv` files.
- This mirrors production connector behaviour (Galaxy, IRIDA) where pipeline output is delivered to `raw_data_dir` by the pipeline itself.

**`source.path` in manifests is a development shortcut only.** It provides a concrete example data path so developers can run the manifest locally from the repo. In production (Galaxy, IRIDA), data is always delivered by the connector to `raw_data_dir` and discovered by schema ID name. The `source.path` field is never used when `prefer_discovery: true`.

**When to use `prefer_discovery: true`:** Pipeline personas (`pipeline-static`, `pipeline-exploration-simple`) and any profile that simulates production connector delivery. The pipeline test profile (`config/deployment/pipeline_test/pipeline_test_profile.yaml`) uses this field to simulate production behaviour during testing. Do NOT set on the local dev fallback profile — developers rely on `source.path` to run manifests from arbitrary locations.

---

## ADR-049: Per-Plot T3 Audit Scoping & Join-Key Propagation (Phase 22-J, 2026-04-25)

> **Note 2026-11-26 (records pass; ledger D-0662, D-0665, D-0667): SUPERSEDED by D-0662** (ADR-105 was the earlier target and is itself changed by D-0662). The scope of a step is the place chosen in "Path of the data" (a table at T1, at T2, or the Result data (T3) of a plot), never "this plot only / all plots / all plots except" (these words are in no ledger line; they come from this ADR and from the rule file). The pop-up this ADR describes, the plot choices, the staged cards and the colour and shape pop-up are REMOVED (FLOW-3, 2026-11-27: a step is tried and added one at a time, `trial_handlers.py`); the stored names (`plot_scope`, the per-plot list) are renamed once with a new session format number in the same slice (`.claude/knowledge/changelog.md`). ADR-049a (a filter on a key column is allowed, with a warning) stays. The body below is history.

> **To be amended by ADR-099 (not yet built):** the propagation dialog "this plot / all plots / all except" is replaced by a reach selector and a stage that follows from the kind of step; plot-level steps become level 3.
> **Correction (2026-11-14, ADR-SYNC-1):** the reach selector and levels of the banner above were themselves superseded on 2026-11-12: the target is ADR-105 (a filter on a field, tick lines on every node of the lineage that has it, written at T1, T2 or T3). Per-plot stacks, the propagation dialog and `plot_scope` are history once it is built. ADR-049a (a filter on a key column is allowed, with a warning) stays.

**Status:** IMPLEMENTED at HEAD `94bb917`, live-UI verified 2026-04-30 (§1 per-plot scoping passed). **AMENDED 2026-04-30 (AUDIT-1)**: the §12g.3 "silent conversion" rule for PK-column filters is removed — see [ADR-049a](#adr-049a-2026-04-30-amendment-pk-filter-allowed) below.

### Problem

Phase 22-I shipped a working but flat T3 audit pipeline: every node lives in one `t3_recipe: list` and applies to every plot. Two real workflows broke under that model:

1. **Per-plot context**: a row filter `value > 90` makes sense on a long-format AMR similarity plot but is wrong on a metadata QC plot. The flat model couldn't express "this filter is specific to this plot's analytical context."
2. **Justification plots**: when a sample is excluded for poor quality, the user often wants to *keep it visible* on the QC plot that justifies the removal. The flat model couldn't express "exclude S2 from analysis but keep it on the QC contamination plot as evidence."

A third concern surfaced from data-integrity review: dropping a join-key column silently corrupts every joined plot. The flat model had no notion of "which columns are structurally protected."

### Decision

**Storage**: replace `t3_recipe: list` with `t3_recipe_by_plot: dict[plot_subtab_id, list[RecipeNode]]`. Each plot has its own stack. Switching plots swaps the visible stack in the right-sidebar audit panel.

**Propagation**: at audit-promotion time, eligible nodes (drop_column non-key, exclusion_row, color/shape/fill aesthetic) trigger a three-option dialog:
- This plot only
- All plots
- All plots except (multiselect)

The "All except" choice captures the justification-plot case directly without requiring the user to apply globally then manually delete from one plot.

**Linked-id propagation**: a node "applied to N plots" is N RecipeNode dicts sharing the same `id`. Linked deletion: clicking 🗑 on any copy removes all copies. Edits propagate by id.

**Primary-key set**: union of all join keys declared in `join_manifests.*.recipe[*].on/left_on/right_on`. Includes long-format secondary keys.

**Authoring rules around primary keys**:
- Drop column on PK: blocked absolutely.
- Filter row on PK: silent convert to `exclusion_row` (audit reads honestly: "Excluded sample S2" not "Filtered to ¬S2").
- `primary_key_warning: true` on every PK-touching node, persisted through ghost save and into the export Methods section as `⚠️ [Primary key affected]`.

**No automatic inheritance for new plots**: if the manifest gains a plot after a propagation, that new plot does NOT inherit the prior "all plots" decision. Re-propagation is explicit.

**Backward compatibility**: legacy ghosts with flat `t3_recipe: [...]` are loaded into an `__legacy__` orphaned bucket and surfaced in the audit panel for re-targeting.

### Rationale

- **Per-plot scoping** matches user mental model: audit decisions are usually local. Forcing a global model created friction whenever they switched plots.
- **Linked-id propagation** keeps the "I made one decision, applied many places" framing intact while allowing convenient bulk-delete.
- **Silent filter→exclusion conversion** trades a small UX surprise for a meaningful improvement in audit-report honesty. The Methods section now reads "Excluded sample S2 (reason: …)" instead of obscuring the deliberate removal as a positive selection.
- **Drop-PK absolute block** is a structural safety rail — if the user needs anonymization in the report, that is a separate concern outside T3's analytical-adjustment scope.
- **Primary-key warning persistence**: the warning is informational at authoring time and a permanent marker in the report. Reviewers see that PK adjustments were made and how the user justified them.

### Implementation references

- Spec (technical): `.claude/rules/ui_implementation_contract.md` §12g.
- User-facing explanation: `docs/user_guide/audit_pipeline.qmd`.
- Task tracking: `.claude/tasks/tasks.md` Phase 22-J (sub-tasks 22-J-1 through 22-J-13, decision matrix 22-J-D1 through 22-J-D13).

### Relationship to existing ADRs

- **ADR-037** (Gallery Browser): Gallery transplants now also receive a propagation dialog when targeting non-key columns. Existing gallery clone behaviour preserved as the default per-plot choice. **REMOVED by ADR-093 (2026-11-08):** the Gallery clone/transplant feature this point describes no longer exists.
- **ADR-044** (Persona-Gated Audit Stack): Unchanged. Persona gates the right-sidebar visibility; per-plot scoping is orthogonal.
- **ADR-046** (Scientific Audit Protocol): Strengthened. The audit protocol now records propagation choices and primary-key warnings explicitly.
- **ADR-047** (Tier-Aware Export Bundle): The export Methods generator now recognises `primary_key_warning: true` and prepends a textual marker.

### ADR-049a (2026-04-30 amendment): PK-filter ALLOWED

**Trigger:** Phase 22-J live UI testing (2026-04-30) by @evezeyl found the §12g.3 silent-conversion rule confusing in practice — `sample_id == "S2"` is intuitively a *select*, not a *remove*, and silently flipping it to `ne` violated the principle of least surprise. Captured as AUDIT-1.

**Amended rule:**
- Filtering on a PK column is **ALLOWED**. The user's operator is preserved verbatim. Node remains a `filter_row`.
- `primary_key_warning=True` is still set; the warning banner appears in the propagation modal and the audit panel.
- Drop-column on a PK column **remains BLOCKED** (unchanged).
- Users who want exclusion semantics author `ne` or `not_in` directly. The audit report's "⚠️ \[Primary key affected\]" prefix still flows through (carried by `primary_key_warning`, not by node_type).

**Implementation commit:** `3c6195f` (2026-04-30) — `app/handlers/home_theater.py` lines around 2183-2193: `node_type = "filter_row"` unconditionally for PK columns; the previous `if is_pk: ... node_type = "exclusion_row"` branch removed.

**Rule of thumb:** **the operator is the truth**. The PK warning is the safety rail. We trust the user to read the warning and pick the operator they actually mean.

---

## ADR-050: Orchestrator Three-Path Materialization & Join-Key Normalisation (2026-04-30)

> **SUPERSEDED in part (ADR-102, decided by Eve 2026-11-14, `tasks.md` JOIN-KEY-TYPES-1, built `bddaf76a`):** the section "Join key normalisation" and the rationale "`String` cast before join is the safe common denominator" no longer hold: a join keeps the types the recipe declares, and differing types fail with a message. Path C ("legacy fallback") and "all schemas as ingredients" are listed as silent paths to remove (`recipe_format_spec.md` section 16, J04, issue #76; not built). Path A, Path B and the ordering law stay.

> **Status 2026-12-19:** Path C is built as a refusal: an id that is neither a join nor a schema of the recipe fails with a message (`DataOrchestrator.materialize_tier1`); no other table is built in its place.

**Status:** IMPLEMENTED — `app/modules/orchestrator.py`, discovered and fixed in session 7.

### Problem

`DataOrchestrator.materialize_tier1(project_id, collection_id, output_path)` had two silent bugs that caused wrong data to be served to plots:

1. **Wrong base ingredient**: `DataAssembler` uses `list(ingredients.keys())[0]` as the base frame for all joins. The orchestrator was passing all project `data_schemas` in manifest iteration order, so the alphabetically/order-first schema became the assembly base — not the collection's declared first ingredient.

2. **No path for bare data schemas**: when a plot's `target_dataset` pointed to a `data_schemas` entry (not an `join_manifests` entry), the orchestrator fell to a legacy fallback that picked the first declared assembly — completely wrong data.

3. **Join key dtype mismatch**: Polars requires join key columns to have matching dtypes across left/right frames. `Categorical` ≠ `String` even when both hold string data, causing `SchemaError` on multi-ingredient assemblies.

### Decision

**Path A — Bare data schema**: when `collection_id` is not in `join_manifests` but IS in `ingredients` (ingested raw sources), write the ingredient directly to parquet without any assembly step.

**Path B — Named assembly**: `collection_id` found in `join_manifests`. Build `assembly_ingredients` as an ordered dict of ONLY the collection's declared `ingredients:` list in declaration order — preserving the intended base frame.

**Path C — Legacy fallback**: `collection_id` not found anywhere. Falls to first declared assembly for backward compat. Should never fire in a well-formed manifest.

**Join key normalisation**: before calling `DataAssembler`, scan all recipe steps for `on`, `left_on`, `right_on` fields. Cast those columns to `String` on the relevant ingredient frames. Handles both symmetric and asymmetric join keys. Applied per-ingredient to avoid unnecessary casts.

### Ordering law (DataAssembler)

The first ingredient in the `assembly_ingredients` dict IS the base frame. This is not configurable — `DataAssembler.assemble()` hardcodes `first_key = list(self.ingredients.keys())[0]`. The orchestrator MUST preserve declaration order from the manifest's `ingredients:` list.

### Rationale

- Correcting ingredient order eliminates the most common "wrong columns in plot" class of bug without any schema changes.
- Path A allows `target_dataset` to point to a bare source schema — a valid and common pattern (e.g. `amr_heatmap → ResFinder`). Without Path A, these plots always got wrong data from the fallback.
- `String` cast before join is the safe common denominator. Downstream consumers that need `Categorical` can re-cast. The alternative (inferring which dtype to upcast to) is fragile.

### Anti-pattern (removed)

`if not out_p.exists(): orchestrator.materialize_tier1(...)` guards were preventing recomputation when manifests or code changed. Removed from all call sites. `DataAssembler` internal hash-check (ADR-024) handles caching correctly and is faster than checking file existence.

### Implementation reference

`app/modules/orchestrator.py` — `materialize_tier1()` method.
`manifest_data_contract_rules.md` §11–§14 — full documentation with code examples.

---

## ADR-051: `home_theater.py` Decomposition — Phase 24

**Status:** IMPLEMENTED (2026-05-01) — Steps 24-A through 24-D landed on `dev`; final layout below. `home_theater.py` is now 1,278 lines (was 2,853 at pre-flight; -55.2%).
**Context:** `app/handlers/home_theater.py` has grown to 2,547 lines after absorbing Phase 21 (Unified Home Theater) and Phase 22-J (per-plot T3 audit scoping). This reproduces the exact monolith problem that motivated ADR-045 (`server.py` at 2,362 lines). Phase 21 is now stable, making this the right moment to design the split before Phase 23 (deployment) adds further complexity.

**Decision:** Split `home_theater.py` into a thin coordinator (~900 lines) plus three focused handler modules and one pure module, following the ADR-045 Two-Category Law and `define_server(input, output, session, *, ...)` contract.

### Boundary Rule (inherited from ADR-045)

| Category | Location | Rule |
|---|---|---|
| Pure data functions | `app/modules/` | No Shiny imports. Importable from headless scripts. |
| Shiny wiring | `app/handlers/` | All `@render.*`, `@reactive.*`. Never imported outside Shiny context. |

Sub-handlers are called from inside `home_theater.define_server()`, not from `server.py`. This nests one delegation level within the Home tier — `server.py` still has a single `define_home_theater_server(...)` call.

### Files (as implemented)

**`app/modules/t3_recipe_engine.py`** (Step 24-A + 24-D folded prep) — pure helpers:
- `_apply_filter_rows(lf, filter_rows)` — LazyFrame predicate application with
  dtype-aware coercion. (Originally a closure inside `define_server`.)
- `_op_label(op)` — symbolic label for filter operators; lifted in Step 24-D
  so both `export_handlers` and `filter_and_audit_handlers` import one copy.

**`app/handlers/session_handlers.py`** (Step 24-B) — session persistence UI:
- `define_session_server(...)` registers `session_management_ui`,
  `_handle_session_import`, `_handle_session_actions`, `_restore_session`.
- Kwargs: `session_manager`, `current_persona`, `home_state` (3 — leaner than
  originally planned).

**`app/handlers/export_handlers.py`** (Step 24-C) — export pipeline:
- `define_export_server(...)` registers `system_tools_ui`,
  `export_bundle_download`, `_export_bundle_filename`.
- `export_audit_report_ui`, `export_audit_report_download`, `_audit_report_filename`
  **deleted 2026-05-04** (EXPORT-REDESIGN-1) — audit trail now auto-included in
  `report.qmd` T3 Audit Trail section; see `.claude/design/export_specification.md`.
- Kwargs (13): `bootloader`, `orchestrator`, `viz_factory`, `current_persona`,
  `active_cfg`, `tier1_anchor`, `tier_reference`, `tier3_leaf`, `tier_toggle`,
  `applied_filters`, `home_state`, `safe_input`, `active_home_subtab`.

**`app/handlers/filter_and_audit_handlers.py`** (Step 24-D) — filter UI + T3
audit + propagation modal kept in **one file** (deviation from initial plan).
- `define_filter_audit_server(...)` registers `sidebar_filters`,
  `filter_rows_ui`, `filter_form_ui`, `filter_controls_ui`, `_filter_add_row`,
  `_filter_apply`, `_filter_reset`, `_col_drop_to_audit`,
  `_column_presence_per_plot`, `_open_propagation_modal`,
  `_handle_propagation_confirm`, `_plot_has_column`,
  `_clear_filters_on_t3_apply`, the `_make_remove_handler` factory + 50-row
  registry, and a private `_last_apply_count = reactive.Value(0)`.
- Why one file: `_filter_apply`, `_col_drop_to_audit`, and
  `_handle_propagation_confirm` share `_propagation_scratch` and call into
  `_open_propagation_modal`. Splitting would force exposing scratch state
  across module boundaries.
- Kwargs: `applied_filters`, `_pending_filters`, `_propagation_scratch`,
  `home_state`, `tier_toggle`, `active_home_subtab`, `safe_input`, plus six
  closure callables from `define_server` (`_resolve_active_spec`,
  `_resolve_active_lf`, `_spec_discrete_axes`, `_t3_drop_columns`,
  `_all_plot_subtab_ids`, `_plot_label`).

### Shared State Protocol (held)

`applied_filters`, `_pending_filters`, and `_propagation_scratch` remain as
`reactive.Value` instances created inside `home_theater.define_server()`
(Home-scoped, not global). They are passed as keyword arguments to
`define_filter_audit_server(...)` — same pattern as `server.py` → handlers
for `tier1_anchor`, `active_cfg`, etc.

### Verification (each step independently)

- 90/90 unit tests pass (incl. 21-case filter regression in
  `test_filter_operators.py`).
- App import clean: `from app.src.main import app`.
- 12/12 Playwright smoke pass (10 + 2 persona-skip), ~20s. Includes all 4
  filter pipeline tests: form_renders, add_filter_row, apply_filter_no_crash,
  filter_reset_clears_rows.

### Line-count comparison

| Phase | `home_theater.py` LoC |
|---|---|
| Pre-flight (2026-04-30 tag `pre-phase24-20260430`) | 2,853 |
| After 24-A (`_apply_filter_rows` extracted) | 2,759 |
| After 24-B (session block extracted) | 2,545 |
| After 24-C (export block extracted) | 2,017 |
| After 24-D (filter + audit block extracted) | 1,278 |
| **Δ** | **-1,575 (-55.2%)** |

### Implementation reference

- Source file: `app/handlers/home_theater.py`.
- Refactor protocol followed: `.claude/knowledge/archive/refactor_protocol_phase24.md`.
- Per-step change manifests: `.claude/tasks/tasks_phase24.md`.
- Two-Category Law: `app/handlers/__init__.py`.

---

## ADR-052: Left Sidebar Restructure & Persona Template Extensions — Phase 25

> **Partly stale (2026-11-14, ADR-SYNC-1):** the flag cascade gains new rules (ADR-099 point 11, P1, 2026-11-12): audit mode requires comparison, sessions and export; comparison requires the audit flag. Validator rules not built.

**Status:** FULLY IMPLEMENTED (steps A–O, 2026-05-01). All substeps complete including cascade enforcement (25-L), doc rewrite (25-M), and persona name anti-pattern elimination (25-O). Remaining tech debt: 25-N (legacy test stubs).

**Implementation audit (2026-05-01):**

| Step | Commits | Verified by |
|---|---|---|
| 25-A | 8f6e41c, a99e126 | qa smoke 10/10 |
| 25-B | 5ac91a3 | unit (test_persona_validator 12/12) + qa smoke |
| 25-C | e792734, 65f48b8, 806a72b | qa smoke after each commit |
| 25-D | dff0092 | qa + pipeline-static smoke (right sidebar absent) |
| 25-E | b817506, fd6dea2 | qa smoke 10/10 |
| 25-F | 29bf346 | qa smoke 10/10 (new `data_import_handlers.py`) |
| 25-G | a92ae53 | qa smoke 10/10 (audit format radio + active-session export) |
| 25-H | 4bc1e05 | qa smoke 10/10 (new `single_graph_export_handlers.py`) |

**Deviations from the design (status):**

1. ~~**§52-7 (Quarto-native PDF/DOCX)** — Pandoc fallback~~ — **CLOSED** in 25-K (commit `5f4c491`). `render_audit_report(fmt=...)` calls `quarto render --to <fmt>` natively; `pandoc_convert` and `pandoc_available` removed from `app/modules/exporter.py`.
2. ~~**Audit report visibility — hardcoded persona set**~~ — **CLOSED** in 25-K. New `audit_report_enabled` flag added to all 6 persona templates; `export_audit_report_ui` gates on `bootloader.is_enabled("audit_report_enabled")`. `qa` now sees the panel as expected.
3. **Per-session Export buttons removed** — accepted design choice. 25-G replaced the broken per-session `session_export_{sk}` download buttons (no registered backend) with one header-level `session_export_active` button keyed off the active `home_state` session_key. Per-session `Export` is no longer offered in the UI; restore + delete remain.

**Open work tracked separately:**

- **25-L** — ~~PersonaManager dependency-cascade enforcement~~ — `app/modules/persona_manager.py` deleted (2026-05-02, unused dead code). Dependency-cascade enforcement now lives entirely in `bootloader._load_persona_config()`. `bootloader.is_enabled()` is the sole flag-check API; persona name checks are prohibited.
- **25-M** — `ui_implementation_contract.md` rewrite for Phase 25 panel structure.

**Context:** Phase 24 closed cleanly. Visual inspection of the running app and a co-design session (2026-05-01) identified four categories of work: (1) persona-gating bugs and missing `bootloader.is_enabled()` calls throughout the left sidebar; (2) the right sidebar layout container always occupying 340px even when hidden for pipeline personas; (3) the left sidebar accordion having a flat, undifferentiated "System Tools" blob that mixes export, session, and data-ingestion concerns; (4) two new persona-template fields needed to support the production/testing-mode architecture and manifest-locked pipeline personas.

**Decisions:**

### 52-1: Right Sidebar — Conditional Layout (Option A)

The right sidebar container (`ui.sidebar(position="right")` in `app/src/ui.py`) is **excluded at layout build time** for pipeline-static and pipeline-exploration-simple. Previously, `right_sidebar_content_ui` returned `ui.div()` (empty) which left the 340px container in the DOM and wasted screen width.

Fix: read `os.getenv("SPARMVET_PERSONA")` in `ui.py` at startup. If persona ∈ `{pipeline-static, pipeline-exploration-simple}`, omit the `ui.sidebar(right)` argument entirely from `ui.layout_sidebar(...)`. The center column then fills full width. No handler changes required — the persona is immutable for the session lifetime.

### 52-2: Persona Template — New `manifest_selector` Section

All `config/ui/templates/*_template.yaml` files gain a `manifest_selector` block:

```yaml
manifest_selector:
  visible: true          # false = Manifest Choice dropdown hidden from UI
  fixed_manifest: null   # Required when visible=false — path to the manifest YAML
```

**Rule:** pipeline-static and pipeline-exploration-simple → `visible: false` (automated pipeline personas; one pipeline produces one data type, one manifest). All exploration personas → `visible: true`.

**Validator:** `PersonaValidator` (new pure module `app/modules/persona_validator.py`) checks at startup: if `visible=false` then `fixed_manifest` must be a non-null path to an existing file. Validator is called from `app/src/server.py` before `define_server()`.

### 52-3: Persona Template — New `testing_mode` Flag

```yaml
testing_mode: true   # true  = use default test data paths from manifest
                     # false = data injected by pipeline OR chosen by user
```

**Principle (architectural invariant):** pipeline-static and pipeline-exploration-simple are **always production-mode** (`testing_mode: false`). Data arrives via pipeline channels (Galaxy history, Nextflow outputs, etc.). Testing of pipeline integrations is done by switching to a more capable persona (developer or pipeline-exploration-advanced). Pipeline personas never need `testing_mode: true` because testing adds functionality — it never reduces it.

Exploration personas (advanced, project-independent, developer, qa) default to `testing_mode: true` — the data selector pre-fills from manifest default test data paths but the user can override.

### 52-4: Left Sidebar Accordion Restructure

The existing flat "System Tools" accordion panel is split into three named panels:

| New panel | Contents | Was |
|---|---|---|
| **Manifest Choice** | Manifest selector (visible/hidden per persona) | "Project Navigator" |
| **Data Import** | Data directory selector, metadata TSV replacement, multi-file/Excel ingestion | Buried in System Tools |
| **Global Project Export** | Bundle name, quality, plot format, audit report format, download | "System Tools — Export Bundle" |
| **Session Management** | Session import/export (.zip) | "System Tools — Session" |
| **Single Graph Export** | Single-plot + data + manifest fragment download | New (un-deferred from Phase 22) |

The "Filters" accordion panel is unchanged structurally. Data ingestion slots (metadata replacement, multi-file) move from System Tools into Data Import.

### 52-5: Gallery for project-independent

`project-independent_template.yaml`: `gallery_enabled` changed from `false` (absent) to `true`. The Gallery feature flag is documented as an independent config knob (ADR-038 / rules_persona_feature_flags.md). This change makes the Gallery accessible to project-independent users.

### 52-6: Test Lab Rename

`developer_mode_enabled` nav pill renamed from "Dev Studio" to "Test Lab". Same gate flag. Purpose: tooling for testing and mock data generation — "Test Lab" better communicates this intent.

### 52-7: Quarto-based Report Rendering (replaces Pandoc)

Audit report exports (HTML / PDF / DOCX) will be rendered server-side via Quarto, bundled with the Docker container. Quarto handles all three formats natively. The current code writes a `.qmd` template into the export bundle zip but does not run Quarto server-side — Phase 25 adds the server-side render step. Pandoc as a separate dependency is removed. Quarto is an acceptable datascience dependency and will ship in the Docker image.

### 52-8: Passive Exploration — Capability Column Added to Persona Matrix

Two new capability columns formalise existing but undocumented behaviour:

- **`passive_exploration`**: user can apply filters and drop columns to explore the view (T1/T2 — plot updates temporarily, nothing saved, no audit trail). Was already implemented; not documented in the matrix.
- **`t3_audit`**: user can promote filters/drops to the T3 audit pipeline (right sidebar, propagation modal, reason gatekeeper, recipe export).

| Persona | passive_exploration | t3_audit |
|---|---|---|
| pipeline-static | ❌ | ❌ |
| pipeline-exploration-simple | ✅ | ❌ |
| pipeline-exploration-advanced | ✅ | ✅ |
| project-independent | ✅ | ✅ |
| developer | ✅ | ✅ |
| qa | ✅ | ✅ |

### Implementation reference

- Design document: `EVE_WORK/daily/2026-05-01/persona_functionality_side_bars_v3_clean.csv`
- Companion persona template spec: `EVE_WORK/daily/2026-05-01/persona_template_new_fields.md`
- Refactor protocol: `.claude/knowledge/archive/refactor_protocol_phase24.md` (reused)
- Per-step change manifests: `.claude/tasks/tasks_phase25.md` (to be created at phase start)

## ADR-053: Flag-Only Persona Gating — Prohibition on Persona Name String Comparisons

**Status:** IMPLEMENTED (Phase 25-O, 2026-05-01)

**Context:** A persona is an abstract named preset — a convenient bundle of feature flags stored in a YAML template. Runtime code was comparing `bootloader.persona` against hardcoded name strings (`"pipeline-static"`, `"pipeline-exploration-advanced"`, etc.) to make UI and logic decisions. This meant that any custom persona template (different flag combination, novel name) would be invisible to those checks, silently breaking the features it was meant to configure.

Seven violation sites were found across 5 files: `ui.py`, `gallery_handlers.py`, `export_handlers.py`, `home_theater.py` (×2), and the `_T3_PERSONAS` module-level set.

**Decision:**

1. **Prohibition:** Runtime application code MUST NOT compare `bootloader.persona` against name strings. All behavioral branching must use `bootloader.is_enabled(flag_name)`.

2. **New flag `t3_sandbox_enabled`:** Added to all six persona templates and the `PersonaValidator._REQUIRED_FLAGS` list. Controls: T3 wrangling tier visibility in the tier toggle, right sidebar audit panel inclusion in the layout, T3 data slice inclusion in export bundle. (The fourth control this flag originally had, the Gallery "Send to T3" button, was removed by ADR-093, 2026-11-08 — the feature it gated no longer exists.)
   - `false`: `pipeline-static`, `pipeline-exploration-simple`
   - `true`: `pipeline-exploration-advanced`, `project-independent`, `developer`, `qa`

3. **Cascade:** `t3_sandbox_enabled` is a child of `interactivity_enabled` in Group B. If `interactivity_enabled=False`, `t3_sandbox_enabled` is forced to `False` by the bootloader cascade (same as `comparison_mode_enabled`, `session_management_enabled`, etc.).

4. **Corollary:** If future behavior needs gating but no flag exists, add a flag to all templates first. Never add a persona name check.

**Rule documented in:** `.claude/rules/rules_persona_feature_flags.md §Anti-Pattern`

---

## ADR-054: Bootloader — Component Architecture & Startup Contract (2026-05-02)

**Status:** IMPLEMENTED (component existed since ADR-031/ADR-048; this ADR formalises the full contract)

**Context:** `app/src/bootloader.py` is the first module executed at app startup. It is the single authority for deployment profile resolution, persona loading, feature flag evaluation, and path resolution. Prior to this ADR, its behaviour was spread across ADR-031 (path authority), ADR-026 (persona concept, now superseded), and ADR-048 (deployment profile chain). No single document described it as a complete component with a public API, startup sequence, caching model, and known limitations. The deletion of `app/modules/persona_manager.py` (2026-05-02) made the bootloader the sole owner of all persona/flag logic, making this gap acute.

**Decisions:**

### 1. Startup sequence (order is contractual)

At `Bootloader()` instantiation:

1. **Profile resolution** — 4-level priority chain (ADR-048 §4); prints resolved path and level to stdout.
2. **Profile load** — YAML loaded and cached by absolute path string (class-level `_connector_cache`).
3. **Connector lifecycle** — `get_connector(profile)` selects connector class; `connector.fetch_data()` runs data acquisition (no-op for filesystem); `connector.resolve_paths()` returns authoritative location paths stored in `self._resolved_locations`. Startup print: `[Bootloader] Connector: <ClassName> — fetch_data()`. The connector result is cached class-level in `_resolved_locations_cache` keyed by profile path — `fetch_data()` runs at most once per process. (ADR-048 §11)
4. **Persona resolution** — `persona=` kwarg > `SPARMVET_PERSONA` env var > `default_persona` in profile > `ValueError`. Raises at startup with a clear message if no persona source is found.
5. **Persona load + cascade** — template YAML loaded; dependency cascade applied (`_load_persona_config`); prints resolved absolute template path to stdout.
6. **Project discovery** — scans `locations["manifests"]` directory for YAML manifests.

### 2. Public API — sole stable interface for the rest of the app

| Method / attribute | Return type | Purpose |
|---|---|---|
| `bootloader.is_enabled(flag: str) → bool` | bool | Check if a UI feature flag is active after cascade. **The only permitted flag-check mechanism.** |
| `bootloader.get_location(key: str) → Path` | Path | Resolve a named path (`raw_data`, `manifests`, `curated_data`, `user_sessions`, `gallery`) from `self._resolved_locations` — the output of `connector.resolve_paths()`. Not read from the raw profile dict. |
| `bootloader.get_manifest_selector() → dict` | dict | Returns `{visible: bool, fixed_manifest: str|None}` from persona template. |
| `bootloader.get_testing_mode() → bool` | bool | Returns `testing_mode` from persona template. |
| `bootloader.get_automation_setting(key, subkey)` | Any | Returns values from persona template `automation:` block (e.g. ghost_save frequency). |
| `bootloader.persona` | str | Active persona ID (shortname). **Read-only reference only** — never use for behavioral branching (ADR-053). |
| `bootloader.deployment_level` | int (1–4) | Which profile resolution level was used. |
| `bootloader.available_projects` | dict | `{project_id: yaml_path}` map from manifest scan. |

### 3. Caching model

Both profile and persona configs are cached at the **class level** (`_persona_cache`, `_connector_cache`). This means:

- A second `Bootloader()` instantiation in the same process with the same persona/profile hits the cache with zero I/O.
- Tests that call `bootloader.set_persona()` to switch personas do NOT re-read the file if the persona was previously loaded.
- Cache is keyed by persona ID string and absolute profile path string respectively.
- There is no cache invalidation mechanism — profiles and templates are treated as immutable for the process lifetime.

### 4. Persona ID → template path coupling (known limitation)

`SPARMVET_PERSONA` accepts a shortname ID, not a file path. The template path is constructed as:

```
config/ui/templates/<persona_id>_template.yaml
```

**Consequence:** persona ID and filename prefix are coupled. A custom deployment with a differently-named template file must match the filename prefix to the env var value. There is no override mechanism to point at an arbitrary file path.

**Forward-looking enhancement (not yet implemented):** Allow `SPARMVET_PERSONA` to accept an absolute file path as well as a shortname ID — if the value starts with `/` or `./`, treat it as a path; otherwise treat it as a shortname. This would decouple naming from filesystem layout for custom deployments.

### 5. Flag cascade

`_load_persona_config()` applies two cascade rules after loading the raw YAML:

- **Group B:** `interactivity_enabled: false` forces to `false`: `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled`, `export_enabled`, `audit_report_enabled`. A WARNING is printed for each suppressed flag.
- **Group C:** `import_helper_enabled: false` forces `data_ingestion_enabled: false`. WARNING printed.
- **Profile override:** `data_ingestion_enabled: false` in the deployment profile is an absolute override regardless of template value (automated-pipeline deployments push data; users cannot upload).

### 6. Startup print contract

The bootloader always prints two lines to stdout at startup:

```
[Bootloader] Profile resolved at level N (<source label>): /absolute/path/to/profile.yaml
[Bootloader] Persona: <id> → /absolute/path/to/config/ui/templates/<id>_template.yaml
```

These lines are the canonical audit trail for "what config was this session using." Any WARNING lines for cascade suppressions appear after the Persona line. Tests and CI can assert on these lines.

### 7. Persona as file path — ADR-054 amendment (2026-05-02)

**Problem with shortname coupling:** The original design required `SPARMVET_PERSONA=developer` to map to `config/ui/templates/developer_template.yaml` by filename convention. This prevented custom personas from living outside that directory and required all deployment tooling (Galaxy XML, Docker Compose, IRIDA) to know the internal directory layout of the image.

**Decision:** `SPARMVET_PERSONA` (and `default_persona` in deployment profiles) now accepts either an **absolute file path**, a **relative file path**, or a **legacy shortname**. The bootloader detects the form by presence of `/`, `\`, or `.yaml` suffix. Shortnames resolve to `config/ui/templates/<id>_template.yaml` for backward compatibility with existing developer workflow.

**Consequences:**

- `bootloader.persona` = the raw value passed (path or shortname) — used only for cache key construction and startup print.
- `bootloader.persona_path` = the resolved absolute `Path` object — used for I/O and validation.
- `bootloader.persona_display_name` = `display_name` from config → `persona_id` → raw value. This is what the UI shows; never a path.
- `current_persona` reactive (server.py) now holds `bootloader.persona_display_name`, not the raw path or shortname.
- `PersonaValidator` Rule 1 (persona_id must match filename) removed — filename is no longer meaningful.
- Any persona config file can live anywhere: bundled in a Docker image at `/profiles/`, on a network share, or in the repo at any depth.

**Galaxy / multi-pipeline pattern:**

```xml
<!-- Each pipeline XML wrapper sets its own persona file path -->
<environment_variable name="SPARMVET_PERSONA">/profiles/amr_pipeline_persona.yaml</environment_variable>
```

Or embed in the deployment profile so only one env var is needed at launch:

```yaml
# amr_profile.yaml
default_persona: /profiles/amr_pipeline_persona.yaml
```

**Documentation:** `docs/reference/environment_variables.qmd`, `.claude/rules/rules_persona_feature_flags.md`

---

## ADR-055: CSS Theme Architecture — Externalised Stylesheet & Per-Persona Override (2026-05-02)

**Status:** IMPLEMENTED

**Context:** `CSS_THEME` was a 150-line Python string embedded in `app/src/ui.py`. It was invisible to CSS tooling (linters, formatters, IDEs), impossible to override per-deployment without editing Python, and contained a latent bug (a CSS comment written as `# text` rather than `/* text */`).

**Decision:**

1. Extract the stylesheet to `config/ui/theme.css` — the authoritative base stylesheet, sectioned with CSS comments. This file is the single place to edit global UI styling.
2. `app/src/bootloader.py` gains a new public method `get_theme_css_path()` that reads the `theme_css` key from the active persona template (falls back to `"config/ui/theme.css"` if not set).
3. `app/src/ui.py` reads the CSS file via `bootloader.get_theme_css_path()` at module load time and injects it via `ui.tags.style()`.
4. All six persona templates (`config/ui/templates/*_template.yaml`) declare `theme_css: "config/ui/theme.css"` after the `logic_access` line, making the extension point explicit.

**Consequences:**

- A deployment creates `config/ui/my_org_theme.css` and sets `theme_css: "config/ui/my_org_theme.css"` in its persona template — no Python changes required for branding.
- The base theme (`config/ui/theme.css`) remains available to any persona that does not override.
- CSS is now editable with standard CSS tooling and diffable in version control.

**Governance (2026-05-09):**

The authoritative CSS design token specification is `.claude/rules/rules_css_style_spec.md`. Before writing any CSS rule, agents MUST read that file to verify color palette, typography scale, border-radius values, and button/panel patterns. An automated compliance audit (`scripts/audit_css_style.py`) runs weekly (thursdays) to detect off-palette colors, forbidden Bootstrap defaults, and out-of-scale font sizes (ADR-073, Routine 14).

---

## ADR-056: View Title Banner Pattern & "Test Lab" Rename (2026-05-02)

**Status:** IMPLEMENTED

**Context:** Blueprint Architect, Test Lab, and Gallery views each had a bare `h4(..., class_="centered-header")` + paragraph + `hr` as their page heading — visually disconnected from the rest of the app chrome. The right sidebar (Dev Inspector / Gallery Explorer) cards appeared as plain static text with no structural match to the Home "Pipeline Audit" sidebar. Additionally the Python module `dev_studio.py` used the label "Developer Studio: Synthetic Engine" in its heading while the nav pill said "Test Lab" — inconsistent naming.

**Decisions:**

1. **`.view-title-banner` CSS component** — a new reusable class provides a rounded, shadowed banner with two text tiers (Primary bold ~1rem, Secondary normal ~0.78rem muted). Used for all view headings. Added to `config/ui/theme.css`.

2. **Rename "Developer Studio" → "Test Lab"** everywhere in user-visible text. The Python module remains `dev_studio.py` (internal name). The old name "Developer Studio" is recorded here as a legacy alias. The nav pill label "Test Lab" is canonical.

3. **Banner texts (all two-line):**
   - Gallery: "📚 Gallery Inspiration" / "Browse visual recipes for inspiration. Did you see a nice figure? Send us a request for recipe implementation."
   - Test Lab: "Test Lab: Synthetic Engine" / "Generate mock datasets to verify pipeline robustness across any schema."
   - Blueprint Architect: "Blueprint Architect Flight Deck" / "Pipeline overview — helps you build manifests."

4. **Right sidebar for Gallery and Test Lab** — structure deferred; functionality not yet defined. Sidebar cards retain placeholder content until ADR-05x specifies Dev Inspector and Gallery Explorer behaviour.

**Consequences:**

- All three views open with a visually consistent, branded top-of-content banner.
- `dev_studio.py` heading string changed from "Developer Studio: Synthetic Engine" to "Test Lab: Synthetic Engine".
- No functional changes to left/right sidebar content in this ADR.

---

## ADR-057: Gallery Sidebar Refactor — Internal Sidebar → nav_sidebar Accordion (2026-05-02)

**Status:** IMPLEMENTED

**Context:** `gallery_viewer.render_explorer_ui()` returned a `ui.layout_sidebar()` with a 280px internal sidebar carrying the recipe selector, clone button, and all three taxonomy filter groups (Family / Data Pattern / Difficulty). This pattern was inconsistent with Home, Blueprint, and Test Lab, all of which keep interactive controls in the persistent left `#nav_sidebar`. The internal sidebar wasted horizontal space and prevented the gallery preview from using the full theater width.

**Decisions:**

1. **Gallery filter UI moves to `#nav_sidebar`** via the `sidebar_tools_ui` Gallery branch in `home_theater.py`. The filter accordion is structured as three `ui.accordion_panel()` sections — Family, Data Pattern, Difficulty — plus a bottom Apply button, mirroring Home's Filters panel layout.

2. **Recipe selector and clone button** move to the top of the `sidebar_tools_ui` Gallery branch (above the filter accordion) — they are the primary navigation controls for the view and belong with the nav tools, not embedded in the content. (The clone button itself was removed by ADR-093, 2026-11-08; the recipe selector's position is unchanged by that removal.)

3. **Gallery main content** (`gallery_tech_tabs` + educational pane) is rendered as a plain full-width `ui.div()` — no `ui.layout_sidebar()` wrapper.

4. **Right sidebar ("Gallery Explorer")** — currently a static card with help text. Deferred to a future ADR once Gallery Explorer functionality is defined.

**Consequences:**

- `gallery_viewer.render_explorer_ui()` no longer calls `ui.layout_sidebar()`.
- `home_theater.py` `sidebar_tools_ui` Gallery branch replaces the "Discovery Mode Active" placeholder with recipe selector + accordion filters.
- Reactive inputs (`gallery_recipe_select`, `gallery_filter_*`, `btn_apply_gallery_filters`) remain at the same IDs — no changes to `gallery_handlers.py` reactive logic.
- `gallery_viewer.render_explorer_ui()` still builds the accordion filter UI via a helper so both callers (sidebar_tools_ui and any future modal) can reuse it.

---

## ADR-058: Data Import — Explicit Assignment Table (IMPORT-1, 2026-05-02)

**Status:** IMPLEMENTED

**Context:** When a user uploads data files, the app needs to know which uploaded file maps to which dataset ID in the manifest. Two options were considered:

- **Option A (naming convention):** infer dataset ID from filename (e.g., `metadata.tsv` → `metadata`). Fast but brittle — breaks when files are renamed or when multiple datasets share a common naming root.
- **Option B (explicit table):** after upload, show a `filename → [dataset dropdown]` assignment table. User assigns each file explicitly.

**Decision:** Option B — explicit assignment table.

Rationale: users uploading real data will often have files with institution-specific names (e.g., `NVI_AMR_2024_export.tsv`, not `amr_profile.tsv`). Guessing by filename is unreliable and provides no recovery path. The assignment table makes the mapping explicit, auditable, and reversible.

**Implementation:**

1. `data_import_handlers.py` — rewritten to:
   - Render `data_import_assignment_ui`: one row per uploaded file, each with a `filename` label + dataset-ID dropdown (`input_select(f"data_import_assign_{i}")`), plus a single **Apply** button and per-file error display.
   - On Apply: run `MetadataValidator.validate()` per file; surface errors inline (column names, wrong dtype); on success, copy to `source.path`, delete parquet cache, bust bootloader LF cache, increment `data_refresh_trigger`.
2. `app/src/server.py` — `data_refresh_trigger = reactive.Value(0)` added to shared state.
3. `app/handlers/home_theater.py` — `_resolve_t1_lf` subscribes to `data_refresh_trigger`; all plot renders invalidate after import.

**Failure path:** if `MetadataValidator` reports errors, no file is written. The user sees per-file error messages inline. They can re-upload without triggering a plot re-render. Only a successful Apply busts the cache.

**Consequences:**
- Import is always explicit: no silent filename-to-dataset matching.
- `data_refresh_trigger` is the standard mechanism for "tell all plots the source data changed" — any future data-mutation path (not just file import) should increment it rather than calling individual render invalidations.

---

## ADR-059: VizFactory `breaks_integer` Param — Integer Axis Breaks (VIZ-BREAKS-INT, 2026-05-02)

**Status:** IMPLEMENTED

**Context:** Year columns stored as `Int64` (after explicit `cast` in wrangling) were rendering with float axis labels (`2018.0`, `2019.0`) because plotnine's default break algorithm uses float arithmetic. A manifest-level parameter was needed so plot authors could opt in to integer-only axis breaks without editing Python.

**Decision:** Add `breaks_integer: true` as an optional parameter to `scale_x_continuous` / `scale_y_continuous` manifest layer specs.

**Implementation:**

`libs/viz_factory/src/viz_factory/scales/core.py`:
```python
def _integer_breaks(lims):
    return MaxNLocator(integer=True).tick_values(lims[0], lims[1])

def _resolve_continuous_spec(spec):
    spec = dict(spec)
    if spec.pop("breaks_integer", False):
        spec.setdefault("breaks", _integer_breaks)
    return spec
```
Both `scale_x_continuous` and `scale_y_continuous` handlers call `_resolve_continuous_spec(spec)` before building the plotnine scale object.

**Key constraint:** plotnine calls `breaks(limits)` where `limits` is a `(min, max)` tuple. `MaxNLocator` is not a direct callable with that signature — it must be wrapped as `_integer_breaks`.

**Manifest usage:**
```yaml
layers:
  - name: scale_x_continuous
    params:
      breaks_integer: true
```
Note: `breaks_integer` must be nested under `params:` — VizFactory reads `layer_spec.get('params', {})`, not the top-level layer dict.

**Consequences:**
- Plot authors can request integer-only breaks in the manifest; no Python changes required per plot.
- The `breaks_integer` key is consumed and removed from `spec` before passing to plotnine — it does not appear as an unknown kwarg.
- Any other custom break logic should follow the same `_resolve_continuous_spec` extension pattern.

---

## ADR-060: Notification Log Pattern — `make_notifier` + Right Sidebar Alert Accordion (UX-NOTIF-1, 2026-05-02)

> **Partly stale (2026-11-14, ADR-SYNC-1):** the notification log moved from the right to the left sidebar on 2026-11-08 (issue #33); the amendment is recorded in ADR-073.

**Status:** IMPLEMENTED

**Context:** `ui.notification_show()` toasts disappear after a few seconds. Users were missing failure notifications (e.g. session import errors, export problems, T3 apply blocks). No persistent log existed.

**Decision:**

1. **`app/handlers/notification_utils.py`** — new module, the sole place that wraps `ui.notification_show`. The `make_notifier(notification_log)` factory returns a `_notify(msg, type, duration)` callable that both fires the toast and appends a timestamped entry to a shared `notification_log` reactive.

2. **`notification_log = reactive.Value([])`** declared in `server.py` shared state block, alongside `data_refresh_trigger`. Passed into `home_theater.define_server` and `audit_stack.define_server`, which in turn thread it to all inner handler define calls.

3. **Right sidebar `notification_log_panel_ui`** — a `@render.ui` in `home_theater.py` that renders the log as a collapsed accordion (`🔔 Alerts (N)`) appended to every right sidebar state except the pipeline-persona empty return. Entries shown newest-first, type-colored, 160px scroll.

4. **Scope:** only user-facing handlers get `_notify` (filter_audit, audit_stack, session, export, data_import, sge — 24 call sites). Developer-internal handlers (Blueprint, Wrangle, Gallery clone, DevStudio, ingestion) keep plain `ui.notification_show` since those notifications are tool-level, not user-pipeline-level.

**Consequences:**

- Any new handler that should log notifications: import `make_notifier`, call at top of `define_*`, use `_notify(...)` throughout. No other changes needed.
- `notification_log` is persisted to the T3 ghost on every `btn_apply` (UX-NOTIF-2, 2026-05-09): `session_manager.write_t3_ghost()` accepts `notification_log: list | None` and stores it under `"notification_log"` in the ghost JSON. On session restore, `session_handlers.py` reads the saved log and calls `notification_log.set(saved_log)` so the right-sidebar alert accordion is repopulated. Old ghosts without the key return `[]` via `.get("notification_log", [])` — no migration needed.
- If a handler has `notification_log=None` (e.g. called from a test or future context that doesn't pass the log), `_notify` gracefully falls back to plain toasts — no crash.
- The pattern does NOT replace `ui.notification_show` globally — it is opt-in per handler, scoped to user-pipeline operations.

## ADR-061: Gallery Theater Collapsible Panes + recipe_meta Standard Format (2026-05-03)

**Status:** Accepted

**Context:** The Gallery theater used a fixed two-pane vertical layout: a `navset_card_tab` at the top and a yellow "Visual Cookbook: Guidance" pane at the bottom (always fully expanded, `min-height: 400px`). Users wanting to read the full guidance content had no way to temporarily hide the preview tabs, and vice versa. Additionally, the educational markdown content had inconsistent heading hierarchy: `# Recipe Metadata: X` (h1) was visually larger than the "Visual Cookbook: Guidance" accordion header, and taxonomy classification lines (`## Family (Purpose): Ranking`) were styled identically to content section headings (`## Suitability`), making both visually indistinguishable.

**Decision:**

1. **Collapsible panes** — both the Preview tabs (`#gallery_preview_accordion`) and the Guidance pane (`#gallery_guidance_accordion`) are wrapped in separate `ui.accordion()` with `open=True`. Both are open on first load; either can be collapsed independently via the accordion header toggle.

2. **recipe_meta.md standard format** — all gallery recipe markdown files follow a 3-tier structure:
   ```markdown
   ## [Recipe Name]
   
   > 📊 [Family] · 🔢 [Data Pattern] · 📈 [Difficulty]
   
   ### Section Heading
   …
   ```
   - `##` = recipe name (h2, `1.0rem/700`) — same visual weight as the accordion header
   - `> ` blockquote = taxonomy tag strip — compact, left amber border, visually distinct from headings
   - `###` = content sections (h3, `0.85rem/700/uppercase`) — sub-headings, clearly below title

3. **CSS consolidated in §17** — all `.gallery-md-pane` content rules (heading scale, blockquote tag strip, images, tables, body text) live in `config/ui/theme.css` section 17 "Educational Guidance Pane Content". Override per deployment via `@import theme.css` + selector override in a persona-specific CSS file (same pattern as `assets/demo/demo_vetinst.css`).

4. **Layout cleanup** — removed `ui.hr()` between the view-title-banner and split viewer; removed the `height: 10px` structural gap div (replaced by `gap-2` on the flex column parent).

**Consequences:**
- `recipe_template.md` updated to document the standard — new recipes must follow this format.
- All 13 existing `recipe_meta.md` files migrated (2026-05-03).
- CSS §15 "Guidance Header Scaling" removed (consolidated into §17). Any future heading-scale overrides belong in §17.
- `#gallery_guidance_accordion .accordion-item { background: #fff9c4 !important }` must win over `.theater-container-main .accordion-item { background: #ffffff !important }` — it does because an ID selector always beats a class selector.

---

## ADR-062: Sidebar Toggle — Defer to bslib Positioning (2026-05-03)

**Status:** Accepted

**Context:** Phase 26 CSS applied `position: fixed !important` to `.collapse-toggle` (bslib's sidebar expand/collapse button) with explicit `top/left/right` coordinates to pin both toggles to viewport corners. Two bugs resulted:
1. The selector `#main_layout_outer > .bslib-sidebar-layout > .collapse-toggle` never matched — `#main_layout_outer` IS the `bslib-sidebar-layout` element, so the intermediate `.bslib-sidebar-layout` class was a phantom extra step. The left toggle received `position: fixed` but no coordinates — behaviour undefined.
2. More fundamentally: bslib uses `display: grid !important` with a `transition: grid-template-columns` for sidebar collapse animation. During this transition, the grid container becomes a new [fixed-containing-block](https://drafts.csswg.org/css-position/#fixed-cb) for its children in most browsers. A `position: fixed` child of an animating grid is re-anchored to that grid — not the viewport — and ends up at an unpredictable position after the transition completes. When both sidebars are collapsed in sequence, the toggles become unclickable or lost.

**Decision:** Remove all `position`, `top`, `left`, `right` overrides from `.collapse-toggle`. Only apply:
```css
.collapse-toggle {
    transform: scale(0.75) !important;
    z-index: 1100 !important;
}
```
Bslib positions the toggle correctly via its own `position: absolute` + CSS variables that adapt when `.sidebar-collapsed` class is added. Our only concern is visual size (scale) and ensuring it sits above any app content (z-index 1100 > bslib default 1000).

**Consequences:**
- Toggle buttons appear at the border between sidebar and main content (natural bslib position), not pinned to viewport corners. This is the standard bslib UX — accepted trade-off for reliable collapse/expand behaviour.
- Any future attempt to reposition toggles must work WITH bslib's grid-based positioning, not against it (e.g., via CSS variable overrides `--bslib-collapse-toggle-*` if bslib exposes them, or a JS portal approach).

---

## ADR-063: Gallery 6-Axis Taxonomy (2026-05-03)

> **SUPERSEDED (ADR-100 point 9; DEC21, DEC47, DEC48, decided by Eve 2026-11-13):** gallery examples are standard recipes in profile `gallery`; the classification is the `taxonomy` key on the plot entry, not the bundle's `info:` block; it has five axes and `geom` is derived from the first layer, not typed; the tag strip of `example_meta.md` is generated from `taxonomy`, not written by hand; the checker runs at index rebuild, at app start and in the tests. The text below is history.

**Status:** Accepted

**Context:** The original gallery taxonomy had 3 axes (family/pattern/difficulty), which were too coarse for users to find the right chart type efficiently. A user wanting a "geom_violin" specifically, or a chart that shows "ranking", had to browse recipe names rather than filter. The sidebar had 3 filter panels; adding 3 more required coordinated changes across the manifest format, pivot index, sidebar UI, and filter logic.

**Decision:** Add 3 new taxonomy axes to every gallery recipe manifest `info:` block:

| Field | CSS icon | Meaning |
|---|---|---|
| `geom` | ⚙️ | Primary plotnine geom/stat function name (exact lowercase, e.g. `geom_violin`) |
| `show` | 🎯 | What the chart communicates (`distribution`, `ranking`, `trend`, `relationship`, `change`, `proportion`, `frequency`, `normality`, `uncertainty`) |
| `sample_size` | 📏 | Recommended data volume (`any`, `individual points`, `medium+`, `large`) |

All 34 existing recipe manifests and `recipe_meta.md` tag strips were updated. The blockquote tag strip is now 6 fields:
```
> 📊 Family · 🔢 Data Pattern · 📈 Difficulty · ⚙️ geom_name · 🎯 show_value · 📏 sample_size_value
```

**Implementation:**
- `gallery_manager.py` — `submit_recipe()` accepts 3 new optional params; `rebuild_index()` adds `by_geom`, `by_show`, `by_sample_size` to the pivot dict
- `gallery_viewer.py` — `build_sidebar_ui()` adds 3 new `_filter_panel()` calls; all 6 taxonomy sub-panels default to `open=False` (collapsed) so the sidebar isn't overwhelming
- `gallery_handlers.py` — 3 new "Select all" sync effects; `_update_gallery_options()` refactored with `_pivot_set(axis, selections)` helper:
  - `_pivot_set` returns the full recipe set when selections is empty (no filter), or the union of matching IDs when selections is non-empty
  - `valid_ids` = 6-way intersection of all axis results
  - Empty = no filter (not "filter everything") — critical for single-axis browsing
- `assets/gallery_data/TAXONOMY_CHEATSHEET.md` — single-file canonical reference for all icon/axis/value mappings

**Consequences:**
- New recipes must populate all 6 fields in `info:` — `rules_gallery_standards.md` updated.
- `gallery_index.json` must be regenerated via `refresh_gallery.py` after any manifest change.
- Allowed values for `geom` are the exact plotnine function names (checked against `TAXONOMY_CHEATSHEET.md`). Values for `show` and `sample_size` are strict enums.

---

## ADR-064: Accordion-First UI Harmonization — §18/18b CSS Pattern (2026-05-03)

**Status:** Accepted

**Context:** Three content panels used inconsistent collapse/expand mechanisms: the Home Main Plot Card and Blueprint Work Area used `data-bs-toggle="collapse"` (Bootstrap's native collapse widget), which renders a visually separate grey strip that looks disconnected from the content below. The Gallery theater (ADR-061) used bslib `ui.accordion()` which renders as a unified card — header + content share one rounded container. The Data Preview accordion title used an inline `style` attribute forcing grey/light font that overrode the CSS bold/dark policy.

Additionally, CSS `border-radius: 0 0 7px 7px` was applied to inner navset-cards to round only the bottom corners, making accordions appear rounded at the bottom but flat at the top — visually inverted from expected card aesthetics.

**Decision:**

1. **`_collapsible_panel()` helper** (in `home_theater.py`) — wraps any content in `ui.accordion(ui.accordion_panel(title, content, value=...), id=..., open=panel_value)`. Single pattern for all collapsible content panels in Home Theater. Matches Gallery §14 style exactly.

2. **Blueprint Work Area** — changed from Bootstrap collapse to `ui.accordion()` with id `blueprint_workarea_accordion`. Bootstrap Glimpse + Plot Preview cards kept as collapse widgets (two small live-view panels at the bottom), but styled to match accordion aesthetics: `font-weight: 700`, `background: #f8f9fa`, `padding: 2px 10px`, `border: none`.

3. **CSS §18 (global)** — applied to ALL `.theater-container-main` and `.wrangle-studio-container` accordion buttons:
   - Bold 0.85rem dark text
   - `#f8f9fa` collapsed / `#ffffff` expanded background
   - `box-shadow: none` on expanded (removes Bootstrap's inset separator line)
   - `border: none` on accordion-items

4. **CSS §18b (per-ID)** — for `#home_plots_body_accordion`, `#acc_home_data`, `#blueprint_workarea_accordion`:
   - `.accordion-item { border-radius: 8px !important; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.08) }` — outer clip fixes top-corner rounding; shadow provides card depth
   - Inner navset-card/pill: `border-radius: 0 !important` — let the accordion-item's `overflow: hidden` handle all corner clipping

5. **Bootstrap collapse cards** (`.wrangle-studio-container > .card`):
   - `border: none; border-radius: 8px; overflow: hidden; box-shadow`
   - `.card-header { border-radius: 8px 8px 0 0; border-bottom: none; padding: 0 }`

6. **Gallery fixes** — `#gallery_preview_accordion .accordion-item { border: none; box-shadow; border-radius: 8px; overflow: hidden }` eliminates Bootstrap's default `1px solid rgba(0,0,0,.125)` that was rendering as a grey bar. `#gallery_guidance_accordion .accordion-item { box-shadow: none }` prevents default shadow from bleeding between stacked accordions.

**Conventions for future agents:**
- Any new collapsible panel in `theater-container-main` MUST use `_collapsible_panel()` or an equivalent `ui.accordion()` wrapper — never `data-bs-toggle="collapse"`.
- All accordion-items in central theater areas need `overflow: hidden` to clip corners correctly.
- Never apply `border-radius: 0 0 7px 7px` on inner navset-cards when the accordion-item already has `border-radius + overflow: hidden`.
- Inline `style=` on panel titles overrides CSS policy — use plain strings or CSS-class spans only.

**Consequences:**
- Bootstrap collapse widgets in Blueprint (Glimpse/Plot Preview) are kept but look like mini-accordion headers — consistent visual language.
- The pattern is now: `ui.accordion()` = primary panel collapsible container; Bootstrap `card` = secondary small live-view widget inside a panel.

---

## ADR-065: CSS Colour Token Consolidation — `#345beb` as Sole Primary Blue (2026-05-03)

**Status:** IMPLEMENTED

**Context:** After ADR-055 (externalised stylesheet) and ADR-064 (accordion normalisation), several CSS rules still carried Bootstrap's default `#0d6efd` or dark-text `#1a1a1a` values on interactive element labels. TubeMap accordion text was deliberately reset to `#1a1a1a` in ADR-064 as part of normalisation, which was correct for neutral headers but wrong for labelled sections that should align with the primary accent. Additionally, ADR-064 Python changes (Home plot-collapse card, Blueprint Plot Preview card) introduced visual regressions caught on demo-day — `home_theater.py` and `wrangle_studio.py` were restored to pre-ADR-064 state via `git checkout bdf8723`, while the ADR-064 CSS rules (§18/18b) were kept.

**Decision:**

1. **`#345beb` is the sole primary blue accent.** Bootstrap default `#0d6efd` MUST NOT appear in `theme.css` or Python inline styles. It is overridden globally on `.btn-primary` (§6). Any new CSS rule introducing an accent colour MUST use `#345beb`.

2. **Full colour pass (§3/§5/§6/§9/§12/§14/§16/§17/§18):** All interactive label text (nav pill links, tab links, accordion headers, card-header titles, sidebar tier h6 dividers, Bootstrap collapse card button text) now uses `#345beb`.

3. **Three-token colour vocabulary for action buttons:**
   - Primary / analytical: `#345beb` (`.btn-primary`, `#btn_apply`)
   - Export / ingest: `#10a395` (teal) — `#btn_export`, `#filter_add_row`, upload buttons
   - Destructive / pending: `#ffc107` (amber) — `#filter_reset`, `.recipe-pending-badge`, `[id^="session_delete_"]`

4. **Right sidebar card full rounding:** `#audit_sidebar .card { border-radius: 8px }` — previously `8px 8px 0 0`. All four views share this rule; bottom corners are now rounded for visual homogeneity.

5. **CSS hard constraints documented** in `docs/reference/ui_style_guide.qmd`:
   - `#acc_home_data .accordion-body` must keep `overflow: visible` — selectize dropdowns clip otherwise.
   - `#gallery_guidance_accordion .accordion-item` intentionally has `overflow: hidden` — no dropdowns inside; needed for corner clipping.
   - `background-color` clips to its own `border-radius` without `overflow: hidden` on parent — apply `border-radius` on the element whose background you want clipped, not its ancestor.
   - Blueprint Live Data Glimpse `<button>` background (`#e9ecef`) is Python inline — CSS must not win this with `!important` (would desync Bootstrap toggle visual state).
   - Shiny's Bootstrap build does NOT use `--bs-form-check-input-checked-bg-color` — checked state must target `.shiny-input-container .radio input:checked`, and even that may lose to Shiny's internal specificity.

6. **Python revert scope:** ADR-064 Python changes to `home_theater.py` (Home plot collapsible card via `_collapsible_panel()`) and `wrangle_studio.py` (Blueprint Plot Preview Bootstrap card) were reverted to `bdf8723`. ADR-064 CSS (§18/18b) is unchanged and valid against the reverted Python.

**Conventions for future agents:**
- Never introduce `#0d6efd`, `#007bc2`, or `#1a1a1a` on accent-role text. Check `theme.css` for the `#345beb` pattern before adding any new colour value.
- When adding a new CSS rule for a Shiny toggle/checkbox checked state, use the `.shiny-input-container .radio input:checked` selector and document in §3 that it may not win against Shiny internals.
- The Blueprint Glimpse header background is pinned in Python — do not fight it with `!important`.
- Refer to `docs/reference/ui_style_guide.qmd` for the full per-element selector/modifiability table before changing any panel's visual style.

**Consequences:**
- Visual language is now consistent: `#345beb` blue = all semantic labels across all 4 views.
- Developer documentation exists: `docs/reference/ui_style_guide.qmd` is the single reference for "what selector do I need and can I safely change it?"
- ADR-064 Python changes deferred — the collapsible Home plot card is `THEATER-1` in the open backlog.

---

## ADR-066: Rename `assembly_manifests` → `join_manifests` (2026-05-04)

**Status:** IMPLEMENTED (2026-05-04)

**Context:** The term "assembly" has a precise and well-known meaning in bioinformatics (genome/contig assembly from sequencing reads). Using it for the dataset-joining section of manifests creates confusion, particularly in the Cytoscape TubeMap which is visible to the whole team.

**Decision:** Rename all occurrences of the `assembly` concept (where it refers to joining datasets) to `join`.

| Old | New |
|-----|-----|
| YAML key `assembly_manifests:` | `join_manifests:` |
| Python dict key `"assembly_manifests"` | `"join_manifests"` |
| Role string `"assembly"` | `"join"` |
| TubeMap node label `…\nAssembly` | `…\nJoin` |
| TubeMap node label `…\nAssembly Wrangling` | `…\nJoin Wrangling` |
| UI label `◆ Assembly` | `◆ Join` |
| UI label `Assembly Output (Input)` | `Join Output (Input)` |
| Variable `assemblies` | `join_defs` |
| Variable `asm_block` | `join_block` |
| Variable `is_assembly` | `is_join_step` |
| Variable `assembly_rels` | `join_rels` |

**Exception — not renamed:**
- `session_manager.py` and `debug_session_flow.py`: `{"assembly": ..., "contracted": ...}` — these are Parquet file path labels internal to the session ghost save mechanism, unrelated to the manifest role.

**Variable name rule:** Never use bare `join` as a Python variable name — it shadows `str.join()` and is confusing adjacent to Polars. Use `join_defs`, `join_block`, `join_step`, `is_join_step`.

**Scope:** ~35 files, ~65 occurrences. Config manifests, test fixtures, app/, libs/, docs. EVE_WORK/ historical daily logs left unchanged.

**Consequences:** Existing session ghost saves referencing `assembly_manifests` in serialised state will fail to find `join_manifests` on restore. Any manifests not in this repo still using the old key will fail to load. See `changelog.md` for full record.

---

## ADR-067: Extract `libs/blueprint_arch/` — Blueprint Architect Pure-Python Logic (2026-05-05)

> **Partly stale (2026-11-14, ADR-SYNC-1):** the navigator is to be rebuilt on the shared `utils.recipe_graph` in `libs/utils`, one source of truth for HOME and Blueprint (ADR-099 point 16(d), 2026-11-12); not built.

**Status:** IMPLEMENTED (2026-05-05)

**Context:** `blueprint_mapper.py` lived in `libs/utils/` — a general-purpose headless lib — alongside config loading, hashing, and error utilities. `manifest_navigator.py` lived in `app/modules/`, violating the Two-Category Law (ADR-045) even though it has zero Shiny dependency and was already declared headless-safe. Both files exist solely to serve the Blueprint Architect feature.

**Decision:** Create `libs/blueprint_arch/` as a dedicated editable lib for all Blueprint Architect pure-Python logic.

**Moved:**
- `libs/utils/src/utils/blueprint_mapper.py` → `libs/blueprint_arch/src/blueprint_arch/blueprint_mapper.py`
- `app/modules/manifest_navigator.py` → `libs/blueprint_arch/src/blueprint_arch/manifest_navigator.py`
- `libs/utils/tests/debug_blueprint_mapper.py` → `libs/blueprint_arch/tests/debug_blueprint_mapper.py`

**Import changes:** `blueprint_handlers.py` updated from `utils.blueprint_mapper` and `app.modules.manifest_navigator` to `blueprint_arch.*`.

**Rationale:** Gives the Blueprint Architect module a clean, growable home. Removes a headless-only module from `app/modules/` (ADR-045 compliance). Keeps `libs/utils/` focused on cross-cutting helpers (config, hashing, errors).

**Consequence:** `libs/blueprint_arch` must be installed as an editable package (`.venv/bin/pip install -e libs/blueprint_arch/`). Confirmed working.

---

## ADR-068: Extract `libs/test_lab/` + Absorb `generator_utils` + Rename `dev_studio` (2026-05-05)

**Status:** IMPLEMENTED (2026-05-05)

**Context:** `libs/generator_utils/` contained four modules (`aqua_synthesizer`, `bootstrapper`, `extractor`, `reconciler`) for synthetic data generation, manifest bootstrapping, XLSX extraction, and key reconciliation. `app/modules/dev_studio.py` (class `DevStudio`) was the Shiny UI for this functionality — its banner already displayed "Test Lab". The old package name `generator_utils` was undersized (it covers extraction and reconciliation, not just generation) and the name `dev_studio` / `DevStudio` referred to a superseded design concept.

**Decision (Option B — absorb):** Create `libs/test_lab/` and move all four `generator_utils` source modules into it. Do NOT keep `generator_utils` as a separate dependency.

**Moved:**
- `libs/generator_utils/src/generator_utils/{aqua_synthesizer,bootstrapper,extractor,reconciler}.py` → `libs/test_lab/src/test_lab/`
- `libs/generator_utils/tests/*` → `libs/test_lab/tests/` (with imports updated `generator_utils.*` → `test_lab.*`)
- `generator_utils` uninstalled from venv; directory removed.

**Renamed:**
- `app/modules/dev_studio.py` → `app/modules/test_lab_studio.py`
- Class `DevStudio` → `TestLabStudio`
- All consumers (`server.py`, `home_theater.py`) updated. The local variable name `dev_studio` is kept as a parameter-name convention.

**Import changes:** `assets/scripts/generate_demo_data.py` updated from `generator_utils.aqua_synthesizer` to `test_lab.aqua_synthesizer`.

**Rationale:** Unified lib allows Test Lab functionality to grow (future: inject T3 node types, run headless schema validation, drive the reconciler from the UI). Simpler dependency graph — one package instead of two.

**Consequence:** `libs/test_lab` must be installed as an editable package (`.venv/bin/pip install -e libs/test_lab/`). Confirmed working.

---

## ADR-069: Complete Export Audit Trail Standard (2026-05-05)

> **Partly stale (2026-11-14, ADR-SYNC-1):** `decision_hash` is retired (ADR-101, 2026-11-12) and no longer in the code (checked 2026-12-29: no hit in `libs`, `app`, `assets`, `scripts`, tests; DECISION-HASH-REMOVE-1 is closed, `.claude/tasks/tasks_archive_2026_12.md`); the provenance record of today is the one of ADR-097 (four legs, `effective_run.yaml`). Not checked here: whether rule 1 (no opt-out) still holds for both export modes of ADR-097.

**Status:** DECIDED — implementation pending

**Context:** Export surfaces (bundle README, report.qmd, image files) currently include only a subset of provenance information. For scientific traceability, reproducibility, and regulatory/institutional compliance, every export must carry a complete, machine-readable and human-readable audit trail. This is a non-negotiable design requirement of the project.

**Decision — three binding rules:**

### Rule 1: All provenance fields are always present — no flag, no opt-out

Every export surface must include the full provenance set below. There is no persona flag, configuration option, or UI toggle that disables this. If an export is generated, the audit trail is generated with it.

### Rule 2: Complete provenance set (mandatory in every export)

| Field | Description | Source |
|---|---|---|
| `data_batch_hash` | SHA256 of raw source files | `home_state["data_batch_hash"]` |
| `manifest_sha256` | SHA256 of the loaded manifest YAML | `home_state["manifest_sha256"]` |
| `decision_hash` | SHA256 of the wrangling recipe (all T1/T2 transforms) | Read from Parquet metadata key `sparmvet_decision_hash` at export time |
| `git_commit` | Short git commit hash at runtime | `git rev-parse --short HEAD` |
| `release_version` | Release tag + offset if ahead of tag | `git describe --tags --always` |
| `created_at` | ISO 8601 UTC timestamp of export creation | `datetime.utcnow().isoformat() + "Z"` |
| `manifest_name` | Human-readable manifest name/path | From loaded manifest `info.name` or path |
| `persona_id` | Active persona ID at export time | `current_persona.id` |
| `active_tier` | Data tier displayed at export (T1 / T2 / T3) | From `home_state` |
| `software_versions` | Python, plotnine, polars, SPARMVET versions | `sys.version`, package metadata |
| `data_source_paths` | Relative paths of all raw source files loaded | From `bootloader` manifest resolution |
| `t3_recipe` | T3 audit steps (only when T3 active and has committed nodes) | From `t3_steps.yaml` content; omitted if T3 not active |
| `plot_id` + `group_id` | Plot and group identifiers | For single-graph exports; omitted in global bundle |

**Note on passive filter state:** Passive filters (applied by passive/non-T3 personas) are ephemeral and are NOT included in the audit trail. Only the T3 recipe captures modification state, because only T3 modifications are permanent and reproducible.

### Rule 3: Image and binary file metadata embedding

Any exported file that does not already contain the provenance information as visible text MUST have it embedded as file-level metadata. This ensures provenance survives file extraction from a bundle.

| Format | Mechanism | Namespace prefix |
|---|---|---|
| PNG | `PngImagePlugin.PngInfo` iTXt chunks (Pillow) | `sparmvet:` |
| SVG | `<metadata>` XML block inside `<svg>` | `sparmvet:` |
| PDF | XMP metadata block | `sparmvet:` |

Minimum fields in image metadata: `data_batch_hash`, `manifest_sha256`, `decision_hash`, `git_commit`, `release_version`, `created_at`, `plot_id`, `persona_id`.

### Export surfaces and their required content

| Surface | Full provenance set | Image metadata |
|---|---|---|
| Bundle README | ✅ All fields | N/A |
| `report.qmd` / rendered HTML | ✅ All fields | N/A |
| PNG plot images | Subset (8 fields above) | ✅ Embedded |
| SVG plot images | Subset (8 fields above) | ✅ Embedded |
| PDF exports | Subset (8 fields above) | ✅ Embedded |
| `t3_steps.yaml` | T3 recipe fields only | N/A |

**Implementation tasks:**
- **EXPORT-HASH-2**: Read `decision_hash` from Parquet metadata at export time (existing task)
- **EXPORT-VERSION-1**: Add `git_commit` + `release_version` to all export surfaces
- **EXPORT-IMG-META-1**: Embed 8-field provenance subset in PNG/SVG/PDF file metadata (Pillow iTXt + SVG `<metadata>` + XMP)
- **EXPORT-AUDIT-COMPLETE-1**: Add all remaining missing fields (`created_at`, `manifest_name`, `persona_id`, `active_tier`, `software_versions`, `data_source_paths`) to bundle README and report.qmd

**Consequence:** Exports are slightly larger (metadata overhead is negligible). The `get_parquet_metadata_hash()` utility must be called at export time for each materialized Parquet file. A helper function `build_export_provenance()` should be introduced in `export_handlers.py` to assemble the full provenance dict once and pass it to all export surfaces, avoiding duplication.

**Amendment (2026-05-09):** The bundle must include a per-source-file hash table (individual SHA256 for every raw data file loaded, not just the rolled-up `data_batch_hash`). Both must appear in README.txt and report.qmd so a reviewer can verify each input file independently, not just the aggregate. The `source_files` dict from the assembly ghost (keyed by dataset ID, value `{path, sha256}`) is the authoritative source.

---

## ADR-070: Functionality-First Deployment Model — Personas are Named Bundles, Not the Primary Concept (2026-05-05)

**Status:** DECIDED (2026-05-05)

**Context:** The project historically described deployment configuration in terms of "personas" — named profiles such as `pipeline-static`, `developer`, etc. This framing caused recurring confusion: agents and developers would reason about what a persona "should have" rather than about what user functionality was needed and what its dependencies were. This led to inconsistent flag assignments, undocumented cascade rules, and difficulty explaining the system to potential deployers.

**The confusion it caused:**
- Flags were added to personas without reasoning about user-functionality dependencies
- Cascade rules (e.g. T3 requires export) existed in code but were not formally documented
- New personas were designed by copying existing ones rather than composing functionalities
- Documentation mixed "what persona X does" with "what the system can do" — making it hard to understand what was configurable vs locked

**Decision: Functionality-first framing**

The primary concept is the **user functionality** — a coherent capability the end user perceives (e.g. "I can filter data", "I can export results"). A **persona** is simply a named, reusable bundle of user functionalities. It is a convenience label, not the architectural primitive.

**Consequences for documentation and design:**
- All design documents lead with user functionalities and their dependency rules
- Personas are documented as "example deployment configurations" — starting points for deployers
- New personas are created by composing functionalities within the cascade rules, not by copying another persona
- Cascade rules are formally validated at startup (`PersonaConfigError`) — not implicit conventions

**Canonical references:**
- `.claude/design/functionality_dependency_map.md` — authoritative user→code flag mapping
- `.claude/design/persona_scoping_guide.md` — flag reference, retitled "Deployment Configuration Guide"
- `.claude/design/persona_capability_matrix.md` — retitled "Deployment Configuration Matrix"
- `docs/user_guide/deployment_personas.qmd` — user/deployer-facing explanation

**Rule going forward:** When adding a new flag or modifying a persona, always start from the user functionality question: *"What does the user need to be able to do, and what does that require?"* Never add flags to a persona template without first verifying the dependency map.

---

## ADR-071: Deployment Hardening Standard — Air-Gap Safety and Positive Inclusion (2026-05-05)

> **Security, two layers (DECIDED 2026-11-15 by Eve, channel M86; chosen here because it is a deployment rule):** (1) in the app, nobody may misuse it to run anything but data science (the allow-list and the checks: formulas, paths, `!include` confinement). (2) At the deployment, who is allowed to deposit new recipes, and which options the user has, is gated by the system where the app is deployed. The app's checks do not replace controlling who may add recipes. The docs state both layers plainly (`DOCS-SECURITY-1`). A security review by a viewpoint that tries to find holes is for the end of the app (`SECURITY-REVIEW-END-1`).

**Status:** DECIDED + PARTIALLY IMPLEMENTED (DEPLOY-CDN-1 done; DEPLOY-MODULES-1 + DEPLOY-LIBS-1 pending)

**Context:** SPARMVET is intended for deployment in institutional environments (e.g. Posit Connect, Galaxy, IRIDA, internal servers) that may have restricted or no outbound internet access. Additionally, the first real deployment must ensure that disabled modules are genuinely inaccessible — not merely hidden in the UI while still initialised server-side.

Two principles from `EVE_WORK/notes/deployment/considerations.md` are elevated here to binding ADR rules:

1. **Air-gap safety**: the app must function identically with no outbound network access.
2. **Positive inclusion**: only modules explicitly enabled by configuration are registered, initialised, and reachable. "Not intended to be used" is not the same as "impossible to access."

---

### Rule 1: No external network dependencies — ever

All JavaScript and CSS assets loaded by the UI **must** be vendored locally. CDN links (`cdn.jsdelivr.net`, `unpkg.com`, or any external URL) are **forbidden** in `ui.py` or any other file in this repository.

**Vendored assets live in `app/src/www/vendor/`**, served via Shiny's `static_assets` parameter in `main.py`. Referenced in `ui.py` as `/vendor/<filename>`.

**When adding a new frontend dependency:**
1. Download the asset at a specific pinned version (never `@latest`)
2. Place it in `app/src/www/vendor/` (CSS font files in `vendor/fonts/`)
3. Update `app/src/www/vendor/VENDOR_MANIFEST.md` with name, version, source URL, and licence
4. Reference it via `/vendor/<filename>` in `ui.py`
5. Never add a CDN fallback

**Current vendor manifest** (as of 2026-05-05):

| Asset | Version | Source | Licence |
|---|---|---|---|
| `cytoscape.min.js` | 3.29.2 | jsdelivr/cytoscape | MIT |
| `dagre.min.js` | 0.8.5 | jsdelivr/dagre | MIT |
| `cytoscape-dagre.js` | 2.5.0 | jsdelivr/cytoscape-dagre | MIT |
| `bootstrap-icons.css` + `fonts/` | 1.11.1 | jsdelivr/bootstrap-icons | MIT |

---

### Rule 2: Positive inclusion for server-side modules

`server.py` **must not** unconditionally instantiate or register modules. Every module instantiation and every `define_server()` call must be gated on the relevant persona flag from `bootloader`.

**The principle:** if a persona does not have a capability enabled, that module's server logic is never initialised, never registered as a reactive endpoint, and never reachable via any UI path, query parameter, or reactive chain.

**Forbidden pattern:**
```python
# BAD — loads Blueprint server logic for all personas, including pipeline-static
define_blueprint_server(...)
```

**Required pattern:**
```python
# GOOD — Blueprint server only initialised when explicitly enabled
if bootloader.is_enabled("blueprint_enabled"):
    define_blueprint_server(...)
```

**Applies to:**
- `WrangleStudio` / `TestLabStudio` instantiation
- `define_blueprint_server()` / `define_gallery_server()` / `define_ingestion_server()`
- Any handler, reactive output, or module that belongs to an optional capability

**Rationale:** "Not intended to be used" ≠ "impossible to access." Inactive modules still consume startup time, may expose reactive endpoints, and create maintenance burden in production. Positive inclusion is the only safe default.

---

### Rule 3: Clean deployment path for internal libraries

All `libs/` packages must be installable via a single command. A deployment without running this command must fail immediately with a clear import error — not silently at runtime.

**Implementation:** `scripts/install_libs.sh` (or equivalent) installs all editable packages in dependency order. This script is the single source of truth for which libs exist and their install order.

**In production environments (non-editable):** build wheel packages from each lib and declare them in the deployment bundle. Editable installs (`pip install -e`) are for development only.

---

### Rule 4: Vendor manifest must be kept current

`app/src/www/vendor/VENDOR_MANIFEST.md` records every vendored asset: name, version, source URL, and licence. This file must be updated whenever a vendor asset is added, upgraded, or removed. It serves as the audit trail for frontend dependencies.

---

### Rule 5: No cross-panel output references

A UI element that references an output (`ui.output_*`, `ui.output_plot`, `ui.output_text`, etc.) from module X **must** live inside module X's gated panel — or be explicitly gated by the same persona flag as module X.

**Forbidden pattern:**
```python
# BAD — Home panel references a Blueprint output; breaks when blueprint_enabled: false
ui.output_text("blueprint_lineage_summary")   # inside home panel
```

**Required pattern:**
```python
# GOOD — Blueprint outputs only referenced inside Blueprint's gated nav panel
# OR gated explicitly:
if bootloader.is_enabled("blueprint_enabled"):
    ui.output_text("blueprint_lineage_summary")
```

**Rationale:** If module X is disabled (not registered server-side), any UI element referencing its outputs will produce a dangling Shiny reference — a permanently-loading spinner or silent error. The only safe contract is: output references and their server registrations are gated by the same flag.

**Corollary — workarounds for cross-module UX:** If a feature genuinely needs to surface information from module X inside another panel (e.g. a "View in Blueprint" button in Home), the correct implementation is a shared reactive value or event bus owned by the core app, not a direct output reference. The button itself must also be gated on `blueprint_enabled`.

---

### Consequences

- Any PR that adds a CDN URL to `ui.py` or any other file violates this ADR and must be rejected.
- Any PR that adds an unconditional `define_<module>_server()` call in `server.py` violates Rule 2.
- Deployment to a new environment requires running `scripts/install_libs.sh` — no manual lib-by-lib installation.
- All future JS/CSS dependencies are vendored at a pinned version before any code referencing them is merged.

**Implementation tasks:**
- [x] **DEPLOY-CDN-1**: Vendor all 4 current CDN assets. `main.py` + `ui.py` updated. ✅ 2026-05-05
- [ ] **DEPLOY-MODULES-1**: Gate all `server.py` module instantiation + handler registration on persona flags
- [ ] **DEPLOY-LIBS-1**: Create `scripts/install_libs.sh`; document in README
- [ ] **VENDOR-MANIFEST-1**: Create `app/src/www/vendor/VENDOR_MANIFEST.md`

---

## ADR-072: [RESERVED — Numbering Gap]

**Status:** RESERVED

Number accidentally skipped during ADR authoring (2026-05-05 to 2026-05-09). Verified via git history: never created or deleted — a true gap. Available for future ADR assignment if needed.

---

## ADR-073: Configurable Sidebar Slot Registry (2026-05-09)

**Status:** DECIDED — implementation pending

**Context:**

The current left and right sidebars are hardcoded accordion panels in `home_theater.py` and `ui.py`, each individually gated by a feature flag. This works for a fixed set of panels but has three limitations:

1. **No per-workspace configuration** — Home, Blueprint, Gallery, and Test Lab each need different sidebar content, but there is no declarative way to express this in a persona template.
2. **No panel reordering or custom panels** — adding a new panel type (e.g. `project_info`, `deployment_info`) requires editing Python.
3. **Right sidebar structural exclusion is done by persona name comparison** — a known ADR-053 violation (tasks.md task 25-O).

The right sidebar currently contains only the T3 audit stack and is excluded from layout for `pipeline-static` and `pipeline-exploration-simple` by reading the persona name string in `ui.py` — which is prohibited by ADR-053. The left sidebar has no visibility control at all; it always renders even when nearly empty (e.g. only Export for static personas).

**Decision:**

### Rule 1 — Two-layer resolution (slot list + flag gate)

Sidebar configuration uses two independent axes:

| Axis | Controls | Defined in |
|---|---|---|
| **Slot list** | Which panel types appear, in what order | Persona template `workspaces.<ws>.left_sidebar.panels` |
| **Feature flag** | Whether the panel's functionality is active | Existing flag system (`bootloader.is_enabled(flag)`) — unchanged |

A panel in the slot list with a disabled gate flag is silently skipped. A panel type not in the slot list but with an enabled flag is not shown. **Flag capability is independent of slot presence.** Cascade rules (ADR-052, PersonaValidator) operate on flags only and are completely unaffected.

### Rule 2 — Per-workspace configuration

The persona template declares sidebar config separately for each user workspace. Workspaces are independent; changing the Home sidebar does not affect the Blueprint sidebar.

```yaml
workspaces:
  home:
    left_sidebar:
      visible: true
      panels:
        - type: project_info
        - type: filters
        - type: export
        - type: session_management
    right_sidebar:
      visible: true
      panels:
        - type: audit_stack
  blueprint:
    left_sidebar:
      visible: true
      panels:
        - type: project_info
        - type: blueprint_nav
    right_sidebar:
      visible: true
      panels:
        - type: blueprint_logic
  gallery:
    left_sidebar:
      visible: true
      panels:
        - type: gallery_search
    right_sidebar:
      visible: false
      panels: []
  test_lab:
    left_sidebar:
      visible: true
      panels:
        - type: project_info
    right_sidebar:
      visible: false
      panels: []
```

### Rule 3 — !include for shared sidebar configs

Sidebar panel lists live in `config/ui/sidebars/` as reusable YAML fragments and are referenced via `!include`. Multiple personas sharing the same sidebar layout use the same file — a change propagates to all.

```
config/ui/sidebars/
  home_static_left.yaml
  home_simple_left.yaml
  home_advanced_left.yaml          ← shared by advanced, independent, developer, qa
  home_advanced_right.yaml         ← shared by all T3-capable personas
  blueprint_standard_left.yaml
  blueprint_standard_right.yaml
  gallery_focus_left.yaml
  testlab_standard_left.yaml
```

Example persona template fragment:

```yaml
workspaces:
  home:
    left_sidebar: !include sidebars/home_advanced_left.yaml
    right_sidebar: !include sidebars/home_advanced_right.yaml
  blueprint:
    left_sidebar: !include sidebars/blueprint_standard_left.yaml
    right_sidebar: !include sidebars/blueprint_standard_right.yaml
```

### Rule 4 — Panel registry

A `PANEL_REGISTRY` dict in `app/modules/sidebar_registry.py` maps panel type names to their renderer function and gate flag. This module is headless-safe (no Shiny imports — Two-Category Law compliant). Shiny rendering is done in the caller (handler), not in the registry.

| Panel type | Gate flag | Workspace(s) | Notes |
|---|---|---|---|
| `project_info` | — | all | Always renders; shows manifest title, description, dataset summary |
| `deployment_info` | — | all | Optional branding; params: `logo`, `contact`, `institution` |
| `filters` | `interactivity_enabled` | home | Row filter recipe builder |
| `export` | `export_enabled` | home | Export bundle panel |
| `session_management` | `session_management_enabled` | home | Session save/restore/import |
| `data_import` | `metadata_ingestion_enabled` | home | Metadata upload + optional multi-file ingestion |
| `manifest_choice` | `manifest_selector.visible` | home | Manifest selector dropdown |
| `audit_stack` | `t3_sandbox_enabled` | home | T3 audit trail — right sidebar |
| `blueprint_nav` | `blueprint_enabled` | blueprint | Dataset pipeline selector, TubeMap node selector |
| `blueprint_logic` | `blueprint_enabled` | blueprint | Active component logic stack — right sidebar |
| `gallery_search` | `gallery_enabled` | gallery | Focus mode: search + filter controls |
| `notification_log` | — | any | Alert accordion (ADR-060) — right sidebar slot |

New panel types are registered by adding an entry to `PANEL_REGISTRY` — no sidebar wiring changes needed.

> **Amendment (2026-11-08, issue #33):** `notification_log` moved from the right sidebar slot
> to the left for every workspace (Home, Gallery, Blueprint, Test Lab) — the right sidebar is
> structurally absent for some app features (`pipeline-static`/`pipeline-exploration-simple`
> for Home) or for an entire workspace (Test Lab's right sidebar is always `visible: false`),
> which made alerts unreachable there. The table row above is kept as the original 2026-05-09
> decision record; current placement is `any left` in `ui_implementation_contract.md §11d`.
> Also added that session: a new `test_lab_info` panel type (gate: none), a Test-Lab-only
> static placeholder, deliberately distinct from `data_analysis_recipe_info` (formerly
> `project_info` in this table) since Test Lab tools never operate on an open recipe.

> **Amendment (2026-11-08, issue #42, same day as the one above):** the registry stopped
> being optional. Until this point, Gallery's and Blueprint's sidebars — both sides — bypassed
> `PANEL_REGISTRY`/`_build_left_sidebar` entirely via hardcoded branches in
> `sidebar_tools_ui()`/`right_sidebar_content_ui()`, while their yaml files (`gallery_focus_left.yaml`,
> `blueprint_standard_left.yaml`, `blueprint_standard_right.yaml`) were validated at startup by
> `SidebarValidator` and had zero effect on what rendered. That was treated as settled, intentional
> design in the amendment above and in `ui_implementation_contract.md §11d`'s note on finding F-01. It
> wasn't: `blueprint_standard_right.yaml` declared `[blueprint_logic, blueprint_agent_chat]` —
> `blueprint_logic` was never a real panel type, and the actual branch always built five different
> cards regardless. `gallery_focus_right.yaml` declared `panels: []` while a "Gallery Explorer" card
> always rendered anyway. Eve, walking through why this bothered her: "still somewhat its bother me a
> bit that we have 2 different mechanisms in the app that differ." Decision, after the tradeoffs were
> laid out: unify rather than keep documenting the split as acceptable.
>
> Every workspace, both sides, now goes through `_build_left_sidebar(workspace_key, open_panels)` /
> `_build_right_sidebar(workspace_key)` (both in `home_theater.py`). A new **freestanding panel**
> category (left side only) lets a panel type's renderer return a complete, already-formed UI block
> (its own accordion, its own id) instead of one `ui.accordion_panel()` to merge into the shared
> `nav_accordion` — needed because Gallery's and Blueprint's sidebar content is each one cohesive
> bespoke unit, not a list of independent panels; forcing a real decomposition would have been fake
> consistency, not real separation of concerns. `gallery_main` and `blueprint_main` are the two
> freestanding types; Blueprint's inline UI (previously ~140 lines living in `home_theater.py`) moved
> into `WrangleStudio.build_sidebar_ui()`, mirroring `GalleryViewer.build_sidebar_ui()`, consistent with
> `rules_app_structure.md`'s "handlers wire, modules own UI" rule. The right sidebar needed no
> freestanding concept — there's no shared outer accordion there to merge into, so every right panel
> (generic or bespoke) is already just one block appended to a flat list; Blueprint's five cards became
> five real registered panel types (`blueprint_surgeon`, `blueprint_action_help`,
> `blueprint_plot_defaults`, `blueprint_branch_node`, reusing `blueprint_agent_chat`). Full panel table
> in `ui_implementation_contract.md §11d`. No visible behaviour changed — same widgets, same DOM
> structure, same CSS classes per workspace — proven by the full Playwright/headless suites passing
> unchanged plus mutation-testing each new wiring. `blueprint_nav`, `blueprint_logic`, `gallery_search`
> removed from `PANEL_REGISTRY` as genuinely superseded; `test_lab` (a fourth, older unused entry, not
> created by either amendment) was checked and left alone as out of scope.

### Rule 5 — Sidebar visibility and structural exclusion

`left_sidebar.visible: false` hides the sidebar entirely (DOM excluded, not CSS hidden). This replaces the current implicit "nearly empty sidebar for static personas" with an explicit choice.

`right_sidebar.visible: false` excludes the right sidebar from layout at build time. This replaces the persona name string comparison in `ui.py` (the known ADR-053 violation, task 25-O) with `bootloader.get_sidebar_config("home", "right").visible`.

**Auto-hide rule:** If `visible` is not explicitly set and all panels in the list are skipped (all gate flags off), the sidebar is treated as `visible: false` and excluded from layout.

**`visible: true` with no active panels** produces an empty sidebar container — allowed when deployment info or project info is the sole content.

### Rule 6 — Compatibility validation (`SidebarValidator` + CLI script)

A `SidebarValidator` class (alongside existing `PersonaValidator`) checks sidebar configs at startup and in CI. A CLI script `scripts/validate_persona_config.py` wraps both validators:

```bash
# Validate one persona
.venv/bin/python scripts/validate_persona_config.py --persona pipeline-exploration-advanced

# Validate all personas (CI gate)
.venv/bin/python scripts/validate_persona_config.py --all --strict
```

Checks performed:

| Check | Severity | Action |
|---|---|---|
| Panel type not in registry | ERROR | Blocks startup and script |
| `!include` target file missing or unparseable | ERROR | Blocks startup and script |
| Panel in slot list but gate flag disabled | WARNING | Logged; panel silently skipped at runtime |
| Workspace listed but workspace flag disabled | WARNING | Logged; sidebar rendered but panels skipped |
| Cascade violations (existing PersonaValidator rules) | ERROR | Unchanged behaviour |
| `right_sidebar.visible: true` but `t3_sandbox_enabled: false` (audit_stack only panel) | WARNING | Right sidebar will be empty at runtime |

`--strict` mode upgrades warnings to errors (recommended for CI).

**Interactive conflict resolution:** When run interactively (not `--strict`), the script prompts for a choice when a panel/flag combination is ambiguous. Choices are recorded and can be applied as template patches.

### Rule 7 — Default templates preserve current behaviour exactly

All 6 existing persona templates receive `workspaces:` sections whose default slot lists reproduce current sidebar behaviour. No breaking change. The upgrade is additive.

### Consequences

- `ui.py` no longer reads persona name to decide right sidebar exclusion — reads `bootloader.get_sidebar_config(ws, "right").visible` (fixes task 25-O).
- `home_theater.py` iterates the panel slot list for the active workspace rather than rendering a hardcoded accordion sequence.
- Adding a new panel type in future: register in `PANEL_REGISTRY`, add to relevant sidebar YAML files, done — no Python sidebar wiring changes.
- Custom deployments can override a single `!include` target (e.g. replace `home_advanced_left.yaml`) without touching the persona template or any Python.
- `scripts/validate_persona_config.py` is the mandatory pre-deployment gate for any persona template change.

**Implementation tasks:**
- **SIDEBAR-CONFIGS-1** `[haiku/low]`: Create `config/ui/sidebars/` directory with shared sidebar YAML files for all workspace × tier combinations
- **SIDEBAR-REGISTRY-1** `[sonnet/high]`: Implement `app/modules/sidebar_registry.py` (panel registry), update `bootloader` to read `workspaces:` config, update `home_theater.py` to iterate slot list, fix `ui.py` right sidebar exclusion (replaces persona name check — task 25-O)
- **SIDEBAR-VALIDATE-1** `[sonnet/medium]`: Implement `SidebarValidator` + `scripts/validate_persona_config.py` CLI with `--all --strict` mode

---

## ADR-074: Lineage Infrastructure as Shared Provision (2026-05-09)

> **Superseded by ADR-109 on one point (D-1406):** `get_plot_ids_in_group` was retired with the old navigator at BP-S21 (D-1140). The rest of this ADR stands.

> **Partly stale (2026-11-14, ADR-SYNC-1):** the placement of the lineage code in `blueprint_arch` is superseded in part: the recipe graph is new shared code in `libs/utils` and the navigator is rebuilt on it (ADR-099 point 16(d), 2026-11-12); not built.

**Status:** DECIDED — implementation pending

**Context:** Two user spaces require manifest lineage tracing from different angles:

- **HOME export** needs per-plot and per-group provenance: for a given plot, which T1/T2 wrangling steps, which join/assembly recipe, and which plot spec contributed to its output — plus any T3 modifications layered on top. For group-scope exports, all plots in the group must first be discovered (forward), then each traced backward.
- **BLUEPRINT IDE** needs the same backward trace for visualization and navigation: when a user selects a node, the IDE shows the contributing upstream chain.

Both needs are served by two new functions in `manifest_navigator.py`. That module already lives in `libs/blueprint_arch/` (Phase 29, ADR-067) as formally shared infrastructure — importable by both HOME's export handler and BLUEPRINT's IDE handler without violating the Two-Category Law.

**Key principle:** *HOME users produce science from a pipeline; BLUEPRINT users produce and document pipelines.* This distinction drives the export format: lineage is a documentation/transparency artifact for HOME users, not a publication artifact — it belongs in the report. SVG export of the manifest DAG for pipeline documentation is a BLUEPRINT-scoped feature for pipeline authors, addressed separately in ADR-075.

---

### 1. Two new functions in `libs/blueprint_arch/.../manifest_navigator.py`

**`build_plot_lineage(plot_id, manifest_path) → list[dict]`**

Backward trace from a `plot_id` through all contributing manifest steps, in pipeline order:

1. Data source declarations (raw input files + schema)
2. T1 wrangling steps (from each contributing data schema)
3. T2 wrangling steps (if present)
4. Join/assembly recipe steps
5. Plot spec

Returns an ordered list of step dicts: `{step_type, source_file, action, params, description}`.

T3 modifications are NOT included — T3 lives in session state, not the manifest. The caller (export handler or BLUEPRINT handler) appends the T3 overlay from `home_state` after calling this function.

**`get_plot_ids_in_group(group_id, manifest_path) → list[str]`** [Superseded by ADR-109: retired with BP-S21, D-1140, D-1406]

Forward trace: reads `analysis_groups[group_id].plots` from the manifest and returns the list of `plot_id`s declared in that group. Used as the first step in group-scope export.

---

### 2. Two tracking modes

| Mode | Used when | Sequence |
|---|---|---|
| **Backward only** | HOME per-plot export; BLUEPRINT node inspection | `build_plot_lineage(plot_id)` → T3 overlay appended by caller |
| **Forward then backward** | HOME group-scope export | `get_plot_ids_in_group(group_id)` → `build_plot_lineage()` for each plot_id |

---

### 3. Export bundle — `lineage/lineage_graph.json`

One JSON file per export scope (not one per plot). Shared steps (T1/T2 assembly nodes used by multiple plots) appear **once** as graph nodes with multiple downstream edges — no duplication. Per-plot paths are expressed as lists of node IDs within the shared graph. The `recipes/` folder already contains the actual YAML content; `lineage_graph.json` is a structural index of how those pieces connect.

```json
{
  "export_scope": "global",
  "generated": "2026-05-09T...",
  "nodes": {
    "node_001": {"step_type": "data_source", "schema_id": "amr_results", "source_file": "..."},
    "node_002": {"step_type": "t1_wrangling", "action": "filter_range", "params": {...}},
    "node_003": {"step_type": "join", "source_file": "assembly/AMR_Profile_Joint.yaml"},
    "node_004": {"step_type": "plot_spec", "plot_id": "multi_resistance_by_country", "source_file": "..."}
  },
  "edges": [
    {"from": "node_001", "to": "node_002"},
    {"from": "node_002", "to": "node_003"},
    {"from": "node_003", "to": "node_004"}
  ],
  "plot_paths": {
    "multi_resistance_by_country": ["node_001", "node_002", "node_003", "node_004"]
  },
  "t3_overlay": {
    "multi_resistance_by_country": []
  }
}
```

---

### 4. `report.qmd` additions

Three lineage-related additions to the report template, all in the report (no separate human-facing files):

1. **Mermaid flowchart** — the full lineage DAG for the export scope, auto-generated from the graph structure. Shared nodes appear once; multiple plot paths branch from the shared trunk. Renders to a visual in HTML/PDF via Quarto's native Mermaid support. No extra dependency — `graphviz` is not added.

2. **Step summary table** — one row per node: Step type | Action/Description | Source file | Plots that use this step. Readable without quarto render (plain markdown in the `.qmd` source). Users who prefer tables over diagrams get full coverage here.

3. **JSON note** — a brief explanatory paragraph adjacent to the download reference: *"`lineage/lineage_graph.json` is a machine-readable version of this lineage graph, intended for tooling and programmatic use (e.g. re-running the pipeline from a script, or building reproducibility checks). Most users can ignore this file — the diagram and summary table above contain the same information in readable form."*

---

### 5. No lineage SVG in HOME export

Pre-rendered SVG of the lineage DAG is explicitly **not** included in HOME exports. The Mermaid block in `report.qmd` is the visual delivery vehicle — it renders when the report is rendered, which is the natural use pattern for this transparency artifact. Adding a standalone SVG would duplicate content and imply publication use, which is not the purpose of lineage documentation.

SVG/PNG export of the manifest DAG for use in pipeline publications is a **BLUEPRINT-scoped feature** (pipeline authors documenting the pipeline architecture itself). This will be addressed in ADR-075.

---

### Consequences

- `manifest_navigator.py` gains two new public functions. Existing five-function public API (ADR-045 §4) is extended — not replaced.
- `export_handlers.py` calls both new functions at export time, appends T3 overlay from `home_state`, builds `lineage_graph.json`, and generates the Mermaid block + step summary table for `report.qmd`.
- `blueprint_handlers.py` uses `build_plot_lineage()` for node inspection in the BLUEPRINT IDE (backward trace from selected plot node).
- `lineage_graph.json` is generated at export time — not stored in session state between exports.
- No new dependencies added.

**Implementation tasks:**
- **LINEAGE-NAV-1** `[sonnet/medium]`: Implement `build_plot_lineage()` and `get_plot_ids_in_group()` in `libs/blueprint_arch/.../manifest_navigator.py`
- **LINEAGE-EXPORT-1** `[sonnet/high]`: Implement `lineage/lineage_graph.json` generation in `export_handlers.py`; add Mermaid flowchart + step summary table + JSON note to `report.qmd` template

---

## ADR-075: BLUEPRINT IDE Build Mode — Design Specification (2026-05-09)

> **Partly superseded by ADR-109 (2026-12-17):** section 1 (the field `context` of `ui_schema`, removed for actions, D-1140), section 5 (position rules: the checker is the only judge), section 6 (the Apply gate: each change is one edit, shown with its check and never blocked, D-0009, D-0079, D-1139) and section 8 (the action picker: the actions offered come from `actions_at(place)`, D-1198).

> **Partly stale (2026-11-14, ADR-SYNC-1):** action names now carry the prefixes `polars_`, `modif_`, `step_`, and the registry has the field `polars` beside `wraps` (ADR-100 point 6, DEC31, 2026-11-13); old action names in the examples below no longer exist.

**Status:** DECIDED — implementation pending (Phase 31+)

**Context:** BLUEPRINT is a visual IDE for building and editing SPARMVET manifests without writing code. The core design must be settled before implementation to avoid structural decisions that would require app-wide refactoring later. This ADR establishes the build mode interaction model, action schema format, documentation strategy, color system, and IDE state management.

**Key principle:** *BLUEPRINT users produce and document pipelines.* The IDE output is a valid SPARMVET manifest YAML loadable directly into HOME.

---

### 1. Action Schema — Embedded in Decorator

> [Superseded by ADR-109 for the field `context`.]

Action UI schemas are declared as a `ui_schema` keyword argument on the existing `@register_action` and `@register_plot_component` decorators. No separate schema files are created — the schema lives where the action lives, so updating a decorator immediately surfaces that its UI schema also needs updating.

```python
@register_action("filter_range", ui_schema={
    "label": "Filter by range",
    "category": "filtering",
    "context": ["t1", "t2"],
    "tags": ["numeric", "cleaning"],
    "description": "Keep rows where a numeric column falls within [min, max]. Use in tier1 to exclude out-of-range values before joining.",
    "wraps": [{"lib": "polars", "attr_path": ["LazyFrame", "filter"],
               "doc_url": "https://docs.pola.rs/..."}],
    "yaml_example": "- action: filter_range\n  columns: [identity]\n  min: 90\n  max: 100",
    "params": {
        "columns": {"widget": "column_selector", "multi": True, "dtype_filter": ["numeric"]},
        "min":     {"widget": "number", "label": "Min value", "required": False},
        "max":     {"widget": "number", "label": "Max value", "required": False},
    }
})
def action_filter_range(lf: pl.LazyFrame, spec: dict) -> pl.LazyFrame:
    ...
```

**Standard optional `ui_schema` fields (all keys are optional — absence is valid):**

| Key | Type | Purpose |
|---|---|---|
| `label` | `str` | Human-readable name shown in the action picker |
| `category` | `str` | Groups actions in the picker (e.g. `"cleaning"`, `"analytical"`) |
| `context` | `list[str]` | Valid DAG positions: `"t1"`, `"t2"`, `"assembly"`, `"plot"` |
| `tags` | `list[str]` | Searchable keywords in the picker |
| `description` | `str` | **One developer-oriented sentence.** What problem this solves; when to reach for it vs. alternatives. Written for manifest authors who know data science but may not know SPARMVET internals. |
| `wraps` | `list[dict]` | Points to the real Polars/Plotnine symbol. Each entry: `{"lib": str, "attr_path": list[str], "doc_url": str (optional)}`. BLUEPRINT resolves the installed library `__doc__` at runtime via `importlib` (see §4). |
| `yaml_example` | `str` | **Minimal correct YAML snippet** showing the action used in a manifest `tier1:`/`tier2:`/`layers:` block. Rendered verbatim as a code block in the help panel and in `help_registry.py`. No imports, no surrounding context — just the step(s). |
| `params` | `dict` | Widget definitions per parameter (see §2) |

**`description` vs function `__doc__`:** The function `__doc__` describes what the code does; `description` explains *when* to reach for it from a manifest design perspective. Both are shown in the help panel — `description` first (context), then the library `__doc__` (technical detail). For pure 1:1 wrappers, `description` is a one-liner pointing to the Polars/Plotnine analogue. For composite/custom actions (e.g. `split_and_explode`), `description` is the primary user-facing explanation.

`blueprint_arch` reads the registry at startup and extracts all `ui_schema` dicts to build the form catalog. No Shiny imports in the action files — Two-Category Law compliant.

---

### 2. Widget Type Vocabulary

| Widget type | Used for | Notes |
|---|---|---|
| `column_selector` | Pick column(s) from upstream schema | `multi: true/false`; `dtype_filter` narrows to compatible types |
| `expression` | Polars expression string | Code editor (Monaco/CodeMirror); schema-aware column autocomplete |
| `enum` | Fixed option list | `options: [...]`; `preview: true` renders a visual sample (e.g. linetype) |
| `dtype_picker` | Polars dtype selection | Dropdown of Polars types |
| `number` | Numeric scalar | `min/max/step/default`; optional `widget: slider` |
| `string` | Free text | Default text input |
| `color` | Color aesthetic binding | See §3 for nested color model |
| `column_or_literal` | Map to column OR set a literal value | Toggle: "Map to column ↔ Set literal value" — fundamental ggplot/plotnine distinction |

**Column selector — dynamic upstream schema propagation:** column selector widgets receive the output schema of the upstream DAG position at form render time. Schema propagates on Apply (not continuously). The `dtype_filter` key restricts the offered columns to compatible types.

---

### 3. Color Widget — Nested Model (v1 scope)

Color is a composite widget with a mode toggle:

```
color field
├── Map to column     → column_selector (categorical columns only)
└── Set literal
    ├── From palette library   → predefined palette picker (ColorBrewer, viridis, etc.)
    ├── From project colors    → [RESERVED — v2, not implemented]
    └── Custom                 → hex color picker
```

**Project color registry (deferred to v2):** the `from_project_colors` slot is reserved in the widget definition and renders as a grayed-out "Coming soon" option. The slot exists so no widget refactoring is required when the registry is implemented. The registry will track `{variable_value → color}` assignments across all plots in the project to enforce visual homogeneity.

---

### 4. Documentation Strategy — `description`, `wraps`, and `yaml_example`

The help panel for each action/component resolves documentation from three sources, rendered in order:

**1. `description` (author-written, in `ui_schema`)** — one developer-oriented sentence explaining *when* to use this action. Rendered first — gives manifest authors immediate context before they read technical details.

**2. `wraps` → runtime `__doc__` resolution** — for 1:1 library wrappers, BLUEPRINT resolves the installed library `__doc__` at runtime:

```python
def _resolve_doc(wraps_entry: dict) -> str:
    import importlib
    obj = importlib.import_module(wraps_entry["lib"])
    for attr in wraps_entry["attr_path"]:
        obj = getattr(obj, attr)
    return getattr(obj, "__doc__", "") or ""
```

**Benefits:** air-gap safe; always matches the installed version; zero maintenance.

For composite/custom actions without a single Polars/Plotnine equivalent, `wraps` may list multiple entries. BLUEPRINT renders each `__doc__` in a collapsible accordion: *"This action combines `[fn1]` and `[fn2]`. See component documentation:"*.

**`doc_url`** inside a `wraps` entry is optional — rendered as an "Open in browser →" button, disabled in isolated deployments.

**3. `yaml_example` (author-written, in `ui_schema`)** — a minimal correct YAML snippet shown in a code block below `description` and above the `wraps` accordion. Lets manifest authors copy-paste a working step without needing to know the full parameter schema. Required for all actions; for composite actions it is the primary usage guide.

**Resolution fallback chain (help panel):**
```
description (if present) → yaml_example code block (if present) → wraps __doc__ accordion (if present) → function __doc__ → "No documentation available."
```

All three fields are additive to the existing `__doc__` fallback — absence of any field is valid and the panel degrades gracefully.

**Action naming alignment:** `@register_action` names should match Polars/Plotnine names for 1:1 wrappers (e.g. `sort`, `cast`, `rename`, `filter`). For composite/custom actions (`split_and_explode`, `label_if`), `description` and `yaml_example` are the primary documentation — `wraps` may list the component Polars functions for completeness.

Action renames are tracked and migrated via **ACTION-RENAME-1** (compatibility shims + manifest scanner).

---

### 5. Position Rules — BLUEPRINT Enforces DAG Validity

> [Superseded by ADR-109.]

BLUEPRINT enforces valid node placement using the `context` tag in each action's `ui_schema`. Invalid positions are blocked at authoring time (not at manifest run time). The "Add node" menu only offers actions valid at the selected insertion point.

| `context` value | Valid positions |
|---|---|
| `t1` | Before any join/assembly node |
| `t2` | After a join/assembly node, before a plot spec |
| `assembly` | Join/assembly nodes connecting data sources |
| `plot` | Leaf positions in the DAG (plot spec nodes) |

---

### 6. Apply Gate and Edit/Remove After Apply

> [Superseded by ADR-109.]

BLUEPRINT Apply propagates schema through the DAG but the manifest YAML is always the ground truth. No change is destructive until the manifest is saved to disk.

**Three-layer correction model:**

1. **Edit in place** (primary): click any node at any time → re-open form → change values → re-Apply. Node returns to "pending"; downstream nodes are marked schema-invalidated; re-propagation runs on the new Apply.

2. **Session undo deque** (immediate mistakes): 20-step Ctrl+Z restores any prior DAG state including pre-Apply snapshots. Session-only — not persisted between sessions.

3. **YAML escape hatch** (complex corrections): raw YAML view of the manifest. Read-only for all personas with `blueprint_enabled: true`. Editable when `manifest_edit_enabled: true` (see §7). Changes in the editable view re-parse and re-render the DAG on save.

---

### 7. New Persona Flag — `manifest_edit_enabled`

Controls whether the YAML escape hatch is editable (not whether it is visible — the read-only view is always available with `blueprint_enabled`).

| Flag | static | simple | advanced | independent | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `manifest_edit_enabled` | false | false | false | false | true | true |

Default `false` for all personas. Custom deployments can enable for any persona without code changes. Cascade: if `blueprint_enabled: false`, `manifest_edit_enabled` is suppressed (BLUEPRINT is not active).

---

### 8. Action Picker — Searchable Catalog

> [Superseded by ADR-109.]

The "Add node" picker in BLUEPRINT is a searchable, filtered catalog driven by `ui_schema` metadata:

- Organized by `category` (cleaning, filtering, reshaping, aggregation, etc.)
- Filtered by `context` (only valid actions for the current insertion point)
- Searchable by `tags` and `label`
- `difficulty` tag is NOT used — BLUEPRINT is already persona-gated; further difficulty-based filtering is deferred

---

### Consequences

- `@register_action` and `@register_plot_component` gain an optional `ui_schema` kwarg. Existing decorators without it remain valid — BLUEPRINT degrades to a "no form available" state for unschemed actions.
- `blueprint_arch` gains a `schema_registry.py` module that reads `ui_schema` from the action/component registries at startup.
- `rules_persona_feature_flags.md` gains `manifest_edit_enabled` in the flag table and cascade rules.
- All six persona templates gain `manifest_edit_enabled` entry.
- Action naming audit and migration: **ACTION-RENAME-1**.
- Project color registry: reserved slot in the color widget, deferred to v2.

**Implementation tasks:**
- **BP-SCHEMA-1** `[sonnet/high]`: Add `ui_schema` kwarg to `@register_action` and `@register_plot_component`; implement `schema_registry.py` in `blueprint_arch`; populate schemas for the 20 most-used transformer actions and core viz_factory components as a first pass
- **BP-FORMS-1** `[sonnet/high]`: Implement form renderer in BLUEPRINT IDE — widget types, column selector with upstream schema propagation, Apply gate, edit-in-place flow
- **BP-ESCAPE-1** `[sonnet/medium]`: Implement YAML escape hatch — read-only view (all `blueprint_enabled` personas) + editable mode (`manifest_edit_enabled`) with re-parse on save
- **BP-UNDO-1** `[haiku/low]`: Implement 20-step session undo deque for BLUEPRINT DAG state
- **BP-HELP-1** `[sonnet/medium]`: Implement help panel — `__doc__` resolution via `_resolve_doc()`, collapsible sections for composite actions, optional external URL button (disabled in isolated deployments)
- **BP-COLOR-1** `[sonnet/medium]`: Implement color widget — column mapping toggle, palette library picker, hex color picker, `from_project_colors` slot reserved (grayed out, v2 placeholder)
- **manifest_edit_enabled flag** `[haiku/low]`: Add to all six persona templates + `rules_persona_feature_flags.md` + bootloader cascade

---

## ADR-076: BLUEPRINT AI Agent Helper — Adapter Architecture and Conversational Design (2026-05-09)

> **Partly superseded by ADR-109 (2026-12-17):** section 3 (the three knowledge layers of the agent) is replaced by the recipe agent's instructions, a short fixed part and the detail of the edited place (D-1138, D-1141). The other sections are not marked; see ADR-109, Consequences.

> **Partly stale (2026-11-14, ADR-SYNC-1):** the tool `get_field_contract` returns `output_fields`, and the manifest rules name `final_contract`; both are removed (ADR-100 point 5, DEC23).

**Status:** MVP-1 IMPLEMENTED (2026-05-09). All six BP-AGENT-* tasks complete. Chat panel live in `app/handlers/blueprint_handlers.py`; wired into Blueprint right sidebar via `home_theater.py`. Tool-call loop (3 rounds max, `asyncio.to_thread` for non-blocking subprocess). `instructions_file` read exclusively from `bootloader.get_agent_config()` — no hardcoded path fallback (raises `ValueError` if key absent). Smoke tests: 14 passed, 3 skipped.

**Context:** ADR-075 establishes BLUEPRINT as a visual IDE for building manifests through forms, schema-aware widgets, and a YAML escape hatch. That model still presumes the user knows *what* they want to build — which actions to chain, which join keys are valid, which aesthetics to map. Bench scientists drafting their first manifest typically do not.

A conversational AI helper, embedded in the BLUEPRINT right sidebar, reduces the floor of expertise required to design a working manifest. The helper interviews the user about the analytical goal, inspects the loaded data schema, proposes a manifest fragment, and drives the user toward a valid YAML output that loads in HOME.

The architectural decision is **how to embed the agent without coupling the app to a single LLM provider**. Three adapter backends are defined, all implementing one protocol. The app stays agnostic. The Two-Category Law (ADR-045) is honoured — the agent layer lives in `libs/blueprint_arch/`, headless-safe, with Shiny wiring confined to a thin handler.

**Key principle:** *The agent never modifies the manifest directly.* Every change is routed through a structured `propose_manifest_diff` tool call which renders as a diff preview in the UI. The user clicks Apply. This invariant is non-negotiable — it preserves user agency, makes the agent's effects auditable, and aligns with the propose-before-apply discipline used throughout SPARMVET (T3 audit gate, BLUEPRINT IDE Apply gate).

---

### 1. Three Adapter Backends — One Protocol

All adapters implement an `AgentAdapter` protocol so the app calls into them through a single interface. Switching backend is a persona-config change, not a code change.

```python
class AgentAdapter(Protocol):
    def start_session(self, system_prompt: str, context: dict) -> str: ...
    def send_message(self, session_id: str, message: str,
                     tools: list[Tool] | None = None) -> AgentResponse: ...
    def end_session(self, session_id: str) -> None: ...
```

| Backend | Identifier | Phase | Auth | Multi-user | Notes |
|---|---|---|---|---|---|
| `ClaudeCliAdapter` | `"claude_cli"` | 1 (now) | Inherits local Claude Code | No | Calls `claude -p "<msg>"` as subprocess in an isolated working directory (see §11). ~1–2 s spawn overhead per turn. Single-user, desktop-style deployment only. |
| `ClaudeApiAdapter` | `"claude_api"` | 2 (planned) | `ANTHROPIC_API_KEY` env var | Yes | Uses `anthropic` Python SDK directly. Per-request isolation. Recommended model `claude-opus-4-7` (configurable). Required for Posit Connect / Galaxy multi-user deployments. |
| `LocalModelAdapter` | `"local"` | 3 (air-gapped) | None | Yes | Calls Ollama / LM Studio compatible endpoint configured via `endpoint:` in persona template. Required for fully offline deployments (NVI internal, classified networks). |
| `DisabledAdapter` | `"disabled"` | always | n/a | n/a | Graceful degradation when `blueprint_agent_enabled: false`, when `claude` CLI is missing/logged-out, when API key is unset, or when adapter initialisation otherwise fails. Returns sentinel responses; UI hides the chat panel and renders an info banner explaining why. |

> **Superseded in part (D-1857, 2026-12-24):** no key of a deployment. `api_key_env` of the block below and the `ANTHROPIC_API_KEY` variable as the authentication of `claude_api` are removed; each person gives their own key.

**Streaming:** All backends are buffered (full response delivered as one block). Token-by-token streaming is **explicitly deferred** — see §9. The UI shows a "thinking…" indicator during in-flight turns. Dropping streaming simplifies adapter implementation, makes the three backends interchangeable from the UI's perspective, and matches the conversational tempo of manifest design (turns are minutes apart, not seconds).

**Selection cascade:** persona template declares `blueprint_agent.backend`. Bootloader instantiates the adapter at startup. If the configured adapter cannot initialise (missing API key, missing endpoint, missing CLI binary, `claude` CLI not logged in), the bootloader falls back to `DisabledAdapter` and logs a warning — startup is never blocked by an agent misconfiguration. `ClaudeCliAdapter.__init__` runs `claude --version` and `claude --status` (or equivalent auth probe) before reporting itself ready.

---

### 2. Persona Configuration Shape

Added to persona templates as a new top-level block, gated by a new flag (Group D — see §6).

```yaml
features:
  blueprint_enabled: true
  blueprint_agent_enabled: true   # new flag — depends on blueprint_enabled

blueprint_agent:
  enabled: true
  backend: "claude_cli"            # claude_cli | claude_api | local | disabled
  model: "claude-opus-4-7"         # claude_api only; ignored by other backends
  api_key_env: "ANTHROPIC_API_KEY" # removed, D-1857: refused at start
  endpoint: null                   # local only — full URL incl. port
  instructions_file: "config/ui/agents/blueprint_default.md"  # system prompt path
  gallery_awareness: false         # reserved flag, Phase 1 = false
```

`instructions_file` is a Markdown file containing the system prompt template. Different personas (or different deployments) can point at different instruction files — e.g. an AMR-focused deployment can ship a system prompt with AMR domain knowledge baked in.

`gallery_awareness` is a reserved flag for a future capability where the agent can browse the gallery (`assets/gallery_data/`) and recommend recipes. Phase 1 leaves it unimplemented.

---

### 3. Knowledge Architecture — Three Layers

> [Superseded by ADR-109.]

The agent never sees the entire codebase. It sees three layers, in decreasing order of stability:

#### Layer 1 — Compressed system prompt (session-start, static per turn)

Injected once on `start_session()`. Contains:

- A condensed summary of the action registry (action names + one-line descriptions, grouped by `category`). Generated from `ui_schema` metadata at runtime — no manual maintenance.
- Manifest structure rules: canonical `action:` syntax, `tier1`/`tier2` requirement, `analysis_groups` shape, `final_contract` whitelist semantics.
- Current project context: active manifest path, list of declared `data_schemas`, list of `analysis_groups`.

This layer is rebuilt each session from registry + manifest state — never hand-written.

#### Layer 2 — Dynamic tools (called by the model, not text-parsed)

The agent uses tool calling. The app exposes seven tools; the agent decides which to invoke and when.

| Tool | Purpose |
|---|---|
| `get_available_actions` | List registered transformer actions with full `ui_schema` metadata (params, widgets, doc URLs). Filter by `context` (`t1`/`t2`/`assembly`/`plot`). |
| `get_available_components` | List registered viz_factory components with `ui_schema`. |
| `get_field_contract` | Return `input_fields` / `output_fields` for a named schema, resolved through the recursive lookup in `manifest_navigator.resolve_fields_for_schema()`. |
| `get_data_schema_summary` | Privacy-preserving schema summary: column names, dtypes, cardinality, min/max/mean/null-count for numerics, top-N values for categoricals. Reuses extraction logic from `AquaSynthesizer` (Test Lab's synthetic data generator) so we have one canonical schema-summary code path. **No raw rows.** |
| `get_current_manifest_section` | Read a section of the active manifest (e.g. `data_schemas.amr_results`, `analysis_groups.amr_insight`, `assembly.AMR_Profile_Joint`). Used so the agent can inspect what's already there before proposing changes. |
| `validate_manifest_fragment` | Run the existing manifest validator on a candidate YAML fragment without applying it. Returns structured errors (line, key, message). |
| `propose_manifest_diff` | **The only path through which manifest changes reach the user.** Submit a structured diff (target file path, JSON-patch-style operations). The UI renders it as a diff preview and unlocks the Apply button. |

Tool calls are structured (JSON) — the agent never emits free-text "here is your manifest, paste this in" output. If it tries, the UI does not render an Apply button.

#### Layer 3 — Per-turn session context (small, dynamic, attached to each turn)

A small dict appended to each user turn so the agent can reason about what the user is currently doing:

```python
{
  "active_workspace": "blueprint",
  "active_plot_subtab": "multi_resistance_by_country",  # if focused
  "current_manifest_section": "assembly.AMR_Profile_Joint",
  "last_validation_error": {...} | None,
  "row_counts": {"t1_anchor": 1240, "t2_branch": 870},  # only when data loaded
}
```

`row_counts` is the **wrangling performance profiler** — it lets the agent recommend ordering operations for UI responsiveness (e.g. "Filter on `Year` first — cuts the frame from 1240 to ~140 rows before the join — keeps the join cheap"). It surfaces through this context layer, not as a separate tool.

---

### 4. Data Visibility Toggle

The agent never sees raw data unless the user explicitly opts in. A three-state toggle in the agent panel governs what `get_data_schema_summary` returns.

| Mode | What the agent sees | Persona availability |
|---|---|---|
| `off` | Tool returns `{"data_visibility": "off"}` — agent has no schema info, must ask the user to describe the data. | All personas |
| `schema_summary` | Column names, dtypes, cardinality, min/max/mean/null-count for numerics, top-N (≤ 20) unique values for categoricals. **No raw rows ever.** Reuses `AquaSynthesizer` extraction. | All personas — **default** |
| `full_sample` | First 5 rows as TSV plus the schema summary. | `developer` persona only — never available to scientist personas |

Default is `schema_summary` — enough for the agent to suggest plausible filter values, join keys, and aesthetic mappings, without exposing patient-level or sample-level rows. Toggling to `off` is a one-click privacy escape; `full_sample` requires an explicit opt-in and is hidden outside the developer persona.

---

### 5. Propose-Before-Apply UI Discipline

The right sidebar in BLUEPRINT, when the agent is enabled, contains:

1. **Conversation log** — turn-by-turn, scrollable. Buffered (no streaming — see §1). A "thinking…" indicator appears between user submit and the next agent message.
2. **Decision summary accordion** — a running list of decisions the user and agent have agreed during the session ("Filter on Year ≥ 2020", "Use sample_id as join key", etc.). Built from `propose_manifest_diff` calls that were applied. Editable as a memory aid — survives panel switches via `home_state`-style reactive value. Persisted to the manifest creation report (§7).
3. **Pending diff preview** — only visible when the agent has just emitted `propose_manifest_diff` and the user has not yet acted. Shows the YAML diff with the BLUEPRINT diff renderer.
4. **Apply button** — gated. Only active when there is a pending `propose_manifest_diff`. Disabled otherwise. Clicking Apply: writes the diff to the in-memory manifest (not yet to disk — manifest persistence is the user's separate Save action), invalidates downstream BLUEPRINT DAG nodes, appends the decision to the summary accordion.
5. **Reject / Revise button** — discards the pending diff; the agent receives a turn message explaining the rejection so it can revise.
6. **Data visibility toggle** — three radio options (off / schema_summary / full_sample), gated by persona.

**Cold start (first open of BLUEPRINT in a session):** the chat panel renders a static greeting — adapter status (claude_cli / claude_api / local / disabled), data visibility default (`schema_summary`), and a one-line prompt ("Describe the analysis you want to build, or paste a goal statement"). No agent turn is consumed until the user submits.

**Single-flight discipline:** while a turn is in flight, the input is disabled and the submit button shows a spinner. Concurrent submissions are not allowed at the UI level (orthogonal to the subprocess lock in §11 — that is the backend safety net).

**Hard invariant:** the agent calling any tool other than `propose_manifest_diff` does NOT enable the Apply button. Reading state (`get_field_contract`, `get_data_schema_summary`, etc.) is read-only — the user sees the agent's responses but the manifest is not touched until a diff is proposed and applied.

---

### 6. New Persona Flag — `blueprint_agent_enabled` (Group D)

Added to `rules_persona_feature_flags.md` Group D (developer features), depends on `blueprint_enabled`.

| Flag | static | simple | advanced | independent | developer | qa |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `blueprint_agent_enabled` | false | false | false | false | true | true |

**Cascade rule:** `bootloader._load_persona_config()` forces `blueprint_agent_enabled = False` whenever `blueprint_enabled == False` (analogous to ADR-075's `manifest_edit_enabled` cascade). Logs `[Bootloader] WARNING: blueprint_agent_enabled=True ignored — blueprint_enabled=False` when the violation is detected.

**Default disabled for scientist personas (advanced, independent).** The agent is rolled out to developer + qa first to validate the prompt/tool surface before exposing it to scientists. Once validated, the flag can be flipped per deployment without code changes — including custom deployments that ship a domain-specific `instructions_file`.

---

### 7. Manifest Creation Report

Each agent session that produces an applied manifest fragment yields a report bundle stored under `agent_sessions/{uuid}/`:

| File | Contents |
|---|---|
| `conversation.jsonl` | Full turn-by-turn log: user message, agent response, tool calls, tool responses. One JSON object per line. |
| `report.qmd` | Quarto-rendered summary: goal statement (extracted from the opening user turns), data summary used, decisions made (from the decision summary accordion), final manifest fragment as YAML code block, agent backend used, model name (if applicable). |
| `manifest_sha256.txt` | SHA256 of the final manifest fragment. Lets a later session verify whether the manifest still matches the agent-produced version. |

`agent_sessions/` is a new directory under the project root, git-ignored. Bundle location is configurable via deployment profile (default: `{project_root}/agent_sessions/`).

---

### 8. Two-Category Law Compliance

| Component | Location | Category |
|---|---|---|
| `AgentAdapter` protocol + concrete adapters | `libs/blueprint_arch/src/blueprint_arch/agent_adapter.py` | Pure module — no Shiny imports. Importable from headless scripts and tests. |
| 7 agent tools | `libs/blueprint_arch/src/blueprint_arch/agent_tools.py` | Pure functions wrapping existing `manifest_navigator` and registry APIs. Headless-safe. |
| System prompt builder + context builder | `libs/blueprint_arch/src/blueprint_arch/agent_context.py` | Pure functions that read manifest + registry state and produce the Layer 1 prompt and Layer 3 context dict. |
| Tool-call parser (claude_cli) | `libs/blueprint_arch/src/blueprint_arch/agent_tool_parser.py` | Pure module. Parses fenced `<!-- AGENT_TOOL_CALL -->` JSON blocks out of `claude -p` stdout (see §10). |
| Default instructions Markdown | `config/ui/agents/blueprint_default.md` | Static asset. |
| Chat panel — sidebar registration | `app/modules/sidebar_registry.py` — new `blueprint_agent_chat` entry. | Headless-safe registry under ADR-073. |
| Chat panel — CSS | `config/ui/theme.css` — new `.bp-agent-*` rule block (per ADR-055, no inline styles). | Static asset. |
| Chat panel UI + reactive wiring | `app/handlers/blueprint_handlers.py` — extended with chat panel render outputs, submit-effect, single-flight gate. | Shiny-only. Imports from `blueprint_arch` adapters. |

This placement keeps the adapter and tool surface testable from the CLI (e.g. drive a `ClaudeCliAdapter` from a debug script with a fake manifest path) and keeps Shiny side-effects out of the library layer.

---

### 9. Confirmed Non-Decisions (Deferred)

- **Token-by-token streaming (SSE)** — explicitly out of scope for Phase 1, all backends. Re-evaluate if user feedback indicates the buffered tempo feels sluggish. Adopting streaming later is a per-adapter concern; the `AgentAdapter` protocol does not need to change (a streaming variant returns an async iterator instead of an `AgentResponse`).
- **MCP server exposing the 7 tools** — Phase 2 path for `claude_cli`. Replaces the JSON-in-fenced-block protocol from §10 with first-class MCP tool calls. Cleaner, more reliable, but requires MCP server boilerplate + user-side `--mcp-config` registration. Defer until the JSON protocol shows reliability problems in practice.
- **Gallery awareness** (`gallery_awareness: true`) — would let the agent browse `assets/gallery_data/` and recommend recipes. Reserved flag; not implemented in Phase 1. The gallery already has a structured `gallery_index.json` (ADR-037) which makes this cheap to add later.
- **Multi-user isolation for `claude_cli`** — even with the per-session `--cwd` discipline in §11, `claude_cli` is single-user by design (subprocess concurrency, local auth). For Posit Connect / Galaxy / IRIDA multi-user contexts, use `claude_api` instead.
- **Token / cost reporting per session** — useful for budgeting but adds adapter-specific code paths. Defer until a deployment requests it.
- **Agent-driven HOME workflows** — the agent in this ADR is BLUEPRINT-scoped (manifest design). A future ADR may extend it to HOME (T3 audit suggestions, filter recommendations). Keep the adapter library generic enough to support this; do not couple the tool surface to BLUEPRINT specifics.

---

### 10. Tool-Call Mechanism — Adapter-Specific

Tool calling (Layer 2 of §3) is the load-bearing mechanism that makes `propose_manifest_diff` reliable. Different adapters expose tool calling differently — this section documents the Phase 1 approach for each.

| Adapter | Mechanism | Reliability | Notes |
|---|---|---|---|
| `ClaudeCliAdapter` | **JSON-in-fenced-block protocol** (Phase 1) | High with strict prompt + parser | `claude -p` does not expose user-defined tools — only Claude Code's own (Read/Edit/Bash/...). The system prompt instructs the agent to emit tool calls as fenced blocks tagged with an HTML comment marker. Server-side parser extracts them. |
| `ClaudeApiAdapter` | Native `tool_use` / `tool_result` blocks via Anthropic SDK | Highest — first-class | Standard tool calling; no parsing fragility. |
| `LocalModelAdapter` | Endpoint-defined (Ollama function-calling, OpenAI-compatible tools, or fenced-block fallback) | Variable | Fenced-block fallback is the lowest common denominator; check endpoint capabilities at init. |

#### 10.1 JSON-in-fenced-block protocol (claude_cli, Phase 1)

The agent is instructed (via the system prompt in `blueprint_default.md`) to emit any tool call as a fenced YAML or JSON block prefixed by an HTML-comment marker:

````
<!-- AGENT_TOOL_CALL -->
```json
{
  "tool": "propose_manifest_diff",
  "arguments": {
    "target": "config/manifests/pipelines/my_pipeline.yaml",
    "operations": [
      {"op": "add", "path": "/data_schemas/amr_results/wrangling/tier1/-",
       "value": {"action": "filter_range", "columns": ["identity"], "min": 90}}
    ]
  }
}
```
<!-- /AGENT_TOOL_CALL -->
````

The server-side parser (`agent_tool_parser.py`) scans each agent reply for these marker pairs, extracts the JSON, validates against a Pydantic / dataclass schema for the named tool, and dispatches to the corresponding function in `agent_tools.py`. If parsing fails, the parser injects a system-turn error message ("Tool call malformed: …") and the agent re-tries on the next turn.

**The parser is not free-text reasoning** — it requires the exact marker pair and valid JSON. Any agent text outside the marker pair is treated as conversation, not a tool call.

#### 10.2 Why not a hybrid

A "hybrid that auto-upgrades to MCP if available" sounds appealing but doubles the surface area to test. Phase 1 ships the fenced-block protocol exclusively; the MCP path becomes a clean migration when authored.

---

### 11. Subprocess Isolation Discipline (claude_cli)

The naïve `claude --continue -p "<msg>"` call inherits the **most recent** conversation in the current project directory. If the user is also running Claude Code in their terminal (the very scenario that motivated this adapter — reusing existing auth), the BLUEPRINT agent's turns would interleave with the user's terminal turns. This is unacceptable: the agent must have its own conversation thread.

**Solution:** every BLUEPRINT agent session runs in a dedicated working directory, isolated from the user's main project conversation.

```
{project_root}/agent_sessions/{uuid}/
    .cwd-marker       # empty file — anchors a separate Claude Code project context
    conversation.jsonl
    lock              # POSIX lock file — single-flight enforcement
    report.qmd        # written on session end (§7)
    manifest_sha256.txt
```

**Subprocess invocation pattern:**

```python
SESSION_DIR = project_root / "agent_sessions" / session_uuid
SESSION_DIR.mkdir(parents=True, exist_ok=True)
(SESSION_DIR / ".cwd-marker").touch()

# First turn of the session:
proc = await asyncio.create_subprocess_exec(
    "claude", "-p", message,
    cwd=str(SESSION_DIR),
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
)

# Every subsequent turn in the same session:
proc = await asyncio.create_subprocess_exec(
    "claude", "--continue", "-p", message,
    cwd=str(SESSION_DIR),
    ...
)
```

Because Claude Code scopes session history per project directory, running the subprocess inside `{project_root}/agent_sessions/{uuid}/` puts each agent session in its own conversation thread, fully isolated from the user's main terminal session and from other agent sessions.

**Single-flight lock.** The adapter takes an exclusive `flock` on `lock` for the duration of a turn. A second concurrent turn blocks (or fails fast — implementation choice; default is fail-fast with a UI message "Agent is busy, please wait"). This prevents subprocess overlap if the UI single-flight gate (§5) is bypassed.

**Cleanup.** `end_session()` removes the lock file but preserves the directory (it contains the report bundle from §7). A periodic cleanup job (out of scope for Phase 1) can purge sessions older than N days.

**Auth precondition.** `ClaudeCliAdapter.__init__` runs `claude --version` and an auth probe (e.g. `claude --status`, or a trivial `claude -p "ok"` in a temp dir) at bootloader time. If either fails, the adapter raises and the bootloader falls back to `DisabledAdapter` with a UI banner explaining the cause ("Claude CLI not installed", "Claude CLI not logged in").

---

### Consequences

- New library module under `libs/blueprint_arch/` for adapters, tools, context, tool-call parser. No new top-level library — agent surface is BLUEPRINT-scoped for now.
- New Group D persona flag (`blueprint_agent_enabled`) with cascade to `blueprint_enabled`.
- New `blueprint_agent:` config block in persona template — only `developer` and `qa` ship with a populated block in Phase 1.
- New static asset directory `config/ui/agents/` containing default system prompts. Deployments can override per persona via `instructions_file`.
- New `agent_sessions/{uuid}/` per-session directory under project root (git-ignored) — used both as the subprocess `cwd` for `claude_cli` isolation (§11) and as the location of the manifest creation report bundle (§7).
- New `blueprint_agent_chat` panel type in `app/modules/sidebar_registry.py` (under ADR-073), wired into the BLUEPRINT workspace `right_sidebar.panels` slot list of the `developer` and `qa` persona templates. Co-exists with the existing `blueprint_logic` panel.
- New `.bp-agent-*` rule block in `config/ui/theme.css` (under ADR-055 — no inline styles).
- BLUEPRINT right sidebar gains the chat panel only when `blueprint_agent_enabled: true` AND a non-`DisabledAdapter` is active. Otherwise the panel slot renders nothing (or a small "agent unavailable" banner if init failed).
- Streaming is explicitly out of scope (Phase 1) — all backends buffer the response and the UI shows a "thinking…" indicator.
- No app-wide refactor required — the agent is purely additive. Existing BLUEPRINT IDE behaviour is unchanged when the flag is off.
- The `propose_manifest_diff` invariant is the discipline that makes the agent safe to ship — auditability and user agency are preserved.

**Implementation tasks** (full text in `.claude/tasks/tasks.md`):

| ID | Effort | Scope |
|---|---|---|
| `BP-AGENT-FLAG-1` | `[haiku/low]` | Persona flag + config block + cascade |
| `BP-AGENT-1` | `[sonnet/high]` | Adapter protocol + ClaudeCliAdapter (with §11 isolation) + DisabledAdapter + auth probe + context builder |
| `BP-AGENT-PARSER-1` | `[sonnet/medium]` | `agent_tool_parser.py` — fenced-block extractor, JSON validator, dispatch (per §10) |
| `BP-AGENT-TOOLS-1` | `[sonnet/medium]` | The 7 agent tools wrapping `manifest_navigator` + registry + `AquaSynthesizer` extraction |
| `BP-AGENT-INSTRUCT-1` | `[sonnet/medium]` | `config/ui/agents/blueprint_default.md` system prompt + tool-call format instructions |
| `BP-AGENT-PANEL-1` | `[haiku/low]` | Register `blueprint_agent_chat` in `sidebar_registry.py` + add to BLUEPRINT right sidebar in developer/qa templates |
| `BP-AGENT-UI-1` | `[sonnet/high]` | Chat panel render outputs in `blueprint_handlers.py`: conversation log, decision accordion, Apply gate, single-flight gate, data visibility toggle, cold-start greeting |
| `BP-AGENT-CSS-1` | `[haiku/low]` | `.bp-agent-*` rules in `config/ui/theme.css` |
| `BP-AGENT-REPORT-1` | `[sonnet/low]` | Per-session `agent_sessions/{uuid}/` bundle (`conversation.jsonl`, `report.qmd`, `manifest_sha256.txt`) |

---

## ADR-077: Configuration Validation Discipline — Fail-Fast over Silent Suppression (2026-05-09)

> **Partly stale (2026-11-14, ADR-SYNC-1):** new cascade rules for audit mode are decided (ADR-099 point 11, 2026-11-12; see ADR-052 note); not built.

**Status:** DECIDED — applied to Group D cascades from this date forward. **Scope note (ADR-087, 2026-11-05):** applies to deployment configuration only; manifest errors raise an exception and never exit the app.

**Context:** While implementing BP-AGENT-FLAG-1 we initially copied the existing cascade pattern: when a child flag (`blueprint_agent_enabled`) was declared `True` while its master gate (`blueprint_enabled`) was `False`, the bootloader silently forced the child to `False` and logged a `[Bootloader] WARNING:` line. The same pattern already existed for several other cascades (`interactivity_enabled` → t3/comparison/session/audit, `import_helper_enabled` → data_ingestion, planned `blueprint_enabled` → manifest_edit).

The user pushed back: *"silent failure / silent suppression usually not desired."* The argument:

- The YAML state and the runtime state diverge from the operator's perspective. The file says one thing; the app does another.
- The only signal is a warning line in stdout. Operators on Galaxy / Posit Connect / IRIDA / production deployments may never see it.
- "If off it's off, if on it's on" — flag values should mean exactly what they say. If the configuration is contradictory, the app should refuse to run rather than guess what the operator meant.

**Decision:** **Silent suppression is the wrong default for new cascades. Configuration contradictions are fatal startup errors.**

The bootloader does not rewrite flag values. `PersonaValidator` (Rule 7) raises a clear error message when a contradiction is detected; the operator must fix the YAML before the app starts.

### Rule application

| Cascade | Treatment | Reason |
|---|---|---|
| Group B: `interactivity_enabled` → t3/comparison/session/audit | **Soft** (silent suppression + warning) — unchanged | Many existing templates carry inherited inconsistencies from earlier phases; converting to fatal would break legacy configurations across Galaxy/IRIDA deployments. Pragmatic acceptance of tech debt. |
| Group C: `import_helper_enabled` → `data_ingestion_enabled` | **Soft** (silent suppression + warning) — unchanged | Same rationale as Group B. |
| Group D: `blueprint_enabled` → `manifest_edit_enabled` (ADR-075) | **FATAL** | Advanced IDE feature added in Phase 31. No legacy configurations carry it. Silent divergence here would mislead developers about what they actually have access to. |
| Group D: `blueprint_enabled` → `blueprint_agent_enabled` (ADR-076) | **FATAL** | Same as above. The agent is a high-trust feature where confusion about its activation state has real consequences (operators may believe the agent is participating in a session when it's silently disabled). |

### Implementation

- `app/modules/persona_validator.py` defines two distinct cascade dicts:
  - `_CASCADE_GATES` — soft cascades, produce Rule 5 warnings only.
  - `_FATAL_CASCADE_GATES` — fatal cascades, produce Rule 7 errors that block startup.
- `app/src/bootloader.py` `_load_persona_config()`:
  - Continues to apply soft cascades (Group B, Group C) for backward compatibility.
  - Does **not** silently suppress Group D flags — they pass through unchanged so the validator sees the operator's actual intent.
- `PersonaValidator.validate()` Rule 7 emits a fatal error per Group D contradiction:
  ```
  '<child>=True' requires '<master>=True'.
  In '<template_path>': '<master>' is False.
  Fix the template — set '<child>: false' or enable '<master>'.
  ```
- `scripts/validate_persona_config.py --all` exits non-zero on Rule 7 violations (CI-gateable).

### Consequences

- **Operator experience:** typos and stale flag combinations surface immediately as a clear error message, not as a feature mysteriously not working.
- **Backward compatibility:** zero breakage — all 8 shipped templates pass under the new rule (verified). The change only affects future templates and operators who deliberately write contradictory configs.
- **Future direction:** the soft-cascade pattern (§1–3 of `rules_persona_feature_flags.md` Cascade Enforcement) is preserved for Groups B and C **only as legacy compatibility**. New cascades introduced by future ADRs SHOULD default to fatal unless there is a specific argument for softness, and the ADR should make that argument explicit.
- **Migration path:** if a future audit confirms no real-world templates carry Group B / Group C inconsistencies, those soft cascades can be promoted to fatal in a separate ADR. This is **not done now** because: (a) it's out of the scope this ADR was raised to address, (b) the soft cascades pre-date this principle and may be load-bearing for deployments outside the developer's visibility.

### General principle (load-bearing for future config decisions)

> **Silent suppression hides bugs. Silent rewriting hides intent. The default response to a contradictory configuration is to halt with a clear error, not to guess what the operator probably meant.**

This principle applies beyond persona templates: deployment profiles, manifest validators, ingestion contracts, persona-deployment compatibility checks, and any future configuration surface. When in doubt, fail fast.

**Exceptions** are documented per ADR with explicit rationale:
- Existing soft cascades (Group B, Group C) — backward compatibility.
- Runtime fallbacks (e.g. `claude` CLI not installed → `DisabledAdapter`) — these are environmental conditions, not configuration mistakes; warning + degraded mode is correct.
- Optional features with safe defaults (e.g. unset `gallery_awareness` → `False`) — absence is not a contradiction.

When adding a new flag with a dependency, the author MUST decide explicitly: fatal cascade (default) or soft cascade with rationale. The decision is recorded in the ADR introducing the flag and reflected in `rules_persona_feature_flags.md` Cascade Enforcement.

---

## ADR-078: Diagnostic Error Discipline — Operator-Readable Failures (2026-05-09)

**Status:** DECIDED — Phase B applied to PersonaValidator; Phase C (full startup sweep) tracked as `DIAG-*` tasks; runtime-error treatment deferred to ADR-079.

**Context:** ADR-077 establishes that contradictory configurations must halt rather than be silently rewritten. That decision is only useful if the resulting halt is *actionable*. The original startup error pattern was:

```python
raise ValueError(f"Persona template validation failed: {'; '.join(errors)}")
```

…which yields a Python traceback in stderr, with the operator having to read past 30 lines of frame stack to find a single `;`-joined sentence. For a developer who wrote the code that's fine; for an NVI lab tech, a Galaxy admin, or a Posit Connect operator who has never opened the codebase, it is approximately useless.

The user framed the requirement: *"defensive programming to help when there is failure to point person developer or in charge to implement / deploy find what is the problem fast"* — and reinforced that this should be a general principle, not a one-off polish.

The principle is the load-bearing decision; the dataclass and preflight wrapper are the first concrete application.

---

### General principle (load-bearing for future error surfaces)

> **When a system fails, surface enough context that the person closest to the fix can act on it without further investigation. Five fields, every time: WHAT broke, WHERE, WHY, HOW to fix, WHO is responsible.**

This applies to startup config errors (this ADR's scope), and is intended to be reused for runtime pipeline errors (ADR-079, deferred), deployment-profile validation, manifest contract validation, ingestion failures, and any future failure mode where the operator and the developer are not the same person.

The discipline has three commitments:

1. **No bare exceptions at user-facing boundaries.** Stack traces are for developers reading logs, not for operators reading a deployment failure.
2. **Every error names its audience.** A `who` field on every error record — `operator`, `developer`, or `both` — so the right person opens the right file.
3. **Every error proposes a fix.** "Invalid configuration" is a diagnostic failure. "Set `blueprint_agent_enabled: false` in `developer_template.yaml` line 18" is a diagnostic success.

---

### Decision — `DeploymentError` dataclass

A single structured record, defined in `app/modules/deployment_error.py`. Headless-safe (no Shiny imports), importable everywhere.

```python
@dataclass(frozen=True)
class DeploymentError:
    component: str           # who emitted it: "PersonaValidator", "Bootloader", "IridaConnector"
    problem: str             # one-sentence statement of what is wrong
    location: str            # file path (+ line/key when available)
    fix: str                 # concrete remediation (multi-line OK)
    who: str = "operator"    # "operator" | "developer" | "both"
    reference: str = ""      # rule file / ADR / URL — optional
    related: tuple[str, ...] = ()  # related identifiers — optional
```

Plus three helpers:

| Helper | Use |
|---|---|
| `error.format()` | Render a single error as a labelled block (used in tests, logs). |
| `format_errors_block(errors, header=...)` | Render a list with separator + header + footer; returns "" if list is empty. |
| `exit_if_errors(errors, header=...)` | Print the block to stderr and `sys.exit(1)`. No-op if list is empty — safe to call unconditionally at startup. |
| `raise_if_errors(errors, header=...)` | Same but raises `DeploymentFailure` instead of exiting (for embedded servers, test harnesses). |

---

### Output format

The format is fixed across every component so operators and tooling can rely on it:

```
========================================================================
SPARMVET startup blocked — persona configuration is invalid
========================================================================

[FATAL] 'blueprint_agent_enabled=True' requires 'blueprint_enabled=True'
  Component:  PersonaValidator
  Location:   features.blueprint_agent_enabled in config/ui/templates/foo_template.yaml
  Fix:        Edit the template — either set 'blueprint_agent_enabled: false'
              (simplest), or set 'blueprint_enabled: true' if you intend to
              give this persona access to the parent feature. Both flags
              must agree.
  Who:        operator
  See:        .claude/rules/rules_persona_feature_flags.md §Cascade-D + ADR-076 §6 + ADR-077
  Related:    blueprint_enabled

========================================================================
Fix the errors above and restart. The app cannot start in a contradictory state.
(See ADR-077 for the no-silent-suppression rule and ADR-078 for the
 diagnostic-error discipline that produced this output.)
```

The block goes to **stderr**, not stdout, so it survives output redirection and is visible in container logs.

---

### Phasing

This ADR defines Phase B and the roadmap to Phase C. ADR-079 picks up runtime errors separately.

#### Phase B (delivered now, 2026-05-09)

| Component | Status |
|---|---|
| `DeploymentError` dataclass + helpers | ✅ `app/modules/deployment_error.py` |
| `PersonaValidator` retrofit | ✅ Returns `list[DeploymentError]`. All 7 active rules emit structured errors. |
| `server.py` startup wiring | ✅ Uses `exit_if_errors()` instead of `raise ValueError`. |
| `scripts/validate_persona_config.py` | ✅ Uses `format_errors_block()`. |
| `SidebarValidator` legacy strings | ⏸ Wrapped at the call site into `DeploymentError` shape. Full retrofit tracked as `DIAG-VALIDATE-SIDEBAR-1`. |

#### Phase C (full startup sweep, scheduled)

Every component that can fail at startup is retrofitted to emit `DeploymentError` records. The user's framing — "deployed maybe one day in many areas, the better it is the most people will want to use it" — is the rationale for committing to this rather than leaving Phase C as opportunistic opt-in.

| Task | Component | Effort |
|---|---|---|
| `DIAG-VALIDATE-SIDEBAR-1` `[sonnet/medium]` | `SidebarValidator` — replace `list[str]` with `list[DeploymentError]`; update all 4 rule sites with `fix:` text. | ~1 h |
| `DIAG-BOOTLOADER-1` `[sonnet/medium]` | `Bootloader` — wrap profile-not-found, persona-path-resolution, connector-init-crash, missing-locations into `DeploymentError`. Currently these are bare `print` warnings or unhandled exceptions. | ~1.5 h |
| `DIAG-CONNECTOR-1` `[sonnet/medium]` | `FilesystemConnector` / `IridaConnector` / `BioBlendConnector` — auth failure, missing locations, unreachable endpoints. Critical for IRIDA/Galaxy deployments. | ~1.5 h |
| `DIAG-MANIFEST-1` `[sonnet/medium]` | Manifest contract / structural validation at load time (not the assembler — that's ADR-079). Covers: missing `analysis_groups`, malformed `data_schemas`, missing `!include` targets. | ~1 h |
| `DIAG-CATALOG-1` `[sonnet/high]` | Author `docs/troubleshooting/index.qmd` — one row per known `DeploymentError` with permalink slug. Each error's `reference:` field optionally points at the catalog entry by anchor. | ~2 h |
| `DIAG-CLI-1` `[haiku/low]` | Update remaining CLI scripts (`assets/scripts/*.py`) to format their failures consistently when relevant. | ~30 min |

**Phase C is committed work, not optional polish.** Cross-deployment usability depends on it.

#### Out of scope — runtime errors → ADR-079

Errors raised mid-pipeline (during ingestion, wrangling, assembly, or rendering) deserve a different treatment than startup config errors:

- The operator may not be the right "who" — many runtime errors are data problems that the analyst caused.
- The fix may not be a config edit — it might be cleaning the data, adjusting the manifest, or re-running an upstream pipeline.
- The render path is different — runtime errors typically surface inside the running Shiny session via `notification_show()` or a plot card error overlay, not via stderr.

Tracked as **ADR-079: Runtime Error Discipline** (placeholder authored alongside this ADR). Reuses the `DeploymentError` dataclass shape conceptually but defines a separate `RuntimeError` (or similar) type with audience-aware rendering inside the app. Targets: `ingestion/ingestor.py`, `transformer/data_assembler.py`, `transformer/data_wrangler.py`, `viz_factory/viz_factory.py`, T3 apply path, manifest-driven plot binding.

---

### Consequences

- **One canonical error shape.** Every startup failure surfaces in the same format. Operators, automated log scrapers, and incident-response tooling can rely on it.
- **Audience clarity.** `who` field tells operators "this is yours to fix" vs "raise a ticket with the developer team".
- **Fix discoverability.** The `fix` field eliminates the "what should I do?" round-trip. Combined with the Phase C catalog (`DIAG-CATALOG-1`), an unfamiliar operator can resolve common failures without contacting the developer team.
- **Backward compatibility.** Components not yet retrofitted (Phase C targets) emit legacy strings; the call sites wrap them into `DeploymentError` shape so the operator sees the unified format regardless. Phase C is non-breaking.
- **No new exception class proliferation.** A single `DeploymentFailure` exception (used by `raise_if_errors`) carries the structured list. Components do not need bespoke exception subclasses for this discipline.
- **Test surface.** Each new component retrofit gains a test that asserts the error fields are populated (component, problem, location, fix non-empty, who in valid set). Cheap, mechanical, and prevents regression to bare strings.

---

### Files Governed by This Rule

| File | Governed aspect |
|---|---|
| `app/modules/deployment_error.py` | Authoritative dataclass + helpers. Do not duplicate in other modules. |
| `app/modules/persona_validator.py` | Returns `list[DeploymentError]`. Reference implementation for Phase C retrofits. |
| `app/modules/sidebar_validator.py` | Phase C target (`DIAG-VALIDATE-SIDEBAR-1`). |
| `app/src/bootloader.py` | Phase C target (`DIAG-BOOTLOADER-1`). |
| `libs/connector/**/*.py` | Phase C target (`DIAG-CONNECTOR-1`). Headless-safe — must not import from `app.modules` directly; copy the dataclass shape if cross-lib import is forbidden, OR move `deployment_error.py` to `libs/utils/` (decision deferred until DIAG-CONNECTOR-1 lands). |
| `app/src/server.py` | Calls `exit_if_errors()` after every validation pass. New validators MUST be added to this gate. |
| `scripts/validate_persona_config.py` | CLI runner uses `format_errors_block()`. |
| `docs/troubleshooting/` | Phase C deliverable (`DIAG-CATALOG-1`). |

---

## ADR-079: Runtime Error Discipline — Pipeline Failures Inside a Running Session (2026-05-10)

**Status:** DECIDED — design complete. Implementation tracked as `DIAG-RUNTIME-*` task family (Phase 1 = base class + helpers in `libs/utils/`; Phase 2 = per-component retrofits; Phase 3 = UI surface + audit-trail capture).
**Implementation status (2026-11-08, ADR-094):** Phase 1 complete (`pipeline_error.py`, `pipeline_error_renderers.py`, `dispatch_pipeline_error()` — all built and unit-tested). `PipelineError` is already raised at all 7 production sites. The catch/dispatch side (what this ADR calls Phase 3's missing half) was entirely unwired — nothing anywhere did `except PipelineError` — until ADR-094 wired the `DataOrchestrator` materialization path (the one HOME needs most: a recipe that passed the load gate but still fails while actually running). **Same day, second pass (Eve: "if it is built then it should be wired"):** the 3 `blueprint_inline` sites in `blueprint_handlers.py` also already built a `PipelineError` on every failure but only printed it server-side — now wired to actually render inline (`render_blueprint_inline()`, extended to include the fix text, not just the problem). Three retrofit targets remain open (`viz_factory` beyond the one path, T3 Apply, Data Import panel), tracked as `PIPELINE-ERROR-WIRE-2`, along with the full audit-trail/ghost-format capture.

**Authority:** @dasharch
**Companion:** ADR-077 (no silent suppression), ADR-078 (startup error discipline). ADR-079 is the *runtime-mode* counterpart to ADR-078. Together they define the error discipline for the two distinct classes of failure: pre-session (ADR-078) and in-session (this ADR).

---

### Context

ADR-078 solved the startup case: when the *operator* opens a deployment and the config refuses to load, the error must name the file, the key, and the fix in one block. That assumption — single audience, single render path (stderr), single moment in time (before the app starts) — does not hold for failures that occur after the app is running.

A runtime failure has three things that a startup failure does not:

1. **Multiple possible audiences.** A wrangling step that breaks because the source TSV has a corrupted Year value is not the operator's fault; it is the data provider's. A manifest cast that produces the wrong dtype is not the analyst's fault; it is the manifest author's. A plotnine exception on an obscure component combination might be a developer bug. The error must say *which* of these is the right next step, because the cost of routing to the wrong person is one round trip per misroute.

2. **Multiple render surfaces.** stderr is invisible to a user clicking around in Shiny. The rendered surface depends on what failed: a plot that won't render needs an in-card overlay where the plot would have been; a Data Import upload that's malformed needs an inline error beside the upload control; a T3 Apply that fails needs a banner in the audit panel; a generic background error needs a toast. One uniform surface is wrong.

3. **An audit-trail expectation.** When the analyst exports a session for peer review, the reviewer needs to know that a particular plot failed during the session — silent absence is misleading. ADR-069 (export audit trail) already captures the analyst's *decisions*; ADR-079 captures the system's *failures* during the same session.

The user framing for the runtime case extends ADR-078's *"point person developer or in charge to implement / deploy find what is the problem fast"* to a runtime audience that includes the analyst, the data provider, and the manifest author — none of whom may be the operator who deployed the app.

---

### General principle (extends ADR-078 §General principle)

> **A runtime failure must surface (a) what specifically broke including a sample of the offending input, (b) which user role can fix it, (c) how to fix it, (d) where in the running UI the failure is visible — and must persist into the session's audit trail so a peer reviewer can see what happened.**

The five ADR-078 fields (component, problem, location, fix, who) remain mandatory. Three new fields are required because the runtime context demands them:

- **`evidence`** — sample rows / offending value / schema diff. Without this the analyst cannot identify the row in their data that caused the failure.
- **`surface`** — explicit render target. Decides whether the error becomes a plot overlay, a panel inline message, or a toast.
- **`category`** — pipeline stage (ingestion / wrangling / assembly / visualization / t3_apply / blueprint_edit). Drives both the surface choice and the audit-trail grouping.

Optional fields cover the runtime-specific extras: `severity` (error / warning), `plot_scope` (which plots are affected), `timestamp` (for audit ordering).

---

### Decision — `PipelineError` dataclass (sits alongside `DeploymentError`)

A separate dataclass, defined in `libs/utils/src/utils/pipeline_error.py`. **Sits alongside `DeploymentError`, does not subclass it.** Reasoning: subclassing would force the audience model and render machinery of one to apply to the other, and they are intentionally different. The shared shape (five mandatory fields) is a *convention*, not an inheritance relationship.

```python
@dataclass(frozen=True)
class PipelineError:
    # ── ADR-078 shared shape (mandatory) ─────────────────────────────
    component: str           # "DataIngestor", "DataAssembler", "DataWrangler",
                             # "VizFactory", "T3ApplyHandler", "BlueprintEditor"
    problem: str             # one-sentence, concrete (column name, action name,
                             # offending value)
    location: str            # manifest path + slug, plot_id, action step index,
                             # uploaded-file name
    fix: str                 # remediation routed to `who`
    who: str                 # "analyst" | "manifest_author" | "data_provider"
                             #   | "developer" | "operator"

    # ── Runtime-specific (mandatory) ─────────────────────────────────
    category: str            # "ingestion" | "wrangling" | "assembly"
                             #   | "visualization" | "t3_apply" | "blueprint_edit"
    surface: str             # "plot_overlay" | "notification" | "audit_panel"
                             #   | "data_import_panel" | "blueprint_inline"

    # ── Runtime-specific (optional) ──────────────────────────────────
    evidence: dict | None = None
        # Free-shape diagnostic payload. Conventional keys:
        #   "sample_rows": list[dict]      — up to 5 rows showing the problem
        #   "offending_value": Any         — the single value that triggered the failure
        #   "expected_schema": dict        — column→dtype expected
        #   "actual_schema":   dict        — column→dtype seen
        #   "row_count_before": int        — pre-step row count
        #   "row_count_after":  int        — post-step row count (e.g. 0 after filter)
        #   "near_match":      str         — typo suggestion ("did you mean ...")
        #   "file_path":       str         — uploaded file (for ingestion errors)
    severity: str = "error"  # "error" (operation aborted) | "warning" (succeeded with caveat)
    plot_scope: tuple[str, ...] = ()  # plot_ids whose card should show the overlay
    reference: str = ""      # ADR / rule-file pointer (same semantics as ADR-078)
    timestamp: str = ""      # ISO-8601 — populated automatically; used for audit ordering
    related: tuple[str, ...] = ()  # other field IDs / step IDs that contributed
```

Plus three categories of helper:

| Helper | Use |
|---|---|
| `error.format()` | Render as a labelled block for tests / logs (parallels ADR-078). |
| `error.to_audit_row()` | Compact dict for the export-bundle audit appendix (ADR-069 integration). |
| `make_render_payload(error) -> dict` | Convert to UI-render payload: `{title, body_md, evidence_md, fix_md, severity, surface}`. Decouples error data from the Shiny render code. |

---

### Audience model — `who` field values

Each value names a single role and the file class they edit. Routing by audience avoids the "what should I do?" round-trip that motivated ADR-078.

| `who` | Who they are | Where the fix lives | Example failure |
|---|---|---|---|
| `analyst` | Person running the session right now (filter values, T3 decisions, file uploads) | Their UI inputs / the file they just uploaded | T3 filter excludes all rows; uploaded TSV has wrong delimiter |
| `data_provider` | Source of the data file (lab tech, upstream pipeline) | The TSV/CSV/XLSX file content | Year column has "2022.0xx" malformed values; metadata file missing required column |
| `manifest_author` | Person who wrote the YAML manifest | A file under `config/manifests/` | Cast Year → Int64 fails because column is non-numeric; join key dtype mismatch |
| `developer` | SPARMVET maintainer | Python source under `libs/` or `app/` | `@register_action` raised an unexpected exception; plotnine internal error |
| `operator` | Same as ADR-078 — deployer | `config/deployment/` profile | Connector path resolves to read-only filesystem; environment variable missing |

The same `problem` can route to different `who` values depending on context. A "column not found" error in `DataWrangler` is `manifest_author` if the action came from a manifest, but `analyst` if it came from a T3 sandbox node. The component raising the error is responsible for the routing decision because it has that context.

---

### Render surfaces — `surface` field values

Each surface has an authoritative renderer; `make_render_payload()` is consumed by exactly one of them.

| `surface` | Renderer location | Visual treatment | Used for |
|---|---|---|---|
| `plot_overlay` | `app/handlers/home_theater.py` plot render functions | Red-bordered card replacing the plot area: title (`problem`), collapsible "Inspect data" (`evidence`), "How to fix" (`fix`), `who` chip in corner | Wrangling / assembly / visualization failures affecting one or more plots |
| `notification` | `ui.notification_show()` via shared notifier (ADR-060 pattern) | Toast with `problem` text; click opens detail modal containing `evidence` + `fix` | Background failures (export, ghost save, blueprint apply when no plot is in scope) |
| `audit_panel` | Right sidebar `audit_stack` panel | Inline timestamped entry — `severity` icon, `problem`, "Show details" disclosure | T3 Apply failures (the audit panel is already where the user is looking) |
| `data_import_panel` | Left sidebar Data Import panel | Inline error block beside the file input that produced it | Ingestion failures during file upload |
| `blueprint_inline` | Blueprint IDE form area | Inline below the Apply button or escape-hatch textarea | Manifest fragment validation failures during IDE editing |

**Surface choice is the error-raiser's responsibility, not the UI's.** A wrangling action that fails knows whether it was triggered by a manifest (→ `plot_overlay` for affected plots) or by T3 Apply (→ `audit_panel`); it sets `surface` accordingly. The UI does not guess.

---

### Evidence — what the analyst sees

Evidence converts "the system rejected your input" into "row 47 had value 'unknown' in the Country column, which is not in the expected list". The dataclass keeps `evidence` as a free-shape `dict | None` to allow each failure category to attach what is most diagnostic, with conventional keys (above) for the common cases.

Each renderer has a fallback: if `evidence` is `None`, the panel hides the "Inspect data" section. If a key is present but unrecognised, it is rendered as a key-value row in a generic table.

**Privacy line:** evidence is captured on the running server only. It is included in the export bundle (audit trail integration below) only when the export scope includes the affected plots — global export captures all errors, plot-scope export captures only errors for that plot. The bundle is downloaded by the analyst, so no cross-session leakage.

**Size cap:** `sample_rows` MUST NOT exceed 5 entries; `expected_schema` / `actual_schema` MUST NOT exceed 50 columns. The error-raiser truncates and adds a `"...truncated"` marker if the underlying data is larger. Caps prevent a runaway error from blowing memory or making the UI overlay unreadable.

---

### Audit trail capture (ADR-069 integration)

A new app-level reactive value:

```python
session_processing_issues = reactive.Value([])   # list[PipelineError]
```

Lives in `app/src/server.py` alongside the other shared reactive values; passed as a kwarg to handlers that emit or render pipeline errors.

**Capture rule:** every `PipelineError` instance, at the moment it is raised and caught at a UI boundary, is appended to this list (with `timestamp` populated). Errors raised inside library code (no Shiny context) are caught by the handler that called the library, which adds `timestamp` and appends.

**Rendering rule:** the `audit_panel` surface always includes the live tail of `session_processing_issues` filtered by the active analysis group. The right sidebar audit panel shows a sub-section "Processing Issues" beneath the T3 audit trail when this list is non-empty.

**Export rule** (extends ADR-069 §report.qmd):

- `report.qmd` gains a new section `## Processing Issues During Session` after the T3 Audit Trail section.
- One sub-section per affected plot (or "Session-wide" for un-scoped errors).
- Each error rendered as: severity icon · timestamp · `problem` · `who` chip · collapsible `evidence` table · `fix` blockquote.
- Section is omitted from `report.qmd` if `session_processing_issues` is empty for the export scope.
- The bundle's `README.txt` reports a count: `Processing issues captured: N (M errors, K warnings)`.

**Cleared on session restore.** Each session has its own log; restoring an older session loads that session's captured errors as part of the ghost (extends T3 Ghost format with `pipeline_errors:` list).

---

### Phasing

**Phase 1 — Base class + helpers** (≤ 2 h)

| Deliverable | Status |
|---|---|
| `libs/utils/src/utils/pipeline_error.py` — `PipelineError` dataclass + `format()` + `to_audit_row()` + `make_render_payload()` | task `DIAG-RUNTIME-BASE-1` `[sonnet/medium]` |
| `app/src/render/pipeline_error_renderers.py` — renderer per `surface` (returns `ui.div(...)` etc.) | bundled with `DIAG-RUNTIME-BASE-1` |
| Unit tests: round-trip dataclass → audit row, render payload shape per surface | bundled |

**Phase 2 — Per-component retrofit** (already-tracked tasks, now unblocked)

| Task | Component | What it covers |
|---|---|---|
| `DIAG-RUNTIME-INGESTION-1` | `libs/ingestion/src/ingestion/ingestor.py` | file-not-found, encoding errors, delimiter mismatch, schema mismatches, sanitization rejections; `who: data_provider` for content errors, `who: analyst` for upload errors |
| `DIAG-RUNTIME-ASSEMBLER-1` | `libs/transformer/src/transformer/data_assembler.py` | `ColumnNotFoundError`, `SchemaError` on join, dtype mismatches, empty result frames, Cartesian-product blowups; `who: manifest_author` for almost all |
| `DIAG-RUNTIME-WRANGLER-1` | `libs/transformer/src/transformer/data_wrangler.py` | action not registered, action arg validation against `ui_schema`; `who: manifest_author` for manifest-source, `who: analyst` for T3 source |
| `DIAG-RUNTIME-VIZFACTORY-1` | `libs/viz_factory/src/viz_factory/viz_factory.py` | component not registered, missing required aesthetic, plotnine render exceptions; `who: manifest_author` for spec issues, `who: developer` for plotnine internals |
| `DIAG-RUNTIME-T3APPLY-1` | `app/handlers/audit_stack.py` | T3 Apply failures (downstream invalidation, comment-gate violations); `surface: audit_panel`; `who: analyst` |
| `DIAG-RUNTIME-BLUEPRINT-1` | `app/handlers/blueprint_handlers.py` | manifest fragment validation failures during BLUEPRINT IDE editing; `surface: blueprint_inline`; `who: manifest_author` |

Existing `SPARMVET_Error` subclasses (`IngestionError`, `TransformationError`, `VisualizationError`, `ManifestError` in `libs/utils/src/utils/errors.py`) are **kept** and **extended** to carry an optional `to_pipeline_error()` adapter method. This preserves library API stability (existing callers still see the same exception types) while letting the UI boundary convert to the structured form. The existing `tip:` field becomes the `fix:` field at conversion time.

**Phase 3 — UI surface + audit-trail capture** (≤ 3 h)

| Deliverable | Task |
|---|---|
| `session_processing_issues` reactive value in `server.py`; pass to handlers that emit / render | `DIAG-RUNTIME-AUDIT-1` `[sonnet/medium]` |
| Audit panel "Processing Issues" sub-section render | bundled with `DIAG-RUNTIME-AUDIT-1` |
| Export bundle `report.qmd` extension (new section after T3 Audit Trail) | bundled with `DIAG-RUNTIME-AUDIT-1` |
| T3 Ghost format extension (`pipeline_errors:` list) | bundled with `DIAG-RUNTIME-AUDIT-1` |
| Plot-overlay renderer wired into `home_theater.py` plot renders (replace bare exception traces) | bundled with each Phase-2 task that affects plots |

---

### Migration & backward compatibility

- **No breaking change to library APIs.** The four existing `SPARMVET_Error` subclasses keep their constructors and `tip:` field. New `to_pipeline_error()` adapter is opt-in; library code can keep raising the existing exceptions. The UI boundary is responsible for catching and converting.
- **No breaking change to existing notifications.** Toasts that already use `ui.notification_show("❌ Failed: ...", type="error")` continue to work; they are *upgrade targets* for Phase 2 retrofits, not regressions.
- **One canonical surface per error category, but errors that pre-date the retrofit fall back to the existing toast pattern.** Phase 2 progress is independently verifiable per component.

---

### Consequences

- **One canonical runtime-error shape** complementing the startup-error shape from ADR-078. UI renderers, the export bundle, ghost saves, and any future log scraper read the same fields.
- **Audience routing replaces guessing.** The `who` field eliminates the "is this my problem or a developer bug?" round-trip for the analyst.
- **Audit-trail completeness.** Peer reviewers of an exported session can see which plots failed and why — silent absence in the export is no longer possible for failures that occurred during the session.
- **Privacy boundary preserved.** Evidence stays on the running server unless the analyst explicitly exports.
- **Extensibility.** New pipeline stages (e.g. live scientific re-computation, future export formats) plug in by raising `PipelineError` with an appropriate `category` and `surface`. No new exception class proliferation.
- **Surface decoupling.** `make_render_payload()` is the single conversion point — UI changes to overlay / notification / panel layouts do not propagate into library code.

---

### Files Governed by This Rule

| File | Governed aspect |
|---|---|
| `libs/utils/src/utils/pipeline_error.py` | Authoritative dataclass + helpers + render-payload converter. Do not duplicate. |
| `libs/utils/src/utils/errors.py` | Existing `SPARMVET_Error` subclasses gain `to_pipeline_error()` adapter; otherwise unchanged. |
| `app/src/render/pipeline_error_renderers.py` | Per-surface renderers; consumed by handlers via `make_render_payload()`. |
| `app/src/server.py` | Owns `session_processing_issues` reactive value; passes to relevant handlers. |
| `app/handlers/home_theater.py` | `plot_overlay` surface; reads `session_processing_issues` for plot card overlays. |
| `app/handlers/audit_stack.py` | `audit_panel` surface; T3 Apply error capture. |
| `app/handlers/blueprint_handlers.py` | `blueprint_inline` surface. |
| `app/handlers/ingestion_handlers.py` | `data_import_panel` surface. |
| `app/handlers/export_handlers.py` | Reads `session_processing_issues`; writes "Pipeline Issues During Session" section into `report.qmd`. |
| `libs/ingestion/**`, `libs/transformer/**`, `libs/viz_factory/**` | Phase 2 retrofit targets — raise existing exceptions; UI boundary converts. |
| `.claude/rules/rules_persona_bioscientist.md` | §7 (Debug Workflow) error-diagnosis table is the canonical reference for `fix:` text on `who: manifest_author` errors — keep aligned. |

---

## ADR-080: Local Systemd Audit Scheduling — Rationale and Infrastructure (2026-05-09)

**Status:** IMPLEMENTED

**Decision:** All 13 audit scripts execute locally via systemd user timers, not via Claude Code cloud `/schedule` Routines.

**Context:** During setup of the automated audit routine system (`.claude/workflows/audit_routine_registry.md`), the question arose whether to use Claude Code cloud Routines (which run agents against GitHub) or local scheduling.

**Rationale for local execution:**

1. **Virtual environment dependency.** Every audit script runs `.venv/bin/python`. The cloud runner has no `.venv/` — it would fail immediately on import for scripts requiring Polars, Plotnine, PyYAML, or any project library.
2. **Local data files.** Scripts like `audit_manifest_integrity.py` call `debug_assembler.py`, which reads source TSV files that are not in the repo.
3. **Uncommitted work visibility.** The dev branch has work-in-progress that should be audited before commit. Cloud runners only see pushed commits.
4. **Cost and latency.** Running agents for grep-level checks wastes cloud tokens. Python scripts executing in milliseconds locally are the right tool.

**Cloud Routines are appropriate only for:** reasoning-level audits where Claude reads and interprets content (e.g. changelog consistency, phase ordering) without needing to execute Python. Noted in `schedule_commands.md §Part 2`.

**Implementation:**

| File | Role |
|------|------|
| `scripts/run_audits.sh` | Wrapper — groups scripts by day slot; auto-switches to `dev` branch; prints unprocessed report summary |
| `scripts/systemd/sparmvet-audit@.service` | Systemd service template; `%i` = day slot argument |
| `scripts/systemd/sparmvet-audit-{day}.timer` | Four timers (Sunday/Wednesday/Thursday/Friday) with `Persistent=true` |
| `scripts/systemd/install.sh` | One-time setup: copies units to `~/.config/systemd/user/`, enables all timers |

**`Persistent=true` behaviour:** Systemd records the last fire time. If the machine was off at the scheduled time, the timer fires immediately on the next boot/login. No missed audits due to PC suspension or shutdown.

**Branch guard:** `run_audits.sh` detects the current branch and switches to `dev` before scanning. If uncommitted changes prevent the switch, the run is skipped safely (git refuses the checkout — work is not lost).

**Session-end manual trigger (Section A in `schedule_commands.md`):** The four highest-value scripts (cross-lib, deps-verify, task-drift, template-flags) can be run in ~seconds at the end of any coding session without waiting for the scheduled time.

**Activation:** Run `./scripts/systemd/install.sh` once to register all four timers.


---

## ADR-081: Deployment Palette Registry & VizFactory Palette Injection (2026-05-09)

**Status:** DECIDED — implemented in BP-COLOR-2 and BP-COLOR-3.

**Context:**
The BLUEPRINT IDE Build Mode (ADR-075) added a `color` widget to the form builder. The initial design reserved a "From project colors" slot as a v2 placeholder. This ADR formalises the design for that slot, the backing registry, and how palettes flow from deployment config through to VizFactory scale injection.

**Problem:** Three separate concerns were conflated:
1. Where do institutional/project palette definitions live?
2. How do they reach the UI widget (BLUEPRINT color picker)?
3. How do they reach the plot rendering engine (VizFactory)?

**Decision:**

### 1. Palette Registry file: `config/palettes.yaml`

A deployment-level YAML file owned by the project/institution operator. Sits outside `libs/` — it is configuration, not library code. Format:

```yaml
palettes:
  nvi_official:
    - "#1D5B8B"
    - "#E8A020"
    # ...
```

Optional file. VizFactory and the bootloader always have `sparmvet_brand` built in.

### 2. Boundary: which layer reads the file

**`bootloader.get_palettes()`** is the sole reader of `config/palettes.yaml` in the application layer. It:
- Always returns a non-empty dict (built-in `sparmvet_brand` is always present)
- Merges built-ins with project palettes (project wins on name collision — intentional branding)
- Emits INFO when the file is absent (optional, not an error)
- Emits WARNING with file path + exact parse error when the file exists but is malformed

**`libs/viz_factory/`** does NOT read `config/palettes.yaml`. The library is fully autonomous — it ships with `_BUILTIN_PALETTES` on the class and accepts an optional `palette_registry` kwarg at construction. The `app/` layer injects the resolved registry.

This respects ADR-011 (no cross-boundary file reads from libs/).

### 3. VizFactory construction

`app/src/server.py` constructs VizFactory as:
```python
viz_factory = VizFactory(palette_registry=bootloader.get_palettes())
```

VizFactory merges built-ins + injected project palettes into `self._palette_registry`. In headless tests, inject a custom dict or omit to use only built-ins.

### 4. Manifest `plot_defaults.palette` key (BP-COLOR-3)

Manifests may declare a named palette at the manifest level (applies to all plots) or per-plot:

```yaml
plot_defaults:
  palette: nvi_official    # default for all plots in this manifest

# Per-plot override:
plots:
  my_plot:
    palette: sparmvet_brand
```

Resolution order: **plot-level palette > `plot_defaults.palette` > no palette (matplotlib default)**.

### 5. Scale injection rules in VizFactory._apply_palette()

- Project palette name (found in `self._palette_registry`) → `scale_fill_manual` / `scale_color_manual` with the hex list
- Viridis family name (`viridis`, `plasma`, `magma`, `inferno`, `cividis`) → `scale_fill_viridis_d` / `scale_color_viridis_d`
- Other matplotlib name → `scale_fill_brewer` / `scale_color_brewer`
- Scale is only injected for aesthetics present in the plot mapping (`fill`, `color`)
- Scale is never injected when the manifest already declares a `scale_fill_*` or `scale_color_*` layer
- On unknown palette name: WARNING with the valid project palette names listed

**Affected files:** `config/palettes.yaml`, `app/src/bootloader.py`, `libs/viz_factory/src/viz_factory/viz_factory.py`, `app/src/server.py`, `app/modules/wrangle_studio.py`, `app/handlers/blueprint_handlers.py`, `docs/appendix/manifest_structure.yaml`

---

## ADR-082: BLUEPRINT Full Feature Set & Build-Mode Contract (2026-05-20)

> **Partly superseded by ADR-109 (2026-12-17):** section 1 (layers L1, L3, L4 as they were built), Q1 (preview on Apply only), Q3 (a branch at a chosen node: now at the end of a tier, D-1149), Q5 (the Joint Designer pane), Q6 (the sidebar inventory list) and section 5 (the form architecture unification mandate). See the table of ADR-109.

> **Partly stale (2026-11-14, ADR-SYNC-1):** the 3-column viewer shows `output_fields`, removed by ADR-100 (DEC23). Q2 "BLUEPRINT never authors or previews T3": Superseded by D-0063 (2026-11-15; it was OPEN, awaiting Eve) (see ADR-100: a recipe maker may write any action in the plot entry's tier-3 list, DEC17, 2026-11-13).

**Status:** ACCEPTED — decided with Eve 2026-05-20. Supersedes the research draft `.claude/design/outdated/blueprint_full_feature_set_research.md` (now RESOLVED). Umbrella ADR over ADR-039/040/056/067/071/074/075/076.

**Context:** BLUEPRINT is a visual IDE for building and editing SPARMVET manifests without writing code. Prior ADRs locked individual pieces (TubeMap navigation, lineage rail, shared infrastructure, the IDE build-mode design, the AI agent). No single ADR named the *full* feature set or how the parts compose into one user experience, and the design had drifted ahead of the docs: between 2026-05-09 and 2026-05-11 the form builder, searchable action picker (BP-ACTION-PARITY-1), Field Gap Analysis (BP-FIELD-GAP-1), forward-propagation hints (BP-FWD-HINT-1), and Visual Fork (BP-VISUAL-FORK-1) all shipped without an umbrella contract. A 2026-05-20 verification pass against the running implementation surfaced four mismatches with the redefined design (below). This ADR locks the feature set so a new contributor can read one document end-to-end, and so the remaining build work is scoped against an agreed target.

**Key principle (unchanged):** *BLUEPRINT users produce and document pipelines.* The IDE output is a valid SPARMVET manifest YAML loadable directly into HOME. HOME users produce science from a pipeline; the BLUEPRINT/HOME split is the spine of every decision below.

---

### 1. The Four-Layer Feature Lock

> [Superseded by ADR-109 for L1, L3 and L4 as built.]

BLUEPRINT is locked into four composable layers. Each layer has an owning ADR; this ADR names the composition.

| Layer | Capability | Owning ADR(s) | State (2026-05-20) |
|---|---|---|---|
| **L1 — Navigation** | TubeMap DAG (primary surface) + Lineage Rail + 3-column contract viewer | ADR-039, ADR-040, ADR-074 | DONE |
| **L2 — Forms** | Action/component picker + 8-widget form renderer driven by `ui_schema` | ADR-075 (this ADR extends) | PARTIAL — see §5 |
| **L3 — Data view** | Live Data Glimpse (on-Apply) | this ADR | DONE (glimpse only — Q7) |
| **L4 — Helpers** | AI agent + YAML escape hatch + 20-step undo + Visual Fork | ADR-075, ADR-076 | DONE |

---

### 2. Decisions on the Seven Open Questions

Resolves §6 of the research draft. Two were already settled by the May 10–11 implementation and are ratified here.

| Q | Decision | Source |
|---|---|---|
| **Q1 — Preview trigger** | **On-Apply only.** Editing a node marks it pending; the Glimpse + plot recompute on Apply. Matches the HOME T3 Apply mental model and the existing `btn_bp_apply_node` gate. | Ratified (implemented) [Superseded by ADR-109] |
| **Q2 — T3 authoring scope** | **Manifest only (T1/T2 + plots).** BLUEPRINT never authors or previews T3. T3 is HOME-only (publication finisher). Clean separation of concerns: BLUEPRINT = pipeline author, HOME = analyst. Superseded by D-0063 (2026-11-15): BLUEPRINT may author a plot entry's tier 3; HOME's audit steps stay HOME's (see the note at ADR-100) | Decided, superseded in part |
| **Q3 — Branch storage** | **LOCKED (2026-05-20): branch = lineage bifurcation at a node.** A "branch" (Eve's manifest sense) splits one lineage into two **at a chosen node**: everything *upstream* of the node stays **shared** (the Tier 1 trunk is materialized once via `sink_parquet`; branches read it via `scan_parquet` — no recompute), and the child lineages **diverge downstream**. Physically this is the existing **fragment-per-component** structure — each branch is a new `!include` fragment (`wrangling/`, `output_fields/`, `assembly/`, `plots/`) wired into the master manifest; the canonical example is `Summary` / `Summary_quality` (shared source + `input_fields`, divergent wrangling/`output_fields`). This is the **Bifurcation Point Rule** (`rules_data_engine.md`) made interactive. NOT whole-file duplication: duplicating an entire manifest is the *rare* path, used only when adding genuinely new data (the usual start is a boilerplate template). Terminology: the TubeMap graph *fan-out* is the visual; the *manifest branch* is the lineage split. | Locked [Superseded by ADR-109] |
| **Q4 — Comments / intent documentation** | **`comment:` keys (data-level), not `#` comments.** Intent documentation is a first-class **free-text `comment` field on every node / step / group / plot**, surfaced in the BLUEPRINT form. It is written into the manifest YAML as a `comment:` data key and is **preserved by the ingest** (PyYAML `SafeLoader` keeps data keys; round-trip-safe with no new dependency). The comment input MUST carry a **hover tooltip** nudging good-comment practice (e.g. "Write your intent — *why* this step, not what"). Hand-written **`#` free-form comments are NOT preserved** through a form round-trip (PyYAML strips them on load and `yaml.dump` on save) — accepted limitation. *v2:* adopt `ruamel.yaml` round-trip across loader + save paths only if `#`-comment preservation becomes a real need. Build task: BP-COMMENTS-1. | Decided 2026-05-20 |
| **Q5 — Join authoring** | **Dedicated Joint Designer pane.** A BLUEPRINT sub-surface showing left + right ingredient schemas side-by-side with a live key-match preview, producing a canonical `join` recipe step. Not just a generic action form. | Decided [Superseded by ADR-109] |
| **Q6 — Group/plot creation** | **Sidebar inventory list (MVP)** — a persistent list of all groups/plots with create/delete/assign affordances. **Expandable to Q6-C (add TubeMap context menu) in v2** — the two are independent affordances over the same group/plot CRUD; the context menu is purely additive, no rework. | Decided + v2 path [Superseded by ADR-109] |
| **Q7 — Data inspection** | **Glimpse only** (current DataGrid + preview). No per-column stats panel or profiler in MVP. | Decided |

---

### 2a. Refinements & Deferrals from BLUEPRINT.md Annotations (2026-05-20)

Eve annotated `BLUEPRINT.md` Open Questions directly; captured here:

- **Preview default** — on-Apply (push) is the default; per-persona "live" opt-in is a possible v2 (Q1 confirmed).
- **Manifest-draft autosave (NEW, DECIDED)** — BLUEPRINT MUST persist the in-progress manifest draft + undo history to disk and restore it on reload/crash, modeled on HOME's ghost-save pattern (ui_implementation_contract.md §12d) but persisting *manifest-draft* state, not data-tier state. This is a new capability beyond the in-memory undo deque (BP-UNDO-1). Tracked as BP-AUTOSAVE-1. Storage: `_sessions/`-style location keyed by manifest path/hash.
- **AI assistant behaviour** — advise-only, NEVER blocking. On an ill-advised choice the assistant opens a Socratic discussion ("is there a better solution? why do you want this?") rather than refusing — an ill-advised insistence usually signals something unclear. Folded into `config/ui/agents/blueprint_default.md` (already exists; refine its instructions). No code gate change.
- **AI assistant definition file** — confirmed already implemented: `config/ui/agents/blueprint_default.md`, wired via persona `instructions_file` → `bootloader.get_agent_config()` (ADR-076 / BP-AGENT-INSTRUCT-1).
- **Library loading** — BLUEPRINT loads the same libraries as HOME (it authors manifests HOME runs); library-set variation stays out of scope.
- **Pattern helper** — reuse the TEST_LAB component if feasible (design-time check); not MVP-blocking.
- **Comments / intent (Q4, revised)** — intent documentation is a free-text `comment:` data field per node/step/group/plot, surfaced in the form with a good-practice hover tooltip, preserved by the ingest (no new dependency). Build task BP-COMMENTS-1. Hand-written `#` comments still lost on form round-trip (ruamel deferred to v2). Save/Export paths inherit this — the `comment:` keys survive `yaml.dump`.
- **Branch storage (Q3)** — LOCKED (see §2 table): branch = node-level lineage bifurcation, shared upstream by reference, divergent downstream fragment. BP-BRANCH-NODE-1 (reshaped from BP-FORK-FILES-1) builds it. Open implementation-level UX detail: how much BLUEPRINT auto-detects the bifurcation node vs. the user choosing it explicitly — decided at task time, not ADR-blocking.

---

### 3. MVP Feature Inventory — BLUEPRINT.md's 18 Functionalities

Each of the functionalities listed in `BLUEPRINT.md` is classified MVP (ships in Phase 32) / v2 (planned, deferred) / out-of-scope. "State" reflects the 2026-05-20 verification.

| # | Functionality | Tier | State |
|---|---|---|---|
| 1 | Open existing manifest | MVP | DONE |
| 2 | Create new manifest from scratch | MVP | GAP — only import exists (BP-NEW-1) |
| 3 | Add nodes | MVP | PARTIAL — primitive add UI; unify with rich form (BP-FORMS-UNIFY-1, gap #1) |
| 4 | Configure action nodes | MVP | DONE (rich 8-widget edit form, all 60 actions verified) |
| 5 | Configure plot/component nodes | MVP | GAP — no component form renderer; 7/191 components schemed (gap #2, BP-COMPONENT-* tasks) |
| 6 | Add groups | MVP | GAP — Q6 sidebar inventory (BP-GROUPS-1) |
| 7 | Add info/metadata | MVP | GAP — manifest `info:` block is YAML-only today (BP-META-1) |
| 8 | Visualise the DAG (TubeMap) | MVP | DONE |
| 9 | Isolate lineage | MVP | PARTIAL — Lineage Rail done; hide-unrelated isolation deferred to v2 |
| 10 | Branch (node-level lineage bifurcation, Q3) | MVP | PARTIAL — current Visual Fork appends into the manifest; rework to node-level bifurcation with shared upstream by reference (BP-BRANCH-NODE-1) |
| 11 | Preview results (on-Apply) | MVP | DONE |
| 12 | Use actions from libraries | MVP | DONE (catalog picker, context-filtered) |
| 13 | Auto-match helper | MVP | PARTIAL — Field Gap Analysis + forward-prop hints done; column auto-mapping suggestions v2 |
| 14 | Pattern-matching escalation ladder | v2 | DEFERRED — regex retry + agentic hook; exploratory (BLUEPRINT.md Open Q) |
| 15 | AI manifest assistant | MVP | DONE (ADR-076 MVP-1) |
| 16 | Validate (inline errors) | MVP | GAP — validator exists; inline BLUEPRINT surfacing not wired (BP-VALIDATE-1) |
| 17 | Save manifest to disk | MVP | DONE (`btn_save_internal`) |
| 18 | Export/download manifest | MVP | DONE (`btn_download_manifest`) |
| — | Joint Designer pane (Q5) | MVP | NEW — (BP-JOINT-1) |
| — | enum visual preview (ADR-075 §2) | MVP | GAP #3 — (BP-ENUM-PREVIEW-1) |
| — | expression code-editor w/ autocomplete (ADR-075 §2) | MVP | GAP #4 — (BP-EXPR-EDITOR-1) |
| — | Intent comment field per node/step/group/plot (Q4) | MVP | PARTIAL — wrangling nodes have a `comment`; extend to all + hover tooltip (BP-COMMENTS-1) |

---

### 4. T1/T2 vs T3 Boundary Statement (authoritative)

- **BLUEPRINT writes the manifest:** `input_fields`, `wrangling.tier1`, `wrangling.tier2`, `join_manifests` (assembly), `output_fields`/`final_contract`, `analysis_groups`, and plot specs.
- **BLUEPRINT never writes T3.** T3 audit nodes (filters, exclusions, column drops, aesthetic overrides) are authored exclusively in HOME by the analyst (ui_implementation_contract.md §12). BLUEPRINT does not preview, simulate, or read T3. (superseded 2026-11-15, see the note at ADR-100)
- This boundary is a hard invariant. Any future request to surface T3 in BLUEPRINT requires a superseding ADR. (superseded 2026-11-15, see the note at ADR-100)

---

### 5. Form Architecture — Unification Mandate (resolves gaps #1, #2)

> [Superseded by ADR-109.]

Verification found the form layer is **half-built**: the rich 8-widget renderer (`_render_action_form`) is wired only for *editing* a node already in the logic stack (right sidebar), while *adding* a node uses a primitive Focus-tab UI (single column selector + one free-text param). Plot/component nodes have no form path at all.

**Mandate:**
1. **Add == Edit.** Adding a node MUST present the same `ui_schema`-driven form as editing one. The primitive add-node UI is retired. A node is created with an empty/default param set and immediately opened in the full form. (BP-FORMS-UNIFY-1)
2. **Component forms.** Plot/component nodes MUST be configurable via the same renderer, driven by `COMPONENT_SCHEMAS`. This requires (a) a component-schema parity pass analogous to ACTION-UISCHEMA-1 (7/191 components currently schemed) and (b) a component branch in the form output path. (BP-COMPONENT-SCHEMA-1, BP-COMPONENT-FORMS-1)
3. **Renderer reuse.** Both action and component forms share `_render_action_form` (renamed/generalised as needed). The 8-widget vocabulary is unchanged (ADR-075 §2).

**Verification baseline (2026-05-20):** all 60 transformer actions render their forms headless with zero failures; all 8 widget types handled. Widget usage: column_selector 64, string 51, enum 12, number 9, column_or_literal 8, dtype_picker 1, expression 1, bool 1. The `expression` widget is used only by `mutate.expression`, scoping the code-editor work (gap #4) to that one field.

---

### 6. Out of Scope (explicit)

- **Pattern helper sharing with TEST_LAB** — each space keeps its own implementation until a clear duplication emerges (separate ADR).
- **Real-time collaboration / concurrent edit** — single-user only.
- **Manifest version control / diff viewer** — defer to git tooling.
- **Schema migration on action rename** — `ACTION-RENAME-1` script (separate task).
- **Pattern-matching agentic escalation (BLUEPRINT.md #14)** — exploratory, opt-in hook only, not authorized for general deployment (BLUEPRINT.md Open Q).
- **Full data profiler (Q7-C)** — overlaps downstream tooling.
- **Library-set variation in BLUEPRINT** — BLUEPRINT loads the same libraries as HOME.

---

### Consequences

- **Documentation:** `BLUEPRINT.md` "Current State" section refreshed (was stale — claimed forms unbuilt); feature set locked. `rules_ui_dashboard.md §7` gains the L1–L4 layer model and the Joint Designer + group/plot inventory surfaces. `blueprint_architect_ux_spec.md` updated for the new panes. Research draft marked RESOLVED.
- **Tasks:** New Phase 32 (cont.) tasks spawned — BP-FORMS-UNIFY-1, BP-ENUM-PREVIEW-1, BP-EXPR-EDITOR-1, BP-COMPONENT-SCHEMA-1, BP-COMPONENT-FORMS-1, BP-JOINT-1, BP-GROUPS-1, BP-META-1, BP-NEW-1, BP-VALIDATE-1, BP-CSS-LEGEND-1, BP-SMOKE-1, BP-AUTOSAVE-1, BP-BRANCH-NODE-1. The originally-open BP-FORMS-1 is reframed: action-form rendering is DONE (verified); BP-ESCAPE-1/BP-UNDO-1/BP-HELP-1 implemented; remaining form/feature work is tracked under the new task IDs.
- **Persona:** No new flags. All BLUEPRINT capability remains gated by `blueprint_enabled`; editable YAML escape hatch + Visual Fork by `manifest_edit_enabled` (ADR-075 §7, ADR-077 fatal cascade).
- **Tests:** Smoke coverage to add — add-node opens full form; component form renders; Joint Designer key-match preview; group/plot inventory create/delete.
- **CSS:** TubeMap legend currently uses forbidden Bootstrap colours (`#0d6efd`, `#198754`) — flagged for correction against `rules_css_style_spec.md` (BP-CSS-LEGEND-1).

### Implementation Order (Phase 32 continuation)

1. **BP-FORMS-UNIFY-1** `[opus/high]` — add-node uses the rich form (gap #1). Unblocks consistent authoring.
2. **BP-ENUM-PREVIEW-1** `[sonnet/medium]` + **BP-EXPR-EDITOR-1** `[sonnet/high]` — ADR-075 §2 widget gaps (#3, #4). Independent, can parallelise.
3. **BP-COMPONENT-SCHEMA-1** `[sonnet/high]` → **BP-COMPONENT-FORMS-1** `[opus/high]` — component schema parity then component form path (gap #2).
4. **BP-JOINT-1** `[opus/high]` — Joint Designer pane (Q5).
5. **BP-BRANCH-NODE-1** `[opus/high]` — node-level lineage bifurcation (Q3); replaces the current Visual Fork append behaviour.
6. **BP-COMMENTS-1** `[sonnet/medium]` — free-text intent `comment` field per node/step/group/plot + good-practice hover tooltip (Q4). **BP-GROUPS-1** `[sonnet/high]` (build CRUD decoupled from the sidebar UI so the TubeMap context menu is additive later — Q6) + **BP-META-1** `[sonnet/medium]` + **BP-NEW-1** `[sonnet/medium]` + **BP-VALIDATE-1** `[sonnet/medium]` — remaining MVP functionalities (#6, #7, #2-create, #16).
7. **BP-AUTOSAVE-1** `[sonnet/high]` — manifest-draft autosave (§2a). **BP-SMOKE-1** `[sonnet/medium]` — functional smoke for BP-ESCAPE-1/BP-HELP-1. **BP-CSS-LEGEND-1** `[haiku/low]` — legend colour fix.
8. *v2:* lineage isolation (#9), TubeMap context menu (Q6-C), column auto-map suggestions (#13), whole-manifest duplication (BP-DUPLICATE-1).

---

## ADR-083: Canonical Plot Model & BLUEPRINT Authoring Seam (2026-05-20)

**Status:** ACCEPTED. Authority: @dasharch. Full design: `.claude/design/plot_authoring_model.md`.
**Refines:** ADR-082 §5 (form unification), ADR-081 / `plot_config_cascade.md` (render cascade), ADR-036 (Artist parity).
> **Note (2026-11-14, ADR-SYNC-1), partly stale:** "ADR-036 (Artist parity)" is a wrong citation; the parity rule was only in `rules_viz_factory.md` and is replaced by ADR-106 (V9). The `_meta` passthrough of point 1 is retired: spec keys are declared (`comment`, `taxonomy`), unknown keys fail (ADR-100, DEC02; `recipe_format_spec.md` section 16, PS01). Point 5 ("HOME authors only `aesthetic_override`") is superseded for data: the audit writes filter and drop steps (ADR-105); it never writes a plot spec. Axis and legend titles default to the field `label` (ADR-100 point 9, DEC22, decided, not built).

**Context.** BP-COMPONENT-FORMS-1 ("configure plot/geom nodes via the shared form") surfaced a deeper
question: a plot spec mixes abstraction levels — the primary geom is hidden behind `factory_id`, the
mapping is flat (`x:`/`y:`/`fill:`), and only secondary components live in `layers:`. So the geom and
mapping are not layers, which makes incremental layer authoring and lossless load/save impossible. The
risk was building a half-feature on a shaky abstraction ("cutting the branch under our feet").

Investigation found the render path **already** normalises sugar into a grammar-of-graphics model:
`_normalise_spec` (plot_config_resolver.py:152) promotes flat aesthetics → `mapping` and expands
`factory_id` → a prepended geom layer; `resolve_plot_config` consumes that. So the correct internal model
already exists — it just isn't named, shared, or invertible.

**Decision.**
1. **One canonical plot model** (grammar-of-graphics, plotnine-faithful): `mapping` (= `aes()`) + ordered
   `layers` where `layers[0]` is the primary geom, plus plot-level scalars (`theme`, `facet_by`,
   `palette`, `target_dataset`), `labels`, `guides`, and a `_meta` passthrough. This is the *only*
   in-code definition of "a plot." See design doc §2.
2. **One shared seam.** Promote `_normalise_spec` → public `normalise_plot_spec(raw)` and add its inverse
   `serialise_plot_spec(canonical)`. The renderer and BLUEPRINT both use it, so they cannot drift.
3. **`factory_id` and top-level flat aesthetics are REMOVED, not kept** (clean break — one format, one
   path). A lingering second representation is exactly the ambiguity that breeds bugs (the lossy
   round-trip). `factory_id` has no plotnine analogue and is not renamed in place. The "pick a chart type"
   UX survives only as a BLUEPRINT authoring **template** that seeds a geom layer, never a stored key.
   Component names (`geom_*`, `scale_*`, …) already match plotnine — unchanged.
   **Transition discipline (design doc §7a):** the legacy reader is removed **last**, only after every
   producer emits canonical (manifests, generators, BLUEPRINT commit, format-authority docs). Until then
   `normalise_plot_spec` still expands legacy (safety net). On removal, legacy keys raise a hard helpful
   `PipelineError` — silent sugar becomes a loud failure. Also delete the dead `_standardize_config`
   (viz_factory.py:455, confirmed uncalled).
4. **BLUEPRINT authors L4** on the canonical model: load via `normalise_plot_spec` → mapping form + layer
   nodes (geom included); edit/add layers via the shared 8-widget form (BP-COMPONENT-FORMS-1); commit via
   `serialise_plot_spec` → the plot spec file's `layers:`.
5. **HOME stays narrow (L5).** ADR-082 §4 boundary holds — HOME authors only `aesthetic_override`
   (session-only); the render cascade merges L4 (BLUEPRINT) + L5 (HOME). Both work efficiently because
   BLUEPRINT serialises the very model the renderer normalises to.
6. **The tier3 commit dump is a bug** (blueprint_handlers.py:826-828, 971): it wipes tier1/tier2 and writes
   the logic stack to `wrangling.tier3`, contradicting ADR-082 §4. Fixed by BP-PLOT-COMMIT-1 — wrangling
   nodes route to their source tier; plot layers route to the plot spec; T3 is never written by BLUEPRINT.

**Consequences.**
- **No render-path change during transition.** Existing plots render unchanged until migration completes
  (reader is transitional). End state: one canonical format; legacy keys raise a hard error.
  Round-trip law: `serialise(normalise(raw))` is render-equivalent to `raw`.
- **Blast radius (inventoried 2026-05-20):** legacy reader in `plot_config_resolver.py` (+ dead
  `_standardize_config`); 19 manifests in `config/manifests/` (13 plot specs + 6 masters); 2 generators
  (`create_manifest.py`, `debug_bootstrap_viz_yamls.py`); format-authority docs/rules (5 files +
  `docs/appendix/manifest_structure.yaml` + structural-reference template); `test_plot_config_resolver.py`.
  Gallery recipes are already canonical (mapping + explicit geom layers; 0 factory_id) — the exemplar.
- **Resequencing (8 tasks, clean break — design doc §9).** **BP-PLOT-MODEL-1** (seam + delete dead code) →
  **BP-PLOT-LOAD-1** → **BP-COMPONENT-FORMS-1** → **BP-MAPPING-FORM-1** → **BP-PLOT-COMMIT-1** (serialise +
  kill tier3 dump) → **BP-PLOT-MIGRATE-1** (manifests + generators) → **BP-PLOT-DOCS-1** (format authority)
  → **BP-PLOT-LEGACY-REMOVE-1** (remove reader + hard error; gated on COMMIT+MIGRATE+DOCS).
- **Lasting + extensible:** any new plotnine component is just a new layer; HOME-adds-layer (if ever
  un-gated) already fits the cascade's append-then-dedupe.

## ADR-084: TEST_LAB Toolbox Architecture (2026-05-21)

> **Partly stale (2026-11-14, ADR-SYNC-1):** the bootstrapper output named here (`type:` key, `output_fields`, `final_contract`, old action names) is format 0; recipes must now be format 1 (ADR-100; `type:` removed by ADR-092). Test Lab is to be adapted later (Eve 2026-11-14: Blueprint and Test Lab last).

**Status:** ACCEPTED. Authority: @dasharch. Design authority: `.claude/design/spaces/TEST_LAB.md`.
**Extends:** ADR-011 (modular monorepo), ADR-016 (Clear Lines), ADR-071 (positive inclusion), ADR-074 (shared provision principle).
**Agent rules:** `.claude/rules/rules_test_lab.md` (companion document — prescriptive build constraints).

**Context.** TEST_LAB is a collection of focused data preparation utilities: ID reconciliation, manifest
boilerplate scaffolding, synthetic/test data generation, anonymisation, and file reformatting. Prior to
this ADR, no architecture decision governed TEST_LAB's library structure, its relationship to the pipeline
manifest system, or the boundary between what TEST_LAB produces and what BLUEPRINT authors. Six decisions
below resolve these gaps before build begins.

**Decision.**

**1. Stateless toolbox — not a workspace.**
Each TEST_LAB tool runs to completion and returns a downloadable artifact (file or set of files), or
displays a transient result in the UI (e.g. a match table the user downloads as YAML). There is no
T3-style sandbox, no incremental committed recipe stack, no ghost-save loop. The only exceptions are
*named files*: ID reconciliation recipes (YAML) and named synthetic data scenarios (YAML). Both are
user-initiated saves — not automatic session state. This keeps every tool independently testable as a
headless function and eliminates the session-management complexity that HOME and BLUEPRINT carry.

**2. `libs/id_reconciliation/` is a new independent Tier 1 library.**
The existing `libs/test_lab/reconciler.py` is a foundation, not the engine. The full ID reconciliation
engine (certainty scoring, pattern detection, progressive matching, recipe persistence) belongs in its own
library for two reasons. First, the pattern-matching logic (Decision 3) must be shareable without creating
a domain-to-domain import. Second, a library callable from headless scripts, test runners, and multiple UI
contexts cannot be entangled with the `test_lab_studio.py` Shiny handler. `libs/id_reconciliation/` obeys
the two-tier dependency model (ADR-011): it may only import from `libs/utils/` (declared in `pyproject.toml`
as `"utils"`) and the Python standard library + `polars`. Zero Shiny imports. Zero imports from any other
domain library. Install: `pip install -e libs/id_reconciliation/`.

**3. ID/column pattern matching helper lives in `libs/utils/` (shared provision).**
Both `libs/id_reconciliation/` (ID pattern detection) and `libs/blueprint_arch/` (Join Designer key
matching) need the same primitives: prefix/suffix detection, delimiter extraction, regex generalisation.
Neither can import from the other — domain layer peer imports are prohibited (ADR-016). The only valid
shared location under the Clear Lines policy is `libs/utils/` (Tier 1). This mirrors the principle in
ADR-074 (lineage infrastructure as shared provision for multiple user spaces). Concretely:
`libs/utils/src/utils/id_patterns.py`, imported by both `libs/id_reconciliation/` and
`libs/blueprint_arch/join_designer.py`, declared in each lib's `pyproject.toml` as `"utils"`.

**4. `synthetic_data_config.yaml` is an archive record — NOT a pipeline manifest.**
A SPARMVET pipeline manifest (read by `ConfigManager`) has a fixed schema: `id:`, `type:`, `data_schemas:`,
`join_manifests:`, `analysis_groups:`. The synthetic data config has a different root key and purpose:
`synthetic_data_config:` with `metadata:`, `columns:`, `error_injection:`, `output:`. It documents how
test data was generated and is never loaded by `ConfigManager`, `DataAssembler`, or any part of the data
engine. Every generated file carries a mandatory header comment:
`# NOT a pipeline manifest. NOT processed by the SPARMVET data engine.`
`AquaSynthesizer.generate()` uses its own schema reader — never `ConfigManager.load()`. Violating this
boundary produces `ConfigManager` errors that are hard to diagnose and confusing to users.

**5. Single-key reconciliation boundary: TEST_LAB validates keys; BLUEPRINT designs joins.**
TEST_LAB's ID Reconciliation Engine handles single-key matching only — one source column vs one target
column per pairwise run. Composite key scenarios (e.g. `on: [sample_id, gene_id]`) require understanding
data grain and join semantics — that is BLUEPRINT Join Designer territory (ADR-082 Q5, BP-JOINT-1).
TEST_LAB hands off a boilerplate stub (`join_manifests: {}` + per-schema `input_fields:` + verified
single-key cleaning recipes baked into `tier1:`). The scientist then opens BLUEPRINT to define join logic.

**6. Manifest boilerplate scope: structure and verified keys only.**
`ManifestBootstrapper` generates: `data_schemas:` per file (inferred types, PK hints), `join_manifests: {}`
(empty stub), `analysis_groups: {}` (empty stub), and ID cleaning steps from reconciliation recipes baked
into `tier1:` wrangling. It does NOT generate analysis wrangling, plot specs, or join recipes beyond
primary-key cleaning. All analysis logic belongs in BLUEPRINT. Boilerplate output is a ZIP archive
following the basename mirroring standard (`rules_manifest_structure.md §1`).

**Consequences.**
- `libs/id_reconciliation/` is a new Tier 1 library (Clear Lines compliant). Tasks: TL-IDLIB-1 through TL-IDLIB-TESTS-1.
- `libs/utils/src/utils/id_patterns.py` is a new shared primitive. Task: TL-UTILS-PATTERN-1.
- `ManifestBootstrapper` has three known bugs and a new capability to add. Task: TL-BOOTSTRAP-FIX-1.
- `AquaSynthesizer` is upgraded (not rewritten) with two modes, error injection, and YAML archive output. Task: TL-SYNTH-1.
- `test_lab_studio.py` UI is gated by `test_lab_enabled` persona flag (ADR-071). Task: TL-UI-SHELL-1.
- `UX-DEVINSP-1` (deferred TEST_LAB sidebar redesign) is superseded by Phase 34 tasks.
- The synthetic data config schema and the pipeline manifest schema are permanently separate firewalls.

**Implementation decisions locked 2026-05-22.**

- **Fuzzy matching algorithm:** `rapidfuzz` token-set ratio. Chosen over plain Levenshtein because biological sample IDs frequently have rearranged segments (e.g. `ABCD_001` vs `001_ABCD`). `rapidfuzz` is the maintained successor to `fuzzywuzzy`, requires no system libs, and handles boundary-aware substring matching in the same pass. Added as a runtime dep in `libs/id_reconciliation/pyproject.toml`.
- **Recipe reuse caching:** none — always fresh matching. User loads a saved recipe manually if they want to reapply it. Keeps the tool stateless and the UI predictable. Auto-suggestion deferred as a future enhancement.
- **`reconciler.py` migration:** all logic from `KeyReconciler` (`calculate_intersection_score`, `suggest_regex`, `reconcile`) migrates to `libs/id_reconciliation/`. `libs/test_lab/src/test_lab/reconciler.py` is deleted after TL-IDLIB-TESTS-1 passes. No parallel maintenance of both.

---

## ADR-085: "My View" (T3) Decoupled from Audit Capability + T1/T2 Tier Isolation (2026-08-10)

> **SUPERSEDED, replacement BUILT (2026-11-20, ledger D-0350):** there is no "My view" any more (D-0179). Slice B built the mode switch Exploration | Audit (only with `t3_sandbox_enabled`) and the data choice Source | T1 | T2 | T3 (D-0016, D-0310). Exploration filters change only the table viewed and never a plot (D-0327); audit nodes apply only in Audit mode. This entry no longer describes the app.

> **HISTORICAL in part (superseded by ADR-098, 2026-11-11):** decision 1 below, for *exploration* filters (`applied_filters`), no longer holds: they now preview on every view. The rule for audit-committed nodes (My view only) and decisions 2-3 stay active until ADR-099 is built, which replaces My view by audit mode.
> **SUPERSEDED as the target design (ADR-099 points 1 and 2, 2026-11-11; ADR-105, 2026-11-12, confirmed 2026-11-14):** My view, the scratchpad without the sandbox flag (decision 2) and Send to Audit from My view (decision 3) are replaced by Exploration (table only, data viewed only) and audit mode. This entry describes the app as built until ADR-099 and ADR-105 are built.

**Status:** ACCEPTED. Authority: @dasharch, decided with @evezeyl during live-app testing (`test_plan_2026-06.md` HOM-41/HOM-43).
**Amends:** `ui_implementation_contract.md §4` (Interaction & Event Mapping), `§5` (Theater Layout Model), `§8` (Filter Recipe Builder), `§12a` (T3 Scope Lock). `rules_persona_feature_flags.md` (Group B). `rules_ui_dashboard.md §1`.

**Context.** Live testing surfaced three related defects in the Home tier-toggle / filter model, all
traced to the same underlying confusion: "T3" conflated three distinct concerns — a view, an exploration
capability, and a permanent-save capability — into one flag-gated concept.

**Problem 1 — T3 audit nodes leaked into T1/T2.** `_t3_filter_rows()` and `_t3_drop_columns()`
(`app/handlers/home_theater.py`) returned committed Tier-3 audit nodes unconditionally. Every consumer —
the plot renderer, the data preview, the column selector — applied them with no tier check, so a filter or
column-drop committed to the Pipeline Audit appeared on the T1 and T2 views too, even though those tiers
are documented as the untouched reference the sandbox is compared against (`ui_implementation_contract.md
§5`, §12a).

**Problem 2 — Exploration filters leaked into T1/T2 as well.** The same defect existed one layer up:
`applied_filters` (the plain, non-audited "Apply" filter) was injected into every tier's rendering with no
gate at all — not a regression from Problem 1's fix, pre-existing behaviour that testing happened to
surface at the same time. Once a filter was applied for exploration, there was no way to see what T1 or T2
looked like beforehand — the "untouched reference" promise was broken by exploration, not just by audit.

**Problem 3 — Reaching "My view" required audit capability to be enabled at all.** The tier toggle only
offered a third option (labelled "My view" in the UI) `if bootloader.is_enabled("t3_sandbox_enabled")`.
Configs without that flag (`pipeline-exploration-simple_template.yaml`) had a Filters panel but nowhere for
a filter to actually show once you conceptually wanted a "look at my changes" surface distinct from the
frozen T1/T2 references — and once `_filter_apply` was fixed to route all commits through `applied_filters`
(HOM-43), that surface became load-bearing rather than optional.

**Decision.**

1. **T1 and T2 are permanently pure — no exploration filter, no audit-committed filter, no column drop,
   ever shows on either tier**, in any configuration. Both `_group_plot_handler` and `home_data_preview`
   now compute filter/drop rows only when `tier_toggle.get() == "T3"`; on T1/T2 the effective filter list
   is unconditionally empty. `home_col_selector_ui`'s column list is similarly unaffected by committed
   drops outside "My view". This is the standing invariant future consumers of `applied_filters`,
   `_t3_filter_rows()`, or `_t3_drop_columns()` must preserve.

2. **"My view" (T3) is decoupled from audit capability.** The tier toggle now offers "My view" whenever the
   Filters panel exists at all (`interactivity_enabled`) — not only when `t3_sandbox_enabled` is on
   (`home_theater.py` `tier_choices`). Without `t3_sandbox_enabled`, "My view" is a pure scratchpad: filters
   apply and render there, but there is no Send to Audit button, no propagation modal, and no right sidebar
   — nothing persists beyond the session and nothing is ever written to an audit trail. With
   `t3_sandbox_enabled`, the identical view additionally gains the permanent-save path. One view, one
   mental model, two capability levels depending on config — instead of a tier that only exists for
   advanced configs and a separate, undocumented "nowhere to explore" gap for simpler ones.

3. **Apply and Send to Audit are two distinct actions, not one button whose meaning changes by tier.**
   `filter_apply` always commits to `applied_filters` (exploration, "My view" only per Decision 1, never
   audited). `filter_send_to_audit` (new) carries the promotion logic `filter_apply`'s T3 branch used to
   hold (primary-key stamping, propagation modal) and is rendered — and defensively re-checked in its own
   handler — only when **both** `tier_toggle == "T3"` **and** `t3_sandbox_enabled`. This mirrors the
   pattern already used for column drops (`preview_col_selector` = explore/view-only, `col_drop_to_audit` =
   commit); filters now follow the same two-step shape instead of a special case.

4. **Terminology: "Audit," not "Make Permanent."** The button keeps the word "Audit" (`Send to Audit`) to
   stay consistent with the existing "Pipeline Audit" right-sidebar panel name, rather than introduce a
   second term for the same concept. Both buttons carry a `title=` hover tooltip spelling out the
   consequence in plain language, since the label alone was judged insufficient for non-technical users.

**Consequences.**
- `rules_persona_feature_flags.md` Group B: `t3_sandbox_enabled` no longer gates the tier-toggle option
  itself — it gates only the audit UI (Send to Audit button, right sidebar Pipeline Audit panel,
  propagation modal). The tier toggle's third option is gated by `interactivity_enabled` alone. The Full
  Flag Matrix's "Tier toggle T3" row needs a note: `pipeline-exploration-simple` now shows "My view" too,
  as a scratchpad without save capability.
- `ui_implementation_contract.md §4/§5/§8/§12a` need the tier-isolation invariant (Decision 1) and the
  view/capability split (Decision 2) folded in — the current text still describes T3 as a single
  flag-gated concept.
- `test_plan_2026-06.md` CFG-02 (`pipeline-exploration-simple_template.yaml`) expectation changes: "My
  view" tier option now present; "Send to Audit" / right sidebar still absent.
- **Still open (not part of this ADR):** no on-screen "Viewing: T1 / T2 / My view" indicator yet
  (`test_plan_2026-06.md` HOM-40, HOM-42) — tracked separately, not blocking.
- Verification: `from app.src.main import app` clean; `app/tests/test_filter_operators.py` 24/24 pass;
  `test_shiny_smoke.py` 14 passed / 3 skipped (unchanged baseline, `qa` persona — which has
  `t3_sandbox_enabled: true`, so the scratchpad-only path per Decision 2 is not yet exercised by the
  automated suite). Live re-test pending (`test_plan_2026-06.md` HOM-41, HOM-43); scratchpad-only path
  (Decision 2) not yet tested live under `pipeline-exploration-simple_template.yaml`.

---

## ADR-086: Separate "Plot to show" from "Data to show"; Comparison Mode is T2 vs My view (2026-11-05)

> **SUPERSEDED, replacement BUILT (2026-11-20, ledger D-0350):** "Data to show" and "Plot to show" are replaced by the mode (Exploration: one plot, the Result; Audit: the audited plot) and the data choice "Table to view: Source | T1 | T2 | T3" (D-0016, D-0019, D-0180, D-0310; D-0310 also supersedes the "Raw | Result" choice of ADR-099). Compare is a switch of Audit mode, "Original" vs "Audited" (gate `comparison_mode_enabled`, which requires the audit, D-0018). Still true: plots never show T1 (a plot is drawn from its T3); the panel badge is built (`view_badge.py`).

> **To be amended by ADR-099 (not yet built):** the header choices "Plot to show" and "Data to show" are replaced by Exploration (Data: Raw | Result); My view and Compare move to audit mode (Compare as an on/off toggle).
> **SUPERSEDED as the target design (2026-11-14, ADR-SYNC-1):** decided by ADR-099 points 1 and 2 (2026-11-11), P2 of 2026-11-12 (Exploration has one plot, the Result, immutable; audit mode shows the Result and the audited plot; handoff 2026-11-12) and ADR-105. Point 4 (tier isolation) was already replaced for exploration filters by ADR-098. Points 2 ("plots never show T1") and 7 (the badge) still hold. The text below describes the app as built. The older notes in this block (the "To be amended by ADR-099 (not yet built)" note above and the "The text below describes the app as built" sentence) are history and no longer describe the app; this SUPERSEDED note stands.

**Status:** ACCEPTED (2026-11-05, confirmed by @evezeyl). Authority: @dasharch, decided with @evezeyl during live-app testing (`test_plan_2026-06.md` HOM-40, HOM-42, CSS-07).
**Amends:** `ui_implementation_contract.md §2` (Tier Toggle Strip, Comparison Mode), `§5` (Theater Layout Model). Refines ADR-043/ADR-044 (single tier toggle) and ADR-085 (the open "Viewing:" indicator note).

**Implementation status:** IMPLEMENTED 2026-11-05 on `dev` (fork issue evezeyl/SPARMVET_VIZ#3), awaiting
live retest. The tier badge (panel titles, HOM-40) is a separate follow-up.

**Context.** One tier toggle (Raw / Result / My view) drove both the plots and the data preview, and a
separate "Compare T2 vs T3" switch (visible only in My view) split the plots in two. Three problems:
1. The two uses of the toggle have different needs. The data preview is for inspection: T1 shows the
   wide raw data, T2 the long prefiltered data (or, for example, wide data, as defined by the
   manifest), and My view what the user's changes did, so the user can decide whether more
   filters or column selection are needed. Plots need the format the manifest prepared (T2);
   plotting T1 is not meaningful (but T2 can be identical to T1).
2. The compare switch kept a hidden state when the user left My view, and the user could not tell which
   controls were active during a comparison.
3. The left comparison pane rendered T1 (`_resolve_t1_lf`) although the switch said "Compare T2 vs T3",
   so the two panes differed by tier-2 steps as well as by the user's filters.

**Decision.**
1. The theater header strip holds two independent choices, each labelled:
   - **Data to show** (Raw T1 / Result T2 / My view T3): controls the data preview table and its
     column selector only.
   - **Plot to show** (Result T2 / My view / Compare Result vs My view): controls the plots only.
2. Plots never show T1. When a dataset has no tier-2 steps, T2 is identical to T1, and the badge says so.
3. Comparison Mode is the third value of "Plot to show". It always shows T2 (reference) on the left
   and My view on the right. It does not follow "Data to show". It replaces the "Compare T2 vs T3"
   switch. `comparison_mode_enabled` still gates whether the choice is offered.
4. Tier isolation (ADR-085) is unchanged: T1 and T2 never include exploration filters or audit nodes,
   in either panel.
5. "Send to Audit" is offered when either selector is on My view (and `t3_sandbox_enabled` is on).
6. Defaults: Data to show = Result, Plot to show = Result.
7. Each panel title carries a badge stating what it shows (HOM-40), including "identical to" lines.
   The badge is never part of an exported plot image.
8. Implementation: today the plots and the data preview both follow the single `tier_toggle`. After
   this change `tier_toggle` follows only the data preview (and sessions, export and the filter
   buttons keep reading it unchanged). The plots follow a new input, `plot_view` (Result / My view /
   Compare), which replaces both the plots' use of `tier_toggle` and the separate `comparison_mode`
   switch.

**Consequences.**
- `ui_implementation_contract.md §2` and `§5` updated (left comparison column is no longer driven by
  the tier toggle).
- Test plan: HOM-05 and HOM-06 are about the data panel; add plot view checks; REG-05 describes the
  new Compare choice.
- Static configurations (`interactivity_enabled: false`) have no header strip: both panels show T2.
- Follow-ups: tier badge (issue 002), My view summary line, CSS-07 label.

---

## ADR-087: Manifest errors raise an exception; the app reports and skips, it never exits (2026-11-05)

**Status:** ACCEPTED (2026-11-05, confirmed by @evezeyl). Authority: @dasharch, decided with @evezeyl while testing manifest handling (fork issue evezeyl/SPARMVET_VIZ#8).
**Refines:** ADR-077 (fail-fast over silent suppression) and ADR-078 (diagnostic error discipline). ADR-077 is unchanged for deployment configuration.
**Implementation status:** PARTIALLY IMPLEMENTED by ADR-094 (2026-11-08) — see that entry; the HOME gate is now ADR-107 (2026-11-29), which supersedes ADR-094 on it: the structure is checked at start, the data when a recipe is chosen. `Bootloader` now validates every recipe at startup and never offers a broken one to HOME, which closes the practical gap this ADR was written for. `ConfigManager` itself still calls `exit_if_errors` on a bad recipe (unchanged) — HOME simply never hands it one. BLUEPRINT's own recipe-load path is untouched by design (BLUEPRINT is meant to show you the error, not hide it).

**Context.** ADR-077 made contradictory configuration a fatal startup error: wrong operator flags, a missing profile, a bad persona template. That is right for deployment configuration, which an operator must fix before anything runs. `ConfigManager` then applied the same exit to **manifests**, which are user content that is loaded while the app runs (project list, project switch, BLUEPRINT upload). Observed on 2026-11-05 with a scratch manifests folder:
1. One manifest without `analysis_groups:` in the folder ended the session with `SystemExit: 1`. The page never showed its project selector, and the reason appeared only in the server terminal. One bad file blocked the app for every user.
2. An empty manifests folder was not a failure of the manifest rules but still ended in a blank page (`No projects found in Location 2`).

**Decision.**
1. **Two kinds of errors.** Deployment configuration errors (profile, connector, persona template, sidebar config) stay fatal at startup, as in ADR-077. Manifest errors are never fatal to the app.
2. **Manifest errors raise an exception.** `ConfigManager` uses `raise_if_errors` (raises `DeploymentFailure`, which carries the same `DeploymentError` records and the same operator-readable block, ADR-078) instead of `exit_if_errors`. Nothing under `app/` or `libs/` may call `sys.exit` or `exit_if_errors` for a manifest problem.
3. **The app reports and skips.** At each place where a manifest is loaded, the caller catches `DeploymentFailure` and (a) shows the problem to the user in the notification/alerts panel with the manifest name, location and fix, (b) leaves that manifest out of the project list, (c) keeps running. A broken manifest never hides the working ones.
4. **Command-line entry points** (debug scripts, audits) catch `DeploymentFailure`, print the block, and exit non-zero themselves. Exiting is the entry point's choice, not the library's.
5. **Zero valid manifests is a valid state** when the manifest selector is visible. The app starts and shows an empty state ("No manifests yet: create one in BLUEPRINT or import one"). Which manifest opens at startup, and when none is configured, is defined in ADR-088.
6. `validate_manifest()` (`app/modules/manifest_validator.py`) keeps catching `SystemExit` as a safety net until step 2 is implemented everywhere.

**Consequences.**
- `ConfigManager` callers must handle `DeploymentFailure`: `app/src/server.py` (`active_cfg`), `app/handlers/home_theater.py`, the project list scan in the bootloader, `app/handlers/blueprint_handlers.py`, `app/modules/orchestrator.py`.
- Tests that expect `SystemExit` from manifest loading change to expect `DeploymentFailure`.
- `rules_manifest_structure.md` gets a section "Manifest load errors" (§11).
- Follow-up: BP-VALIDATE-1 (Validate manifest button) shows the same problem list.

---

## ADR-088: Configuration vocabulary, manifest selection and data location (2026-11-05)

**Status:** ACCEPTED (2026-11-05, confirmed by @evezeyl). Authority: @dasharch, decided with @evezeyl after reviewing ADR-048, ADR-052 and the deployment docs against the code.
**Amends:** ADR-048 (deployment profile schema, §7 manifest selection), ADR-052 (`manifest_selector`), and the use of the word "persona" for configuration (ADR-030, ADR-052, ADR-053, ADR-073). Builds on ADR-077 and ADR-087.
> **HISTORICAL for points 1, 3 and 4 (replaced by ADR-091, 2026-11-07):** the vocabulary table, the manifest identity and the startup order below use the words that ADR-091 retires (persona, manifest, `SPARMVET_DEPLOYMENT_PROFILE`). Current rules are in ADR-091 only. Points 2, 5, 6 and 7 are unchanged.
**Implementation status:** NOT YET IMPLEMENTED. Tracked in fork issues for the vocabulary rename, the manifest selection, and the data hash check.

**Context.** Review found four mismatches between design, documentation and code:
1. "Persona" named a configuration file, but it describes a type of user, and the same word names AI agent roles. The two uses were confused.
2. ADR-048 and the docs say the **deployment profile** decides which manifest opens at startup (`default_manifest`, a path). The code ignores that key (`bootloader.py` reads it and nothing uses it) and uses the **app features template** (`manifest_selector.fixed_manifest`, a bare name).
3. The startup error documented for "selector hidden and no manifest" does not exist in the code.
4. `prefer_discovery` (a profile field that makes a deployment use the data its pipeline delivers) is documented only in `docs/workflows/connector.qmd`.

**Decision.**
1. **Vocabulary.** Three kinds of configuration, three names:
   | Name | What it is | Where | Environment variable (old name) |
   |---|---|---|---|
   | **Deployment profile** | where the folders are, which manifest and app features this deployment uses, how data arrives | `config/deployment/` | `SPARMVET_DEPLOYMENT_PROFILE` (`SPARMVET_PROFILE`) |
   | **App features template** | which features of the app are on or off | `config/ui/templates/*_template.yaml` | `SPARMVET_APP_FEATURES` (`SPARMVET_PERSONA`) |
   | **Manifest** | the data processing and plotting recipe | `config/manifests/` | none |

   The profile key `default_persona` becomes `default_app_features`; `PersonaValidator` becomes `AppFeaturesValidator`. "Persona" is no longer a name for configuration. It may still be used in documentation to describe a **type of user** an app features template is made for. For AI agent roles it is kept and written "AI agent persona" where it could be confused.
2. **The rename is automated and fails early.** A script lists every word containing "persona", the mapping table is approved before any change, files are moved with `git mv`, replacements run with a dry run first, and a check proves that no old word is left outside the exclusions (AI agent persona documents, immutable history). An old environment variable or profile key makes the app stop at startup with a message naming the new one. There is no silent alias (ADR-077).
3. **Manifest identity.** A manifest is identified by its file name without `.yaml` in Location 2 (`manifests`). The entry point `name.yaml` and its mirrored folder `name/` (basename mirroring, `rules_manifest_structure.md` section 1) belong together and the folder is found automatically. `name.yaml` is also accepted. Location 2 stays flat: only entry points are listed.
4. **Which manifest opens at startup**, first match wins:
   1. deployment profile `default_manifest` (the deployment pins it; for example a pipeline's results viewer),
   2. app features template `manifest_selector.fixed_manifest` (optional default, for example a test harness or demo),
   3. the manifest selector, when it is visible (the user chooses from Location 2 or imports one),
   4. an empty state, when the selector is visible and no manifest exists (ADR-087),
   5. otherwise (selector hidden and no manifest configured) a **startup error** naming both keys. This is an operator mistake, so it is fatal (ADR-077).
5. **Data location.** In a manifest, `source.path` is the **default data** (a development and test shortcut). A deployment with `prefer_discovery: true` in its profile ignores `source.path` and finds each dataset in `locations.raw_data` by dataset id (`<dataset_id>.tsv`, then a name search), which is where a pipeline delivers its output. `prefer_discovery` (optional, default false) is added to the profile schema of ADR-048.
6. **Parquet refresh (verified 2026-11-05 with a three-row test manifest and a scratch deployment).** The Tier 1 parquet is rebuilt when the manifest or the data file changes: replacing `tiny.tsv` under the same name and opening a new session rebuilt `anchors/C.parquet` (new timestamp and size) and the preview showed the new rows. Within an **open** session, a data file changed on disk is **not** picked up (`_resolve_t1_lf` reuses the parquet by name); a page reload refreshes it. This behaviour is kept for now. Live refresh inside an open session is a possible later enhancement. A fork issue adds a headless regression test for the hash-based rebuild.
7. **History is kept.** Older ADRs keep their text; a vocabulary note at the top of this log maps the old words to the new.

**Consequences.**
- Renamed everywhere that is live: code, config, rules, docs, tasks, tests, `CLAUDE.md` vocabulary line, helper scripts. Examples: `ui_persona.qmd` becomes `ui_app_features.qmd`, `persona_validator.py` becomes `app_features_validator.py`, `rules_persona_feature_flags.md` becomes `rules_app_features_flags.md`. `rules_persona_bioscientist.md` and `dasharch.md` (AI agent personas) are not renamed.
- `get_default_project()` follows the order in point 4; the profile's `default_manifest` finally has an effect.
- The deployment guide and `connector.qmd` already describe point 4.1 and point 5; they are updated for the new names.
- No deployment uses the old names yet (Galaxy and IRIDA wrappers are backlog items 23-C/D/E), so a hard rename is safe.

---

## ADR-089: Cache chain, chained content keys for Tier 1, Tier 2 and the loaded manifest (2026-11-05)

> **Status note (2026-11-20, ledger D-0350):** the series of labelled parts of ADR-101 is BUILT (a key per stored table, cache version 6, `libs/utils/src/utils/table_keys.py:77`), and the engine of a tier is an argument of its key while the plot engine is in no table key (D-0240). Points 3 to 7 below stay.

> **To be amended by ADR-099 (not yet built):** the original cache keeps these rules; a separate audit cache with chained keys is added next to it (key = hash of the upstream key and the operations that will run, stored in the file).
> **Amended by ADR-099 point 16 (Eve, 2026-11-12, not yet built):** a key is a **series of labelled parts** joined in execution order, not a hash of hashes: `E . rC . dC . [a1] . [s2] . [a2] . [s3] . [a3]`, 128 bits per part, an empty part is left out (T3 = T2 = T1); the T1 key is per collection with precise parts from the recipe graph (point 2 of the decision below stays fail-safe for a collection whose inputs cannot be listed); T3 and audit nodes have keys; `data_batch_hash` stays the full content hashed once per session (point 8, no stat cache; later maybe a pre-hash when new data arrives); the plot input key of the table below is dropped (never built); the older `decision_hash` is retired. Model: `.claude/design/home_evidence/home_hash_model_2026-11-12.md`, diagram `DM-KEYS-HOME-AUDIT` (the older `DM-KEYS*` diagrams were deleted on 2026-11-26).
> **Correction (2026-11-14, ADR-SYNC-1):** the banner above cites ADR-099 point 16, which does not hold this text. The series-of-parts model is recorded in **ADR-101** (decided 2026-11-12). It supersedes decision points 1 and 2 below and the "key = hash of the upstream key and the operations" wording of the first banner; points 3 to 7 stay.

**Status:** ACCEPTED (2026-11-05, confirmed by @evezeyl). Authority: @dasharch, decided with @evezeyl after a verified bug (fork issues evezeyl/SPARMVET_VIZ#9 and #10).
**Extends:** ADR-024 (tiers), the reproducibility hash schema (`docs/foundations/reproducibility_hash_schema.qmd`), ADR-031 (decision hash in Parquet metadata), ADR-088 point 6.
**Implementation status:** Tier 1 chain, file-set `manifest_sha256` and the in-memory manifest check IMPLEMENTED 2026-11-05 (fork issue evezeyl/SPARMVET_VIZ#9). Storing Tier 2 (point 6) IMPLEMENTED 2026-11-06 (fork issue evezeyl/SPARMVET_VIZ#10): `DataOrchestrator.materialize_tier2()`, tests in `app/tests/test_tier2_store.py`. The export bundle also reads T1 and T2 through the key-checked orchestrator (the old "reuse the anchor if the file exists" shortcut is gone) and renders its plots from T2, as HOME does. The export refuses to run when the keys of the open view differ from the keys now (EXPORT-KEYCHECK-1). Parquet anchors are written with Polars itself (metadata inside the file), because the pyarrow route produced categorical columns that Polars could not read back.

**Context.** Results must always reflect the manifest exactly. Experiments on 2026-11-05 (tiny manifest, scratch deployment) showed:
1. A change in a file **included** by a manifest (wrangling, assembly recipe, input fields: the files BLUEPRINT edits) did not rebuild the Tier 1 parquet. `manifest_sha256` hashes only the entry file.
2. A changed Tier 2 step was not seen by a running server: the parsed manifest is kept in memory (`active_cfg`) and never reloaded.
3. `_resolve_t1_lf` reuses an existing `anchors/<name>.parquet` by name without checking it, so any assembly other than the default collection can serve stale data.
4. Tier 2 is designed to be stored (`rules_data_engine.md`) but only Tier 1 is written; Tier 2 is recomputed on every read.

**Decision.**
1. **Chained keys.** Every stored stage has a key made from its own inputs and the key of the stage before it. A change anywhere upstream changes every key downstream, so nothing can be missed. A change that touches only one stage recomputes only that stage and the ones after it.

```
data files ──┐
             ├─> tier1_key = hash(engine version, Tier 1 parts of the resolved manifest, data_batch_hash)
manifest  ───┤                       -> stored as the Tier 1 parquet
             ├─> tier2_key = hash(tier1_key, the join's tier2 steps)
             │                       -> stored as the Tier 2 parquet (none when tier2 is empty: T2 = T1)
             └─> plot input = hash(tier2_key, plot spec, plot_defaults, palette)   (not stored)
                                     T3 (user filters and drops) is applied on top and never stored
```

2. **Inputs of each key.**
   | Key | Inputs |
   |---|---|
   | `tier1_key` | engine cache version (constant bumped when an action's behaviour or these rules change, plus the installed `polars` and `transformer` versions); the **resolved manifest** (what `ConfigManager` returns after every `!include` is merged, as if all fragments were one file) without the downstream-only parts below; `data_batch_hash` |
   | `tier2_key` | `tier1_key`; the `tier2` steps of that join's recipe |
   | plot input (not stored) | `tier2_key`; the plot spec; `plot_defaults`; the palette registry (`config/palettes.yaml`) |
3. **Fail-safe default.** The Tier 1 key covers **everything in the resolved manifest except a short list of known downstream parts**: `info`, `analysis_groups`, `plot_defaults`, plots, and the `tier2` steps of the join recipes. A new or unknown section is part of Tier 1 automatically, so a wrong guess can only cause an extra recompute, never a stale result.
4. **Two manifest hashes with two purposes.**
   - `manifest_sha256` (provenance, session key, export reports): hash of the **file set**: the entry file and every file it includes, each hashed, listed by relative path in sorted order and hashed again. It is independently verifiable with `sha256sum`, and it now covers fragments.
   - the cache keys use the **resolved content**, so comments, spacing and how the manifest is split into files do not force a rebuild.
5. **The loaded manifest in memory is checked at the start of each session.** `ConfigManager` records every file it read; the cache entry keeps a content digest of each; a difference reloads and rehashes the manifest. Content, not size and modification time: an edit with the same size in the same clock tick would be missed otherwise, and manifest files are small enough to read each time.
6. **Tier 2 is stored.** One Parquet per join with a non-empty `tier2` (next to its Tier 1 parquet, `<name>__T2.parquet`), with its key in the file metadata. A missing or mismatched file is recomputed from the (valid) Tier 1. Going back from T3 to T2 is a file read.
7. **Every read of an anchor goes through the orchestrator's key check, once per session.** The "file exists, so reuse it by name" shortcut is removed.
8. **Data fingerprint.** `data_batch_hash` is a content hash (as today). A cheaper size-and-time option for very large deployments is a possible later setting in the deployment profile, never the default.
9. **Development workflow in BLUEPRINT.** While testing a manifest, new steps are put in **Tier 2**: editing them recomputes only Tier 2, which is fast. Once stable, they are moved to **Tier 1** (Bifurcation Point Rule, `rules_data_engine.md`), so that all plots of the data source share the result.
10. **Cache location is unchanged by this ADR.** Parquet files stay in `user_sessions/anchors`, although the docs name Location 3 (`curated_data`). Aligning them is a separate issue.

**Consequences.**
- `SessionManager.compute_manifest_sha256` changes to the file-set hash; sessions saved before this change show the "saved against a different manifest version" warning once (test and development data only).
- `upstream_provenance` of the Tier 1 sink step becomes `tier1_key`, so the existing `decision_hash` comparison in `DataAssembler` stays the single mechanism.
- `ConfigManager` exposes the list of files it loaded (`libs/utils`).
- `rules_data_engine.md` (Tier 2 persistence) and `reproducibility_hash_schema.qmd` are updated; the hash document gets the graph above.
- Tests are headless and use temporary manifests: data change, entry change, included-file change, Tier 2-only change, plot-only change, no change, and one-file versus split-manifest hash equality.

---

## ADR-090: Reproducibility, the same data and manifest give the same rows and the same picture (2026-11-05)

> **Status note (2026-11-20, ledger D-0350):** in point 2 below, "The seed is a default, never a rule: `random_state: null` (or `random`) ... asks for a different arrangement on every render" no longer holds. The seed is fixed at 0 by default and written in the recipe; every seed that is used is written in the recipe or the audit recipe; HOME draws no seed per session (D-0056, which replaces that part of D-0004; built, merge 653e70b1). `random_state: null` or `random` on a random layer or in `plot_defaults` is refused by the checker and the render (built). A seed written in the recipe holds (D-0052). The Reshuffle button is offered only in Audit mode (D-0341, built); how a reshuffle is written as an audit step is not decided (D-0341).

> **Partly stale (2026-11-14, ADR-SYNC-1):** decision points 1 and 3 are amended by ADR-100 (DEC34, 2026-11-13): the order rule is a required parameter written in each step, with the Polars name, and the action adds no default (`polars_group_by`, `polars_sort`, `polars_join`, `polars_unique`, `polars_sample`; `summarize`, `drop_duplicates`, `join_filter`, `value_counts` no longer exist). The full new wording is in `.claude/design/adr_100_recipe_format_1_draft.md`, section "ADR-090, proposed new wording". Point 5: the cache version is now "4". Point 2: a seed written in the recipe holds in every view (ADR-104, 2026-11-14; HOME does not follow it yet, SEED-HOLDS-1). **The default when the recipe writes no seed is OPEN, awaiting Eve:** this point says 0; ADR-097 point 2 and HOME's code draw one per session (see ADR-104).

**Status:** ACCEPTED (2026-11-05, confirmed by @evezeyl: "it should be reproducible"; a fixed seed for tests is required). Authority: @dasharch.
**Implementation status:** IMPLEMENTED 2026-11-05 on `dev`.
**Extends:** ADR-089 (cache chain, `ENGINE_CACHE_VERSION` raised to 2), `rules_data_engine.md`, `rules_viz_factory.md`.

**Context.** Rendering all plots twice from identical inputs gave different pictures, and two builds of the same anchor had the same rows in a different order. Reports, exports and audits need the same input to give the same output. Causes found by building every collection several times and bisecting the recipe:
1. Polars runs operations on several threads and promises no row order unless asked. `summarize` (`group_by`), `drop_duplicates` (`keep="any"`), `value_counts` and `sort` (ties) were not asked to keep one. `sample` had no default seed.
2. A many-to-many join (samples x genes) returned the matches of one left row in a different order on each run. `maintain_order="left"` fixes only the order of the left table; `"left_right"` also defines the order of the matches within a left row.
3. Random scatter (`position: jitter`) had no seed.
4. plotnine treats `random_state=0` as "no seed" (`if not random_state: use the global generator`), so a default seed of 0 silently did nothing.

**Decision.**
1. **Order rules** (each has a test that states the rule on data large enough to expose a random order):
   | Action | Rule |
   |---|---|
   | `summarize` | groups in the order they first appear in the input |
   | `sort` | stable: equal keys keep their input order |
   | `join`, `join_filter` | `maintain_order="left_right"` (left order, then right order of the matches); `"right_left"` for a right join |
   | `drop_duplicates` | keeps the first row of each duplicate group, in input order (`maintain_order: false` is an explicit opt-out) |
   | `value_counts` | values in first-appearance order |
   | `sample` | fixed default seed 0; another `seed` gives another sample |
2. **Plots.** Every random component is seeded by default. `DEFAULT_RANDOM_STATE = 0` in `viz_factory.py`; a layer sets its own `random_state`; `VizFactory(random_state=...)` changes the default for a whole factory (**the handle for tests** that need a known arrangement, or a deliberately different one). **The seed is a default, never a rule:** `random_state: null` (or `random`) on a layer, or `VizFactory(random_state=None)`, asks for a different arrangement on every render, because jitter can be useful to try again. A user-facing reshuffle (with the seed recorded in the export so the report stays reproducible) is a possible later feature. **Built 2026-11-09 (#49, ADR-097):** a "Reshuffle arrangement" button next to any plot with an unpinned jitter layer draws and pins a new seed into that plot's T3 `aesthetic_override.random_state` — recorded in `effective_run.yaml` via the same `seeds_per_plot` mechanism REPRO-SEED-2 already built for the unpinned-`random` case. The seed is passed to plotnine as a numpy generator object, never as a bare number, because of the zero trap above. Routes covered: `position: jitter` and `jitterdodge` on a geom, `geom_jitter`, `position_jitter`, `position_jitterdodge`.
3. **A new action that can reorder rows** (grouping, deduplication, joins, sorting, sampling, anything with parallel execution) must state its order rule in its description and have a test of that rule. A new random component must be seeded.
4. **Guards.** `app/tests/test_anchor_determinism.py` builds every collection of the shipped test manifests several times in empty folders and requires identical rows in identical order. Each fix was switched off once and the matching test failed (including the original bug).
5. **Cache.** `ENGINE_CACHE_VERSION` is raised to "2", so anchors built with the old, unordered behaviour are rebuilt (ADR-089).
6. **Documentation.** `docs/foundations/reproducibility_same_input_same_output.qmd` explains where Polars and jitter can change a result, why, and how to remediate it for manifest authors and for tests.

**Consequences.**
- Row order of anchors is now defined, so "first 100 rows", factor levels, legends and exported data hashes no longer change between sessions.
- A manifest author who wants another jitter arrangement sets `random_state` on the layer.
- Performance: stable sort, ordered `group_by` and ordered joins are slightly slower than their unordered forms; correctness comes first. `maintain_order: false` remains available for `drop_duplicates`.

---

Note 2026-11-15 (Eve): **[Superseded in part by ADR-108 (C7 confirmed by D-1324; D-1292, D-1330): there is no audit recipe file; the Reshuffle seed pins travel in the saves of the audit steps, so the OPEN point below on the exported recipe has no object.]** the seed is fixed at 0 by default; HOME draws no seed per session; every seed that is used is written in the recipe or in the audit recipe; the gallery's jitter is fixed and written in its recipes. OPEN: whether a seed field linked to each jitter step carries the audit pin into the exported recipe (being answered by a panel on branch task/seed-holds). Not built yet.

## ADR-091: Final configuration names, launch variables, and where each setting lives (2026-11-07)

**Status:** ACCEPTED (2026-11-07, reviewed by @evezeyl; the review decisions are listed at the end of this entry; two design gaps found during the review are open). The names were agreed with @evezeyl in chat; the entry becomes ACCEPTED when Eve has reviewed it together with the issue evezeyl/SPARMVET_VIZ#27 (the IRIDA check is evezeyl/SPARMVET_VIZ#28). Authority: @dasharch.
**Replaces:** the vocabulary table (point 1), the manifest identity and startup order (points 3 and 4) of ADR-088. ADR-088 keeps its text as history under a HISTORICAL banner; the live rules exist only here, in the new terms.
**Amends:** ADR-048 (deployment profile becomes "deployment"; its IRIDA token assumption is flagged below), ADR-052 (`manifest_selector.fixed_manifest` leaves the app features files).
**Implementation status:** IMPLEMENTED on the branch `rename/config-vocabulary` (2026-11-07, phases 0 to 9, tags `rename-phase-N`), waiting for the full retest and the merge into `dev`. Plan and phases: `.claude/tasks/outdated/config_rename_strategy.md`.

**Context.** ADR-088 fixed the three kinds of configuration but left three problems:
1. Several settings sit in the wrong file (verified in code, 2026-11-07):

   | Setting | Where it is | Problem |
   |---|---|---|
   | `default_manifest` | deployment profile | read in `bootloader.py:103`, never used |
   | `fixed_manifest` | each app features template | the code uses it (`get_default_project`), so a preset names a project; `pipeline-static` pins `1_test_data_ST22_dummy`, so a real pipeline deployment opens the test data unless the template is edited |
   | `data_ingestion_enabled` | deployment profile | a feature switch in the system file, as a one-off key |
   | `logic_access`, `persona_name` | app features templates | no code reads them |
   | branding | `deployment_name` in the profile, `theme_css` in the template | split over two files |

2. The words "profile" and "persona" are ambiguous. "Profile" means three different things in the field (Nextflow: the settings of where a run happens; Snakemake: a folder of default command-line options; Docker Compose: which optional services start). "Persona" is a UX design term for a fictional type of user, not a configuration (sources below).
3. The word "manifest" is overloaded outside the project (Kubernetes and Docker manifests, package manifests) and no replacement is free of collisions inside it (counts below).

**Decision.**

1. **Three kinds of configuration, final names.**

   | What it answers | Name | Environment variable | Folder (file = `<name>.yaml`) | Old name |
   |---|---|---|---|---|
   | Where and how it runs, folders, how data arrives, the operator's defaults | **deployment** | `SPARMVET_DEPLOYMENT` | `config/deployment/` | deployment profile, connector config, `SPARMVET_PROFILE` |
   | What the user may do | **app features** (a named set of **feature flags**) | `SPARMVET_APP_FEATURES` | `config/app_features/` (the `_template` suffix is dropped: a template is copied, these are selected as they are) | persona, app features template, `SPARMVET_PERSONA`, `config/ui/templates/` |
   | The data-to-plots definition (inputs, tier steps, joins, plots) | **data analysis recipe** | `SPARMVET_DATA_ANALYSIS_RECIPE` | `config/data_analysis_recipes/` (entry point `<name>.yaml`, its mirrored folder `<name>/`) | manifest, `SPARMVET_MANIFEST`, `config/manifests/`, `locations.manifests` |

   "App features", not "features": a feature is a data column in machine learning and a genomic annotation in bioinformatics.
2. **Variable values.** A bare name is a file in the folder of that concept; anything with a `/` or ending in `.yaml` is a path (the convention `SPARMVET_PERSONA` already has, and the one Snakemake uses for `--profile`). The prefix `SPARMVET` is a single constant in the bootloader, so renaming the application changes one line. An old variable (`SPARMVET_PROFILE`, `SPARMVET_PERSONA`, `SPARMVET_DEPLOYMENT_PROFILE`) or an old profile key (`default_persona`) stops the app at startup with a message naming the new one. There is no silent alias (ADR-077, ADR-088).
3. **Where each setting lives, and the precedence.** One home per setting. A launch variable overrides the file default for that one choice and nothing else, so the three choices stay independent (twelve-factor "granular, orthogonal controls"; Hydra overrides one config group on the command line).

   | Choice | Order, first match wins |
   |---|---|
   | deployment file | `SPARMVET_DEPLOYMENT`, then `~/.sparmvet/deployment.yaml`, then `/etc/sparmvet/deployment.yaml`, then the development fallback (ADR-048 chain, file names updated) |
   | app features | `SPARMVET_APP_FEATURES`, then `default_app_features` in the deployment file, otherwise a fatal startup error |
   | data analysis recipe | `SPARMVET_DATA_ANALYSIS_RECIPE`, then `default_data_analysis_recipe` in the deployment file, then the data analysis recipe selector when the app features show it, then the empty state (ADR-087), otherwise a fatal startup error naming both keys |

   The old `fixed_manifest` leaves the app features files: a preset names no data analysis recipe. A features file that still carries it, or a deployment file that still carries `default_manifest`, stops the app at startup with the migration message. The deployment key `default_data_analysis_recipe` finally takes effect (the old key was read and never used). Whether the user may choose a recipe (the selector, formerly `manifest_selector`, now `data_analysis_recipe_selector`) stays an app features flag, because it describes a type of user. A recipe is identified by its file name without `.yaml` in the location `data_analysis_recipes` (formerly `locations.manifests`); the entry point and its mirrored folder belong together as before (basename mirroring).
4. **Path expansion.** Every path in the deployment file accepts `~` and `${VAR}`. After expansion, a path that still contains `$` stops the app at startup with the name of the unset variable (Python's `os.path.expandvars` leaves an unset reference unchanged, so without this check a typo would become a folder called `${HOME}`). This solves "each person starts their own copy on their own computer". It does not give one web user a folder of their own on a shared server: the server process has one home directory, and Shiny for Python has no built-in login. That needs the system to supply the identity (Galaxy offers the user id and e-mail to the tool, Posit Connect a username in the session). It is a connector task for later, not a configuration key.
5. **"Persona" is retired for the application.** In code, configuration, rules, docs and tests the word is replaced by "app features"; in prose that describes a type of user, "user type" is used. `PersonaValidator` becomes `AppFeaturesValidator` and `persona_manager`-style names follow the table in the issue. The word stays only for the two AI agent role files under `.claude/rules/` (`dasharch.md`, `rules_persona_bioscientist.md`), written "AI agent persona" so the two meanings cannot be confused. Claude Code's own documentation calls such a definition a "subagent" (a Markdown file whose body is the system prompt), not a persona; ours are role instructions read as rules, so "agent role" is the better word. Renaming them is optional and left to Eve (open point 4).
6. **Dead and vestigial keys are deleted, not renamed.** `logic_access`, `persona_name` and the vestigial `data_import_panel_visible` (task LEGACY-DATAIMPORT-FLAG-1) go now. An inventory of every key in the deployment files and the app features files, each marked used, unused or in the wrong home, is produced first (read-only) and reviewed by Eve before any deletion.
7. **One pass, no hybrid.** The rename of points 1 to 6 and the rename of "manifest" to "data analysis recipe" run together, in one scripted pass and one issue. After it, code, class and module names, folder and file names, configuration keys, user interface labels, rules, docs, tests and tooling use the same words; a half-renamed state (for example folders still called `manifests/` while the variable says recipe) is not allowed to reach a shared branch. Everything with the old word is in scope, including:
   - folders and files: `config/manifests/`, `assets/template_manifests/`, `rules_manifest_structure.md`, `manifest_data_contract_rules.md`, `manifest_validator.py`, `manifest_navigator.py`, the audit scripts and report names (`audit_manifest_*`), `persona_*` design and knowledge files, `config/ui/templates/`;
   - classes and keys: `ManifestNavigator`, `join_manifests`, `manifest_selector`, `locations.manifests`, `default_manifest`, `manifest_sha256`, `PersonaValidator`;
   - the gallery bundle (`recipe_manifest.yaml`, `recipe_meta.md`) takes the full name too, for example `data_analysis_recipe.yaml`, so the bare word "recipe" is free;
   - the inner uses of "recipe" are renamed in the same run so the long name cannot be shortened into a collision: the `recipe:` step list becomes `steps:`, the T3 "recipe" becomes audit steps, the "Filter Recipe Builder" becomes the filter builder, `t3_recipe_engine.py` follows, `TransformationRecipe` is decided in the mapping table.
   Stored formats change (YAML files, `manifest_sha256` in sessions and exports, saved sessions and audit files, gallery bundles). A migration script rewrites shipped files and an error that names the fix handles old files and old sessions (ADR-083 precedent, `migrate_plot_specs.py --apply`). Immutable history is exempt and marked: old ADR text, archived task files, audit logs, `docs/_freeze/`; the vocabulary note at the top of this log maps old words to new. Rough size (2026-11-07): about 290 tracked paths contain "manifest" (most are generated audit reports), 13 contain "persona", 76 contain "recipe"; word counts: manifest 2414 (one meaning), recipe 791 (four meanings), persona in 51 Python files and 87 doc and rule files.
8. **Mechanics.** As ADR-088 point 2: a script lists every use with its meaning, the mapping table (words, paths, keys) is approved by Eve before any change, files move with `git mv`, replacements run as a dry run first, and a check proves that no old word is left in a live file or path outside the exclusions (the two AI agent files, immutable history). The check stays in the repository as an audit so the old words cannot return. Because there is no second pass, every open point below is decided before the run.

**Names considered and rejected.**

| Name | Why not |
|---|---|
| one variable that names everything (a profile that contains the features) | a copy of the profile for each feature set on the same machine; the combinatorial explosion twelve-factor warns about |
| a third "project" file | the recipe already is the project file: it names its datasets and data paths |
| a launch file that composes the other three (Hydra style) | one more layer; named setups belong in a launcher outside the configuration |
| `profile`, `persona`, `template`, `environment` | see Context 2; "environment" is also the Python environment, and twelve-factor discourages named bundles |
| `features`, `feature set` alone | a data column or genomic feature in this field |
| `recipe` alone, `project`, `pipeline`, `workflow`, `blueprint`, `study` | four internal meanings; `project_root` and IRIDA's `project_id`; the upstream program; Galaxy's term; a user space; ENA/ISA metadata object (not checked) |
| `data_processing_recipe`, `analysis_recipe` | the first leaves the plots out; the second may collide with IRIDA analysis objects (not checked) |

**External checks (2026-11-07).** Confirmed: twelve-factor config (12factor.net/config); Hydra config groups and command-line overrides (hydra.cc); Galaxy tool XML `<environment_variables>` reach the container (Galaxy training material); `os.path.expandvars` leaves unset references unchanged (docs.python.org); `profile` in Nextflow, Snakemake and Docker Compose; persona as a UX design term; Kubernetes ConfigMap and manifests. **Not confirmed:** that IRIDA injects an OAuth2 token into the container at launch (the IRIDA documentation found describes the password grant for command-line tools and the `authorization_code` flow for web services; ADR-048's `SPARMVET_IRIDA_TOKEN` design must be checked with someone who knows IRIDA before the IRIDA connector is built); which Galaxy reserved variables reach the container environment; how Shiny for Python shares module-level variables across sessions of one process.

**Open points (parked by Eve; all must be decided before the single run, because there is no second pass).**
1. Key renames inside the files: `curated_data` to `cache`, `user_sessions` to `user_data`, `prefer_discovery` to a named choice (for example `data_lookup: by_dataset_id | manifest_paths`), the `features:` block to `flags:`, `show_persona_badge` to `show_app_features_badge`, one `name` instead of `persona_name` and `persona_id`.
2. A launcher with named launch configurations (`./launch dev`, `./launch retest`), the VS Code `launch.json` convention. It sits outside the configuration model.
3. A general operator lock (a block of feature overrides in the deployment file) instead of the one-off `data_ingestion_enabled`.
4. "Agent role" instead of "AI agent persona" for the two agent files.
5. The IRIDA connector assumption above.

**Consequences.**
- A deployment is one file; a Galaxy tool wrapper sets one variable. A developer can start the same deployment with other app features by setting one more variable.
- The words in the UI, the code and the docs mean one thing each; the retired words fail early instead of working silently.
- The rename is large but mechanical: "persona" is in 51 Python files and 87 documentation and rule files, "manifest" in most of the code base. The tests (1215 headless, 37 browser) plus the old-words audit are the safety net.
- Memory notes and the project instruction file that use "persona" or "manifest" are updated in the same run.

**Review decisions (Eve, 2026-11-07).**
- Scope rule: the rename covers the application configuration and what reads, writes or shows it; names of wrapped Python libraries, data content and domain terms, and external tools' own terms (for example the Posit Connect `manifest.json`) are kept. Wrapper libraries are reviewed per file, never replaced blind.
- "Connector" names two things: the adapter library `libs/connector` keeps its name; the deployment-file sense (`connector_path`, `connector_config`, `_load_connector_config`, `connector_template.yaml`, `local_connector`) is renamed to `deployment_*`; `SPARMVET_CONNECTOR` is removed; `docs/workflows/connector.qmd` is split or renamed. It is a fifth retired word in the audit.
- Open points 1 to 4 accepted as proposed: key renames (`curated_data` to `cache`, `user_sessions` to `user_data`, `features:` to `flags:`, `persona_id` to `name` with `persona_name` deleted, `show_persona_badge` to `show_app_features_badge`, `prefer_discovery` to `data_lookup`); the launcher as a later small issue; an `app_features_override:` block in the deployment file instead of the one-off `data_ingestion_enabled`; "agent role" for the two AI agent files. Open point 5 (IRIDA) is issue evezeyl/SPARMVET_VIZ#28.
- Unused or unfinished keys become tasks, not silent deletions: the timed autosave of `user_preferences.qmd` was never built, the saving is event-driven (Apply, leaving Home, assembly), so the key `ghost_save.frequency_minutes` is deleted and the Quarto page corrected (task CONFIG-GHOST-DOC-1); the four `blueprint_agent.*` keys stay, marked "reserved, not implemented" (task CONFIG-AGENT-BACKENDS-1); dead `scripts.*` keys and `get_script_path()` are deleted.
- Stale entries of `.claude/settings.json` are removed (task CONFIG-SETTINGS-CLEAN-1). The history folders `.claude/baselines/` and `.claude/conversations/` are excluded from the audit.
- Design records under `.claude/design/`: live ones are rewritten, history ones get a HISTORICAL banner (the live list is confirmed in the mapping step).

**Gaps found during the review (open, tracked as tasks).**
1. *Recipes location write access.* The deployment guide says the recipes location is read-only for the app, but BLUEPRINT writes component files and branch fragments into it (`blueprint_handlers.py`, around lines 1104 and 1412). The app features and the deployment can therefore be a combination that fails at the first save. Eve's direction (2026-11-07): never overwrite what matters silently. Interim: warn and keep a timestamped backup before overwriting a recipe file. Target design: BLUEPRINT works on a draft copy in the user data location, the manifest validation (issue evezeyl/SPARMVET_VIZ#26) runs on it, and an explicit publish step copies it into the recipes location when it is good. The recipes location can then stay read-only for production and static deployments (CONFIG-RECIPES-WRITE-1).
2. *Application resources are found relative to the working directory.* The app features folder, `config/ui/theme.css`, the sidebars and the development fallback are all read as relative paths (`bootloader.py`, `ui.py`), so a container or an installed copy started from another folder fails. They belong to the code, not to the operator's data, and should be located from the code root, with an explicit setting only if a deployment needs another folder (CONFIG-APP-RESOURCES-1). Built 2026-12-30: `app_file` in `app/src/bootloader.py`; a missing file is said at the start.
3. *Branding is read from the app features file, but belongs to the deployment.* The base stylesheet `config/ui/theme.css` is always loaded and a second stylesheet is layered on top when `theme_css` names another file (`ui.py` lines 18 to 25), which is the intended "default plus optional override" for sites that need their own banner. But `theme_css` and the banner (`get_ui_banner()`, `logo_url`) are read from the app features file, so a static site that needs its own banner would need a copy of a features file; ADR-055 says the deployment overrides it, which the code does not do. Decision (Eve, 2026-11-07): a `branding:` block in the deployment file (`theme_css`, banner title, `logo_url`); the default stylesheet always loads from the code root and the deployment stylesheet only has to hold the differences; the old keys in an app features file stop the app at startup with the migration message. Part of the behaviour phase of the rename (CONFIG-BRANDING-1). The characterization tests of phase 0 already run with the repository as working directory.

**Implementation notes (2026-11-07).**
- Deployment values: `data_lookup` is `data_analysis_recipe_paths` (default) or `by_dataset_id`; `default_data_analysis_recipe` holds the recipe **name** (file name without `.yaml`), not a path; the unused connector method for the default recipe path was removed.
- Names of the old meanings of "recipe": `steps` (the `recipe:` key, `steps_tier1`), `audit_steps` (T3: `t3_audit_steps_by_plot`, `AuditStep`), `example` (gallery: `data_analysis_recipe.yaml`, `example_meta.md`, `example_data.tsv`), `IdTransformation` (libs/id_reconciliation). A name shared between files has one meaning in all of them.
- Old names fail loudly: `app/modules/renamed_keys.py` (launch variables, deployment keys, locations, app features keys, session keys), `libs/utils/src/utils/legacy_keys.py` (recipe file keys, gallery file names). `assets/scripts/migrate_config_vocabulary.py` converts recipes, saved sessions and gallery bundles (dry run by default).
- Two demo deployments (`config/deployment/demo/`) carry the banner and stylesheet the two demo app features used to hold.
- Kept on purpose, with a phrase in the audit: the vendored assets list (`VENDOR_MANIFEST.md`), Posit Connect's `manifest.json`, `AMR_Profile_Joint` and other biology words.
- Not done here (own tasks): the launcher (open point 2), CONFIG-RECIPES-WRITE-1, CONFIG-APP-RESOURCES-1 (built 2026-12-30), CONFIG-CACHE-LOCATION-1, CONFIG-AGENT-BACKENDS-1, CONFIG-IRIDA-CHECK-1.



### ADR-091 follow-up: the word "project" (2026-11-07, issue evezeyl/SPARMVET_VIZ#29)

"Project" was the generic word that replaced "species" (Terminology, ADR-003/ADR-029b). Today it was a second name for the data analysis recipe, and IRIDA and Galaxy have their own project, so it is retired for the recipe.

1. `project_id` and related names become `data_analysis_recipe_id`; the text says "data analysis recipe" or "recipe id" where the identifier is meant.
2. The sidebar panel `project_info` (it showed only the deployment name) becomes `data_analysis_recipe_info` ("Info"). It shows the `info:` mapping of the open recipe as written: any keys, nested mappings indented, no fixed field list. `info:` is outside the cache keys.
3. The top-level recipe key `type:` (species, project, pipeline, audit) was read by no code and is removed; `legacy_keys.py` refuses it and the migration script drops it.
4. "Project palette" becomes "Deployment palette"; the app features name `project-independent` becomes `standalone`.
5. Kept: IRIDA's project (`irida.project_id`), `pyproject`, `project_root`, "this project" for the repository.
6. Old names are refused with a "renamed to" message (`renamed_keys.py`); the old-words audit counts "project". Mapping: `.claude/tasks/outdated/project_word_mapping.md`.

Lesson: a panel renderer that reads `active_cfg()` re-renders the whole sidebar (shell stability pattern, ADR-045 R4): the Info content is its own output slot.

## ADR-092: One flag for the Blueprint Architect, one identifier for a data analysis recipe (2026-11-07)

**Status:** ACCEPTED (Eve, 2026-11-07), implemented on branch `rename/config-vocabulary`. Drafts: `issue-drafts/one-flag-for-the-blueprint-architect.md`, `issue-drafts/one-identifier-per-data-analysis-recipe.md`.

**Context 1 (flags).** Three flags covered the same Blueprint Architect: `developer_mode_enabled`, `wrangle_studio_enabled` (the tab) and `blueprint_enabled` (the panels and handlers). In seven of the eight shipped app features they were equal. In `standalone` the tab was off while the panels were on, so the Blueprint Architect was set up and unreachable. `developer_mode_enabled` was read by nothing except the creation of the `WrangleStudio` state object, and `standalone` and `pipeline-exploration-advanced` (Pipeline Audit on, developer mode off) opened a blank page, because the audit panel reads that object (found 2026-11-07; the old code behaved the same).

**Decision 1.**
1. `blueprint_enabled` alone controls the Blueprint Architect: the tab, the panels, the handlers and the Blueprint state. `test_lab_enabled` controls the Test Lab, `t3_sandbox_enabled` the audit panel.
2. `WrangleStudio` (the state object) exists when `blueprint_enabled` or `t3_sandbox_enabled` is on.
3. `developer_mode_enabled` and `wrangle_studio_enabled` are retired. An app features file that still carries them stops the app with a message that names the replacement (`renamed_keys.RETIRED_FLAG_KEYS`, ADR-077: no silent alias).
4. `standalone` now has the Blueprint Architect tab (its `blueprint_enabled` was already true).
5. Tests: `test_every_app_features_starts.py` starts every shipped app features (and opens the Blueprint tab where the flag is on); `test_flag_matrix_doc.py` keeps the flag table in the rules equal to the files.

**Context 2 (identifier).** The file name is the identifier of a data analysis recipe everywhere (selector, cache keys, sessions, export, `data_analysis_recipe_id`). The `id:` key inside the file was read only for the audit panel header and differed from the file name in two shipped recipes (and in all templates). Two identifiers for one thing.

**Decision 2.** The `id:` key stays (it marks the root of a recipe, `rules_test_lab.md` §3a) and must equal the file name. `validate_data_analysis_recipe` reports a difference with a tip; a test checks every shipped recipe and template; the shipped ones are corrected (`1_test_data_ST22_dummy`, `figshare_integration`, `audit`, `e_coli`, `simple_template`, `universal_template`, `complex_template`). The include folder of `complex_template` is renamed to match the file (basename mirroring).

**Not done (tracked in tasks.md):** the Blueprint selector still lists file paths instead of ids (CONFIG-BLUEPRINT-ID-DISPLAY-1); `complex_template` lacks `analysis_groups:` and does not load; the templates are not covered by a load test.

## ADR-093: Remove Gallery's T3 clone — GALLERY is a static reference browser, no interactive handoff to any other space (2026-11-08)

**Status:** ACCEPTED and IMPLEMENTED (Eve, 2026-11-08).

**Context.** GALLERY had one interactive feature (`handle_gallery_clone`, the "Clone to Sandbox"
button, `app/handlers/gallery_handlers.py`): it sent the active example's whole `wrangling` block
into HOME's T3 as a `developer_raw_yaml` audit node. Investigating a doc discrepancy about it
(`.claude/tasks/uml_findings.md` F-22, then F-23) surfaced two problems with the feature itself,
not just its documentation:

1. Two rule files disagreed about T3's own scope — `rules_ui_dashboard.md §1` named four node
   types (filters, exclusions, column visibility, aesthetic overrides); `ui_implementation_contract.md
   §12a` named five, `developer_raw_yaml` being the fifth, built for BLUEPRINT's own YAML-escape-hatch
   save path. Gallery's clone only fit the five-type contract, not the four-type summary.
2. Eve's clarification settled which was right: **T3 is audited modifications a HOME user makes to
   their own running analysis** — never a place to import recipe content from anywhere. BLUEPRINT has
   no T3 and no audit stack at all; it is the IDE for building T1/T2 recipes. Gallery pushing a whole
   example into T3 was recipe-authoring wearing a T3 costume — one level deeper than what ADR-082 §4
   ("BLUEPRINT never authors T3 — T3 is HOME-only") already said, extended here to "no recipe-building
   content in T3, regardless of source." (superseded 2026-11-15, see the note at ADR-100: Blueprint may author the plot entry's tier 3; the Gallery rule of this ADR is not changed by it)

Eve also declined the alternative of building a real Gallery→BLUEPRINT handoff: GALLERY now serves
purely as inspiration and a demonstration of what the app can plot; a builder who wants to reuse a
recipe fragment copies the YAML by hand, same as any other file-based handoff
(`.claude/design/developer_workflow.md §7`). This keeps the user spaces independent with no special
case to maintain.

**Decision.**
1. `handle_gallery_clone` and its `btn_clone_gallery` button are removed (`gallery_handlers.py`,
   `gallery_viewer.py`). GALLERY has zero interactive handoff into any other space.
2. `rules_ui_dashboard.md §5`'s Gallery Isolation Boundary carve-out ("The ONLY permitted interactive
   functionality is the transplantation...into the Tier 3 active sandbox") is deleted — GALLERY is now
   unconditionally the static reference browser the rest of that rule already said it must be.
3. `ui_implementation_contract.md §12e` ("Gallery → T3 Transplant Rules") is marked REMOVED.
4. `.claude/design/spaces/GALLERY.md`'s Non-Goals, Key Design Constraints, Current State and Open
   Questions sections are corrected to match (no transplant, no BLUEPRINT handoff, inspiration only).
5. `t3_sandbox_enabled`'s "Gallery 'Send to T3' button" control (ADR-052/053-era flag definition,
   this log, 2026-04/05) no longer applies — the flag's other three controls (T3 tier visibility, right
   sidebar audit panel, T3 export data) are unchanged.
6. `developer_workflow.md §7` reverts to its general rule with no exception: every cross-space
   handoff is file-based.

**Consequences.** F-22 and F-23 (`uml_findings.md`) are closed by removal rather than by picking one of
the open options. `rules_test_lab.md`-style module independence now also holds for GALLERY↔HOME and
GALLERY↔BLUEPRINT: no space writes into another space's state at runtime, ever. If a future need for
machine-assisted "start a new recipe from this gallery example" emerges, it is a new BLUEPRINT feature
(e.g. an import-from-YAML entry point alongside `btn_bp_new_data_analysis_recipe`), decided and
designed on its own — not a revival of the T3 clone.

## ADR-094: HOME gates automatically on load (structure + data contract); BLUEPRINT stays manual; runtime failures get a real surface, not a traceback (2026-11-08)

> **Superseded by ADR-107 on the HOME gate (2026-11-29, ledger D-0760 to D-0768).** No longer true: point 1 (the data check at start removes a recipe from the list; the data is checked when the user chooses the recipe, and a wrong FILE is refused, not the recipe), point 2 for data problems (only a recipe with a bug is shown under the selector), point 5 (a named default with a bug: HOME opens on the empty choice and shows its error, no fall-through), and the first consequence below ("available" now means "passed the structure check"). Still true: the structure check at start, points 3 and 4 (the contact), 7 (pre-release testing) and 8 (the ADR-079 wiring). The text below is kept as history; read ADR-107 for the rule.

> **Partly stale (2026-11-14, ADR-SYNC-1):** the gate's checks are now the one checker `check_recipe` of `libs/utils` (ADR-100 point 3, DEC03, 2026-11-13); "data vs declared contract" no longer includes `output_fields` (DEC23). The gate itself stays.

**Status:** SUPERSEDED by ADR-107 (2026-11-29) on the HOME gate (points 1, 2 for data problems, 5); points 3, 4, 7, 8 stand. Was: ACCEPTED and IMPLEMENTED (Eve, 2026-11-08). Authority: @dasharch, decided with @evezeyl.
**Completes:** ADR-087 ("Data analysis recipe errors raise an exception; the app reports and skips, it never exits") — extends its scope from structural load errors to include the data-vs-contract check, and implements what ADR-087 left as "NOT YET IMPLEMENTED". **Begins wiring:** ADR-079 (Runtime Error Discipline) — the renderer side was already fully built and unit-tested; this ADR starts the catch/dispatch side, for the path HOME needs most.

**Context.** Eve: *"Home is the production place — I have a recipe and some data and I want to view and eventually do some refinement. Blueprint is the IDE to create new recipes."* The two spaces need opposite failure behaviour, not the same one tuned differently:

- **BLUEPRINT** — errors are the expected, normal state while building. The existing "Validate" action (BP-VALIDATE-1 / VALIDATE-UI-1, this log, 2026-11-08) is manual and advisory: press it, see what's wrong, fix it, press it again. This is unchanged by this ADR.
- **HOME** — *"we want a system to safeguard the quality of the science behind the app: we want to avoid that a problem with data or recipe go through silently and that the results are not what they ought to be."* A HOME user runs an already-built recipe; they did not write it and may not be able to fix it. The check must be automatic, not a button they have to remember to press, and a failure must never mean "the app crashed" or "the plot rendered anyway, silently wrong."

A real gap made this concrete, not hypothetical: *"the user might not be able to fix it in blueprint because it might not have the possibility (e.g. deployment without blueprint)."* `pipeline-static` and `pipeline-exploration-simple` app features have `blueprint_enabled: false` — a HOME user there has no BLUEPRINT to be pointed at. The rejection message needs someone to contact instead, and until this ADR no deployment had anywhere to declare one.

**Decision.**

1. **[SUPERSEDED by ADR-107 points 1 and 2, 2026-11-29: only the structure check runs at start; the data is checked when the user chooses the recipe and never removes it from the list.]** **HOME's load gate runs automatically, once per recipe, at app startup.** `Bootloader` (the module-level singleton, created once per app process, not per session) runs both `validate_data_analysis_recipe()` (structure) and `validate_data_analysis_recipe_data()` (data vs. declared contract — the same two functions VALIDATE-UI-1 wired into BLUEPRINT's button, same module) against every discovered data analysis recipe. A recipe that fails either check is excluded from `bootloader.available_data_analysis_recipes` — it can never be selected, never becomes the default, never reaches `ConfigManager` through the normal HOME path. It is recorded in a new `bootloader.rejected_data_analysis_recipes` dict (per name: the problem list, the resolved contact) instead.
2. **[For data problems SUPERSEDED by ADR-107 points 3 and 4: a missing file waits and is named, a wrong file is refused as a file; only a recipe with a bug is shown under the selector.]** **Never crashes, never silent.** Excluding a recipe is not an error the app reports and halts on — the app keeps running on whatever recipes did pass. HOME's "Data analysis recipe Choice" panel (`home_theater.py`) shows rejected recipes beneath the selector: name, the first two problems, and who to contact. A recipe that fails is simply not an option, with a visible reason — never a silent wrong plot, never a crash.
3. **Contact resolution, two tiers, no fabrication.** `resolve_contact(info, deployment_contact)` (`data_analysis_recipe_validator.py`): the failing recipe's own `info.contact` first, else the deployment's new `branding.contact` field, else nothing shown (never an invented placeholder). `info.contact` already existed as an unenforced convention (`data_analysis_recipe_info.py`, demonstrated in a test since before this ADR); `branding.contact` is new (`config/deployment/templates/deployment_template.yaml`, documented as "strongly recommended for any deployment that hides the recipe selector" — exactly Eve's static-deployment case).
4. **Reading the contact must survive a badly broken recipe.** `read_data_analysis_recipe_header(path)` reads just `id:`/`info:` via a bare `yaml.safe_load` — no `ConfigManager`, no `!include` resolution, no engine involvement — so a recipe whose `data_schemas:`/`wrangling:` is malformed still shows who to contact. Only a YAML syntax error bad enough to break the whole file falls back to the deployment contact alone.
5. **[The visible-selector half SUPERSEDED by ADR-107 point 8, D-0767: HOME opens on the empty choice and shows the error of the named recipe; no fall-through. The hidden-selector half stands.]** **The operator-named default gets the same gate, with sharper error text, not a bypass.** If `default_data_analysis_recipe` / `SPARMVET_DATA_ANALYSIS_RECIPE` names a recipe that exists on disk but fails the gate: with the selector visible, HOME falls through to the first recipe that *does* pass (the user can pick differently) — it never silently opens the broken one. With the selector hidden (the exact case with no escape hatch), this is still fatal at startup, same severity as today's "name not found", but the message now says *what failed and who to contact* instead of suggesting a spelling mistake — because it is not one.
6. **Scope boundary, stated plainly:** if literally every discovered recipe fails the gate, the app still raises at the point a recipe is needed (`get_default_data_analysis_recipe()`, unchanged exception type, improved message) rather than a new graceful empty-state screen. Building that empty state is a real, separate, larger piece of work (`home_theater.py` has no empty-state rendering path today, for this or for the pre-existing "zero recipes exist on disk at all" case) — out of scope here. The common case (some recipes valid, some not) is what this ADR makes safe; the degenerate all-fail case is unchanged from before, not worse.

   **Closed (issue #38, 2026-11-09):** `get_default_data_analysis_recipe()` itself no longer raises
   since D2 (2026-11-29, D-0741): it returns None when no recipe is chosen (visible selector and
   none named) or none passed the gate, and HOME then shows a plain "No data analysis recipe is
   chosen yet" line (or the "No data analysis recipes yet" message when none passed). At the time
   of issue #38 it raised `FileNotFoundError`, and the session-startup path was made safe: the two
   places that ran it eagerly, outside any
   `@render`/`@reactive` error boundary — `home_theater.py`'s eager `reactive.Value(...)` at
   session init, and the always-on `_sync_session_provenance` effect — now use it. `active_cfg()`
   (`app/src/server.py`), read by every handler that touches the active recipe, now returns an
   empty stand-in (`SimpleNamespace(raw_config={})`) instead of raising when there is no usable
   recipe and no explicit selection, which fixes every one of its ~15 call sites in one place
   (all of them only ever read `.raw_config`). `dynamic_tabs()`'s Home branch checks the new
   `bootloader.has_usable_data_analysis_recipe` and renders a short "No data analysis recipes
   yet" message naming Blueprint/Test Lab (whichever this deployment actually enables) instead
   of reaching the assembly `try/except` at all. BLUEPRINT, Test Lab, and Gallery's own nav and
   sidebars were already recipe-independent by construction (confirmed by reading
   `wrangle_studio.render_ui()`/`build_sidebar_ui()`) — no change needed there, consistent with
   point 2 of the "What should happen" framing in the issue (they are where recipes are
   authored). Rescan cadence (the issue's other open question): documented, not changed — the
   `bootloader` singleton still scans once per process at `__init__` time
   (`_discover_data_analysis_recipes`, comment added); picking up a newly added or fixed recipe
   needs a restart, same as any other app features/deployment change today. A few remaining raw
   `get_default_data_analysis_recipe()` call sites stay as they were: they are either reachable
   only via a user-initiated event (`@reactive.event`, e.g. the Data Import "Apply" button) or
   only from plot-id-specific handlers that are never registered when zero recipes exist
   (`_collect_all_group_plot_ids` returns `[]`) — a real gap only if a feature built for
   "a recipe is open" is used with none open, a materially smaller and different problem than
   "the app won't start."
7. **Pre-release testing is a separate, earlier line of defense, not replaced by this gate.** Eve: a static deployment should ideally catch a bad recipe during deployment testing, before it ever reaches a user. This ADR's gate is the second line — for drift after release (a data file changes shape on disk, a recipe is hand-edited on the server). Neither replaces the other.
8. **ADR-079 wiring begins, scoped to the path HOME needs most.** The renderer side (`libs/utils/src/utils/pipeline_error.py`, `app/src/render/pipeline_error_renderers.py`, `dispatch_pipeline_error()`) was already complete and unit-tested; `PipelineError` was already raised at all 7 production sites; nothing caught it anywhere. This ADR wires the catch point for data materialization (`DataOrchestrator`, the path a recipe that passed the load gate still goes through to actually run) using the `notification` surface. The remaining five retrofit targets (`viz_factory` render failures, T3 Apply, Blueprint inline, Data Import panel, plus the full audit-trail/export/ghost-format capture of ADR-079 Phase 3) are **not** done here — tracked as `PIPELINE-ERROR-WIRE-2` (`tasks.md`), not silently dropped.

**Consequences.**
- `bootloader.__init__` now does real work (two validation passes per recipe) once per app process — measured 2026-11-08: 6 shipped recipes, ≈0.76 s total including Python import time. Acceptable as a one-time startup cost; would need revisiting for a deployment shipping dozens of large recipes.
- **[SUPERSEDED by ADR-107: "available" now means "found at start and passed the STRUCTURE check".]** `bootloader.available_data_analysis_recipes` changes meaning: "exists on disk" becomes "exists on disk **and** passed the load gate". Anything that iterated it assuming the former (none found at audit time) would need updating.
- `rules_data_analysis_recipe_structure.md §11`'s "Implementation status: target behaviour" banner is corrected — the data-vs-contract half and the HOME-side gate are implemented; the full graceful-degradation promise of ADR-087 (catch *any* `ConfigManager` exit, anywhere, including inside BLUEPRINT's own load path) is **not** fully implemented by this ADR — only the HOME discovery-time gate is. `ConfigManager` itself still calls `exit_if_errors`; BLUEPRINT's own recipe-load path is untouched (correct, per the BLUEPRINT-is-permissive principle above).
- `info.contact` goes from an undocumented convention to a documented, recommended field (`rules_data_analysis_recipe_structure.md §11`).

**Files touched:** `app/src/bootloader.py` (`_validate_data_analysis_recipes`, `get_contact`, `_resolve_default_data_analysis_recipe`, `get_default_data_analysis_recipe`), `app/modules/data_analysis_recipe_validator.py` (`read_data_analysis_recipe_header`, `resolve_contact`), `app/handlers/home_theater.py` (`_render_data_analysis_recipe_choice`), `app/modules/orchestrator.py` (ADR-079 catch point), `config/deployment/templates/deployment_template.yaml`, `config/deployment/local/local.yaml`, `config/deployment/demo/demo-vetinst.yaml`, `.claude/rules/rules_data_analysis_recipe_structure.md §11`, `docs/UML/data_contract_and_failures.md`, `docs/UML/quality_goals.md`.

## ADR-095: `PipelineError` survives the raise — `SPARMVET_Error` carries the original instance instead of discarding it (2026-11-08)

**Status:** ACCEPTED and IMPLEMENTED (Eve, 2026-11-08: "if it is built then it should be wired").
**Found while completing:** `PIPELINE-ERROR-WIRE-2` (ADR-094). **Corrects an unstated assumption in:** ADR-079.

**Context.** Finishing `PIPELINE-ERROR-WIRE-2`'s remaining three targets (VizFactory beyond the
one wired path, T3 Apply, Data Import) surfaced something more fundamental than a missing catch
point. Every one of the 24 `PipelineError(...)` construction sites across the 4 library files
(`ingestor.py` ×4, `data_assembler.py` ×7, `data_wrangler.py` ×5, `viz_factory.py` ×8) follows the
identical pattern:

```python
pe = PipelineError(component=..., problem=..., fix=..., who=..., ...)
print(pe.format())
raise TransformationError(pe.problem, tip=pe.fix)   # <- the rich pe is discarded here
```

A full `PipelineError` is built, printed to the server console, and then thrown away in favour of
a plain `SPARMVET_Error` subclass (`IngestionError`/`TransformationError`/`VisualizationError`)
carrying only `message`+`tip`. ADR-079's own migration section anticipated this exact problem —
"New `to_pipeline_error()` adapter is opt-in; library code can keep raising the existing
exceptions" — but that adapter was never built anywhere (`grep -rn "to_pipeline_error" libs/ app/`
returns nothing). The practical consequence: `home_theater.py`'s `isinstance(e, PipelineError)`
check, added earlier today while wiring the HOME data-materialization catch point, could **never
actually be true** for a real library failure — the exception reaching that `except` block is
always `TransformationError`/`IngestionError`/`VisualizationError`, never a bare `PipelineError`.
The fix built on a false premise about what the library layer actually raises.

**Decision.**
1. **`SPARMVET_Error.__init__` gains an optional `pipeline_error: PipelineError | None = None`
   kwarg** (`libs/utils/src/utils/errors.py`), stored as `self.pipeline_error`. Every subclass
   (`IngestionError`, `TransformationError`, `VisualizationError`, `DataAnalysisRecipeError`)
   forwards it. **No breaking change**: the kwarg is optional, every existing call site that
   doesn't pass it keeps working exactly as before, `self.message`/`self.tip`/`self.context` are
   unchanged.
2. **Not the ADR-079 adapter-method design — a carried instance instead.** `to_pipeline_error()`
   as originally specified would reconstruct a `PipelineError` from `message`+`tip`+`context`
   alone, which loses `who`, `category`, `evidence`, and `severity` — information the raise site
   already computed once and would otherwise be rebuilt worse. Carrying the original `pe` object
   directly is strictly more information, for the same one-line change at each raise site.
3. **All 24 raise sites updated**: `raise TransformationError(pe.problem, tip=pe.fix)` becomes
   `raise TransformationError(pe.problem, tip=pe.fix, pipeline_error=pe)` (mechanical, bulk-applied,
   verified by diff count matching the construction count per file).
4. **New shared helper `capture_entry(exc, fallback_component, fallback_location) -> dict`**
   (`libs/utils/src/utils/pipeline_error.py`): `getattr(exc, "pipeline_error", None)` — if present,
   `pe.with_timestamp().to_audit_row()` (the real fields); otherwise a minimal fallback entry from
   the exception's own string, same shape either way. Replaces the hand-rolled
   `isinstance(e, PipelineError)` check (which could never fire) and the duplicated
   construct-a-dict code that existed at each catch point.
5. **Every catch point updated to use it**: `home_theater.py`'s two `_group_plot_handler` blocks
   (data materialization + VizFactory render) and the previously-unwired `_cmp_baseline_handler`
   (Comparison Mode's T2 reference plot — same two failure points, found to have the data-
   materialization capture missing entirely and the render capture still using the old
   hand-rolled dict). `audit_stack.py`'s `processing_issues_ui` now shows `fix`/`who` when present,
   not just `component`/`problem`. `export_handlers.py`'s per-plot export error stub
   (`{p_id}_ERROR.txt`) now includes the fix text when the caught exception carries a
   `PipelineError` — a file nobody can ask a follow-up question about needs the guidance in the
   file itself.
6. **T3 Apply's two existing-but-silent `PipelineError` constructions, found along the way, also
   fixed:** the gatekeeper-blocked notification (`handle_apply()`) showed only "N node(s) require
   a reason" — the `pe.fix` text ("Fill in the Reason text field...") was built, printed, and
   discarded exactly like the library pattern above; now included in the toast and
   `notification_log`. **Caveat, stated plainly:** this path is effectively unreachable through
   normal browser interaction today — `btn_apply` renders with the real HTML `disabled` attribute
   while blocked (`audit_stack.py` `btn_apply_ui`), so a user cannot click it into firing this
   branch. Fixed anyway as defensive depth (dev tools, a race between render and click), not
   because it closes a reachable gap. `_write_t3_ghost()` (session ghost save failure — T3 state
   silently not surviving a page refresh) previously printed to console only and returned nothing;
   now returns a warning string the caller shows via `_notify()`. This one **is** reachable (a
   read-only or missing session directory at the wrong moment).
7. **Not done, scoped out deliberately:** the "warning" (non-raising) `PipelineError` constructions
   in `ingestor.py` and `viz_factory.py` (4 sites total — e.g. ingestion's documented "Silent Skip
   Warning", `rules_agent_role_bioscientist.md §3-A`) print to console and nothing else, same as
   before. These don't raise, so there's no exception to carry a `pipeline_error` through — fixing
   them needs a different mechanism (a return value or collected-warnings list from
   `DataIngestor.ingest()`/`VizFactory.render()`), a distinct, smaller piece of work, not a mechanical
   extension of this fix. Tracked as `PIPELINE-WARNING-SURFACE-1`.

**Consequences.**
- `PIPELINE-ERROR-WIRE-2`'s three remaining targets are now closed: VizFactory (both call sites in
  `home_theater.py` now wired, the second one — `_cmp_baseline_handler` — was the literal "beyond
  the one existing catch point" gap), T3 Apply, Data Import. The originally-scoped "Data Import
  panel (`ingestion_handlers.py`)" target turned out to be based on an imprecise premise: real
  `IngestionError` failures from `DataIngestor.ingest()` already flow through
  `DataOrchestrator.prepare_ingredient()` → `materialize_tier1`, the same path the HOME
  data-materialization catch point already covers — there was no separate unwired catch point in
  `ingestion_handlers.py` to wire. `data_import_handlers.py`'s own per-file upload-assignment flow
  (a different, already-reasonable mechanism, generic exceptions with `.tip` shown inline via the
  existing `import_error_block()`) is a separate concern, not touched here.
- The outstanding items from `PIPELINE-ERROR-WIRE-1`/`-2` are now: reconciling
  `pipeline_error_renderers.py`'s `dispatch_pipeline_error()` with the dict-shape capture pattern
  now used consistently everywhere (a real design choice — are these renderers the intended future,
  or should they be retired in favour of the pattern actually in production use); the full
  audit-trail/ghost-format capture (T3 Ghost's `pipeline_errors:` list) from ADR-079 Phase 3; and
  the new `PIPELINE-WARNING-SURFACE-1` for the 4 non-raising warning sites.
- No change to any existing exception's public shape (`message`, `tip`, `context` unchanged) — a
  caller matching on `except TransformationError` or reading `.tip` today is unaffected.

**Files touched:** `libs/utils/src/utils/errors.py` (the carry-through kwarg),
`libs/utils/src/utils/pipeline_error.py` (`capture_entry()`), `libs/ingestion/src/ingestion/ingestor.py`,
`libs/transformer/src/transformer/data_assembler.py`, `libs/transformer/src/transformer/data_wrangler.py`,
`libs/viz_factory/src/viz_factory/viz_factory.py` (19 raise sites), `app/handlers/home_theater.py`
(3 catch points), `app/handlers/audit_stack.py` (`processing_issues_ui`, `handle_apply`,
`_write_t3_ghost`), `app/handlers/export_handlers.py` (export error stub). Tests:
`libs/utils/tests/test_pipeline_error.py` (carry-through + `capture_entry`, mutation-proven),
`app/tests/test_write_t3_ghost_warning.py` (new, mutation-proven).

## ADR-096: Ship the full Quarto book with the app — one book, one link, built at release time (2026-11-08)

**Status:** IMPLEMENTED (2026-11-08)

**Context:** The `? Help` button (HELP-INLINE-1) shows a short, per-workspace markdown
quick-reference in a modal — useful, but not the full documentation. `docs/` is already a Quarto
**book** (sidebar navigation + full-text search already configured in `docs/_quarto.yml`), built
separately from the app and never shipped with it. A half-built stub for bundling it already
existed in `app/src/main.py`: a `docs_available` flag computed by checking whether `docs/_site`
exists, with a comment describing the intended mechanism — but never wired to anything. Found
while planning this with Eve (2026-11-08):

- The flag was computed but never read anywhere — `static_assets=_www` in `App(...)` never
  conditionally added a second mount, and the help modal never checked the flag or showed a link.
- **Path mismatch**: `docs/_quarto.yml`'s `project.output-dir` was `../_book` (repo-root `_book/`),
  but `main.py` checked for `docs/_site/` — these never pointed at the same place, so the flag
  would always resolve `False` even after a real `quarto render docs/`.
- The stub's own comment cited "ADR-061" as the governing decision. ADR-061 is about Gallery
  Theater collapsible panes — unrelated. A dangling citation, the same bug class as F-21
  (`ADR-037`) and F-25 (34 mis-headed ADRs) found earlier this session: a citation with nothing
  real behind it. This ADR is that missing decision, written for real this time.

**Decision:**

1. **One book, not deep-linked pages.** The "Full Documentation" link always opens the book's
   root (`index.html`), in a new tab. Simpler than tracking a per-workspace → doc-page mapping,
   and Quarto's own sidebar + search (already configured) get the user to the right chapter from
   there — building a second navigation layer on top would duplicate what the book already does.
2. **Two buttons, not one modal with two tabs.** `? Help` (left, existing) stays the short
   per-workspace quick reference. A second button/link, shown only when `docs_available` is
   `True`, opens the book. Kept as two separate, independently-gated affordances rather than
   merging them — the short help has zero build dependency and must keep working even when the
   book hasn't been rendered for this deployment; conflating them would make the quick reference's
   availability depend on a Quarto build existing, which defeats its purpose as the always-there
   fallback.
3. **Built at release time, not at runtime.** `quarto render docs/` runs as a build/release step
   (Docker image build, or a pre-deploy script — folds into the already-pending `DOCKER-RELEASE-1`
   task), not inside the running app. Each shipped version carries the docs snapshot that matches
   its own code, the way the walking-skeleton's other build artifacts work. A deployment that
   skips the render simply doesn't show the link (`docs_available = False`) — fails closed, not
   with a broken link.
4. **Fix the path mismatch by changing the Quarto output, not the app's check.** `output-dir` in
   `docs/_quarto.yml` changes to `_site` (so Quarto writes to `docs/_site/`, inside the project,
   next to the source) rather than changing `main.py`'s check to match `../_book`. Keeps the built
   output inside the same project subtree it documents, consistent with how `docs/_site/` was
   already the name the stub's own comment used — the comment was right, the config just never
   matched it.

**Consequences:**

- `app = App(app_ui, server, static_assets={...})` becomes a dict mount: `_www` at `/`, and
  `docs/_site` at `/docs` only when `docs_available` is `True` — Shiny's `static_assets` already
  accepts a `Mapping[str, Path]`, so this needed no new serving infrastructure, only using what
  was already imported.
- `check_doc_links.py`'s ignore list already excludes `_book/`; add `docs/_site/` to it too, so the
  rendered HTML output is never scanned as if it were source markdown.
- Does not touch the short-help content staleness (separate, already logged — `home.md` still
  describes the pre-ADR-086 tier toggle, `gallery.md` still describes the ADR-093-removed Gallery→
  Blueprint clone). That is a content fix, independent of this plumbing.
- `DOCKER-RELEASE-1` gains a concrete sub-step: run `quarto render docs/` as part of the image
  build, before the app starts.

**Files touched:** `app/src/main.py` (dict `static_assets`), `docs/_quarto.yml` (`output-dir`),
`app/handlers/home_theater.py` (the second link, `sidebar_nav_ui`), `assets/scripts/check_doc_links.py`
(ignore list).

## ADR-097: Reproducible export & import — two export modes, T3 reaches the engine only through a forked copy, verification warns rather than blocks (2026-11-09)

> **Superseded by ADR-108 (2026-12-13, ledger D-1292, D-1296, D-1298, D-1315) on the export and the import.** No longer true: decision 1 (two export modes; one whole bundle, D-1315), decision 4 (the forked copy; no audited or forked recipe file is written, D-1292) and with it decision 5 (it has no object), decision 7 (verification warns; altered or unhashed audit steps are refused, D-1296), decision 3 in part (the import legs only inform), decision 6 in part (the import writes a session, no recipe file; the file-based rule of ADR-093 stays), decision 8 in part (the notification tied to Mode 2), and the status note below where it says the export holds the audit recipe (D-0324, D-0333). Still true: `effective_run.yaml` in every export, the engine leg, the steps hash checked at restore, the documentation advice of decision 8. The text below is kept as history; read ADR-108.

> **Status note (2026-11-20, ledger D-0350):** decision 2 below (for `random_state: random`, the seed actually drawn is remembered per session and per plot) is replaced: the seed is fixed at 0 by default and written; HOME draws no seed per session; `random` is refused (D-0056; built, merge 653e70b1). Decision 4 (T3 steps reach the engine through a forked copy of the join's tier 2) is to be replaced: when audit steps have been added, the export holds the audit recipe as the recipe that produced the figures, the original may be added as the baseline, and an audit record with the hash of the audit recipe goes with it (D-0324, D-0333; DECIDED, not built). The old name `decision_hash` is retired with the bundle texts when the export of an audit is built (D-0345).

> **To be amended by ADR-099 (not yet built):** the forked-recipe mechanism gains shared late insertion (level 2) and early source insertion (levels 0-1); the importer's verification legs are to be re-specified for audit steps.

**Status:** ACCEPTED, implemented 2026-11-09. Tracked by
[#44](https://github.com/evezeyl/SPARMVET_VIZ/issues/44) (parent) and sub-issues
[#39](https://github.com/evezeyl/SPARMVET_VIZ/issues/39) (4A),
[#45](https://github.com/evezeyl/SPARMVET_VIZ/issues/45) (4B),
[#46](https://github.com/evezeyl/SPARMVET_VIZ/issues/46) (4C),
[#47](https://github.com/evezeyl/SPARMVET_VIZ/issues/47) (4D),
[#48](https://github.com/evezeyl/SPARMVET_VIZ/issues/48) (4E) — all done; related, independent
[#49](https://github.com/evezeyl/SPARMVET_VIZ/issues/49) (reshuffle control — done) and
[#50](https://github.com/evezeyl/SPARMVET_VIZ/issues/50) (Session Management labels — done). Decided
by Eve, with @dasharch. Full discussion, grounding citations, and the audit that checked this
design before anything was built: `.claude/design/reproducible_export_design.md` — this ADR is
the settled summary; that file is the working history and stays more detailed.

**Implementation status (2026-11-09):** REPRO-SEED-1/2, REPRO-PROV-1, and
REPRO-RESTORE-HASH-1 (all of #39/4A) are done. REPRO-TRANSLATOR-1 (#47/4D, decision 4) has
its core — `libs/blueprint_arch/src/blueprint_arch/t3_translator.py` — built, tested (40 unit
tests), and verified live end-to-end against the real engine (`DataOrchestrator`'s actual
`materialize_tier1`/`materialize_tier2`, not a mock): a forked join's materialized Tier 2
output was confirmed byte-identical to manually filtering the original join's Tier 1 the same
way, using the real shipped `2_test_data_ST22_dummy` recipe and data. Two things found while
building it, not assumed in the original design:

1. **A real engine-coverage gap**, not approximated — the registered wrangling actions only
   cover `eq`, inclusive `ge`/`le`, and `in`. There is no action for `ne`, strict `gt`/`lt`, or
   `not_in`. Filed as [#52](https://github.com/evezeyl/SPARMVET_VIZ/issues/52) rather than
   approximated (e.g. strict `gt` as inclusive `ge` would silently include one extra boundary
   value — a correctness bug, not a translator detail). A plot whose T3 steps use one of these
   ops is reported in `build_mode2_recipe()`'s `skipped` dict, never silently exported as
   falsely "fully reproducible". **Closed 2026-11-09 (ACTIONS-FILTER-GAPS-1):** `filter_ne`,
   `filter_gt`, `filter_lt` and `not_in` actions added following the existing pattern; all
   eight T3 filter ops are now translatable. `_TRANSLATABLE_OPS` extended accordingly.
2. **`ConfigManager` injects a root-level `plots:` key into `raw_config`** as an internal
   convenience mirror of `analysis_groups` (`config_loader.py`'s own comment: "engine detail
   only... for VizFactory"). Confirmed live, not hypothetical: dumping a `raw_config` with this
   key present and reloading it trips `LEGACY-FLAT-PLOTS-1`'s own fatal check. `t3_translator.py`
   strips this key unconditionally so its output is always safe to dump and reload — this
   matters for #45's Mode 2 writer and #48's Import too, not just this translator.

The fork-vs-per-plot-tier3 choice (option B of two, decision 4) remains the implemented
default; option A (a genuine per-plot tier3 recipe concept) is not ruled out as a longer-term
alternative. The marker convention is a structured `_t3_origin` dict key on the forked join
(not a YAML comment) — chosen because it round-trips through plain `yaml.safe_dump`/`safe_load`
and is directly machine-readable on read-back, closing the "we do not read T3" gap more
robustly than a comment would.

**#45 (export mode split) is also done — corrected once already, 2026-11-09, after Eve's
review of the first pass.** First pass kept Mode 1's recipe copy unchanged, reasoning that
changing existing output needed its own go-ahead. Eve corrected this directly: Mode 1 must
never contain the recipe at all (only report/plots/hashes — "the point is for the user to
provide evidence that its the same and where things come from"), and the two modes are
**complements, not alternatives** — minimizing repeats between them, not keeping two near-
identical recipe copies side by side. Settled design, confirmed against a native StarUML
diagram (`docs/UML/app.mdj`, HOME package, `EXP-MODES Export bundle contents by mode`) built
and iterated live with her before any code changed:

- **Mode 1 (Publication)** never includes the recipe or raw data — only `report.qmd` (plots +
  Methods prose), `plots/`, `README.txt`, `t3_steps.yaml` (the human-readable audit record).
- **`effective_run.yaml` is written unconditionally, identical content either way** — not
  scattered hash values restated as prose, the literal shared file both modes carry. This is
  the actual mechanism for Eve's requirement that two *separately* exported bundles (Mode 1
  today, Mode 2 next week) can be proven to correspond: diff the file field by field (not
  eyeball, not one collapsed code — #48's per-leg verify logic is the real comparison tool).
  If recipe/data/T3-steps hashes match but `engine_fingerprint`/`git_commit` differ, that is
  itself the evidence that a software change (e.g. a bug fix) explains a result difference,
  not a problem with the analysis — Eve: "can justify that yeah was a bug of the software for
  a user... not my logic problem but now its fixed."
- **Mode 2 (Reproducibility)** adds the translator's frozen recipe and the actual data files
  (not just hashes — "needs all to be fully reproducible") under
  `data_analysis_recipes_reproducibility/` and `data_reproducibility/`. Never plots or report.
- `git_commit` was already in `effective_run.yaml` since the first pass (REPRO-PROV-1) — Eve's
  "that is why we need also to include the commit id" confirmed the requirement was already
  met, not a new gap.

#48 (Import) still needs this translator and the Mode 2 bundle shape; it has not started.

**Context.** Issue #39 started narrow — "record the random seed and the data files used at
export" — and widened once its own open questions were answered: the data-provenance half was
already mostly built (`data_source_paths`, `decision_hashes`, `data_analysis_recipe_sha256`,
`data_batch_hash`, `git_commit` all already existed in `export_handlers.py`), but two deeper
gaps surfaced. First, export today conflates two different jobs under one button: producing
plots for a paper (with the T3 audit trail's human justification, "why was this row excluded")
and producing something someone else can later reconstruct and verify (which needs the recipe,
the data, and the seed, not just the plots). Second, T3 state — row filters, exclusions, column
drops committed during interactive analysis in HOME — exists only inside a running Shiny
session; the headless engine (`ConfigManager`/`DataAssembler`) has never had a way to replay it
without the app running, so a "reproducibility" export containing only a recipe copy was not
actually reproducible for the T3-adjusted result.

**Decision.**

1. **[Superseded by ADR-108 (D-1315): one bundle, no tick boxes, always whole; plus a separate selection export, D-1316.]** **Two export modes, combinable into one zip.** Mode 1 (Publication — today's export,
   unchanged 3-way scope global/group/plot, T3 content stays human prose in the Methods
   section) and Mode 2 (Reproducibility/reimport — new, `export_scope` forced to `global`,
   carries the full recipe, the data, and a consolidated provenance record). A single export
   action can produce both at once.

2. **Seed-in-effect, per plot, via the existing T3 cascade.** `random_state` is added to the
   `aesthetic_override` data shape (L5 of the plot-config cascade) — reusing the per-plot,
   session-level, already-exported mechanism that `fill_color`/`theme`/`alpha`/etc. already
   use, rather than inventing a parallel one. For the default case (`random_state: random`, no
   pinned override), the seed actually drawn is remembered automatically per session, per plot
   — captured via a `@reactive.Calc` and persisted via a separate, idempotency-guarded
   `@reactive.Effect` (never inside the `@render.plot` itself — Reactive Write Discipline R1,
   `ui_implementation_contract.md §14`), in an ordinary per-session `reactive.Value`, never the
   bootloader's process-wide asset cache. Multiple jittered layers in one plot continue to
   share one seed (unchanged behaviour).
   > **Note (2026-11-14, ADR-SYNC-1):** this point is written for the unpinned case. A seed written in the recipe holds (ADR-104); HOME draws over it today (verified by running, `tmpAI/results.md` section 1, task SEED-HOLDS-1). For the unpinned case, the drawn seed (this point) against the default 0 (ADR-090 point 2) is OPEN, awaiting Eve; the run showed that the recorded seed does not reproduce the exported plot. DECIDED 2026-11-15 (Eve): fixed at 0 by default, HOME draws no seed per session; see the note at the end of ADR-090. Still open: the seed field per jitter step (panel).

3. **[Superseded in part by ADR-108 (D-1296, D-1298, D-1330): the legs no longer only inform; altered or unhashed audit steps are refused at import and restore; the steps hash covers the audit steps plus the Reshuffle seed pins.]** **A consolidated provenance record carries four hash legs, not three.** Recipe (file-set
   hash, already computed), data (content hash per dataset, already computed), engine
   (environment-aware: a containerized run records image name + tag + digest — the digest
   being the only real pin, tags are mutable — a source-clone run records `git_commit` +
   `uv.lock` + Python version; release-based pinning is deferred until the project has a mature
   release process to pin to), and — newly added here — **the T3 steps themselves**
   (`t3_audit_steps_sha256`). This field was specified once in the original design
   (`ui_implementation_contract.md §12f`'s own example front-matter) and never actually wired
   into `export_handlers.py` — confirmed absent by grep, not assumed. The hash is a snapshot,
   recomputed on every save or export, exactly like the existing recipe/data hashes — it never
   freezes T3, which stays fully editable during the live session. The same fourth check
   (T3-steps mismatch) extends to ordinary session restore (`session_handlers.py`), not only
   to Mode 2 import — reopening a saved T3 ghost deserves the same integrity check as the
   recipe-sha/data-batch-hash checks it already gets. Field names in this record should reuse
   RO-Crate's Provenance Run Crate profile vocabulary (`arXiv:2312.07852`, W3C-PROV-aligned)
   where it naturally overlaps — not full adoption, but aligned naming with the source cited
   inline, so a future move to full adoption starts from something traceable.

4. **[Superseded by ADR-108 (D-1292, D-1311): no forked or audited recipe file is written; HOME builds the audited recipe in memory from the session's copy and its saved steps.]** **T3 steps reach the engine only through a forked, export-time copy of the join — never
   through the live, shared recipe.** Tier 2 is shared across every plot using a given join
   (`rules_data_engine.md`'s Bifurcation Point Rule); T3 steps are per-plot. Writing a plot's T3
   steps directly into that join's shared `tier2:` would wrongly affect every other plot
   sharing the branch. The chosen mechanism (option B of two considered in the design doc;
   option A — a genuine new per-plot "tier3" concept taught to `DataAssembler` — stays on the
   table as a longer-term alternative, not ruled out): for each plot carrying T3 steps, fork
   just that one join under a plot-specific id, append the plot's own translated actions to the
   end of the fork's `tier2:` list (after the join's existing tier2 steps — T2-then-T3, exactly
   today's live ordering; when the original tier2 is empty, T2≡T1, the fork's tier2 is just the
   translated actions alone), and repoint only that plot's `target_dataset` at the fork. This
   reuses the Bifurcation Point Rule mechanically — no new engine code, `debug_assembler.py`
   needs no changes. Because T3 nodes can propagate across several plots (sharing one `id` but
   living in each plot's own ordered per-plot list, and potentially spanning different joins),
   **the fork must be keyed by each plot's own fully-resolved, ordered action sequence for a
   given join — never by "which plots received a given node."** Two plots may share one fork
   only when their resulting sequences for the same join turn out byte-identical; that is a
   deduplication step performed *after* independent per-plot computation, never the primary
   grouping. Exact marker convention distinguishing translated-from-T3 steps from native recipe
   steps on read-back is left open, to be decided inside #47.

5. **[No object since ADR-108 superseded decision 4.]** **This never touches BLUEPRINT's own invariant, and is not a new crossing of ADR-093's
   boundary** — worth stating explicitly since an early read of this design mistakenly flagged
   it as one. ADR-082 §4 forbids BLUEPRINT from writing T3; decision 4 above is the opposite
   direction, HOME's own T3 (which HOME legitimately owns) flowing *out* into an export
   artifact, and only into a frozen, export-time copy — never back into the live recipe on
   disk. ADR-093 removed a third, different direction (Gallery content flowing *into* T3). None
   of the three ADRs' forbidden directions is what decision 4 does.

6. **[Superseded in part by ADR-108 (D-1292, D-1298, D-1317): the import reads a session (one reader, either zip) and writes a session only, no recipe file; file-based, as here.]** **Import is file-based only — this is where ADR-093's boundary does apply.** ADR-093: *"every
   cross-space handoff is file-based... no space writes into another space's state at runtime,
   ever."* Import reads a Mode 2 bundle, writes a new recipe file plus a new session under
   `_sessions/`, and the user opens it through the existing selector/restore entry points —
   it never injects parsed bundle content directly into a live `wrangle_studio`/`home_state`
   object. This is a hard rule for #48, not a UX preference.

7. **[Superseded by ADR-108 (D-1296, D-1324): a mismatch or a missing hash of the audit steps is refused at import and at restore; the import is all or nothing.]** **Verification warns, it never blocks.** Both Import (#48) and ordinary session restore
   (#50, decision 3) report each hash leg's match/fail individually and let the user proceed
   regardless — a mismatch is a loud, hard-to-miss warning, matching this project's existing
   non-blocking pattern (the `random_state: random` export warning). Import is a genuinely
   distinct capability from `SessionManager`'s existing `export_session_zip`/`import_session_zip`
   (confirmed by reading `session_manager.py`: those only ever zip ghost metadata and *paths*
   to source files, never the recipe or the data itself) — #48 should state explicitly whether
   it extends that machinery or builds a parallel importer.

8. **[Superseded in part by ADR-108 (D-1315): there is no Mode 2; every bundle holds the data. Where the raw-data warning stands now is open.]** **Sensitive data is a documentation concern, not a code-enforced one.** The app cannot know
   what counts as sensitive in a given dataset. Mode 2 gets one non-blocking in-app
   notification when it will copy real data into a shareable bundle; the user guide gets a new
   section recommending anonymisation before data ever reaches the app, with any
   de-anonymisation key kept outside it entirely.

**Consequences.**
- `export_handlers.py` gains a fourth hash field (`t3_audit_steps_sha256`) and a consolidated
  record structure; `session_handlers.py` gains a third restore-mismatch check; `viz_factory.py`
  / `plot_config_resolver.py` gain `random_state` as a recognised `aesthetic_override` key;
  `home_theater.py` gains the per-session seed-bookkeeping Calc+Effect pair. None of this is
  built yet — this ADR fixes the shape, not the code.
- Left genuinely open, to decide inside the relevant sub-issue, not fixed by this ADR: option A
  vs. B for #47 (join-forking is the current default, not an exclusion of the per-plot-tier3
  alternative); the exact marker convention for translated-vs-native recipe steps (#47); the
  consolidated record's filename and full field list beyond the four hash legs (#39); whether
  Mode 2 copies data into the bundle or references+hashes it, and whether Mode 1 keeps a
  lightweight recipe reference (#45); Import's exact UI placement (#48).
- Supersedes nothing. Clarifies, for the record, that ADR-082 §4 and ADR-093 do not block
  decision 4 above, and that ADR-093 does govern decision 6 — both findings came from an
  explicit audit pass that checked this design against the ADR set before implementation,
  not from the original design discussion.

**Files touched (updated 2026-11-09 as #39/#45–#48 shipped — see `tasks.md`'s REPRO-* entries
for the full per-task detail):** `app/handlers/export_handlers.py` (provenance record,
`effective_run.yaml`, Mode 2 add-on, Import UI); `libs/utils/src/utils/table_keys.py`
(`engine_fingerprint`); `app/handlers/home_theater.py` + `app/src/server.py`
(`last_drawn_seeds` Calc+Effect, REPRO-SEED-2); `libs/blueprint_arch/src/blueprint_arch/t3_translator.py`
(new — T3→recipe-action translator, `build_mode2_recipe`); `app/modules/bundle_importer.py`
(new — Import + four-leg verification); `app/tests/test_bundle_importer.py` (new),
`libs/blueprint_arch/tests/test_t3_translator.py` (new), `app/tests/test_export_download.py`
(Mode 2 + Import coverage); `docs/user_guide/understanding_your_export.qmd` and
`docs/user_guide/reproducible_plots.qmd` (rewritten for the two-mode/`effective_run.yaml`
shape — both had gone stale describing the pre-#45 single-bundle design).


Note 2026-11-15 (Eve): **[Superseded in part by ADR-108 (C7 confirmed by D-1324; D-1292, D-1330): there is no audit recipe file; the Reshuffle seed pins travel in the saves of the audit steps, so the OPEN point below on the exported recipe has no object.]** the seed is fixed at 0 by default; HOME draws no seed per session; every seed that is used is written in the recipe or in the audit recipe; the gallery's jitter is fixed and written in its recipes. OPEN: whether a seed field linked to each jitter step carries the audit pin into the exported recipe (being answered by a panel on branch task/seed-holds). Not built yet.

## ADR-098: Exploration filters preview on every view; only audited steps are permanent (2026-11-11)

> **SUPERSEDED for exploration filters, replacement BUILT (2026-11-20, ledger D-0350):** an exploration filter is built on the table viewed (Source, T1, T2 or T3), changes only that table and never a plot, a stored table or the export, and is removed when the viewed table changes (D-0178, D-0310, D-0311, D-0327; slice B). Point 1 ("plots only on My view") no longer holds; there is no My view (D-0179).

> **Built on dev 2026-11-11. To be amended by ADR-099 (not yet built).** It was first numbered ADR-087 by mistake and renumbered the same day, because ADR-087 is the manifest-errors decision. It describes what the app does today; ADR-099 is the target.
> **Target superseded in part (2026-11-14, ADR-SYNC-1):** point 1 (exploration filters change plots on My view) by ADR-099 point 1 (the table only; the plot is the recipe's plot) and P2; points 7 and 8 (a step belongs to one plot's T3 and is propagated by "this plot / all / all except") by ADR-105 (the user ticks the nodes of the lineage). **Point 4 (a filter on a column absent from the view is skipped) CONTRADICTS ADR-104 ("no silent error", 2026-11-14).** ~~Its replacement is OPEN, awaiting Eve (D1, see ADR-104).~~ **[Corrected 2026-11-14 after review: point 4 no longer holds. A filter that cannot run is never skipped silently; it gives a plain error (ADR-104 point 1). D1 (a value of another type than its column) was decided the same day: the engine stays strict and gives a plain error (ADR-104 point 7).]** Point 9 is settled by ADR-099 (My view is replaced). Points 2, 3, 5, 6 describe today's app.

**Status:** ACCEPTED (2026-11-11, confirmed by @evezeyl). Authority: @dasharch. Issues: evezeyl/SPARMVET_VIZ#56 (behaviour), evezeyl/SPARMVET_VIZ#57 (operator labels).
**Supersedes:** ADR-085 decision 1 and ADR-086 point 4 for **exploration filters** (`applied_filters`). Audit-committed nodes keep the ADR-085 rule.

**Context.** ADR-085 hid exploration filters on Raw and Result: the filter was accepted, listed as applied, and changed nothing (found in HOM-09). A control that shows and does nothing breaks the logic of the tiers. The contract table (`ui_implementation_contract.md` section 4) already said "visual-only filter for inspection" and contradicted ADR-085.

**Decision.**
1. Row filters (and the preview column selector) are a temporary preview. **In the data table** they apply on every view: Raw, Result, My view. **In plots** they apply only on My view (and the right pane of Compare): Raw and Result plots are the recipe's plots (Eve, 2026-11-11). They are applied to a lazy copy at render time, never written to Parquet, never exported (only audited steps are exported).
2. Audit-committed nodes (`filter_row`, `exclusion_row`, `drop_column`) still apply only on My view. "Send to Audit" with a reason is the only way a step becomes permanent: applied to the exported plot and data and recorded in the audit trail. The T1/T2 Parquet files stay cache files keyed by recipe and data hash.
3. Compare: the left pane (Result) never applies preview filters or audit nodes; the right pane is My view (preview filters + audited steps).
4. A filter naming a column absent from the active view (T1 wide, T2 maybe long) is skipped, not an error. **[No longer holds, 2026-11-14: a filter that cannot run gives a plain error, ADR-104 point 1.]** A filter leaving zero rows gives an empty table.
5. The Raw/Result data badge says "N preview filter(s) on, not saved"; the Result plot badge says the filters change the table only and plots change on My view.
7. Scope (Eve, 2026-11-11): a preview filter belongs to a **dataset** (the dataset the plot targets; plots sharing it share the filter); today it is one global list (to change). An audited step belongs to **one plot's T3** (T3 = that plot's T2 + its audited steps, derived, not stored); the scope option (this plot / all / all except) propagates it into every concerned plot, concerned = the column is in that plot's T2 (follows the lineage). T1 and T2 never change.
8. Column drops follow the same logic as filters: preview on Raw/Result/My view is table-only; drop to audit is offered like Send to Audit, with the same scope options, and a warning listing the plots that use the column (issue #59).
9. Still to confirm: My view without audit capability (ADR-085 scratchpad vs "My view only when audit is on"); what Apply of an audit clears. See `.claude/design/outdated/home_filter_scoping_concept.md` and the HOME-FILTER-* / HOME-AUDIT-* diagrams.
6. One operator vocabulary (`OP_WORDS` in `t3_audit_engine.py`): dropdown, staged list and help use the same words; a one-value set reads "column = value".

**Consequences.** Tier-isolation tests flipped; `TestPreviewFiltersOnReferenceViews` guards the behaviour (mutation-tested). Help (`app/src/help/home.md`), user guide, FAQ, contract updated.


## ADR-099: Exploration and audit mode — original and audit data, four levels of audit step, no draft (2026-11-11)

> **Note 2026-11-26 (records pass; ledger D-0652 to D-0657, D-0663): point 2, the position of the mode switch.** "Mode switch at the left of the group-tabs row" is replaced by the toggle "Exploration | Audit" in a row beside the recipe title, with "Table to view" in Exploration only and "Compare with the original" as a switch above the plot area (decided 2026-11-26, to be confirmed as a whole, D-0652; in build: slice 1 on branch `task/strip-toggle-compare`). The single entry that creates an audit step is the step bar next to the preview title (D-0663). Read `.claude/design/home_audit_what_is_true_now.md` first.

> **Status note (2026-11-20, ledger D-0350):** BUILT in part. Slice A: a key per stored table, the plot's T3 reader, the audit copy in memory. Slice B: Exploration with the data choice Source | T1 | T2 | T3 (D-0310 supersedes the "Raw and Result" choice of point 1), Audit mode with Compare, the flag rule of point 8 (fatal, D-0018). Refined on 2026-11-20 by D-0310 to D-0347: filters cleared on a view change (D-0311); old and other-recipe sessions refused (D-0312, D-0317); one undo control "Remove step" (D-0314); the audit log (D-0315); the dialog: all places ticked, table and picture changed, distinct tables with their reach, the lineage walk (D-0316, D-0318, D-0337, D-0346, D-0347); the entity key and the join columns (D-0313); only filters and drops (D-0322); the audit recipe file: folder, comments kept, id counter, `info.audit_of`, `audit_comment`, `audit_steps`, tamper check, audit record (D-0319, D-0320, D-0321, D-0328, D-0329, D-0331, D-0332, D-0333, D-0339, D-0340); places by the engine's plan (D-0325); the build at opening (D-0326, D-0334, D-0335, D-0336, D-0343); exploration never changes a plot (D-0327); the export of an audit (D-0324). NOT BUILT: the audit recipe file and its record, the new dialog and its walk, the opening build, the export of an audit.

> **Status 2026-12-19:** the opening build (`app/modules/opening_build.py`) and the audit log (`app/modules/audit_log.py`) are built, and an export carries the session with its audit steps; no audit recipe file is written (ADR-108, D-1292). `.claude/design/home_audit_what_is_true_now.md` says what is built.

> **[HISTORICAL title words, 2026-11-14: "four levels of audit step" no longer holds. A step is written at T1 or T2 of a table or at T3 of a plot, on the nodes the user ticks (point 12, 2026-11-12, and ADR-105).]**

**Status:** ACCEPTED in principle by @evezeyl (2026-11-11). **Not built.** Items marked [confirm] in
`.claude/design/home_audit_steps.md` section 16 need her OK before the code starts. Authority: @dasharch.
Tracked by evezeyl/SPARMVET_VIZ#60 (parent), #56 (Exploration), #59 (helper and message). Full text:
`.claude/design/home_preview_filters.md` and `.claude/design/home_audit_steps.md`; diagrams HOME-EXPLORATION,
HOME-VIEW-MATRIX, HOME-AUDIT-LINEAGE, HOME-AUDIT-FLOW, HOME-AUDIT-EFFECT, HOME-AUDIT-CACHE, UI-HOME-EXPLORATION,
UI-HOME-AUDIT. Archive tag before the redesign: `archive/home-filters-uml-2026-11-11`.
**Amends:** ADR-098 (what is built today becomes the starting point), ADR-085 (My view), ADR-086 (header choices,
Compare), ADR-049 (propagation dialog), ADR-044 (content of the right panel), ADR-024 (audit stages), ADR-089 (audit
cache), ADR-097 (forked recipe modes, verification legs). **Consistent with:** ADR-082 (T3 is HOME-only; BLUEPRINT
never authors it) (superseded 2026-11-15, see the note at ADR-100), ADR-093 (no recipe content comes from anywhere else; the forked recipe is generated from the
user's own steps). **Not changed:** BLUEPRINT, GALLERY, VizFactory, the original cache, the original T1/T2.

> **Reading guide (2026-11-14, ADR-SYNC-1; Eve's rule: the latest record holds).** This entry was written on 2026-11-11 and extended on 2026-11-12 (points 11 to 16, printed in reverse order until 2026-11-14, now in order 1 to 16; no text removed). Later points and later records supersede some earlier sentences, which stay below with an inline **[HISTORICAL ...]** marker. What holds now:
> - **Where a step goes and how far it reaches:** point 12 and ADR-105 (field, lineage, tick lines, written at T1, T2 or T3). Point 4 (reach selector, levels 0 to 3, "early at the sources") and the title words "four levels of audit step" are HISTORICAL. "No tick boxes" in point 12 is HISTORICAL: the tick lines of the same point hold (`home_audit_steps.md` 5a point 7, "safe mode").
> - **Keys of entities:** declared, never guessed (point 6), but the key is information, not mechanism (point 16(i), ADR-105); the field is `is_entity_id` (first `is_entity_key` in ADR-100, DEC13; renamed `is_entity_id` on 2026-11-23, D-0562, and the old name is refused with the new one).
> - **Node keys:** ADR-101 (series of labelled parts). The formula in point 5 and `hash(previous key, steps)` in point 12 are HISTORICAL.
> - **Source of truth of the audit:** the copy of the recipe with its marked audit steps, plus an event log (ADR-105 point 6, 2026-11-13). "The step list is the source of truth" (point 5) is HISTORICAL.
> - **Missing values:** ADR-103 (2026-11-14). The sentence on missing values in point 12 and "the NA rule (missing values are a visible, selectable value)" in "The software's role" are HISTORICAL; "never silent" holds.
> - **Unknown recipe keys fail** (point 16(i) and ADR-100, DEC02); "unknown keys are warnings" in point 16(g) is HISTORICAL.
> - **Column drops** follow the filter logic at any level (point 16(i); `home_audit_steps.md` 5a point 6); "Drops are not recommended outside plot level" (point 7) is HISTORICAL.
> - **"BLUEPRINT never authors T3"** (header, from ADR-082): OPEN, see ADR-100 (a recipe maker may write any action in the plot entry's tier-3 list, DEC17). (superseded 2026-11-15, see the note at ADR-100)
> - **Point 15, items left open:** the entity noun (AR4, `home_audit_steps.md` 5a point 17), special datasets (AR1) and the action-registry test (AR2) were closed on 2026-11-12 (`home_audit_steps.md` section 16 item 7); the check on the plotted variable was withdrawn (point 16(e)). The rest: `home_audit_steps.md` section 16.
> - **Status:** still not built, except what ADR-098 built.

**Context.** Testing HOM-09 and a review of the filter diagrams found a science problem in the audit as built. An
audited step is a per-plot filter on a column of that plot's T2. A bad sample removed with "all plots" is skipped on
every plot whose data has no such column (for example counts per year or aggregates), and those plots still show
the sample. The user cannot tell which plots changed, and nothing keeps the project consistent. Also: "My view"
mixed three things (a view, a preview and the place where changes are made), the preview filter list was global,
and a filter built on Raw can be wrong on Result (wide vs long, renamed columns, Year 2022.0 vs "2022").

**Decision.**
1. **Exploration (preview) and audit are two different things.** Exploration (Data: Raw (T1) | Result (T2)) is for
   looking: filters and column choices change the **table only**, per view and dataset, are cleared on a view or
   recipe change (reason: a filter is built against one stage's columns, names and types), and are never saved or
   exported. The plot is the recipe's plot. Everything that changes a plot, the data or the export is an audit step.
2. **Audit mode** replaces My view and Compare. It is a mode of HOME (mode switch at the left of the group-tabs
   row), exclusive with Exploration, and gated by the sandbox flag. It reuses the Filters panel (button "Create
   audit step"), the centre plot and table components, and the right Pipeline Audit panel (step list, chain,
   affected list); a dialog replaces the propagation dialog. Compare is an on/off toggle (flag
   `comparison_mode_enabled`, which becomes a child of the sandbox flag). Without the sandbox flag only Exploration
   exists.
3. **No draft.** A step is made in a dialog that shows the chain, the plots and datasets affected, the rows
   before/after and the warnings, needs a **reason**, and takes effect on **Apply** (Cancel changes nothing).
   Removing a step is the undo (recompute without it; later steps are kept and re-checked; statuses applied / not
   concerned / broken; a broken step blocks the export). Controls: Undo last, Revert to step N, Remove all.
4. **[HISTORICAL: this whole point is superseded by point 12 (2026-11-12, P5) and ADR-105.]** **Reach and stage, four internal levels.** The user picks the **reach** (nothing preselected): selected plots (a
   checklist built from the recipe's plots; one checked = only this plot), all plots that use the same table,
   every plot in the project [confirm: three options with a checklist; where the selector sits is open]. The **stage** follows from the kind of
   step: *remove samples (by ID)* is early, at the sources inside the build of each reached collection (level 0
   project, level 1 this collection); value filters and column drops are late, on T2 (level 2), or on the plot
   frame (level 3); value filters and drops are never early [confirm]. Order: levels 0-1, the recipe's own steps,
   level 2, level 3. A key exclusion on a plot reach is a level 3 row filter on the key column.
5. **Original and audit data.** Original T1/T2 are never changed. Audit T1/T2 are **recomputed** (nothing is
   copied) and live in a **separate audit cache** with chained keys: key = SHA-256(upstream key + the canonical
   list of operations that will run) **[HISTORICAL: the key is a series of labelled parts, ADR-101, 2026-11-12]**; the reason, initials and date are not hashed; the key is stored in the file
   and checked on read. N = 5 recent states by default (a setting); a missing entry is recomputed from the step
   list. The step list is the source of truth. **[HISTORICAL: the copy of the recipe with its marked audit steps is the source of truth, with an event log; ADR-105 point 6, 2026-11-13.]**
6. **[HISTORICAL in part: the field is now `is_entity_id` (first `is_entity_key` in ADR-100, DEC13; renamed `is_entity_id` on 2026-11-23, D-0562, and the old name is refused with the new one); the key is information, not a mechanism of removal, and a key-less schema keeps the full audit (point 16(i), ADR-105). "Declared, never guessed" holds.]** **Keys are declared, not guessed** [confirm]: a key is a field with `is_primary_key: true` in a data schema's
   `input_fields` (this works in recipes without any join), and the join steps link differently named columns into
   one key family; never found from column names. A key exclusion applies to every ingredient of a reached collection
   that has the key (left joins); a data schema with no declared key falls back to a row filter on a column the user
   picks; a missing key or value is a reported no-op; a renamed key in tier-1 is refused with a message. Recipe
   practice (documented): same ID name everywhere, `is_primary_key` set, key never renamed in tier-1. Filter
   columns and values come from the data (T3 frame, audit T2, key values of the sources), never from the plots.
7. **Project consistency is shown, never silent:** a chain drawing with the changed stages in bold and colour, the
   affected list, a project overview (collections x steps) and a coverage check for key exclusions. Drops are not
   recommended outside plot level **[HISTORICAL: drops follow the filter logic at any level, `home_audit_steps.md` 5a point 6 and P3, 2026-11-12]**; a warning lists the plots and steps that use the column (#59).
8. **[Superseded in part by ADR-108 (D-1292, D-1311, D-1315, D-1319): the export carries the session as it is (original recipe copy, data, saved audit steps) and the audited tables; no forked or audited recipe file, no `t3_translator` step. "Exploration is never exported" and the user's recipe files never edited stay.]** **Export** carries the steps with reasons, original and audit data, an attrition table, the coverage check, the
   audit keys and the forked recipe. Exploration is never exported. The forked recipe is generated from the user's
   steps through `t3_translator` (extended with shared late and early source insertion); the user's recipe files
   are never edited.
9. **Names kept:** the flag `t3_sandbox_enabled`, `t3_steps.yaml`, `T3_data_<plot>.tsv`, the ghost `t3_*.json` and
   `t3_audit_engine.py` keep their names for now; a rename is a separate task (`renamed_keys` mechanism).
10. **Intended use:** publication-ready results with a justified "data not shown" (poor-quality samples, or data that makes no sense in a plot, with a reason), not exploration and not a way to clean messy,
    non-standardised fields (that is a recipe change; wording corrected 2026-11-12, Eve). Help says so and advises "use the lowest reach that fits". **[HISTORICAL, 2026-11-14: there is no reach selector any more (point 12 and ADR-105); the help advice on reach no longer applies. The intended use in the first sentence holds.]**
11. **Configuration (Eve, 2026-11-12, P1):** audit mode requires comparison, sessions and export (the user compares the effect, saves unfinished work, exports what is finished so others can verify); comparison requires the audit flag.
12. **Where a step goes (Eve, 2026-11-12, P5, revised the same day):** an audit is every change with a recorded reason, expressed as the original recipe plus steps written into its own lists; a step changes data, not a plot. Every plot has a T3 and every table a T2, all defined the same way: an ordered step list, key = hash(previous key, steps) **[HISTORICAL: series of labelled parts, ADR-101, same day 17:19]**, an empty list keeps the previous key (T3 = T2 = T1 when empty); the recipe file has an explicit optional T3 container at the plot entry, with any registered action allowed (the maker is responsible for good practice, we for transparency), while the audit writes only filters, drops and removals by key (this amends ADR-089, ADR-024 and the contract text on wrangling in T3); equal keys imply identical data, different keys do not imply different data, and the T1 key must include the collection (today one key serves the whole recipe: verified); a step is written at T1 or T2 of a table or at T3 of a plot, chosen by the user, who is shown the lineage backwards to the roots and forwards to every descendant, with rows and samples before and after. The only automatic placement is "remove these entities from all tables" (T1 of every plotted table that has the key, whatever the recipe names it). The dialog lists every place a step will be written as a tick line stating exactly the write; nothing is written that is not ticked (safe mode), and tables with the same T1 definition are listed unticked. No tick boxes **[HISTORICAL: the tick lines of this same point hold, `home_audit_steps.md` 5a point 7, decided 2026-11-12 "safe mode"]**, no earliest-safe-point rule, no per-action locality registry; checks run on the data after Apply. No pinning, no hiding; labels and descriptions uniform on every recipe element. Missing values are a value: "not x" keeps them, "only x" and comparisons remove them, always reported. **[HISTORICAL: superseded by ADR-103, Eve 2026-11-14: the engine follows Polars, every filter states `na: keep|remove`.]** Full text: `.claude/design/home_audit_steps.md` sections 5a and 19.
13. **Reason (Eve, 2026-11-12, P7):** free text, required, a good justification; no fixed categories (data-agnostic); the help suggests a hashtag convention (`#technical failure: sequencing run bad`) with examples; `home_audit_steps.md` section 19.
14. **Import and recipe text (Eve, 2026-11-12, P9):** Import is its own functionality, on only by the configuration file and only for an authorised person; recipes normally come from a system manager's directory; protection is warn and validate, with one new rule in the existing recipe validation (formulas only from an allowed list of Polars operations, by function name), which also covers the load gate and Blueprint's Validate; `home_audit_steps.md` section 11.
    **DECIDED 2026-11-15 (Eve, channel M86, D22 and D23):** the allow-list as built (`formula_check.py`, fe856c26) is accepted for now; FORMULA-SAFETY-1 and ADR-099 point 14 are one decision and are closed. No time or size limit now; the known limit (processor and memory use) is stated in the docs.
15. **Small items after the independent review (Eve, 2026-11-12):** remove by an attribute = select with the filter on a table that carries it, resolve to keys, remove by key; a plot is affected when its data differs; step order is the position in the dataflow; exact rule for the early-versus-late data check; limits of the first version (one key family); steps are built from named parameterised actions, never from formula text with user values; `exclusions.tsv` in the bundle; the older word T3 is used again (see point 12). Which samples a selector finds, the check on the plotted variable, the caption count for key-less plots (the caption count is decided: Eve's "Ok proposal" of 2026-11-12, attrition per step; what stays open is N7-4, which samples a removal by a property takes), the entity noun, the action-registry oracle test and special datasets stay open (`home_audit_steps.md` section 16 item 7). Full text: `home_audit_steps.md` sections 4, 5a (points 10-14), 11, 16.
16. **Development rules (Eve, 2026-11-12):** (a) during development a wrong recipe is corrected, never protected by a compatibility default or a shim, so that errors stay understandable; Claude may write recipes and the user messages for testing; (b) every step is complete, no half fixes; (c) the tests are adapted to the decided architecture **before** they are run, and each must fail for the right reason on the current code first, otherwise it cannot capture the problem; (d) the recipe graph is new shared code in `libs/utils` (`utils.recipe_graph`: pure, headless, tested), by the existing rule that a primitive needed by two domain libraries goes to `libs/utils` (`rules_test_lab.md` 2c); HOME and Blueprint both import it, and Blueprint's navigator is rebuilt on it so there is one source of truth (this supersedes in part the placement of the navigator in `blueprint_arch`, ADR-067 and ADR-074); HOME never calls Blueprint's screens. (f) Attrition per step, derived and never stored, composes the figure caption (Eve, "Ok proposal"); one reason per user action. (j) The recipe declares `data_engine` and `plot_engine` (required, unknown = failure, names carry the language, overrides later by collection and plot entry); the engines and versions are parts of the engine fingerprint. (i) One mechanism for every removal (Eve, 2026-11-12): a filter on a field, with the lineage showing every node where the field exists as tick lines; "remove by key" and "remove by attribute" are no longer separate kinds; the key is information (counts, population, suggestions, the join-break warning); drops use the same logic; the recipe graph knows the columns of every node; fail instead of warn (HOME rejects, BLUEPRINT reports); every table has T1, T2, T3 with or without a join and a dataset's own tier-2 is applied. See `home_audit_steps.md` 5a points 3, 18, 19 and section 9. (h) The audit step type `developer_raw_yaml` is removed (task AUDIT-RAWYAML-REMOVE-1); the node popup and the project overview are a popup in its own window built as a pure content function (position changeable later); the step compiler is defined in `home_audit_steps.md` section 2. (g) Confirmed by Eve 2026-11-12: the loader builds the recipe and stops on errors, the validator reports every problem (one rule set `check_recipe` in `libs/utils`, unknown keys are warnings **[HISTORICAL: unknown keys fail, point 16(i) the same day and ADR-100, DEC02, 2026-11-13]**); the read-only popup per node, kept open; permission to change `libs/transformer` (retire `decision_hash`, the persistence action, per-collection keys) with tests first; the rule texts reworded (Tier 1 dependencies, T3 in the contract); the configuration stage at the end. (e) Selecting by the value of a plotted variable is an ordinary audit step; the check C2 is withdrawn; transparency (reason, attrition table, caption count, original plot beside the audited one) lets the reader judge.

**Alternatives not chosen.** Filtering the stored T1 file by key (cheaper, but not exact when a tier-1 step
aggregates across samples); keeping per-plot propagation only (the failure above); showing levels to the user (too
many words for the same question); a draft or staged list in audit (Eve: every step is validated and reversible);
keeping My view as a scratchpad without the sandbox flag (plots would change without a reason or a record); editing
the original data or the recipe files; early value filters (column names at the sources differ from what the user
sees).

**Review as a scientist and a data scientist (2026-11-11), details in `home_audit_steps.md` section 18:** the design is
not to be trusted for publication figures until these are built: explicit missing-value rule in every step (#63) and
correct integer thresholds (#62), both in today's engine; entities counted as well as rows; a post-condition check
after every key exclusion; a warning when samples are removed downstream of population statistics (z-score,
percentile, rank, top-N, pivot, summaries); a sample census; reason categories and the event log; "no effect" and
zero-row statuses; export self-checks; a canonical hash; atomic cache writes. Proposed change, to confirm: stage = the
table the user looks at (T1, T2 or plot) with a reach that depends on the stage, replacing the levels 0-3 by (stage,
reach). **[Settled 2026-11-12 by point 12 (P5) and P7: see ADR-105.]**

**The software's role (Eve, 2026-11-11), issue #64:** the software informs, warns and lets the user decide; a risky
choice needs a written reason that is recorded and exported; only technical problems block. Three levels since 2026-11-12 (info,
warning, block; the level "confirm with a reason" is dropped, one reason per user action); a guard-rail registry (one module, one entry and one test per check) feeds
the dialog, the help and the export; the NA rule (missing values are a visible, selectable value, never silent) **[HISTORICAL in part: ADR-103, 2026-11-14; "never silent" holds, the `na` tick replaces the selectable value]**; a
read-only lineage map in audit mode so the user understands how the recipe is built: it reuses the pure lineage data
code of `blueprint_arch` but has its own renderer in HOME's own dialog (the cross-panel rule forbids mounting
Blueprint's panel; Blueprint is not modified).

**Review as the software developer (2026-11-11), `home_audit_steps.md` section 20:** the rules hold, the architecture changes: one
recipe graph that every feature queries; an event-sourced, append-only log from which the step list is derived; a step
compiler (steps become existing registered recipe actions, used for the hash, the execution, the forked recipe and the
lineage highlight); a three-step dialog (what, check with an effect preview, why); a pre-export review gate; a policy
block in the configuration; honest wording of the checks; executable guarantees as property tests; format versions; a
build order with the user interface last. To confirm before code.

**Added during the review (2026-11-11):** Apply is atomic (the step list changes only if the recomputation
succeeds); an append-only event log records creations, removals and reverts and is exported [confirm].

**Verified facts it rests on (2026-11-11).** `extract_primary_keys` returns an empty list on tiered join steps,
verified with the real `ConfigManager` (issue #61), so the key safeguards of ADR-049 do not fire today;
`is_primary_key: true` is set on `sample_id` in 10 of the 11 ST22 data schemas, not on the reference table; the
engine accepts `on`, `left_on`/`right_on`; `3_test_no_joins` has a data schema used directly and declares its key. `prepare_ingredient` runs once per collection build, so an early step is
local to the collections reached; a join cannot be an ingredient of another join (T2 is a leaf); the existing
translator already forks the join per plot because T2 is shared; `1_test_data_ST22_dummy` has `sample_id` in all
collections, casts it to String at tier-1 in two places, renames it nowhere, and has no tier-1 step that
aggregates across samples; the right sidebar is configured by slot and visible in every configuration that has the
sandbox flag on today; `pipeline-exploration-simple` has comparison on and sandbox off (a dead flag under this
decision).

**Consequences.** Impact and retest list: `home_audit_steps.md` section 14 (handlers, session, orchestrator and
cache, export and importer, translator, flags and validator, rules, docs, tests, the older UML). New validator
rules: comparison requires the sandbox flag; the sandbox flag requires the `audit_stack` slot. A filter and audit
test suite with a data oracle and screenshots, with a mutation check per rule, is part of the work. Recipe good
practice (declare only the ingredients a collection uses) goes into the docs, and later a Blueprint check.

**Open.** Wording of the reach options and kinds (to test with a user); manual key mapping and secondary keys
(later); where the project overview opens (DECIDED 2026-11-15 (Eve): the "recipe overview" (the name replaces "project overview") is built as accordions in the right panel, with one switch that moves it into a dialog); what stays of the existing right panel; the importer's verification legs
with levels 0-2. **[HISTORICAL in part, 2026-11-14: the reach options and the levels 0 to 3 no longer exist (point 12, ADR-105), so "wording of the reach options" and "levels 0-2" no longer apply. The state of the other items is kept in `home_audit_steps.md` section 16, not here.]**


## ADR-100: Recipe format version 1 (decided 2026-11-12 to 2026-11-14)

> **Status note (2026-11-20, ledger D-0350):** point 9 below is out of date in two places: the engine reads `tier3` (`DataOrchestrator.materialize_tier3`, built) and P05 is retired (`recipe_check.py:1064`); the tier-3 container is written `tier3: {steps: [...]}` since the amendment of 2026-11-17 (D-0236, D-0250). An audit recipe is a recipe of format 1 and the format number stays 1; `audit_steps`, `audit_comment` and `info.audit_of` are refused in every other recipe (DECIDED, not built; D-0354). The axis-title default of DEC22 is NOT built, and D-0253 (figure text only in `labs`) is in tension with it: listed for Eve.

**Status:** DECIDED by @evezeyl, decision by decision (DEC01 to DEC49, each dated in `.claude/design/recipe_format_spec.md` section 2.1). Recorded here on 2026-11-14 (ADR-SYNC-1) from the draft `.claude/design/adr_100_recipe_format_1_draft.md`, which keeps the per-item build table (checked against the code at `27f7a2e3`; not re-checked here). Eve reads this wording. Mostly BUILT on `feat/recipe-format-1`; items NOT BUILT are named below.
**Supersedes:** ADR-013 and ADR-014 (DEC23, DEC24, DEC45); the last point of ADR-042 (an unquoted `on` is refused, DEC02 and check T07).
**Amends:** ADR-090 points 1 and 3 (DEC34: order rules are required parameters; the new wording is in the draft, section "ADR-090, proposed new wording"); ADR-001 and ADR-004 (the `columns` rule, DEC14, DEC15, DEC32); ADR-041 point 1 (`output_fields` is gone; the rest is confirmed by DEC08); ADR-046 (`final_contract`); ADR-037 and ADR-063 (gallery taxonomy, DEC21, DEC47, DEC48); ADR-094 (one checker, DEC03); ADR-099 point 16(g) (unknown keys fail, DEC02).
**Consistent with:** ADR-041 (containers), ADR-099 point 16 (development rules: correct a wrong recipe, no shim).

**Context.** A recipe could be wrong without anyone knowing: the loader tolerated old keys and forms, unknown keys were ignored, actions had hidden defaults (missing values dropped, keys put first, the text `NA` read as missing), four type lists disagreed, and `final_contract` was a second hidden column selection. Eve's rule (spec, 2026-11-13): the recipe describes the science; what it specifies must be done; nothing may be hidden.

**Decision.**
1. **Scope and version.** Every recipe is in format 1, in the app and in the tests (DEC01). `spec_version: 1` is required; another version is refused and the message names the migration tool (DEC04). `data_engine: python-polars` and `plot_engine: python-plotnine` are required; an unknown engine fails (DEC05; `home_audit_steps.md` 5a point 21, 2026-11-12).
2. **Strict file shape.** Unknown keys fail; old names are refused at once and the message names the new one; no compatibility default (DEC02). Containers follow ADR-041, a wrong form is refused with the corrected text (DEC08). ~~`label` on every element,~~ a missing `description` is advice only (DEC06). **[Corrected 2026-11-14 after review: DEC06 (`recipe_format_spec.md` line 92) says `description` on every element, a missing one is advice; `label` is the short name. It does not require `label` on every element.]** A `comment` key, `#` comments kept by every tool (DEC07). Schema-level `info`, `category`, `sub_category` dropped (DEC20). `is_primary_key` becomes `is_entity_key` (DEC13); renamed `is_entity_id` on 2026-11-23 (D-0562).
3. **One checker** `check_recipe` in `libs/utils` for HOME, Blueprint, importer, gallery, scripts and tests, with profiles `run`, `build`, `gallery`, `audit` (DEC03, DEC18). HOME refuses a failing recipe; Blueprint reports and never blocks building (`home_audit_steps.md` 5a point 19, 2026-11-12). PARTLY BUILT: `ConfigManager` still repairs an unquoted `on` and unwraps fragments (draft row 40).
4. **Fields and reading.** Strict import: only declared `input_fields` are read, a declared column missing from the file fails (DEC24, built `9bfdaf4c`). `type` is required and is a Polars dtype (DEC27). `null_values` and `strip` are always stated, no default (DEC28). Paths: no engine change, the deployment's `data_lookup` decides (DEC30). A float-to-integer cast that would drop decimals fails (DEC49).
5. **Published columns.** `final_contract` and the schema `output_fields` are removed; the published columns are the last tier-1 step, `polars_select` or `polars_drop`; display names go in `labels` on the collection (DEC23; this part is superseded: the key is removed, items 646, 647). BUILT (cache version "4").
6. **Actions.** Prefixes `polars_`, `modif_`, `step_` and a registry field `polars` (DEC31). A `polars_` action is exactly Polars, proved by a test against the direct call (DEC32). No hidden choice: a parameter that changes the result is required or has the Polars default (DEC33). Determinism is a required parameter (DEC34). One name per action (DEC35). No action returns the table unchanged on a missing parameter or column (DEC36). `polars_select`/`polars_drop` (DEC37), `polars_with_columns` (DEC38), `modif_filter` with `column`, `op`, `value`, `na` (DEC39, DEC29), `percentile` removed (DEC40), `polars_fill_nan`/`polars_drop_nans` added (DEC41), `scan_parquet`/`sink_parquet` engine-only (DEC42).
   **[Note 2026-11-14: DEC41 (2026-11-13) also says that the other Polars methods without an action are deferred. That part no longer holds. Eve, 2026-11-14 (channel M77 point 4): start them now, without further decisions. `polars_fill_nan` and `polars_drop_nans` exist. Next: `head`, `tail`, `slice`, `limit`, `top_k`, `bottom_k`, `reverse`, `gather_every`, `with_row_index`, `remove`, the table aggregations (`sum`, `min`, `max`, `mean`, `median`, `std`, `var`, `quantile`, `count`, `null_count`, `first`, `last`), `rank`, then `join_asof`, `join_where`, `group_by_dynamic`, `rolling`, each as a `polars_` action under the rules of this point. See `tasks.md` for the state.]**
7. **Where Polars can do it, the Polars action and nothing else** (Eve, 2026-11-13, relayed in `tmpAI/agent_channel.md` M56; commit `d07fe567`; later than DEC36). `polars_group_by` and `polars_str_splitn` replace `summarize`, `split_column`, `split_column_to_parts`; ~~`derive_categories` is removed;~~ **[Corrected 2026-11-14 after review: "`derive_categories` is removed as dead" in M56 point 2 is the remark of the session that relayed Eve's rule, not a decision of Eve. The spec (section 2.4, Q2, line 189) says "read it, then decide". The action is gone from the code. Its removal is OPEN, see below.]** `step_` is only `step_top_n_other`. BUILT: 41 actions (39 `polars_`, 1 `modif_`, 1 `step_`). The spec 7.5.1 count ("about 12 `step_`") is out of date.
8. **Parameter names in `modif_` and `step_` actions.** One name per role (DEC15). ~~For the input column the later DEC39 (same day) holds: `column` (`modif_filter`; the code follows it, also `step_top_n_other`). DEC15's sentence "input columns are `columns` (a list)" is superseded on this point.~~ **[Corrected 2026-11-14 after review: the name of the input column is OPEN. DEC15 and DEC39 are both dated 2026-11-13 (`recipe_format_spec.md` lines 107 and 141), so neither is the later one. DEC15 says input columns are `columns` (a list). DEC39 gives `modif_filter` the parameter `column`. The code follows DEC39 (`modif_filter` and `step_top_n_other` take `column`). The draft lists this as discrepancy D2.]**
9. **Plot entry.** A schema plotted directly applies its own tier 2 (DEC16; NOT BUILT in the engine, RECIPE-DATASET-TIER2-1). The plot entry holds `steps: {tier3: [...]}`; until the engine reads it a non-empty list is refused, P05 (DEC17; reader NOT BUILT, STAGE2-SPEC-1). `taxonomy` is on the plot entry (DEC21); gallery examples are standard recipes in profile `gallery`, five taxonomy axes, `geom` derived, the tag strip generated (DEC47, DEC48). Axis and legend titles default to the field `label` (DEC22): DECIDED, NOT BUILT (no code found; draft D3).
10. **Security.** A bad recipe must not run code or read or write where it should not (DEC44). Formulas may use only an allowed list of Polars functions, by name (ADR-099 point 14, 2026-11-12; ~~FORMULA-SAFETY-1 of 2026-11-13 is the same decision~~ **[corrected 2026-11-14 after review: FORMULA-SAFETY-1 of 2026-11-13 is believed to be the same decision; Eve to confirm. `tasks.md` FORMULA-SAFETY-1 says her confirmation of option A, the allow-list, is still pending]**). The allow-list is BUILT (`fe856c26`, `libs/utils/src/utils/formula_check.py`); a time or size limit is still listed as open in `tasks.md` (FORMULA-SAFETY-1). **DECIDED 2026-11-15 (Eve, channel M86, D22 and D23): the allow-list as built is accepted for now; FORMULA-SAFETY-1 and ADR-099 point 14 are one decision and are closed; no time or size limit now; the known limit is stated in the docs.**
11. **Process.** Migration by one tool with a golden baseline and one cache bump (DEC43; built as four runs A to D, draft D5). Data-science errors of a recipe are fixed, not documented (DEC10; NOT BUILT, RECIPE-ST22-FIX-1). The two legacy recipes are removed (DEC12).

**OPEN, awaiting Eve.**
- **`categorical`.** Record 1: DEC27 (Eve, 2026-11-13, `recipe_format_spec.md`:124): `categorical` is refused with the message "this was String". Record 2: commit `e9ac815f` (2026-11-13 22:15, an agent): the migration writes `Categorical` ("String would change the level order of plots"); 75 shipped fields hold `type: Categorical`. No later record by Eve settles it. Note 2026-11-15 (Eve): DEC27 was a refactoring choice for the shipped recipes, not a rule of the standard. The recipe standard follows Polars: both `Categorical` and `String` are usable and written as such; the type names are Polars' names. The shipped recipes change to `String` where the field is plain text and stay `Categorical` where the order of the categories or memory matters; the list is being prepared by the scientist viewpoint and nothing is migrated before Eve has seen it. (see the note of 2026-11-15: the standard follows Polars; the capitalised `Categorical` and `String` are both valid types. The old lower-case word `categorical` is still not a type name of the format.)
- ~~**Whether Blueprint may author a plot entry's tier 3.**~~ **[DECIDED 2026-11-15 by Eve: see the note below.]** Record 1: ADR-082 point 4 and ADR-099 header (2026-11-11): "BLUEPRINT never authors T3". Record 2: `home_audit_steps.md` 5a point 15 (2026-11-12) and DEC17 (2026-11-13): a recipe maker may write any registered action in the tier-3 list.
- **`column` or `columns` for the input column of `modif_` and `step_` actions** (point 8). Record 1: DEC15 (2026-11-13): `columns`, a list. Record 2: DEC39 (2026-11-13, same day): `modif_filter` takes `column`; the code follows it. Added 2026-11-14 after review.
- **Whether FORMULA-SAFETY-1 (2026-11-13) and ADR-099 point 14 (2026-11-12) are one decision** (point 10), and **a time or size limit for formulas** (`tasks.md` FORMULA-SAFETY-1). Added 2026-11-14 after review. **CLOSED: DECIDED 2026-11-15 by Eve (channel M86, D22 and D23): one decision, the allow-list as built is accepted for now, no time or size limit now, the known limit is stated in the docs.**
- **`derive_categories`** (point 7). Spec Q2 (line 189): "read it, then decide". The action is gone from the code; no record of Eve deciding it. Added 2026-11-14 after review.
- The recommendations R1 to R11 of the spec (section 2.3) are not decisions. (The spec lists them as "Recommended, awaiting Eve".)

Note 2026-11-15 (Eve): `polars_join_where` becomes `modif_join_where` (it fixes the order of its result; DEC31, DEC32); being built on branch task/row-order.
Note 2026-11-15 (Eve): an empty `exprs` of `polars_select`, an empty `on` of `polars_unpivot`, an empty `by` of `polars_top_k` / `polars_bottom_k` are refused with the reason (a writing error in the recipe); being built.
Note 2026-11-15 (Eve): row order: the user is informed; warnings are clearly distinct from errors in the checker, HOME and Blueprint; the wording for ties in `top_k` waits for a test of what Polars does.

**Note 2026-11-15 (Eve), tier 3 of a plot entry (channel M84, points 10e and 10a to 10c; supersedes the "no" of ADR-082 point 4, ADR-093 and ADR-099 header where they say Blueprint never authors tier 3).** Blueprint MAY author the plot entry's tier 3. Tier 3 is the data step that goes to a plot (a per-plot data preparation), NOT the plot recipe (geoms, mapping, theme). Good practice: steps shared by several plots go in the lower tiers (1 or 2); tier 3 holds what only that plot needs. Spec: `.claude/design/recipe_format_spec.md`, plot entry `steps`.

**Note 2026-11-15 (Eve), the three removed actions and the shipped examples.** `beeswarm_sina` is converted to the new form (not removed). Small synthetic data is made for `complex_template`. The orphan fragment `ResFinder_Abromics_wrangling.yaml` is converted, not deleted: find what the three removed actions were, then convert the fragment accordingly.

**Consequences.** Every recipe says what it does; an error names the place and the fix. Rule files and documents that still describe format 0: `.claude/design/decisions_2026-11-14/adr_sync_changes.md`.


## ADR-101: Node keys are a series of labelled parts (decided 2026-11-12)

> **Status note (2026-11-20, ledger D-0350):** BUILT for the stored tables and the plot's T3 (slice A: a key per stored table, cache version 6, `libs/utils/src/utils/table_keys.py`; `DataAnalysisRecipeKeys.plot_key_of`); the audit parts a1, a2, a3 are built for the audit copy in memory (`cache_keys.py` with `utils.audit_copy`). The "NOT BUILT" of the status line below is out of date. The engine of a tier is an argument of its key (D-0240). The retirement of `decision_hash` is done with the bundle texts when the export of an audit is built (D-0345; not built).

**Status:** DECIDED by @evezeyl on 2026-11-12 (`.claude/design/home_evidence/home_hash_model_2026-11-12.md` section 5, points 1 to 5; commit `4e1407bb`, 17:19). Recorded here 2026-11-14 (ADR-SYNC-1). PARTLY BUILT (status corrected 2026-11-26): the key of every stored table and of the plot's Tier 3 table as a series of labelled parts (cache version 6, `libs/utils/src/utils/table_keys.py`, `DataAnalysisRecipeKeys.plot_key_of`; the precise parts come from the recipe graph, `libs/utils/src/utils/recipe_graph.py`), and the audit parts a1, a2, a3 of a copy of a recipe that holds audit steps (`table_keys.py:224-250`, `libs/utils/src/utils/audit_copy.py`, read by HOME through `app/modules/audit_view.py`). NOT BUILT: the points that need an audit export (point 5 of the decision: the content hash of a frame as a stored value, the hash of the ordered audit operations, the record hash, the audit recipe hash) and the retirement of `decision_hash` (point 7), which waits for the audit export texts (D-0345).
**Supersedes:** ADR-089 decision points 1 and 2 (a key as a hash of the upstream key and inputs; the "plot input" key); the key formula of ADR-099 point 5 ("SHA-256(upstream key + the canonical list of operations)"); the wording `hash(previous key, steps)` of ADR-099 point 12 and `home_audit_steps.md` 5a point 15 (same day, earlier). Retires `decision_hash` (ADR-031, ADR-069, ADR-089 consequence 2).
**Keeps:** ADR-089 points 3 to 7 (fail-safe default, file-set hash, in-memory check, stored Tier 2, every read key-checked).

**Context.** Verified 2026-11-12: today one T1 key serves the whole recipe (three collections, three tables, one stored key), there is no key for T3 or for audit steps, no content hash, and two mechanisms (`decision_hash` and the keys).

**Decision.**
1. **Two families.** Identity hashes say "is this the same project state": `R` (recipe file set, checkable with `sha256sum`), `D` (content of all data files), `E` (declared `data_engine` and `plot_engine` with versions and the cache version); `session_key = R[:12]:D[:12]`. They never decide what to rebuild. Node keys decide what to rebuild, in every deployment mode.
2. **A node key is a series of labelled parts joined in execution order, not hashed again:** `T1 = E . rC . dC . [a1]`, `T2 = key(T1) . [s2] . [a2]`, `T3 = key(T2) . [s3] . [a3]` (`rC`, `dC`: definition and data of collection C; `s`: recipe steps; `a`: audit operations, without reasons, dates or initials). An empty part is left out, so an empty T3 has the key of T2 and an empty T2 the key of T1. Each part is 128 bits (32 hex characters). The key is stored in the file and compared on read; a mismatch recomputes and removes the stale file.
3. **Precise parts** come from the recipe graph in `libs/utils`, built first; a collection whose inputs cannot be listed safely keeps a coarse part (fail-safe). A property test is the gate: changing any input of a collection changes its key.
4. **Data hash:** the full content, once per session; no stat cache now; later maybe a pre-hash when new data arrives.
5. **On demand or at export:** a content hash `c` of a frame (is a plot really affected); `A` (ordered audit operations); `Rec` (steps with reasons, initials, dates and the event log: tamper evidence); `AR` (the audit recipe file). **[`AR` superseded by ADR-108 (D-1292; C14 confirmed by D-1324): no audit recipe file is written, so `AR` has no object; `Rec` stays.]**
6. **Identity rule:** equal keys imply identical data; different keys do not imply different data. A plot is affected when the content of its T3 differs between the original and the audit run (`home_audit_steps.md` 5a point 10).
7. `decision_hash` is retired after checking that nothing else calls it; the plot input key (documented, never built) is dropped.

**Consequences.** Property tests first (same inputs same key; any upstream change changes a part; an empty list adds no part; order matters; equal keys give equal content). `docs/foundations/reproducibility_hash_schema.qmd` and the ADR-089 text describe the older model. UML: `DM-KEYS-HOME-AUDIT` (the one diagram of the chain of keys and hashes for HOME and the audit; it replaces `DM-KEYS`, `DM-KEYS-CHAIN`, `DM-KEYS-USE` and `DM-KEYS-EXPORT`, which were deleted on 2026-11-26, owner's order M700; what is only proposed is marked "not decided" in it).

> **Note 2026-11-26 (records, owner's order M700 point 4): which points of this ADR have NO ledger line.** Ledger `D-0025` carries the series of labelled parts, the 128 bits, the empty part left out, the precise parts from the recipe graph, the data hash as the full content once per session, the retirement of `decision_hash` and the dropped plot input key; `D-0023` and `D-0024` carry the affected plot (its T3 content differs) and the T1/T2/T3 definition; `D-0331` and `D-0333` carry the hash of the audit recipe (it detects hand editing, it travels in the run file of the bundle) and the audit record beside it. No ledger line decides: the content hash `c` of a table or frame as a value kept or exported (point 5), the hash `A` of the ordered audit operations ("steps"), the hash `Rec` of the steps with their reasons, initials and dates ("record", tamper evidence) as a hash of its own (`D-0333` decides that a record is written and that the hash of the audit recipe is in the run file; it names no hash of the record), the identity hashes `R`, `D`, `E` as three named values of point 1 (the session key built from `R[:12]:D[:12]` exists in code, `app/modules/session_manager.py:345`). The owner has not answered whether these were decided: they are **not decided** until she says so, and a diagram or a record must show them as such. Built and unrelated to this ADR's point 5: `t3_audit_steps_sha256`, the hash of the audit steps of a session or an export (`app/handlers/export_handlers.py:204`, `app/modules/session_manager.py:577`).

> **Update 2026-12-12 (D-1276, Eve; records only, DOC-FIXES-2026-12-12 point d):** the identity hashes `R`, `D` and `E`, the record hash `Rec` (decided, not built; task HASH-REC-BUILD) and the retirement of `decision_hash` with the plot input key are decided by D-1276, so the sentence "No ledger line decides" above is out of date for them. The content hash `c` and the hash `A` stay not decided. The hash `AR` of the audit recipe is decided by D-0331 and D-0333 (not built).


## ADR-102: A join keeps the declared key types; no join step is skipped silently (2026-11-14)

**Status:** DECIDED by @evezeyl on 2026-11-14 (`.claude/tasks/tasks.md` JOIN-KEY-TYPES-1). Recorded here 2026-11-14 (ADR-SYNC-1). BUILT: the cast removed (`bddaf76a`), build checks extended (`77538c54`), checker J09 to J11 (CHECKER-JOIN-KEYS-1), Blueprint preview gives the build's verdict (JOIN-PREVIEW-STRICT-1). Point 4 is decided as a rule (no join step is skipped without a message); whether a same-key self-join is refused or runs as written with an advice is open (see below).
**Supersedes:** ADR-050 section "Join key normalisation" and the rationale sentence "`String` cast before join is the safe common denominator". The rest of ADR-050 (Path A, Path B, the ordering law) stays.

**Context.** The orchestrator cast every join key to String before the join. Run 2026-11-14: a key declared Float64 merges "001", "1" and "1.0" into one sample (4 rows from 2); the shipped `complex_template` declared `sample_id` as Float64. The assembler skipped every first join step whose right table is the base table ("redundant init"), including a real self-join, without a message.

**Decision.**
1. **A join keeps the types the recipe declares.** The hidden cast is removed. A change of type is a step written in the recipe (`polars_cast`; before a join it changes only the left table).
2. **Differing key types fail.** The build refuses differing types, a key column missing on one side, and `left_on`/`right_on` of unequal length (`77538c54`). The checker refuses them at load: J09 (types differ), J10 (key not declared on a side), J11 (unequal lengths). The checker gives no J09 when a type cannot be known from the declarations; the build still refuses differing types when it runs.
3. A non-key column present in both tables of a join is an error (J08, DEC19, ADR-100). PARTLY BUILT: the check needs the recipe graph.
4. **No join step is skipped silently** (Eve, 2026-11-14: "No silent error: that is the rule"; "self-join skipped silently" is in her list of flags to fix, `tmpAI/coordinator/progress_2026-11-14_session3.md` "EVE DIRECT 00:30").
5. **A float join key is not silent either** (same list, "float join key").

~~**Built on another branch, not merged into `feat/recipe-format-1` at `70b01370`:**~~ **[Corrected 2026-11-14 after review: merged into `feat/recipe-format-1` as `af5560a9` (2026-11-14 20:04), with `38fa288e` (advice J12 made true for every self-join). The merge message says that whether a same-key self-join should be refused instead is still open for Eve. See `tasks.md` for the current state.]** Branch `task/join-flags`: a first join step whose right table is the base table runs as written, with the checker advice J12 for a self-join on the same key (`b27f89e4`); the advice J13 for a float join key and both advices shown in HOME's recipe choice and Blueprint's Validate (`7be8bf76`); the complex template's key declared String (`8a534a4c`).

**OPEN, awaiting Eve.**
- **Form of point 4.** (DECIDED 2026-11-15, Eve, N3 (a): see the dated note below: one error, the anti-join on the same key; every other case a warning with the row numbers.) Record 1: proposal D9 (`.claude/design/decisions_2026-11-14/proposals_for_eve.md`:115-126, 2026-11-14): fail with a plain message, recommended by all three viewpoints; whether a real self-join on different keys is allowed is left to Eve. Record 2: the build on `task/join-flags` (`b27f89e4`, merged as `af5560a9`): the step runs as written, with advice J12. No record of Eve choosing between them was found.
- D7 (one join-key rule in `libs/utils`, or three copies with parity tests) and D8 (confirm the refusal J10) are listed as open in channel M72.
- Path C of ADR-050 and "all schemas as ingredients" are listed as silent paths to remove (`recipe_format_spec.md` section 16, J04, issue #76); not built. **[2026-11-14 after review: this item waits for no choice of Eve. A silent path is an error by ADR-104 point 1; only the build is missing.]**
> **Status 2026-12-19:** the silent Path C of ADR-050 is built as a refusal (`DataOrchestrator.materialize_tier1`: an id that is neither a join nor a schema of the recipe fails with a message; see the status line at ADR-050). "All schemas as ingredients" was not checked in this pass.

**Consequences.** The 14 baseline records changed only by the type of `sample_id`; no joined table or plot changed (`tasks.md` JOIN-KEY-TYPES-1). Statements of the removed cast remain in rule and knowledge files (DOC-JOIN-CAST-1).
**2026-11-15 (Eve, channel M94, N3, decided (a)):** a table anti-joined with itself on the same key is an ERROR (always empty); every other join of a table with itself runs with a warning that gives the row numbers when the step runs. Not built yet.


## ADR-103: Missing values in filters follow Polars; every filter states `na` (2026-11-14)

**Status:** DECIDED by @evezeyl on 2026-11-14 (channel `tmpAI/agent_channel.md` M65; recorded in `.claude/tasks/tasks.md` NA-RULE-63 and `.claude/design/home_audit_steps.md` section 19, commit `412e7d4a`). The tick replacing "NA (missing)" was decided the same day (M69, quoted in `home_audit_steps.md` section 19 and `tasks.md` NA-RULE-63). The follow-up questions Q-NA3 to Q-NA6 were settled the same day (points 7 to 10, added after review). Recorded here 2026-11-14 (ADR-SYNC-1).
**Supersedes:** the rule of 2026-11-12 ("missing values are a value: 'not x' keeps them, 'only x' and comparisons remove them"; "NA (missing)" as a selectable value; "NaN follows the same rule"), written in ADR-099 point 12, the ADR-099 paragraph "The software's role", `home_audit_steps.md` 5a point 14 and section 19.
**Consistent with:** ADR-100 (DEC28 reading of missing values, DEC29 `na` required, DEC41 NaN actions).

**Context.** The 2026-11-12 rule said `!=` and "none of" keep rows with a missing value. Checked by running (Polars 1.40.1): Polars removes them for `!=` and "not in" too, and NaN is a number larger than every number (`> 1` keeps NaN rows).

**Decision.**
1. **The engine follows Polars.** `==`, `!=`, "in", "not in", `>`, `<`, between all remove rows with a missing value unless the step says otherwise.
2. **Every filter step states `na: keep|remove`**, required, no default (`modif_filter`). "Keep" adds `| is_null()`; for equality filters it equals Polars `ne_missing` or `is_in(nulls_equal=True)`; Polars has no such switch for `>`, `<`, between.
3. **All filter options are offered; the information is clear.** HOME may preselect by operator (`!=`, "not in": keep; others: remove) as a visible tick the user can flip. The tick replaces "NA (missing)" as a selectable value in value lists. The tick and the export translator ship together (Eve 2026-11-14: the frozen files may be edited for this).
4. **Counts and warnings.** Blueprint and the checker show the number of missing and NaN rows at the step and warn when the column has missing values and the operator is `!=` or "not in". The sentence names what happens: "N rows have no value in <column>: they are kept / removed".
5. **NaN is reported on its own** ("N rows have a failed calculation"), never folded into "missing"; it is treated by explicit steps (`polars_fill_nan`, `polars_drop_nans`); `na` does not touch NaN.
6. **Documentation is part of the work:** help text and user documentation state what an empty cell, NaN and the text "NA" mean, the Polars equivalents, and that `na: keep` adds rows Polars would drop.

**Build status.** `na` required in `modif_filter`: BUILT (ADR-100 point 6). Part 1 (tests of the rule in the engine, HOME table and plot; `libs/utils/src/utils/missing_values.py`; help and docs): BUILT, merge `4b41b719`. Part 2 (the tick with counts in HOME's filter dialog; HOME table and plot read `na`; the translator writes the chosen `na`): built on branch `task/na-rule-b` (`c2cf1851`, `d3938877`, `22a0dc14`), not merged into `feat/recipe-format-1` at `70b01370` (see `tasks.md` NA-RULE-63 for the current state).
~~**Not settled here:** Q-NA3 to Q-NA6 (old steps without `na`, exploration filters, "keep" for comparisons, which table is counted) are listed in `tasks.md` NA-RULE-63 as waiting; `d3938877` carries an old step as `remove`.~~ **[Corrected 2026-11-14 after review: Q-NA3 to Q-NA6 are decided.]**

**Follow-up questions, DECIDED by @evezeyl on 2026-11-14.** Source: her words relayed in channel message M70 ("four of my six NA questions needed no question"), quoted in `tmpAI/coordinator/progress_2026-11-14_session3.md` line 161: the answers follow from her decision above. They are the recommendations of `.claude/design/decisions_2026-11-14/proposals_for_eve.md` lines 161-164, listed to build in channel M77 point 2.
7. **Old steps (Q-NA3).** A HOME filter row, a saved session or an old audit step that has no `na` is carried as `na: remove`. That is what it did when it was made, so no result changes. The step says so when it is shown and exported.
8. **Every filter (Q-NA4).** Every filter in HOME, in exploration and in audit, makes the user choose `na`; every audit step records the choice.
9. **Every operator (Q-NA5).** The choice is offered for every operator, `>`, `<` and between included; the sentence says what happens.
10. **The count (Q-NA6).** The count is taken on the rows the filter acts on (the table the filter runs on).


## ADR-104: No silent error; the recipe is the scientific document (2026-11-14)

**Status:** DECIDED by @evezeyl on 2026-11-14, in the evening (the channel message and the progress note label it "2026-11-15 00:30" by a clock error, corrected by the coordinator) (channel M72 points 1, 3, 5, 6; `tmpAI/coordinator/progress_2026-11-14_session3.md` "EVE DIRECT 00:30" points 1, 4, 5, 6, 8). Recorded here 2026-11-14 (ADR-SYNC-1). Mostly NOT BUILT (tasks named below).
**Builds on:** ADR-077 (fail-fast over silent suppression), ADR-099 "The software's role" (2026-11-11: inform, warn, let the user decide; only technical problems block), the RULE of `recipe_format_spec.md` (2026-11-13: what the recipe specifies must be done).
**Contradicts, later wins:** ADR-098 point 4 (a filter on a column absent from the view is skipped); ~~its replacement waits for D1 below.~~ **[Corrected 2026-11-14 after review: a filter that cannot run gives a plain error (point 1); D1 is decided, point 7.]**
**Later sources, same day (added after review):** channel M74 points 1 and 2 (Eve's words, relayed by the review session), M76 ("Decided by Eve"), M77 points 2 and 3 (points 3, 4 and 7 below).

**Decision.**
1. **"No silent error: that is the rule."** The flags found by the proposals and the visualisation plan must be fixed, not only listed: the plot ignores a filter on a dropped column; plot `in`/`not_in` compares as text; the visualisation library's silent paths (unknown filter operator or column among them); HOME accepted what the gallery refused; a raw drawing error; a float join key; a self-join skipped silently; a failing gallery example shown; a stale Blueprint view.
2. **The recipe is the scientific document.** The app makes what the recipe says happen and adds warnings that help build good recipes; it does not overwrite what the recipe states.
3. **A seed fixed in the recipe holds** (R4). HOME, the export and the gallery must use the recipe's `random_state`. NOT BUILT: today HOME replaces it by a seed drawn per session (verified by running, `tmpAI/results.md` section 1; task SEED-HOLDS-1; see `tasks.md` for the current state).
   **A seed pinned by an audit step is the same everywhere** (Eve, 2026-11-14, channel M74 point 1; added after review): in the HOME table and plot, the results bundle, the reproducibility export and its re-run. [Superseded by ADR-108 (D-1292, D-1311): there is no exported recipe to re-run; the seed travels in the saves of the session.] It is tested: one test per place, and a mutation check (change the seed in one place and a test must fail). Eve's yes covers the frozen `export_handlers.py`, edited through a builder (M76).
4. **Every operator the engine has must be usable from the screens** (HOME filter dialog, audit, export translation). NOT BUILT: gaps found by running (`between` not translated, `closed: none` lost on Send to Audit, Boolean filters keep wrong rows, Date and Boolean steps refused, comparisons on text and dates not offered; `tmpAI/results.md` section 5; task OPERATORS-SCREENS-1; see `tasks.md` for the current state).
   **All operators are offered in HOME** (Eve, 2026-11-14, channel M74 point 2, M76 and M77 point 3; added after review). `between` is kept: it is a real Polars operator (`Expr.is_between(lo, hi, closed=...)`), offered with its four `closed` values (`both`, `left`, `right`, `none`). The export translator must carry `between`, its `closed` value and the chosen `na`. Today "Send to Audit" loses `closed: none`; this must be fixed. The frozen `t3_translator.py` and `export_handlers.py` may be edited for this, through a builder.
5. **Reviewers break the code themselves** to see a test fail, in every review.
6. **The ADR log follows the latest decisions and is unambiguous;** where records disagree, the source is found and the latest decision holds.
7. **A filter value has the type of its column (D1, "Q9 Option 1"; Eve, 2026-11-14, channel M76 from the review session and M77 point 2; added after review).** The filter panel keeps a map from the text it shows to the real value, and stores the real value in the column's type. The engine stays strict: a value of another type gives a plain error. The checker checks a value against the declared type. Old audit nodes are given their type at export, from the dtype they carry. The screen shows the column's type. On a numeric column the comparison operators use the number box, also when the plot uses the column as a discrete axis. The type comes from the schema of the table at that node, not from a sample of rows. Native widgets per type ("Option 3") are not chosen, because a user picks several values with `>` and `<` (for example "> 1998 and < 2003"). Eve: keep it as simple as possible. **Not part of this decision:** Date and Boolean comparisons. Eve asked for the options first; nothing is built for them (M76). BUILT 2026-11-15 on branch `task/typed-values` (not merged): the panel keeps the real value (`dialog_value`), the type and the list come from the table (schema, whole column), the type is shown, a comparison on a number column that is a discrete axis uses the number box; `modif_filter` is strict with a plain error; the checker has ST12; an old step is typed at export from its `dtype` (a date stays year-month-day text in the row and is typed at export). Point 4 is built for the operators of the decided scope: `between` with its four `closed` values in HOME, audit, export and report; Date, Boolean and text comparisons stay open (below).

**OPEN, awaiting Eve.**
- **Seed when the recipe writes none.** Record 1: ADR-090 point 2 and `rules_viz_factory.md` section 8 (2026-11-05): default seed 0; the gallery and the export use 0. Record 2: ADR-097 point 2 (2026-11-09) and HOME's code: one seed drawn per session and plot, recorded in `effective_run.yaml`. Run 2026-11-14: the recorded seed does not reproduce the exported plot (`tmpAI/results.md` section 2). DECIDED 2026-11-15 (Eve): fixed at 0 by default, HOME draws no seed per session; see the note at the end of ADR-090. Still open: the seed field per jitter step (panel).
- ~~**D1, a filter value of another type than its column** (`.claude/design/decisions_2026-11-14/proposals_for_eve.md`, FILTER-UNIFY-1): the engine converts it (coordinator's recommendation, with a plain error when it cannot) or refuses it (scientist viewpoint). Record against record: ADR-098 point 4 and VizFactory skip such a filter today; point 1 above forbids a silent skip.~~ **[Corrected 2026-11-14 after review: D1 is DECIDED, point 7 above. It is no longer open.]**
- **Date and Boolean comparisons in the filter panel** (point 7). Eve asked for the options before any choice; nothing is built (M76, 2026-11-14). Added 2026-11-14 after review.
- **[DECIDED 2026-11-15 by Eve, channel M84 point 9; the Date and Boolean items above are answered by it]** Text greater/less is not offered in the HOME filter (reversible). Date uses a date picker, Boolean a two-choice control; every type is usable with the control that fits it.

**Note 2026-11-15 (S2-1):** the order of audit steps (recorded order, an error and never a skip, the dialog does not offer a dropped column) is decided and recorded in full in ADR-105, the note after point 8 (ADR-105 holds the audit order, point 7; this ADR's point 1 is the rule it applies). Tracked in `.claude/tasks/tasks.md` section 7.


## ADR-105: Audit acts along the lineage, chosen by the user; exploration acts only on the data viewed (2026-11-12, confirmed 2026-11-14)

> **Note 2026-11-26 (records pass; ledger D-0662, D-0663, D-0649):** the scope of a step is the place or places chosen in the lineage (D-0662); the single entry that creates a step is a step bar (D-0663); tick lines on every node of the lineage are not the target; D-0316 and D-0359 (every place ticked when the dialog opens) would be replaced, TO BE CONFIRMED (D-0649). The body below is unchanged.

> **Status note (2026-11-20, ledger D-0350):** refined, NOT BUILT: the tick lines are only distinct tables, the lowest level of the lineage that really has steps, each with its reach, plus a line for one plot only; a join that no plot reads is not offered (D-0346); every place starts ticked (D-0316), a place with another type too, with its type stated (D-0337); the places are found by the engine's plan (D-0325) and a walk back, forward and back again (D-0347); the dialog says "table changed" and "picture changed" per plot (D-0318). Point 6 ("the copy minus its marked audit steps must equal the original") is kept, with the file form of D-0332: the author's `steps` untouched and a second list `audit_steps` per tier, `audit_comment` as the reason (D-0329), tamper check by hash (D-0331); an audit recipe is a recipe of format 1 and those keys are refused in every other recipe (D-0354; DECIDED, not built). The walk may read, beside the engine's plan, a short fixed list of what a step itself writes, each reading checked against the plan, a disagreement shown grey with the reason (D-0351); a column is judged at the tier it is on, when both renames are within the same tier it is the same column (D-0352; what holds across two tiers: [not decided: a rename across two tiers]); a column recomputed under its own name is the same column, with a note (D-0353). Built today: exploration acts only on the data viewed (slice B); the audit writes at T3 of a plot with the old dialog.

**Status:** DECIDED by @evezeyl. The design: `.claude/design/home_audit_steps.md` sections 3, 4 and 5a (2026-11-12, P1, P3, P5, P7; 2026-11-13, point 22). Confirmed 2026-11-14 as R1 (channel M73, her words: "We decided the lineage for audit. For exploration it is only the data that is viewed. That is the rule."). Recorded here 2026-11-14 (ADR-SYNC-1). NOT BUILT (stage 2, STAGE2-SPEC-1; the recipe graph, RECIPE-GRAPH-UTILS-1).
**Supersedes:** ADR-099 point 4 (reach selector, levels 0 to 3, "remove samples by ID is early, at the sources"), point 6 as a mechanism (the key is information, not mechanism), point 7 sentence "Drops are not recommended outside plot level"; ADR-098 points 7 and 8 (a step propagated by "this plot / all / all except"); ADR-049 (propagation dialog, `plot_scope`).
**Keeps:** ADR-099 points 1, 2, 3, 8 to 16 as read in its reading guide.

**Decision.**
1. **Exploration** acts only on the data being viewed: a filter or column choice changes the table of the stage shown, nothing else; it is never saved or exported. Exploration has one plot, the Result, immutable (P2, handoff 2026-11-12).
2. **Audit** is the original recipe plus audit steps; a step changes data, not a plot. The user picks a field, an operator and a value or list; the software lists, as tick lines, every node of the lineage (backwards to the roots, forwards to every descendant) where the field exists; what is ticked is written, nothing else (5a points 3 and 7). The only automatic placement is "remove these entities from all tables". A step is written at T1 or T2 of a table or at T3 of a plot (5a point 4).
3. **Two kinds of step:** filter rows by a value or a list, and drop a column; drops follow the same logic as filters (section 4; 5a point 6; P3). The entity key is information (counts, suggestions, the join-break warning), not a mechanism; a recipe without a declared key keeps the full audit (5a points 3 and 18).
4. **One candidate step at a time**, previewed in a modal dialog; Apply with a reason adopts it; Cancel changes nothing (P3, section 3).
5. **Every stage can be viewed**, original and audit T1, T2 and T3; audit filters apply to the audit table shown; the originals never change; an audit never removes or overrides a recipe step (P7, section 3).
6. **[Superseded in part by ADR-108 (D-1292, D-1324): no audited recipe file exists; the session holds the copy of the original and the saved audit steps (hashed, D-1330), and HOME builds the copy with the audit steps in memory. "The copy minus its marked audit steps must equal the original" stays for that in-memory copy.]** **The audit steps live in a copy of the recipe**, which is the source of truth, with an append-only event log; the copy minus its marked audit steps must equal the original, otherwise it blocks (5a point 22, 2026-11-13).
7. A plot is affected when the content of its T3 differs; the order of steps is their position in the dataflow; checks run after Apply (5a points 10 to 12).
8. **Flags:** audit mode requires comparison, sessions and export; comparison requires the audit flag (P1, section 3).

**Note 2026-11-15 (S2-1, DECIDED by Eve, channel M116 "(a) and (a)"; built by PLOT-TABLE-ORDER-1, task/plot-table-order; the one full note, ADR-104 points here):** point 7 "the order of steps is their position in the dataflow" holds for the steps of one plot's audit list as follows. (a) **The recorded order is the order run**, everywhere: the HOME table, the HOME plot (also the Compare pane), the results bundle (`T3_data_<plot>.tsv` and its plot), the exported recipe and its re-run **[superseded by ADR-108 (D-1292, D-1311): no recipe is exported; an import and Restore rebuild the audited results]**, the check before an export. One function builds the frame, `audited_frame` in `app/modules/t3_audit_engine.py`; the order rule is `audit_steps_in_order` only. (b) **A step that cannot run is an error, never a skip**: a filter or drop on a column that does not exist, or that an earlier step removed, gives a plain error that names the plot, the audit step (its number and reason), the column, the step that removed it and the fix; the table and the plot show it in their place and the Alerts panel holds it; the export checks every plot before it writes anything and refuses (`EXPORT_NOT_CREATED.txt` names every failing plot). (c) **The filter dialog acts on the table after the plot's audited steps** (My view only), so it does not offer a column that an earlier step dropped; steps still pending are not applied, so a list that cannot run can still be recorded, and the engine then refuses it as in (b). Verified by `app/tests/test_step_order.py`, `test_filter_dialog_after_audit.py`, `test_audit_error_names_the_plot.py` and the browser file `test_shiny_step_order.py`. Also 2026-11-15: the audit step type `developer_raw_yaml` is removed (AUDIT-RAWYAML-REMOVE-1): a session file, an imported bundle or an audit list that holds one is refused with a message naming the step.


## ADR-106: The visualisation library follows the recipe standard (2026-11-14)

**Status:** DECIDED by @evezeyl on 2026-11-14, in the evening: "V1 to V10 are OK as recommended" (channel M72 point 2; `tmpAI/coordinator/progress_2026-11-14_session3.md` "EVE DIRECT" point 2, both labelled 2026-11-15 by a clock error). The plan and its evidence: `.claude/design/decisions_2026-11-14/viz_plan_for_eve.md` section 5. Recorded here 2026-11-14 (ADR-SYNC-1). BUILT: V5 only (VIZ-STANDARD-1, merge `70b01370`). The rest is NOT BUILT (task VIZ-STANDARD-1).
**Replaces:** the "Artist Parity Mandate" of `.claude/rules/rules_viz_factory.md` section 1 ("1:1 Functional Parity ... MUST"), written only in the rule file (commit `342f7980`, 2026-04-17) and never in this log. Eve approved the rule-file change with V9.
**Corrects a citation:** the rule files cite ADR-035 for Polars parity (`rules_data_engine.md` section 5) and ADR-036 for plotnine parity (`rules_viz_factory.md` section 1), and ADR-083 "Refines ... ADR-036 (Artist parity)". **ADR-035 is the gallery taxonomy and ADR-036 the ID sanitation pivot; neither holds a parity decision.**
**Consistent with:** ADR-100 (one checker, no hidden choice, `plot_engine` declared), ADR-104 (no silent error).

**Context.** Verified 2026-11-14 (plan section 3): 191 components (125 pass-through, 66 with own logic); layer parameters never judged; seven silent paths (a mistyped spec key or an unknown filter operator changes the picture without a message); HOME accepted a parameter the gallery refused; a drawing error reached the user as raw text; `plot_engine` read by nothing; 0 of 194 test recipes in format 1 and the integrity suite could not run.

**Decision** (the recommendation of each question, accepted):
1. **V1** A registry field `exact` / `modified` / `own`, shown in the help and the checker; no component is renamed.
2. **V2** An `exact` component equals the direct plotnine call, proved by a test for each; a `modified` one states its change.
3. **V3** Parameter lists are read from plotnine, in two steps: a compare test first, then reading from plotnine with a hand overlay for descriptions and choices.
4. **V4** One strict rule set for layer parameters (unknown, required, shape, allowed values), shared with the data steps, used by the checker and the engine; after V3.
5. **V5** The same full check at HOME as in the gallery (BUILT).
6. **V6** The silent paths become errors; ~~the two filter paths wait for D1 (ADR-104).~~ **[Corrected 2026-11-14 after review: D1 is decided (ADR-104 point 7: values typed at the source, the engine strict with a plain error). The two filter paths (a filter with an unknown operator, a filter with an unknown column: both draw all rows today) no longer wait; they close when the plot uses `modif_filter` (plan section 7, step 6). See `tasks.md` VIZ-STANDARD-1 for the state.]**
7. **V7** One error form: "what, which plot and layer, how to fix".
8. **V8** The factory refuses a plot engine it does not implement; the export records the plotnine version.
9. **V9** No parity "MUST": what is registered is exact, what is missing is listed, a test reports new plotnine objects at an upgrade; both spellings `color` and `colour` are accepted.
10. **V10** The 194 old test recipes and the dead integrity suite are dropped; each component's YAML example becomes its test, through a small generated recipe. This replaces RECIPE-MIGRATE-1 for those files.

**Not decided here:** V11 (the seed) and V12 (order of work). The seed: ADR-104 (a recipe seed holds; the default is OPEN).
**Polars side:** the "Polars Parity Mandate" of `rules_data_engine.md` section 5 is qualified by ADR-100 (DEC32: a `polars_` action is exactly Polars; DEC41: Polars methods without an action are deferred **[no longer holds, 2026-11-14: Eve said to start them now, channel M77 point 4, see the note under ADR-100 point 6]**). Whether the mandate is withdrawn like V9 is not recorded: Eve to confirm in the rule file.

**Note 2026-11-15 (Eve, channel M107 and M108): V1-B supersedes V1 (V1-A, 2026-11-14), and point 1 above is reversed for names.** Every true plotnine equivalent is named `plotnine_<name>`. A component with a documented change is `modif_<name>`, and the exact plotnine one stays registered next to it. A composite of several is `step_<name>`. No old name is accepted: an old name is refused with "did you mean <new name>" and the migration command. The field `exact` / `modified` / `own` stays, and a test checks that the prefix and the field agree. Eve: "the price of the transparency and reproducibility we opted for". Not built. The registry audit comes first; the rename waits for Eve to see the impact list (`.claude/tasks/tasks.md` section 7).


## ADR-107: The recipe gate of HOME: the structure is checked at start, the data when the recipe is chosen; a wrong FILE is refused, not the recipe (2026-11-29)

**Status:** DECIDED by @evezeyl on 2026-11-29 (her answers to Q-038 and to its points 1 to 3 in `FOR_EVE/QUESTIONS.md`; ledger `D-0760` to `D-0768`). BUILT on branch `task/d1-d2-checks-split` (commit `24ab67a0`), not yet merged to `dev`; the words on screen are PROVISIONAL. Written by an agent (RULES-SUPERSEDED-SWEEP, 2026-11-29); the decisions are hers, the wording of this entry is not.
**Supersedes:** ADR-094 on the HOME gate: its point 1 (the data check at start removes a recipe from the list), point 2 for data problems, point 5 (a named default with a bug makes HOME fall through to the first recipe that passes). Its points 3 and 4 (the contact), 7 (pre-release testing) and 8 (the ADR-079 wiring) stand. ADR-094 is marked in place; its text is kept as history.
**Refines:** `D-0698` (the D1 direction of 2026-11-27: its "a rejected recipe is taken back when its data appears, with no restart" is removed by `D-0762` and `D-0768`), the opening part of `D-0327` (a plot that cannot be drawn at opening refused the recipe: `D-0766`), `D-0741` (start with no recipe chosen, kept), `D-0745` (a table with no rows is valid, with a warning, kept).
**Builds on:** ADR-087 (a bad recipe never ends the app), ADR-104 (no silent error; the recipe is the scientific document).

**Context.** ADR-094 (2026-11-08) ran two checks on every recipe at start, the structure and the data, and a recipe that failed either was not in HOME's list. A recipe whose data is not there yet (the demo case "recipe first, data uploaded later", study `.claude/design/studies/demo_upload_study_2026-11/WHAT_HAPPENS_TODAY.md`) was therefore refused at start and could not be chosen. D1 (D-0698) listed such a recipe and re-ran the data check every 2 seconds so that HOME opened the recipe by itself when its data appeared. Her answers of 2026-11-29 change both: "The recipes should not be removed from the list" (D-0760); "So technically it is not the recipe that is refused - but the file that is refused." and "ADR-094 formulation is not good." (D-0763); the rule that HOME opens the recipe by itself is removed (D-0762) and there is no periodic check (D-0768).

**Decision.**

1. **The structure is checked once, at app start, for every recipe file found.** The structure check is the recipe checker and the engine's own load (`validate_data_analysis_recipe`: form, keys, steps against the registries, a missing included file, a YAML error). A recipe with a bug (its structure check fails, an included file is missing, a YAML error) is not in the list; it is shown under the selector with its reason and the contact person (D-0766). The contact is resolved as in ADR-094 points 3 and 4 (the recipe's `info.contact`, else the deployment's `branding.contact`, else nothing). Built: `Bootloader._apply_gate`, `_gate_one` (`app/src/bootloader.py:475-503`); the set of recipe files is the one found at start (a new recipe file needs a restart, as before).
2. **The data is checked when the user chooses a recipe and its data, never at start and never by itself** (D-0768). A recipe is never removed from the list because of its data (D-0760). Built: `Bootloader.data_status(name)` (`bootloader.py:505-526`), called by HOME when a recipe is chosen; the result is kept while the recipe files and the data files keep their size and modification time (only `stat` is read to know).
3. **A missing file waits, and is named.** A file the recipe needs and that is not there is normal: it must be provided for the recipe to work (D-0764). HOME shows the recipe as chosen, names each missing file and its table, builds and reads nothing, and says to provide the file (upload it in Data Import, or put it where the recipe expects it) and to choose the recipe again (`data_status_text`, `app/modules/data_analysis_recipe_validator.py:741-754`; `home_theater.py:1390-1397`). Missing or wrong is decided by whether the file the app reads for the table exists, not by the type of the error (`_file_problem_kind`, `data_analysis_recipe_validator.py:533-544`).
4. **A wrong file is refused as a FILE, with what is wrong and pointers** (D-0763). A file that is there and does not meet the recipe (an input column missing, a value that does not take its declared type, a step that cannot run on it) is refused; the sentence names the file and its table, gives the engine's reason, and points at what to check: the columns and types the recipe declares, a misspelt header or a stray value in a file made by hand, and the contact when the file is right (`wrong_file_text`, `data_analysis_recipe_validator.py:716-725`). The recipe stays in the list. An upload in Data Import is checked file by file before anything is written, all files or none (`ui_implementation_contract.md` section 9, unchanged). The checks of the ids never block (D-0763; the completion and the id warnings, `rules_data_analysis_recipe_structure.md` section 13). A table with no rows is valid, with a plain warning under the selector (D-0745, D-0764).
5. **A plot that cannot be drawn at opening keeps the recipe in the list and is reported** (D-0766: "a plot cannot be drawn at opening could be a file/data problem not a recipe problem"). The opening goes on with the other tables and plots; a notice names the plot and the reason and says it may be a problem of the data file; each plot or table that fails shows its own error in its place (`app/handlers/opening_handlers.py:153-160`, status `problems`). Nothing removes the recipe at opening any more (`Bootloader.reject_after_opening` is gone).
6. **The empty choice is always offered.** The first entry of the selector is "Choose a data analysis recipe", always (`Bootloader.recipe_selector_choices`, `bootloader.py:692-695`); the user can go back to it from any recipe and choose another (D-0765); going back forgets the recipe shown; a check of the gate never moves the user off it (`follow_gate`, `recipe_gate_handlers.py:27-42`). With the selector visible and no recipe named, HOME opens on it (D-0741, unchanged).
7. **The user chooses a recipe, then its data** (D-0762). When the recipe names its data (the default data) and the files are there, the recipe opens on that data: "for now because of development/demo needs" (D-0762). [As built, reasoned from the code: there is no separate control that chooses the data; the data is the file the recipe names, or a file uploaded in Data Import for a table of the recipe.]
8. **A named default with a bug** (`SPARMVET_DATA_ANALYSIS_RECIPE` or `default_data_analysis_recipe`) makes HOME open on the empty choice and show the error of the named recipe; no other recipe is opened for the user (D-0767; `recipe_start.initial_recipe`, `Bootloader.named_recipe_failure`, `home_theater.py:1373-1382`). With the selector hidden the app does not start, and the message names the problems and the contact (unchanged from ADR-094 point 5; `bootloader.py:647-656`). A name that matches no recipe file, and a hidden selector with nothing named, stop the app as before.
9. **No periodic check** (D-0768). The 2-second check of D1 is removed, with the rule that HOME opens a recipe by itself when its data is found (D-0762).
10. **Two recheck paths remain, both explicit, both of the STRUCTURE of the recipes whose files changed** (`Bootloader.recheck_changed_data_analysis_recipes`, `bootloader.py:570-593`): (a) after a save in BLUEPRINT (`app/handlers/blueprint_handlers.py:287`); (b) when the user chooses a recipe or changes user space (`recipe_gate_handlers._check_gate`, `app/handlers/recipe_gate_handlers.py:167-177`). A recipe that a recheck finds broken leaves the list (shown under the selector with its reason and contact); one that is repaired comes back. The data of a recipe is not part of a recheck: it is read again when the recipe is chosen (point 2).

**Consequences.**
- `bootloader.available_data_analysis_recipes` means "found at start and passed the STRUCTURE check"; `rejected_data_analysis_recipes` holds only recipes with a bug.
- A file uploaded or put in place while a recipe is chosen is seen when the user chooses the recipe again (the empty choice, then the recipe) or reloads the page; nothing opens by itself.
- Pre-release testing stays the first line of defence (ADR-094 point 7); how a recipe is tested before production (edge cases) is a task to study (D-0761).
- The rule texts that stated the old gate were rewritten in place and their old wording moved to `.claude/outdated/` (D-0769; manifest `.claude/outdated/manifests/wave_3_recipe_gate.md`). The folder is deleted (D-2001): read its files with `git show 1582817ac:<path>`.

**Open, not settled by these decisions (for the owner).**
- A recipe bug and a file problem cannot be told apart in every case (D-0765: "We will ways to distinguish what is what"). A step that cannot run on the data (for example a `polars_select` of a column that does not exist) is told today as a problem of the FILE, with "if the file is right, the recipe may need a change".
- After a recheck drops the recipe that is open (not the empty choice), the selector moves to the first available recipe with a notice (ADR-104, as built in `follow_gate`); D-0767 covers only the named recipe at start. Whether this case should go to the empty choice is not decided. Deferred to the BLUEPRINT design (D-0846, 2026-11-30): a "Check again" button, where HOME goes after a BLUEPRINT save, and a lasting line for failed plots. BLUEPRINT must not disturb HOME's work: the recipes BLUEPRINT edits are separate from the recipes HOME uses (D-0847).
- The problems found at opening are told in a notice (and the Alerts log) and in each plot's place; there is no lasting list of them in the theater.

---

## ADR-108: Export, import and session are one format; no audited recipe file is written (2026-12-13)

**Status:** DECIDED by @evezeyl on 2026-12-13 (her answers to items 198 to 205 and 211 to 218 of `FOR_EVE/QUESTIONS.md`; ledger `D-1290` to `D-1298`, `D-1311` to `D-1313`, `D-1315` to `D-1325`, `D-1330`). NOT BUILT: the build is the slices ES-1 to ES-7 of the design page `.claude/design/studies/export_as_session_2026-12/DESIGN.md` (section 10). Written by an agent (task ES-0, 2026-12-14); the decisions are hers, the wording of this entry is not. Where the design page and the ledger differ, this entry follows the ledger. The words on screen and the names of new fields are PROVISIONAL.
**Supersedes:** ADR-097 in its decisions 1 (two export modes), 4 (the forked copy of a join; decision 5 loses its object with it), 7 (verification warns, never blocks), and in part its decisions 3 (the import legs only inform), 6 (the import writes a new recipe file) and 8 (the notification of Mode 2), and its status note of 2026-11-20 (the export holds the audit recipe, D-0324, D-0333). ADR-099 point 8 in part (the forked recipe of the export through `t3_translator`). ADR-101 point 5 in part (the hash `AR` of the audit recipe file). ADR-105 point 6 in part (a copy of the recipe as the file that holds the audit). ADR-047's bundle structure in part (`recipes/<proj>/`). The seed notes of 2026-11-15 at ADR-090 and ADR-097 in part (the audit recipe that holds the seeds), and the words "the exported recipe and its re-run" of the 2026-11-15 note of ADR-105. Each is marked in place with `Superseded by ADR-108`; their text is kept as history.
**Ledger lines replaced (named by the deciding lines themselves):** D-0298 (two ticks; by D-1315), D-1268 (the audit recipe as one file in `final_audited/`; by D-1292), D-0977 and D-0492 where they ask for an audit recipe file (by D-1292), D-1272 where it lets an altered file through (by D-1296), the second sentence of D-0622 (by D-1311), D-0743 (changed by D-1325), D-1062 (refined by D-1325).
**Builds on:** ADR-090 (the same data and recipe give the same result), ADR-093 (every handoff between user spaces is file-based), ADR-104 (no silent error), ADR-105 (the audit is the original recipe plus audit steps).

**Context.** As built on 2026-12-13 (design page section 1, code read at file:line there): the export had two ticks, Publication and Reproducibility (D-0298). The Reproducibility part held a recipe with every audit step baked in, without audit ids, and a copy of each data file; an export made in Audit mode also wrote `audit_recipe/<id>_audit.yaml`. The bundle import made a session whose recipe copy was that baked recipe, so the audit steps came back as the recipe's own steps and were no longer shown as audit steps with their reasons and places (design finding F1). Its four verification legs only informed (D-1272). The session zip of Session Management was a second format with a second reader: it carried no audit log (F2) and did not check the hash of the audit steps (F3), and Restore only warned when that hash did not match. Her answer (D-1292): "one format for export, import and session."

**Decision.**

1. **One format** (D-1292). There is one format for export, import and session. The export holds the session as it is (the original recipe, the data, the audit steps); an import reads it as a session.
2. **One bundle, always whole, always reimportable** (D-1315, which replaces D-0298; D-1321). There are no tick boxes. Every bundle holds the plots, the report, the tables, the audit steps when there are any, the original recipe and the original data, and it can be imported again with no extra step or check in the interface (D-1315). Every bundle holds the session part (D-1321): the session folder as it is (the register, the copy of the original recipe, the data copies, every save of the audit steps), put into the bundle unchanged; nothing inside it is written at export (C1 of the design, confirmed by D-1324). The data are stored once, as the session's own copies (D-1292, D-1315; the 'data once' of D-0492 stands, the part of it that D-1292 does not replace). When no session was saved, the export builds a session folder in a temporary place at export time and removes it afterwards; where sessions are on, the session is saved as today (D-1321).
3. **No audited recipe file is written, anywhere** (D-1292; C2, confirmed by D-1324). Not in a bundle, not in a session, not in the recipes folder. HOME builds the audited recipe in memory from the session's copy of the original recipe and its saved audit steps (as built: `audit_copy_for`, `app/modules/audit_places.py:145`). Audit ids and `info.audit_of` exist only inside a session (D-1290): a recipe that holds them is refused in the recipes folder and in BLUEPRINT, and a session copy that holds them is refused at import and at Restore (C2). The recipes folder holds templates only, and templates are never read as sessions (D-1290, D-1295). The export text that tells the user to put the audit recipe in the recipes folder is removed (D-1290). Restore and import run the recipe check with the profile `audit` on the session's copy and refuse a copy that fails it (D-1313); an audit step that stands before one of the recipe's own steps in a tier is refused (D-1294). The comment of an audit step is "<reason>; Note at this place: <note>; <date>", the date being the day only (D-1291, D-1312); it is understandable without `audit_steps.yaml`, which is the record of the audit and keeps the mark "User verified" (D-1291, D-1311).
4. **One layout and one reader for every import; four buttons** (D-1317, D-1298). Four buttons stay: export and import of the bundle, export and import of the session; each import button accepts either zip. An import is a session import with its own checks; no reader is kept for the old bundle format (D-1298): such a zip is recognised and refused with one plain line (C10, confirmed by D-1324). The import reads only the session part; the results are outputs and are not read; it is all or nothing: every check runs before anything is written, and a refusal writes nothing (C6, confirmed by D-1324). The audit steps of the session are read and applied again whenever they exist (D-1324). [Reading, not decided: the import never opens the session, the user presses Restore (as built for the session zip; the design page's reading of D-0950, not a separate ledger line).] The import writes a session and nothing else, never into a live state (ADR-093 holds).
5. **The audit log is carried and continued** (D-1318). The session part carries the audit log of the session; the import continues it with one new record kind, "imported" (an addition to the closed list of record kinds of D-0679, approved by D-1318). The copy of the log inside a bundle ends just before that export's own record (D-0929, unchanged).
6. **The audited tables are kept** (D-1319). `T1_data_audited.tsv` and `T2_data_audited.tsv` stay beside the original tables (D-0619; the file names stay PROVISIONAL as D-0619 says).
7. **The report is the reminder of what changed** (D-1320, D-1292). The report holds no "recipe as run" listing and no full recipe. Its audit table lists, for each change, where it was made, why (the comment), the number of samples removed, the plots affected by name, and the date. The report and the audit steps list (`audit_steps.yaml`) show what was done, where and why (D-1292). [Reading, not a ledger line: "the recipe with the audit steps is the proof" (D-1320) is read under D-1292 and C2 as the session's copy of the original recipe plus its saved audit steps, not as a file.]
8. **The checks** (D-1330, D-1296, D-1324).
   - The hash of a session's audit steps covers the audit steps plus the Reshuffle seed pins as stored in the session file (the save definition), at save, export and import (D-1330).
   - Audit steps that do not match their hash are refused with a plain line, at Restore and at import, as for the data and the recipe; a session file with no hash is refused like one whose hash does not match; no older file gets an exception (D-1296, which replaces D-1272 where it let an altered file through).
   - The readable list `audit_steps.yaml` and the other output files (tables, plots, report) get a fingerprint too (D-1324). What the import does with them is listed under "Open" below.
   - An export whose session folder does not match its own run record (`effective_run.yaml`: recipe copy, data, audit steps) is refused at import (C8, confirmed by D-1324).
   - The key check of the export stays and also refuses the export (nothing exported) when the newest save's steps differ from the steps the view shows (C4, confirmed by D-1324).
   - What a hash proves (C13, confirmed by D-1324): it shows an edit made by hand or by accident; it cannot stop a person who recomputes it. The documentation says so, and says that the files of a session or an export are not to be edited by hand (D-1296).
   - The version check of an imported session is unchanged: another app, polars or plotnine version is refused (D-0961).
9. **Import and export are each switched on per setup** (D-1322, which applies D-0030). A server may let people export and inspect results without allowing any import. Off means no import buttons, and the app refuses an import on the server side too. The setting itself is OPEN: its name, what it covers and its value in each app features file are `FOR_EVE/QUESTIONS.md` item 221; this entry does not choose it.
10. **A separate selection export, not reimportable** (D-1316). Besides the bundle, a second export in which tables and figures are chosen one by one, in an accordion; for plots and the report, format, quality and file type are selectable as before. After an audit the audited files are named `_audited`, and a short list of the audit steps and their reasons goes with them. Same content as the bundle, with no duplicates. Timing: later, when the app is revised, or now if it can be done (D-1316).
11. **Duplicates** (D-1325, which changes D-0743 and refines D-1062). A session is a duplicate when it has the same recipe, the same main data AND the same audit steps; a duplicate is refused, and the user reuses the stored session or deletes it and imports again (D-0743 on this point). When the audit steps differ, the user can keep both. The session list shows who last changed each session and when.
12. **What is lost, and accepted** (D-1311). There is no single recipe file that runs the audited analysis by itself, without the app's audit code. The export (the audit steps, the original recipe and the original data) is applied again by an import into the app, on the same or another computer, then Restore. There is no headless or automatic rerun of an audit: audit steps are added interactively and belong to one dataset; what should apply generally is changed in the recipe. The second sentence of D-0622 ("The full audit recipe can be exported and run independently") is dropped (D-1311). [Reading of an agent, not a ledger line: neither the old nor the new bundle reruns without SPARMVET, and an import refuses another app, polars or plotnine version (D-0961).]
13. **Seeds** (C7, confirmed by D-1324). The Reshuffle seed pins travel in the saves of the audit steps (and in their hash, D-1330); the recipe's own seeds travel in the recipe copy. Nothing bakes a seed into an exported recipe.
14. **The app removes nothing on a user's own machine** (D-1323). The temporary session folder of point 2 is the export's own scratch and is removed by the export (D-1321). The clean-up of old sessions on a server is OPEN (D-1323: proposed for the many-users study).

**Alternatives not chosen** (design page section 8). Two ticks with the session folder always in the bundle and its data only with the Reproducibility tick (O1 b; D-1315 chose one whole bundle). One import button in Session Management (O2 a; D-1317 kept four). An audit log not carried, or carried for reading only (O3 b, c; D-1318). Dropping the audited tables (O4 b; D-1319). A command-line rebuild of the audited results, or a read-only audited recipe file in the bundle (O5 b, c; D-1311 chose a, and c contradicts D-1292). A "recipe as run" listing in the report (O6 a; D-1320). No session part when no session was saved (O7 a; D-1321 chose b).

**Consequences.**
- The bundle no longer holds `audit_recipe/`, `data_analysis_recipes_reproducibility/` or `data_reproducibility/`; the Reproducibility tick goes. The code that wrote the exported audit recipe and the baked recipe, the bundle importer of ADR-097 and their tests are removed (slice ES-6 lists them); the `_audit` suffix and the room it takes in the name budget go to the names study (D-1307), with the two meanings of `audit_of` (a session id in the register, an original recipe in `info.audit_of`; C12, confirmed by D-1324).
- Restore turns the warning on a steps-hash mismatch into a refusal (slice ES-1; as built today the warning is in `app/handlers/session_handlers.py`, around lines 1100 to 1115).
- The hash `AR` of D-1276 (the generated audit recipe) has no object; `Rec` stays for HASH-REC-BUILD (C14, confirmed by D-1324).
- The recipe switch of D-0690 (HOME reads the original or the audit recipe) has no object: RECIPE-SWITCH-AUDIT-RECIPE is closed as dissolved (C5, confirmed by D-1324; D-1292, D-1295).
- Ledger lines that still ask for an exported audit recipe and that D-1292 does not name (design page section 7: D-0102 export part, D-0148, D-0187, D-0193, D-0324, D-0328, D-0331, D-0333, D-0339, D-1051, D-1126) get a mark "replaced in part" by a scribe (C3, confirmed by D-1324); no ledger line is rewritten.
- Raw data always leave the app in a bundle (D-1315).
- The UML model is checked against this entry (C11; workspace standard, UML and ADR sync) in slice ES-7; ES-0 did not check it.

**Open, not settled by these decisions (for the owner).**
- The setting that switches import (and export) per setup: its name, what it covers, its values (`FOR_EVE/QUESTIONS.md` item 221; D-1322 decides the behaviour, not the setting).
- "The number of samples removed" in the report's audit table: rows removed, samples removed, or both (`FOR_EVE/QUESTIONS.md` item 222; D-1320 asked that the code be checked).
- The warning about raw data (D-0301) was a line beside the Reproducibility tick, which goes (D-1315). Where the warning stands now is not decided.
- The fingerprints of `audit_steps.yaml` and of the output files (D-1324): no ledger line says whether the import checks them, or refuses a bundle when one does not match, since the import does not read the results (C6). [Reading, not decided: they are recorded in the run record, which C8 checks against the session folder.]
- A carried audit log whose hash chain is broken: the design reads D-1296 as a refusal (option O3 a); no ledger line states it.
- The clean-up of old sessions on a server (D-1323; many-users study).
- The fields of the register event and of the log record "imported", and every refusal line: PROVISIONAL.

---

## ADR-109: BLUEPRINT is rebuilt as a whole on a shared core; what it replaces in ADR-039, ADR-040, ADR-075, ADR-076 section 3 and ADR-082 (2026-12-17)

**Status:** DECIDED by @evezeyl (ledger lines named in each point; the design page is `.claude/design/spaces/BLUEPRINT.md`, sections 15 and 8). BUILT: the new screen, `app/blueprint/`, replaced the old one at BP-S21 (merged 2026-12-17, commit 74d4059c). Three points of the screen are decided and being built as separate tasks (point 6). Written by an agent (task BP-D2); the D-numbers are those of the design page and the ledger, none is new.
**Supersedes:** points of ADR-039, ADR-040, ADR-075, ADR-076 (section 3) and ADR-082, listed in the table below. Their texts stay; each changed point carries "Superseded by ADR-109".
**Builds on:** ADR-045 (the Two-Category Law), ADR-071 (positive inclusion), ADR-077 (the flag cascades), ADR-093 (every handoff between user spaces is a file), ADR-100 (recipe format 1), ADR-104 (no silent error).
**Also superseded (D-1406, Eve, question 243):** ADR-074 on the point of `get_plot_ids_in_group` (it went with the retired navigator, BP-S21, D-1140); the entry and the point carry "Superseded by ADR-109". The rest of ADR-074 stands.

**Context.** ADR-039, 040, 075, 076 and 082 describe the first BLUEPRINT: a screen of about 5,300 lines in `wrangle_studio.py` and `blueprint_handlers.py`, a TubeMap, a 3-column contract viewer, an Apply gate, a Joint Designer, a chat helper with tool calls, and BLUEPRINT's own rules for what a recipe may hold. Eve decided to rebuild BLUEPRINT as a whole (D-0885, D-1105), with no shim and no repair of the old code (D-0031, D-1140). The new design is the page `.claude/design/spaces/BLUEPRINT.md`.

**Decisions.**
1. **A whole rebuild; the old screen goes at once.** The new screen replaces the old one with no tab and no switch (D-1368). The old code is retired and leaves a tombstone, not a copy (D-0885, D-0031; list: design page section 9).
2. **A core without Shiny, with a layered import rule.** What BLUEPRINT may import is a rule with a boundary test (D-1136). The build of tables and plots is shared with HOME in `app/shared/` (D-1137). `app/blueprint/` holds BLUEPRINT's own code and imports the libraries and `app/shared` only.
3. **The recipe is held as text.** Each edit is re-read and compared with the expected recipe, else refused; the comments of the file are kept; no new YAML library (D-1139, D-0174). Each change is one edit of an edit list, with undo and redo. BLUEPRINT has its own place and sessions, never HOME's recipe folder (D-1144, D-0847, D-1025).
4. **One judge, forms from the specification.** The checker (`recipe_check`) is the only judge of what a recipe may hold; the forms are generated from `recipe_spec.yaml` and the registries; the field `context` is removed from the action entries; the actions offered at a place come from `actions_at(place)` (D-1140, D-1198, D-1154).
5. **BLUEPRINT informs and never blocks the building.** The check runs after each change and "What HOME would say" is HOME's own gate; the export for HOME is refused only when HOME would refuse the recipe (D-0009, D-0079, D-1142). The problems of the check go to ONE place, HOME's Alerts panel in the left panel (D-1383, refined by D-1394), and a fixed problem leaves it (D-1395). [Superseded by D-1412 (Alerts per user space, 2026-12-17): the problems go to BLUEPRINT's own Alerts panel, not HOME's.]
6. **The screen** (design page 8.1): the left panel holds the tree of the recipe parts and the Alerts panel; the centre holds the lineage map as a foldable block above the tabs (D-1385; its action bar stays under it, D-1384) and the tabs Table, Plot, Recipe text and Claude (D-1364); the right panel holds the form of the part. The script that draws the map is shared with HOME and tested in both (D-1386); it lives directly in `app/src/www/` (D-1396). **Being built when this was written:** the removal of the Problems tab (D-1394), the Alerts-only rule (D-1395) and the move of `lineage_view.js` from `app/src/www/shared/` to `app/src/www/` (D-1396) are separate tasks (BP-ALERTS-ONLY); until they merge, the model and the page name the path that exists.
7. **One executor for the preview.** The table and the plot of a half-built recipe are made by the shared build in a folder of BLUEPRINT's own, step by step, with the failing step named in plain words (D-1137, D-0176). Tier 3 may be authored as a plot's own steps (D-0063, D-0306).
8. **Branching, joins and tables.** A branch is made at the end of a tier (D-1145, D-1149); a join is the generated form of its step; a table is added to an open recipe from a data file with the same column-type check as a new recipe (D-1381); a new recipe starts from data files with one scaffolder in BLUEPRINT (D-1163, D-1188).
9. **The Claude helper** is a specialised recipe agent with short instructions (a fixed part and the detail of the edited place, D-1138, D-1141), a tab of the centre (D-1364); the command line runs with `--setting-sources ""` (D-1150); the API and the command line are both allowed by the deployment (D-1143, D-1146, D-1152, D-1157); it is sent the whole recipe, and each time data rows would be sent the app asks again (D-1389, D-1391); it changes only the recipe being worked on (D-1388). That the helper proposes edits and the user applies or discards them is PROVISIONAL: no ledger line says it (design page 17).
10. **The flags keep their names** and switch the new screen: `blueprint_enabled`, `data_analysis_recipe_edit_enabled` (the recipe text is editable only with it), `blueprint_agent_enabled` (ADR-076 section 6, ADR-077).

**What this supersedes** (the old text stays where it is, marked):

| Old point | Superseded by | Replaced by |
|---|---|---|
| ADR-039: the right sidebar as the "Active Blueprint Stack"; the stacked live preview (plot over data); the Mermaid/SVG map | points 6 and 7 | forms in the right panel; tabs Table, Plot, Recipe text; the shared lineage map of the centre. The map-first idea and the click that focuses the screen stand |
| ADR-040 point 1 (two TubeMap levels), point 2 (the 3-column contract viewer, with `output_fields` and `final_contract`), point 4 (`pre_plot_wrangling`) | points 4, 6 and 7 | one map and the tree; forms; a plot's own tier 3 (D-0063, D-0306). Point 3 (the two-way workflow) is a user need that the map keeps; it is not marked |
| ADR-075 section 1 (the field `context` of `ui_schema`), section 5 (position rules enforced by BLUEPRINT), section 6 (the Apply gate and edit or remove after Apply), section 8 (the searchable action picker) | points 3, 4 and 5 | the checker as the only judge; `actions_at(place)`; each change one edit, shown with its check, never blocked |
| ADR-076 section 3 (the three knowledge layers of the agent) | point 9 | the recipe agent's instructions: a short fixed part and the detail of the edited place |
| ADR-082 section 1 (layers L1, L3, L4 as built: the contract viewer, the Glimpse on Apply, the 20-step undo); Q1 (preview on Apply only); Q3 (a branch "at a chosen node": now at the end of a tier); Q5 (the Joint Designer pane); Q6 (the sidebar inventory list); section 5 (the form architecture unification mandate) | points 3, 4, 7 and 8 | the edit list with undo and redo; the preview after each change; the generated join form; the tree; forms generated from the specification. Q2 was already superseded by D-0063 |

**Alternatives not chosen.** Repairing the old screen (D-0885: the rebuild is whole); two screens side by side with a switch (D-1368); the lineage map in the left panel (D-1145; replaced by D-1385); a Problems tab inside BLUEPRINT (D-1383, D-1394).

**Consequences.**
- The retired code is `app/modules/wrangle_studio.py`, `app/handlers/blueprint_handlers.py`, `app/modules/blueprint_plot_view.py`, `blueprint_tier_refusal.py`, `plot_defaults_form.py`, and in `libs/blueprint_arch/src/blueprint_arch/`: `agent_adapter.py`, `agent_context.py`, `agent_tools.py`, `agent_tool_parser.py`, `blueprint_mapper.py`, `data_analysis_recipe_navigator.py`, `group_plot_manager.py`, `join_designer.py`, `schema_registry.py`, `widget_text.py`. `blueprint_arch` keeps `draft_session.py` and `recipe_agent.py` (and `new_recipe.py`, which the design page lists for removal).
- The UML model, the design page, `current_limits.md` and the user pages are drawn for the new screen (task BP-D2).
- Not marked here and still to be checked against the design page by the reviewer: ADR-076 sections 1, 2, 4 to 7 (the adapters, the configuration, the data toggle, the proposal discipline, the flag, the creation report), changed in part by D-1143, D-1146, D-1150, D-1152; ADR-082 sections 2a, 3 and 6.
