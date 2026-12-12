# TEST_LAB — Data Utility & Testing Suite

**Type:** User space  
**Status:** Code exists (checked 2026-11-07), built before recipe format 1 and not yet adapted to it; a first version of TEST_LAB (with BLUEPRINT) goes into the app now (D-1166, 2026-12-10; it replaces in part the deferral of D-0896, D-1098, D-1104). TEST_LAB is for scientists and developers in the release (the set check and the reformatter for scientists) and stays gated in the deployment (D-1158); one switch `test_lab_enabled` covers all its tools: on in the release, off in web-demo and in the pipeline deployments (D-1185). Detailed design, which wins over the older text of this page where they differ: `.claude/design/studies/testlab_2026-12/round4/design.md` (decisions D-1147 to D-1196, D-1201, D-1202). Whether each piece is built is not checked here; the build tasks are in `tasks.md`. Of the older text below: the scaffold has moved to BLUEPRINT (D-1163), and every function is kept (D-1187). The six tools are implemented and wired: Reformatter,
ID Reconciliation (`libs/id_reconciliation/`), Anonymiser, AquaSynthesizer, Data analysis recipe
Scaffolding, and the Excel/XLSX Extractor (`libs/test_lab/src/test_lab/*.py`,
`app/handlers/test_lab_handlers.py`, 990 lines; 94 passing tests in `libs/test_lab/tests/`).  
**Last updated:** 2026-05-05

---

## Purpose

TEST_LAB is a collection of small, focused utilities that help users prepare data for the app and test the app itself. It is not a single coherent workflow — it is a toolbox. Each tool solves one specific preparation or validation problem.

Primary audiences:
- **Data stewards** who need to reformat, clean, or anonymise data before loading into HOME.
- **Developers / testers** who need synthetic datasets (with controlled errors and edge cases) to validate the app's behaviour.
- **Data analysis recipe authors** who want a boilerplate starting point generated from their actual file structure.

---

## User Functionalities

### Data Reformatting

| Functionality | What the user can do |
|---|---|
| **XLSX → TSV** | Convert a multi-sheet Excel file to individual TSV |
| **CSV → TSV** | Reformat CSV files to TSV (standardise delimiter) |
| **Bulk reformat** | Process a folder of files in one operation |

### Data analysis recipe Scaffolding

> **The scaffold moves to BLUEPRINT: one scaffolder (D-1163, 2026-12-10).** The table and sections below that describe the scaffold in TEST_LAB are the older design; the scaffold's new home is BLUEPRINT (`.claude/design/spaces/BLUEPRINT.md`). Whether the move is built is not checked. Old wording kept in place as the record of what the scaffolder does.

| Functionality | What the user can do |
|---|---|
| **Boilerplate data analysis recipe from files** | Point TEST_LAB at a set of data files; it reads column names and types and generates a skeleton data analysis recipe YAML with correct column references, recognizing data types, ready to edit in BLUEPRINT |
| **ID reconciliation + primary key selection** | After reconciling IDs across files, user selects which columns are primary keys (ID as join keys, must be unique). ID cleaning id transformations are automatically baked into the boilerplate data analysis recipe as tier1 wrangling steps |

**Composite / secondary keys:** BLUEPRINT's Join Designer already supports composite keys (`"on": ["col1", "col2"]` or asymmetric `left_on` / `right_on`). TEST_LAB's ID Reconciliation Engine handles **single-key matching only** — composite key scenarios are defined directly in BLUEPRINT's Join Designer after boilerplate generation.

**Boilerplate output format:** The boilerplate is a **ZIP archive** following the basename mirroring standard (`rules_data_analysis_recipe_structure.md §1`). Contents: a master YAML with `!include` tags + subdirectory fragments (`input_fields/`, `wrangling/`, `assembly/`). Structure is identical to the reference data analysis recipe `testing/recipes/1_test_data_ST22_dummy.yaml`. Single flat YAML is not used for data analysis recipes that include join steps.

### Anonymisation (PROCESS 1: Real Data → Reversible Mapping)

Anonymisation takes a data file with an ID column and replaces all ID values with consistent synthetic equivalents. The same original ID always maps to the same anonymised ID. Mappings are output as TSV files (no access control system built in — deferred future enhancement; TSV format chosen to remain compatible when access control is added). **Anonymisation handles ID/key columns only** — the rest of the data is passed through unchanged (except personal info columns, which are stripped from anonymised output and bundled into the mapping TSV).

| Functionality | What the user can do |
|---|---|
| **Anonymise ID column** | Take a file with an ID column; replace all ID values with consistent synthetic equivalents. Same original_id always → same anon_id (preserves joins across files). Safe to share, reversible by authorized users |
| **Mapping TSV storage** | Store original_id → anon_id mapping (TSV), including any stripped personal info columns (name, address, etc.). No access control system built in — user keeps this file and shares only the anonymised output |
| **De-anonymisation via BLUEPRINT** | No dedicated de-anonymisation tool needed — restore original IDs by joining anonymised data with mapping TSV in BLUEPRINT (join on anon_id). Instructions provided in TEST_LAB output summary |
| **ID pattern for synthetic IDs** | Choose how synthetic IDs are generated: simple sequencing (ANON_0001, ANON_0002, ...), hash-based, or custom pattern |
| **Ensure ID consistency across files** | When anonymising multiple related files with the same ID column, same original_id maps to same anon_id everywhere (required for joins to remain valid post-anonymisation) |

### Synthetic / Test Data Generation (PROCESS 2: Schema → Fresh Data)

Synthetic data generation creates independent, fresh data matching a schema. No mapping to originals — used for testing or safe sharing without reversibility concerns.

| Functionality | What the user can do |
|---|---|
| **Generate synthetic data from schema** | Define column names, types, constraints — system generates plausible synthetic data. Built on `AquaSynthesizer` (`libs/test_lab/`). Two modes: **Demo** (clean realistic data) and **Stress test** (with controlled error injection) |
| **Generate synthetic data from example** | Upload real data — system learns schema + distributions per column (type, range, allowed values), proposes a generation config for user review; user adjusts, then generates. No link to original data |
| **Control synthetic distributions per column** | Two-step flow: system proposes config → user adjusts before generating. Extend allowed values beyond source data (diversity). YAML config saved for reproducibility and human adjustment after experience |
| **Inject controlled errors / edge cases** | Error types: missing values (null, messy strings like "-", "N/A"), wrong types (string in numeric column), duplicate IDs, PK mismatches across files, out-of-range values, empty groups, single-row groups. Schema-level errors: missing column, wrong column name, extra column. All error types configurable by rate/column |
| **Named error scenarios** | Save full generation config (schema + distributions + error injection) as named YAML file. Reload by name to reproduce exactly — regression test suite for the app |

### ID Reconciliation Engine (for Data analysis recipe Scaffolding & Data Ingestion)

| Functionality | What the user can do |
|---|---|
| **Multi-file ID alignment** | Upload 2–6 files with candidate ID columns; the engine analyzes format compatibility, groups compatible files, and suggests matching sequence |
| **Pairwise ID matching** | For each file pair, view side-by-side table of IDs with match status (exact, pattern-based, unmatched); certainty score per pair (not global) |
| **Pattern-based matching suggestions** | Engine suggests transformation rules (prefix/suffix removal, delimiter extraction, case normalization, substring extraction, regex); user verifies each match < 100% certainty |
| **Recode workflow** | If pattern matching insufficient, user can clean problematic IDs (trim, extract, normalize, custom regex); engine re-runs matching after cleaning |
| **id transformation storage** | Save declarative id transformation (YAML format) with human-readable audit log for reuse on future imports of same file types |
| **Progressive processing** | Process full file using Polars LazyFrame streaming (memory-efficient); display results in manageable chunks sorted by certainty descending; verify button per chunk; user can bulk-accept 100% exact matches or review individually; engine re-runs pattern detection on remaining unmatched after each acceptance round |
| **Many-to-many detection & suppression** | Flag true many-to-many (one source ID matches multiple distinct target IDs); offer option to suppress and continue — user must provide written reason for bypassing the warning |

**Workflow modes:** Standalone tool (user starts from ID reconciliation and downloads id transformation + outputs) or **continuation** (engine output feeds directly into Data analysis recipe Scaffolding boilerplate generation without re-upload).
---

## ID Reconciliation Engine — Detailed Design

**In plain terms (Eve, 2026-11-08):** "when people are trying to match different data to
make join - each dataset has a column that will be used for the join but the match is not
exact, its to try to help get the instructions that will allow to correct the id registered
in those column to be able to match those, and there is a manual step where people have to
confirm or not." That is exactly what §"Purpose & Scope" and §"Workflow: Pairwise Matching
Example" below describe — recorded here in Eve's own words as the standing answer, so this
doesn't need re-explaining.

### Purpose & Scope

The ID Reconciliation Engine is the foundational tool for **Data analysis recipe Scaffolding**. Before TEST_LAB can generate a boilerplate data analysis recipe, join keys must be validated across all input files. The engine:

1. Analyzes ID formats across multiple files
2. Suggests compatible file pairs and matching order
3. Performs pairwise matching with per-pair certainty scores
4. Requires user verification for all matches < 100% (100% = exact string match only)
5. Generates reusable id transformation
6. Flags data quality issues (many-to-many relationships)

**Integration point:** Data analysis recipe Scaffolding workflow calls the ID Reconciliation Engine as step 1 before boilerplate generation.

### Workflow: Pairwise Matching Example

```
User uploads: metadata.tsv (sample_id column) + amr_results.tsv (S_id column)
              │
              ├─ PRE-CHECK: Analyze formats
              │   - Detect column types (displayed for info; ID columns always
              │     processed as categorical/text for matching regardless of type)
              │   - metadata: "sample_S001", "sample_S002", "sample_S999"
              │   - amr_results: "S001", "S002", "S999_QC_pass"
              │   ✓ Formats are compatible (IDs are present in both)
              │
              ├─ PHASE 1: Exact Match
              │   Left ID          │ Certainty │ Right ID
              │   sample_S001      │    100%   │ S001 ✓
              │   sample_S002      │    100%   │ S002 ✓
              │   sample_S999      │      0%   │ ??? (unmatched)
              │
              ├─ PHASE 2: Pattern Detection
              │   Engine suggests: "Left has 'sample_' prefix"
              │   Applied transformation: remove_prefix("sample_")
              │   sample_S999 → S999 → ??? (still no match in right)
              │
              │   Engine suggests next: "Right has '_' delimiters; extract first field"
              │   Applied transformation: extract_delimiter("_", position=0)
              │   S999_QC_pass → S999 → MATCH with transformed left ID
              │   Certainty: 87% (pattern-based, not exact)
              │
              ├─ PHASE 3: User Verification
              │   100% matches (exact string match) → auto-accept (user can override)
              │   87% match → MUST verify:
              │     "sample_S999 → S999_QC_pass. Is this correct? [Yes/No/Manual Pick]"
              │   Unmatched → User choice:
              │     "Leave unmatched" | "Manual pick from list" | "Needs cleaning"
              │
              └─ OUTPUT: id transformation (YAML)
                 - Matched pairs: 452/455
                 - Unmatched source: 3
                 - Transformation steps applied
                 - Audit log of user decisions
                 - Id transformation saved for reuse on future imports
```

### Design Decisions Locked

#### 1. Certainty Scoring (Per Pair, Not Global)

Each ID pair receives an individual certainty score:

| Score | Meaning | User Action |
|---|---|---|
| **100%** | Exact string match | Auto-accept (user can override/reject). Promoted to "verified" status. Unverify option available if false positive later detected. |
| **95%** | Pattern match (e.g., remove prefix, extract from delimiter) | MUST manually verify each pair. On confirmation → promoted to "verified" status. Unverify option available. |
| **80%** | Fuzzy match (`rapidfuzz` token-set ratio — handles rearranged ID segments; certainty = normalised score 0.0–0.99) | MUST manually verify each pair. On confirmation → promoted to "verified" status. Unverify option available. |
| **0%** | No match found | User decides: leave unmatched, discard this ID, try manual pairing, or recode |

**Critical rule:** No false positives allowed. Any match < 100% requires explicit user confirmation.

#### 2. id transformation Format (Declarative + Audit)

Stored as YAML for reusability and auditability:

```yaml
id_id_transformation:
  metadata:
    source_file: "metadata.tsv"
    target_file: "amr_results.tsv"
    source_id_column: "sample_id"
    target_id_column: "S_id"
    created_at: "2026-05-20T14:30:00"
    verified_by: "eve"
  
  transformation_steps:
    - step: 1
      action: "remove_prefix"
      pattern: "sample_"
      applied_to: "source"
    - step: 2
      action: "normalize_case"
      applied_to: "source"
    - step: 3
      action: "extract_delimiter"
      delimiter: "_"
      position: 0
      applied_to: "target"
  
  match_summary:
    total_source_ids: 455
    total_target_ids: 454
    matched_pairs: 452
    unmatched_source: 3
    unmatched_target: 2
  
  audit_log:
    - "Step 1: Removed 'sample_' prefix from 455 source IDs"
    - "Step 2: Normalized case (no IDs changed)"
    - "Step 3: Extracted first field from 454 target IDs"
    - "Exact matches after transformation: 452"
    - "User manually verified 452 matches (all >= 95% certainty)"
    - "Unmatched source IDs: S998, S997, S996 (no corresponding target)"
    - "Unmatched target IDs: CONTROL_001, BLANK_001 (expected — not samples)"
    - "User decision: Leave unmatched IDs as-is (data quality note added)"
```
Id transformation is reusable: future imports of the same file types apply these steps automatically.

#### 3. Visualization: Side-by-Side Table

Table is **sorted by certainty descending** (100% first). Results are displayed in chunks (default 50 rows per chunk, configurable).

```
╔════════════════════════╦════════════════════════╦════════════╦══════════════╗
║  Source ID (left)      ║  Target ID (right)     ║ Certainty  ║  Action      ║
╠════════════════════════╬════════════════════════╬════════════╬══════════════╣
║ sample_S001            ║ S001                   ║  100%      ║ ✓ Verified   ║
║ sample_S002            ║ S002                   ║  100%      ║ ✓ Verified   ║
║ sample_S999            ║ S999_QC_pass           ║   87%      ║ ? Review     ║
║ sample_S998            ║ ❌ UNMATCHED          ║    0%      ║ ? Action req ║
║ sample_S997            ║ ❌ UNMATCHED          ║    0%      ║ ? Action req ║
╚════════════════════════╩════════════════════════╩════════════╩══════════════╝
  [ Bulk-accept all 100% matches ]    [ Accept chunk ]
```

**Review strategy:** Accept the easy cases first (100% exact matches), then work down through lower certainty. After each acceptance round, the engine re-runs pattern detection on remaining unmatched — new patterns may emerge as the problem space narrows.

User can:
- **"Bulk-accept all 100%"** → accept all exact matches at once, promoted to "verified"
- **"Accept chunk"** → accept all verified decisions in the current chunk and advance to next chunk
- Click "Review" → see transformation steps that produced the match
- Click "❌" → choose "Leave unmatched" | "Discard this ID" | "Manual pick" | "Recode"
- **Unverify** any previously accepted match if a false positive is detected

#### 4. Progressive Matching (Chunked Processing)

The engine **always processes the full file** — no sampling. Efficiency is achieved through Polars LazyFrame streaming (not by processing less data).

1. **Full processing via streaming**: Engine runs matching on the complete file using Polars LazyFrame (`scan_parquet` / lazy evaluation). Memory stays bounded regardless of file size — results are streamed as computed.
2. **Sorted chunk display**: Results presented sorted by certainty descending (100% first) in chunks of 50 rows (configurable in app features config). User sees the easiest cases first.
3. **Verify button per chunk**: Each displayed chunk has an explicit "Accept chunk" button. User reviews decisions in the chunk, adjusts any individual action, then accepts to advance to the next chunk.
4. **Iterative re-run**: After each acceptance round, the engine re-runs pattern detection on remaining unmatched IDs. Pattern space narrows with each round, making new patterns detectable.
5. **Unmatched chunking**: If many unmatched IDs remain after all rounds, they are also presented in chunks of 50 for manageable review rather than one overwhelming list.

#### 5. Many-to-Many Detection & Suppression

**Distinction:**
- **One-to-many** (one source ID matches one target ID, but target has multiple result rows): normal — not flagged. Expected in long-format data (e.g., same sample, multiple genes).
- **True many-to-many** (one source ID matches multiple *distinct* target IDs at the ID-alignment level): flagged as a data error. This almost always indicates duplicates or misaligned data.

**Example:**
```
sample_S001 matches → S001 AND S001_replicate (true many-to-many detected)
                      ↓
                      Banner: "⚠️ Many-to-many relationship detected.
                               This usually indicates duplicate or misaligned data.
                               Review before proceeding.
                               [Suppress & Continue — requires written reason]"
```

If user confirms "Suppress & Continue":
- User **must provide written reason** (free-text field, mandatory — cannot be empty)
- Reason logged in audit trail alongside the warning
- Many-to-many pair kept (user's responsibility)
- Engine proceeds with matching

**Warning system covers all use cases** (including future internal join scenarios where the same entity appears multiple times). No deferral needed — the warning + reason requirement is sufficient for all known cases.

#### 6. Recode Workflow (If Pattern Matching Fails)

If pattern detection + user manual pairing insufficient:

**Threshold rule (C11):** If more than **50 unmatched IDs** remain after all pattern rounds (threshold configurable in app features config), the engine suggests: *"You have [N] unmatched IDs with no consistent pattern detected. Consider standardising your ID format and retrying — this will produce better results than manual case-by-case resolution."* User can accept this advice (download a list of unmatched IDs, clean externally, re-upload) or continue with manual resolution.


```
User selects: "sample_S999 needs cleaning"
              ↓
              Engine offers menu:
              - Trim whitespace
              - Remove special characters
              - Extract substring (specify range or delimiters)
              - Case normalize
              - Custom regex replace
              ↓
              User applies: extract_substring(0, 4)  # "sample_" → "S999"
              ↓
              Engine re-runs matching on cleaned IDs
              ↓
              sample_S999 (cleaned to S999) → S999 ✓ Match found
              ↓
              User verifies result
              ↓
              Recode step added to id transformation
```

#### 7. Multi-File Smart Sequencing (Pre-Check)

When user uploads 3+ files:

```
Input: Files A, B, C, D, E (5 files total)

PRE-CHECK analyzes ID formats:
  A & B: identical format ("S001", "S002", ...) → exact match expected
  C & D: similar format ("S_001", "S_002", ...) → pattern match expected
  E: different format ("run1-S001", "run2-S002") → needs extraction

SUGGEST SEQUENCE:
  1. Match A ↔ B (trivial — build confidence)
  2. Match (A↔B result) ↔ C (introduce variation)
  3. Match result ↔ D (more variation)
  4. Match result ↔ E (complex transformation)

RATIONALE: Start easy, build pattern understanding, tackle hardest last.
```

**Complexity warning:** If pre-check detects that the expected transformation between two files is multi-step or involves complex pattern extraction (e.g., regex with capture groups, multiple delimiter operations in sequence), the engine shows: *"Complex transformation detected between [File A] and [File C]. Consider standardising your ID format before matching — this will produce more reliable results."* User can proceed or clean data first. (Exact definition of "complex" is to be specified during implementation based on pattern classifier outputs.)

---

## Data analysis recipe Scaffolding — Primary Key Selection & Id transformation Integration

### Workflow: From ID Reconciliation to Data analysis recipe Boilerplate

After ID reconciliation is complete and user has verified matches, the scaffolding workflow:

```
1. User identifies join keys in input_fields
   - For each schema, which column is the join key (used to link files)?
   - E.g., metadata_schema → sample_id
   - E.g., amr_schema → sample_id
   - User confirms these will be unique after cleaning
   - (Composite keys defined later in BLUEPRINT Join Designer — not in TEST_LAB)

2. System validates join key uniqueness
   - Check if columns have duplicate values before cleaning
   - Flag problematic duplicates (data quality warning)

3. System generates boilerplate data analysis recipe ZIP (basename mirroring format)
   - Master YAML: data_schemas, joins stubs with !include tags
   - Fragment files: input_fields per schema (columns, types from actual data)
   - Fragment files: wrangling per schema (id transformation in tier1)
   - Fragment files: join wrangling file pre-filled with verified join keys
   - Validation checks in tier1: drop_duplicates, null_if + drop_nulls on join keys

4. User downloads ZIP and opens master data analysis recipe in BLUEPRINT
   - Join key alignment already done (from ID reconciliation)
   - ID cleaning id transformations in tier1 — ready to verify/extend
   - Stub join steps already wired to the correct key
   - analysis_groups stub: user adds plots and groups in BLUEPRINT
```

### Example Boilerplate Data Analysis Recipe (with id transformations baked in)

The boilerplate is downloaded as a **ZIP** containing a master data analysis recipe + fragment files.
The files below are the real output of `DataAnalysisRecipeScaffolder.scaffold` for two small tables (`metadata.tsv`, `amr_results.tsv`)
with the ID cleaning steps of a matching session (`id_reconciliation.recipe_steps`), checked with the recipe checker.
The paths of the files follow the mirrored folder of the master (`rules_data_analysis_recipe_structure.md §1`).

```yaml
# ── FILE: sample_amr_pipeline.yaml  (master data analysis recipe) ──────────────────────────

id: sample_amr_pipeline
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info:
  label: Sample Amr Pipeline
  version: '1.0'
  description: Auto-scaffolded pipeline for sample_amr_pipeline
data_schemas:
  metadata:
    label: Metadata
    source:
      type: local_tsv
      path: data/metadata.tsv   # the path of the file given to the scaffolder; the user updates it
    null_values: []
    strip: false
    input_fields: !include 'sample_amr_pipeline/metadata_input_fields.yaml'
    tier1: !include 'sample_amr_pipeline/metadata_wrangling.yaml'
  amr_results:
    label: Amr results
    source:
      type: local_tsv
      path: data/amr_results.tsv
    null_values: []
    strip: false
    input_fields: !include 'sample_amr_pipeline/amr_results_input_fields.yaml'
    tier1: !include 'sample_amr_pipeline/amr_results_wrangling.yaml'
joins:
  sample_amr_pipeline_joint:
    label: Sample amr pipeline joint
    ingredients:
    - dataset_id: metadata
    - dataset_id: amr_results
    tier1: !include 'sample_amr_pipeline/assembly/sample_amr_pipeline_joint.yaml'
analysis_groups: {}
```

```yaml
# ── FILE: sample_amr_pipeline/metadata_input_fields.yaml ───────────────────────

sample_id:
  type: Categorical
  label: Sample Id
  original_name: sample_id
  is_entity_id: true
collection_date:
  type: Categorical
  label: Collection Date
  original_name: collection_date
site:
  type: Categorical
  label: Site
  original_name: site
age:
  type: Int64
  label: Age
  original_name: age
```

```yaml
# ── FILE: sample_amr_pipeline/metadata_wrangling.yaml ──────────────────────────
# id transformation baked in from the TEST_LAB matching session (remove_prefix, then the join key integrity)

# Candidate PK: sample_id, collection_date, site, age (100% unique)
steps:
- action: polars_str_replace_all
  columns:
  - sample_id
  pattern: ^sample_
  value: ''
  literal: false
- action: polars_unique
  subset:
  - sample_id
  keep: first
  maintain_order: true
- action: polars_with_columns
  named_exprs:
    sample_id: pl.when(pl.col('sample_id') == '').then(None).otherwise(pl.col('sample_id'))
- action: polars_drop_nulls
  subset:
  - sample_id
```

```yaml
# ── FILE: sample_amr_pipeline/amr_results_input_fields.yaml ────────────────────

sample_id:
  type: Categorical
  label: Sample Id
  original_name: sample_id
  is_entity_id: true
amr_gene:
  type: Categorical
  label: Amr Gene
  original_name: amr_gene
phenotype:
  type: Categorical
  label: Phenotype
  original_name: phenotype
```

```yaml
# ── FILE: sample_amr_pipeline/amr_results_wrangling.yaml ───────────────────────
# id transformation baked in from the TEST_LAB matching session (extract_delimiter, then the join key integrity)

# Candidate PK: sample_id, amr_gene, phenotype (100% unique)
steps:
- action: polars_with_columns
  named_exprs:
    sample_id: pl.col('sample_id').str.split('_').list.first()
- action: polars_unique
  subset:
  - sample_id
  keep: first
  maintain_order: true
- action: polars_with_columns
  named_exprs:
    sample_id: pl.when(pl.col('sample_id') == '').then(None).otherwise(pl.col('sample_id'))
- action: polars_drop_nulls
  subset:
  - sample_id
```

```yaml
# ── FILE: sample_amr_pipeline/assembly/sample_amr_pipeline_joint.yaml ──────────
# Pre-filled with the verified join key from ID reconciliation; `how` is a placeholder to choose in BLUEPRINT

steps:
- action: polars_join
  right_ingredient: amr_results
  'on':
  - sample_id
  how: inner
  maintain_order: left_right
```

**Key points:**
- `data_schemas:` is the correct top-level key (not `input_schemas:`)
- `source:` block is required per schema (user updates path before loading in BLUEPRINT)
- Join defined via `ingredients:` list + `tier1: !include` (the file holds `steps`) — never inline in the master
- ID cleaning in `tier1` uses registered transformer actions with the `polars_` prefix (`polars_str_replace_all`, `polars_with_columns`, `polars_unique`, `polars_drop_nulls`), written by `id_reconciliation.recipe_steps`
- Field types are Polars dtype names (`Categorical`, `Int64`, ...); a field has no `description:`
- There is no `output_fields` (data analysis recipe format 1): the published columns of a join are the last step of its `tier1`; no `tier2` is written (an absent tier 2 means tier 2 equals tier 1)
- `analysis_groups: {}` = stub — user fills in BLUEPRINT with plots and groups. The recipe checker accepts the files above as written; the engine's own load refuses a recipe with no analysis group ("missing the required 'analysis_groups:' block") until the first plot is added

---

## Anonymisation — Design & Workflow (PROCESS 1)

### Design Decisions Locked

**Q1: ID Mapping & Reversibility** → **Reversible with manual access control**
- Store original_id → anon_id mapping as **TSV file** (joinable, not YAML)
- No access control system built into TEST_LAB now — one designated person runs the anonymisation, shares the anonymised files, and keeps the mapping TSV for themselves
- Access control (admin/role system) is a **future enhancement** — deferred

**Q2: Access Control** → **Deferred (manual for now)**
- Current model: person who runs anonymisation holds the mapping TSV; they decide what to share
- No app features flags or deployment controls for this in the current build
- Plan for access control system in a future enhancement without needing to refactor the output format (TSV is already compatible)

**Q3: ID Pattern for Synthetic IDs** → **Simple Sequencing (with options)**
- Default: ANON_0001, ANON_0002, ANON_0003, ... (simple sequencing)
- Option: User can choose custom pattern or hash-based
- Consistency required: all synthetic IDs in anonymised dataset follow the same pattern

**Q5: ID Alignment Across Files** → **Same Anon ID for Same Original ID**
- When anonymising multiple related files, same original_id always maps to same anon_id
- Ensures joins remain valid post-anonymisation
- Use ID Reconciliation Engine to validate join keys before & after anonymisation

**Several files at once (D-1202, 2026-12-11):** when several files are anonymised together, the mapping keeps the personal columns of every file, joined on the id; the user chooses which columns are anonymised, in which file. Anonymising one file at a time stays the usual case. The original files are never changed; the anonymised files are saved as new, separate files. Whether this is built is not checked. The hash mode is a keyed hash, labelled pseudonymisation (D-1194).

### Recommended Workflow (visual)

```
BEFORE ANONYMISING:
  ┌──────────────────────────────────────────────────────┐
  │ STEP 0 (Recommended): Run ID Reconciliation first    │
  │  → validate IDs match across all files               │
  │  → ensures anonymisation preserves join validity     │
  └──────────────────────────────────────────────────────┘
                         ↓

ANONYMISATION WORKFLOW:
  1. Upload files          2. Select columns          3. Configure & run
  ─────────────────        ──────────────────         ─────────────────────
  metadata.tsv      →      ID column: sample_id  →    Pattern: ANON_{:04d}
  results.tsv              Personal columns to         Apply to: all files
                           strip: name, address,
                           phone → go to mapping TSV
                         ↓
  4. Outputs
  ────────────────────────────────────────────────────────
  anonymised_metadata.tsv   (sample_id → ANON_0001, personal cols removed)
  anonymised_results.tsv    (sample_id → ANON_0001, personal cols removed)
  mapping_sample_id.tsv     (original_id | anon_id | name | address | phone)
  anonymisation_config.yaml (audit record — NOT a pipeline data analysis recipe)
                         ↓
  5. Share
  ────────────────────────────────────────────────────────
  Share → anonymised files (safe to distribute)
  Keep  → mapping_sample_id.tsv (you hold this; no built-in access control)
                         ↓
  6. De-anonymise later (via BLUEPRINT)
  ────────────────────────────────────────────────────────
  Join anonymised_results.tsv ← mapping_sample_id.tsv (on anon_sample_id)
  → original IDs + personal columns restored
  (TEST_LAB output includes copy-paste BLUEPRINT join steps)
```

### Workflow Steps Detail

```
1. Upload files to anonymise (1+ files with same ID column)

2. (Recommended) Run ID reconciliation pre-check
   - Validates ID columns are aligned across files
   - Ensures same original_id maps to same anon_id after anonymisation

3. User configures anonymisation
   - Select ID column: sample_id
   - Select personal info columns to strip (name, address, phone, email, etc.)
     → these will be REMOVED from anonymised output
     → and ADDED as extra columns in mapping TSV
   - Choose ID pattern: ANON_0001, ANON_0002, ... (or custom)
   - Confirm: "apply to all selected files"

4. System generates anonymised datasets
   - Same original_id → same anon_id across all files (preserves joins)
   - Personal info columns: stripped from output, bundled into mapping TSV
   - Output:
     * anonymised_metadata.tsv
     * anonymised_results.tsv
     * mapping_sample_id.tsv (original_id + anon_id + personal columns)
     * anonymisation_config.yaml (audit/transparency record, not a pipeline data analysis recipe)

5. Access control
   - No system built in — user keeps mapping TSV, shares anonymised files only
   - Future enhancement: role-based access control (deferred)

6. Anonymised datasets safe to share
   - De-anonymise later via BLUEPRINT join (id transformation included in TEST_LAB output)
```

### Example Anonymisation Configuration

**Note:** The YAML below is an **audit/transparency record only** — it is NOT a pipeline data analysis recipe and is never processed by the SPARMVET engine. It documents what was done, with what settings, on what date. Stored alongside the output files so the run can be understood or repeated months later.

**Input:** Files to anonymise with ID column
- metadata.tsv (sample_id column)
- results.tsv (sample_id column)

**Configuration:**
```yaml
anonymisation:
  id_column: sample_id
  id_pattern: "ANON_{:04d}"  # ANON_0001, ANON_0002, ANON_0003, ...
  apply_to_files: [metadata.tsv, results.tsv]
  output_mapping_file: mapping_sample_id.tsv
  mapping_access_level: admin_and_researchers
```

**What happens:**
- All rows in metadata.tsv: sample_id "S001" → "ANON_0001"
- All rows in results.tsv: sample_id "S001" → "ANON_0001" (same mapping)
- All other columns passed through unchanged
- Mapping stored in TSV: `original_sample_id \t anon_sample_id`

### Output Files

1. **anonymised_metadata.tsv** — Real data with anonymised values, same structure
2. **anonymised_results.tsv** — Real data with anonymised values, same structure
3. **mapping_sample_id.tsv** — Joinable TSV: original_sample_id ↔ anon_sample_id + any personal info columns stripped from the anonymised output (name, address, phone, etc.)

Example mapping_sample_id.tsv (with personal info columns stripped from anonymised data):
```
original_sample_id	anon_sample_id	patient_name	address	phone
S001	ANON_0001	Jane Doe	Oslo, Norway	+47 123 45 678
S002	ANON_0002	John Smith	Bergen, Norway	+47 987 65 432
S003	ANON_0003	Anna Hansen	Tromsø, Norway	+47 555 12 345
```

**Use case:** Authorized user can join this with anonymised_results.tsv to restore original IDs:
```
JOIN anonymised_results ON anon_sample_id
     WITH mapping_sample_id ON anon_sample_id
     → SELECT original_sample_id, ... FROM results (deidentified)
```

---

## Synthetic / Test Data Generation — Design & Workflow (PROCESS 2)

### Purpose

Generate fresh, independent data matching a schema. Used for:
- Testing app behavior with edge cases
- Safe sharing when true anonymity (not reversibility) is required
- Developing & validating data analysis recipes without real data

### Two Modes

**Demo mode** — clean, realistic synthetic data for sharing and visualization development. No injected errors. Distributions match the real data or schema ranges.

**Stress test mode** — same data with controlled error injection to validate app behavior (ingest failures, join mismatches, malformed fields, schema errors). Used for regression testing and edge-case exploration.

### Workflow: Generate Synthetic Data

```
1. User chooses input source:
   Option A: Upload schema (column names, types, constraints)
   Option B: Upload example real data (system learns schema + distributions)

2. System proposes generation config (two-step flow):
   - Inspects columns → proposes types, ranges, and distribution parameters
   - For Option B: matches observed distributions (min/max for numerics,
     unique values for categoricals, null rates)
   - User reviews the proposed config and adjusts as needed:
     - Change distribution (uniform → normal, etc.)
     - Extend allowed_values for categoricals
     - Set ID pattern (sequential, hash, custom prefix)
     - Switch to Demo or Stress test mode

3. User presses Generate
   - For Demo mode: clean output matching schema + distributions
   - For Stress test mode: user configures error injection before generating:
       • missing values (per column, configurable rate)
       • wrong type (e.g. string in numeric column, rate)
       • duplicate IDs (rate)
       • PK mismatches (IDs in one file not in another, rate)
       • schema-level errors (missing column, wrong column name, extra column)
       • malformed fields (unparseable dates, out-of-range values)
   - Output: TSV + accompanying synthetic_data_config.yaml (see below)

4. User can save as a named scenario
   - Name: "edge_case_duplicates_10pct"
   - Saves full config: schema + distributions + error injection params
   - Reusable for regression testing across app versions
```

### Synthetic Data Config YAML — Purpose and Format

> **This YAML is NOT a pipeline data analysis recipe.** It is an archive/transparency record saved
> alongside the generated TSV. It is never loaded by the HOME or BLUEPRINT data engine
> and never goes through the wrangling/ingestion pipeline. Its only purpose is to document
> what was generated and how, so the generation can be reproduced exactly.
>
> This is distinct from the analysis data analysis recipes used in HOME and BLUEPRINT, which define
> data schemas, wrangling steps, and join steps for actual data processing.

```yaml
# synthetic_data_config.yaml
# Archive record — saved alongside the generated TSV.
# NOT a pipeline data analysis recipe. NOT processed by the SPARMVET data engine.

metadata:
  generated_at: "2026-05-21T14:30:00"
  source: "example_data"      # or "schema"
  source_file: "real_metadata.tsv"   # if source=example_data
  n_rows: 100
  mode: demo                  # demo | stress_test
  output_file: "synthetic_test_data.tsv"

columns:
  sample_id:
    type: id
    pattern: "SAMPLE_{:05d}"    # sequential ID pattern
    unique: true

  collection_date:
    type: date
    min: "2024-01-01"
    max: "2024-12-31"
    distribution: uniform

  age:
    type: numeric
    min: 18
    max: 90
    distribution: normal
    mean: 45
    stdev: 15

  site_name:
    type: categorical
    allowed_values: ["Site_A", "Site_B", "Site_C", "Site_D"]
    # extend_with: ["Site_E"]   # add values beyond observed set

  test_result:
    type: categorical
    allowed_values: ["positive", "negative"]

# error_injection block is only present for mode: stress_test
error_injection:
  missing_values:
    - {column: age, rate: 0.02}
    - {column: test_result, rate: 0.01}
  wrong_type:
    - {column: age, rate: 0.01}   # string injected into numeric column
  duplicate_ids:
    column: sample_id
    rate: 0.05                     # 5% of IDs will be duplicated
  pk_mismatches:
    rate: 0.03                     # 3% of IDs will not match the join partner file
  schema_errors:
    missing_column: null           # name of column to drop entirely, or null
    wrong_column_name: null        # {from: old_name, to: typo_name}, or null
    extra_column: null             # name of extra column to inject, or null
```

### Named Error Scenarios (Saved & Reusable)

Users can save a named scenario: the full config (schema + distributions + error injection params)
is saved as a YAML file in the `test_lab/scenarios/` directory. The file is the same format as
above, with an added `name:` and `description:` in the `metadata:` block.

```yaml
# scenario: edge_case_duplicates_10pct.yaml
metadata:
  name: "edge_case_duplicates_10pct"
  description: "10% duplicate sample IDs — tests join error handling in ingest layer"
  generated_at: "2026-05-21T14:30:00"
  source: "schema"
  n_rows: 100
  mode: stress_test
  output_file: "synthetic_edge_case_duplicates_10pct.tsv"

columns:
  sample_id:
    type: id
    pattern: "SAMPLE_{:05d}"
    unique: true
  collection_date:
    type: date
    min: "2024-01-01"
    max: "2024-12-31"

error_injection:
  duplicate_ids:
    column: sample_id
    rate: 0.10
```

Saved scenarios are listed in the TEST_LAB UI and can be re-run with one click to regenerate
the same TSV (identical structure and error patterns) for regression testing across app versions.

---

## Stack batches: combine the results of several batch runs (DECIDED D-1211, D-1213 to D-1221, D-1223, D-1224, D-1227 to D-1248, D-1253, D-1254)

Moved here from section 17 of the study `.claude/design/studies/testlab_2026-12/round4/design.md` on 2026-12-12 (D-1255: a settled design lives in the live design files). Order E (D-1254) replaces the earlier order (clean each batch, then stack). D-1254 replaces D-1247 in part (cleaning before stacking) and D-1216 in part. Tags: DECIDED (D-number); PROPOSAL = the coordinator's proposal on a point no decision covers, read by Eve in slice TB-W; nothing is built on a PROPOSAL as if decided.

**The rule (D-1227): the tool stays simple.** It concatenates the files of the batches, adds a column that names the batch, and lets the user choose among the repeated ids. The tool does no cleaning and changes no id (D-1247, the part D-1254 keeps). Facts behind order E (study `tmpAI/study/batch_order/report.md`, one synthetic data set, 3 batches, 11 reruns; not real data): looking at all batches together decides the result; exact detection on each batch alone resolved only 5 to 6 of 11 reruns, order E 10 of 11.

### Order of work (D-1254, D-1224)

1. **Convert** Excel files to tab-separated text (TEST_LAB's conversion).
2. **Stack** (this tool, step A): concatenate the files of each output type, add the `batch` column, check columns, order and kinds. Nothing is cleaned and no id is repaired.
3. **After stacking, the user runs TEST_LAB's file check and the cleaning tool on the combined files** (D-1228, D-1254); the stacking tool does no cleaning itself. The user answers the items of the cleaning tool (look-alike groups, invisible characters); every id gets one written form in all batches. The column `batch` is not an id column: the cleaning tool copies it unchanged, so each row keeps its batch. The combined files have unique names (`amr.tsv`, `virulence.tsv`), so no renaming is needed.
4. **Choose the repeated ids** (this tool, step B) on the cleaned combined files: the user chooses, for each repeated id, the one batch that is kept.
5. **Write** the files and the log.

The order of work is written in the documentation and in the help text of TEST_LAB (D-1224). The file check and the cleaning tool run on the combined files (D-1228, D-1254); that is step 3. PROPOSAL, not decided: whether step B requires that this check was done before the ids are chosen (today it only reads the cleaned files it is given). `data_matching.md` section 3 (batch stacking row) carries the same wording.

### Inputs, step A

- **How the files are given (D-1223).** One folder per batch; the user selects all its files in the browser's file dialog. PROPOSAL (no decision covers the form): one `ui.input_file(multiple=True)` box per batch; Shiny has no folder input and no zip input. Excel files are refused: "Excel files are not read here. Convert them to tab-separated text first. Nothing was changed." Reading and encoding: the reading rules of TEST_LAB (strict read, one detector of the encoding).
- **The batch name (D-1229).** From the name of the batch's folder, at most 40 characters. PROPOSAL: unique, no tab or line break. The browser does not give the folder name; where the app cannot read it, the name box is pre-filled from what the file names of the batch share and the user corrects it (TO CONFIRM with Eve, as written in the ledger line).
- **Output types (D-1230, D-1223).** A type is the exact same file name in every batch. The tool proposes the type of each file and the user confirms it in a grid (PROPOSAL: row per batch, column per type). When names do not match across batches the tool warns; no part of a name is dropped. A file that matches no type is "not used".
- **A batch without a file for a type (D-1218).** Allowed with the user's tick and a warning; PROPOSAL: an empty cell without the tick stops the run.
- **The id column (D-1231).** The user chooses the common id column (same name in every batch). No look-up tables here: files without an id column are named "not processed automatically" and are not stacked (to `current_limits.md`).
- **Metadata (D-1219, D-1236).** A metadata file per batch may be stacked as an option; the tool does not check it as HOME does. The user's own metadata is checked on its own (a guideline in the documentation).

### Step A: the stack and what stops it

Nothing is written when any of these fails; every problem is listed at once, with file and line:

1. **Same columns (D-1233)** and 2. **same order (D-1234)**: a difference gives the information and stops; nothing is filled.
3. **Same kind of values in a column (D-1217, D-1235)**: recognised automatically; a column of another kind in one batch stops, naming the batches and an example; nothing is converted.
4. **Empty rows (D-1237)**: removed with a warning; empty rows at the end of a file without one.
5. **The batch column (D-1216, replaced in part by D-1254):** step A adds it, named `batch`, on by default; if an input file already has a column of that name, step A stops. PROPOSAL (no decision covers it): step B requires the `batch` column in the files it receives (they come from step A through the cleaning tool).
6. **Output format (D-1235):** tab-separated text, no column types, the format of the input files; nothing is reformatted by step A (trimming of cell ends is done by the cleaning tool and recorded there).

A header name twice, a row of another width or an empty file is refused with file and line.

### Step B: the repeated ids and the choice

- **Input.** The cleaned combined files, one per output type, each with the `batch` column (PROPOSAL: the user downloads the output of step A, cleans it, and gives the cleaned files back; the app keeps nothing between runs, ADR-084 section 1). PROPOSAL (no decision covers it): step B stops with the information when `batch` is missing, when a batch name differs from the one of step A, or when an id column is missing.
- **A repeated id (D-1238):** an id that is in two or more batches, read from the `batch` column. An id repeated inside one batch (a long table) is not a repeat.
- **Look-alike ids (D-1239, D-1254):** ids that still look alike after the cleaning are listed, never merged and never acted on without the user. The kinds (strong "same", weak "possible, check") and the function `utils.value_variants` are defined in `.claude/design/data_matching.md` (sections 2 and 3.1); this tool only lists them and does not repeat the rules. A weak match can join different samples, as the planted S060 / S60 did. Cell ends are trimmed by the cleaning tool (D-1176), so spaces are no kind. PROPOSAL (reasoned, not measured): also list ids that hold a letter of another script than the other ids (the Cyrillic S is invisible to every existing check).
- **Rows with no id** (PROPOSAL): kept as they are, counted in the summary.
- **No keep-all (D-1215); one choice for all output types (D-1214).** PROPOSAL: step B lists ids that exist in one output type only, because a sample must not mix batches between types.
- **The choice.** For each repeated id the user sees its rows in each batch with the batch information (D-1241). Nothing is preselected and there is no "latest batch" suggestion (D-1241). One button "keep batch X for every repeated id" (D-1242), clicked by the user; PROPOSAL: it fills only the ids that are in batch X, the others stay open and are shown. No list of decisions with undo: the user changes a choice before writing (D-1243). The files can be written only when every repeated id has a choice (D-1240).
- **Summary before writing (D-1244):** per file, the rows dropped and the ids left with no rows; the same summary is in the log. What HOME does with an id that has no rows in a table (not stated again in this tool): a table that takes part in HOME's id completion gets one line for it, marked "missing in original table" (D-0584, D-0586; `.claude/design/data_engine.md`, id completion); a table that does not take part (a look-up, the cgMLST pair table, D-1063) gets none, the id is simply not there. PROPOSAL: the summary says so in these words.
- **The metadata never holds an id twice (D-0775, D-0828).** A metadata file with an id repeated inside one batch is refused as HOME refuses it (`data_engine.md`, `recipe_format_spec.md`: completion of the ids); after the choice each id has one row.
- **No notes, no initials, no ticked columns (D-1232).** The tool has none of them.

### What is written (PROVISIONAL form; content decided as marked)

One folder (PROPOSAL: one zip).

| File | Content | Decision |
|---|---|---|
| `<type>.tsv` per output type | the combined file in the format of the inputs, batches in the order given, without the rows not kept; the `batch` column | D-1235, D-1216 |
| `<type>_rows_not_kept.tsv` per output type | the rows not kept, with the `batch` column | D-1245, D-1253 |
| `batch_log.txt` (PROPOSAL: the name) | ONE log file per run: the record of the choices (id, batch kept), the summary per file, the rows dropped, the ids left with no rows, the warnings, the names of the rows-not-kept files | D-1244, D-1246, D-1253 |

PROPOSAL: step A also writes its own short log with its warnings (empty rows removed, missing files with their tick), because it is a run of its own. The record of the choices can be given back at a later run (D-1220); PROPOSAL: an earlier choice is offered only for an id whose batches and files are unchanged, and applies only after the user's click.

### The headless functions (D-1248)

A module `test_lab.batches` in `libs/test_lab`, no Shiny, no `ingestion`, no `id_reconciliation` (Clear Lines): propose the types from the file names, `stack` (step A, checks above), `repeated_ids` and the look-alike listing (step B; the look-alike kinds come from `utils.value_variants`, a Tier 1 import), apply the choices (refused while an id is open), write the files and the log. No clock and no random value inside; the same files and choices give the same bytes.

### Tests the build must have (each one: break the code once and see it fail)

| Test | What it checks | Fails when |
|---|---|---|
| columns and order stop | another column set or order stops with the list; nothing filled or written (D-1233, D-1234) | files are stacked by name or filled |
| kinds of values | another kind in one batch stops with batches and example; whole numbers and decimals with a point do not stop (D-1235, D-1217) | the stack goes on or converts |
| exact file name | same name gives the type; a different name warns and gives no type; no part of a name is dropped (D-1230) | a prefix is dropped or a type is taken without confirmation |
| Excel refused | a workbook is refused with the words above (D-1223) | it is read |
| missing file | an empty cell without the tick stops; with the tick, a warning (D-1218) | the type shrinks silently |
| empty rows | removed with a warning; at the end of a file without one (D-1237) | an empty row stays or goes silently |
| batch column | step A adds it; an existing `batch` column stops step A (D-1216); step B stops when it is missing (PROPOSAL) | a column is overwritten, or step B runs without it |
| order E end to end | stack, clean the combined files with the existing tool, choose: on a planted set (case, spaces, invisible character, separator, zeros, suffix) every rerun is found; an id written two ways before cleaning is one repeat after it (D-1254) | a variant stays hidden |
| repeated ids | an id in two or more batches is a repeat; an id repeated inside one batch (long table) is not (D-1238) | a long table is taken for a repeat |
| look-alikes | strong and weak kinds as in `data_matching.md`, listed "same" and "possible, check"; never merged, never acted on without the user; two different samples (S060 / S60) are not dropped by a click that did not name them (D-1239, D-1254) | ids are folded or a weak group is applied silently |
| the choice | nothing preselected, no keep-all; "keep batch X" fills only ids in batch X (PROPOSAL); no write while an id is open (D-1240); one choice for all types (D-1214, D-1215, D-1241, D-1242) | a default batch is chosen, or a sample mixes batches |
| summary, log, rows not kept | the summary per file (rows dropped, ids with no rows) is shown and in the one log; the rows not kept are in their own file; the log holds every choice and gives the same files when applied to the originals; reuse only for unchanged ids (D-1244, D-1245, D-1253, D-1220) | a dropped row is not recoverable, or the log cannot recompute |
| one id in three batches | the id shows three batches with their row counts; the choice keeps one and the other two go to the rows-not-kept file | an id of three batches is treated as a pair |
| an empty batch | a batch with a header only does not stop the run; a missing file needs the tick (D-1218) | an empty file and a missing file are silently the same |
| rows with no id | kept, counted, listed with file and line, in no choice (PROPOSAL) | they are dropped or chosen |
| header and width refusals | a header name twice, a short row, an empty file: each refused with file and line | a bad file is stacked or padded |
| reuse of a record | a record given back reuses a choice only for an id with the same batches and counts; a changed id reopens (D-1220) | an earlier choice is applied to a changed situation |
| round trip of the log | an independent applier written in the test file from the log format applies the log to the originals and gets each combined file byte for byte (D-1253) | the log is not enough to recompute |
| metadata id | a metadata file with an id repeated inside one batch is refused with its lines (D-0775) | it is written |
| no id column | a file with no id column is named and not stacked (D-1231) | it is stacked or ignored without a word |
| originals and determinism | inputs unchanged; same inputs, same bytes (D-1248) | a source is written or the order leaks |
| no Shiny, no ingestion | `test_lab.batches` imports none (the boundary test) | Clear Lines is broken |

### Where it sits in TEST_LAB

The entry "Stack batches" of the top bar comes after "Prepare and check files" (D-1247), next to "Dummy data", "Anonymise" and "Recipe ids"; same frame, gated with the other entries (D-1158, D-1185). PROPOSAL: one entry with two steps, "1. Stack" and "2. Choose repeated ids", the user going through "Prepare and check files" between them. Words (PROVISIONAL, read by Eve in TB-W): "Each folder is one batch. Select all the files of one folder for one batch." / "Batch 3 lacks the column `coverage`. Nothing was filled in. Nothing was written." / "You choose; nothing is chosen for you." / "Order of work: 1. convert Excel files to tab-separated text, 2. stack batches, 3. clean the combined files, 4. choose the repeated ids." Also PROVISIONAL, kept from the earlier design for TB-W: top line "3 batches, 2 output types, 17 repeated ids: 9 decided. Nothing is written until every repeated id is decided. Your files are not changed."; end message "Written: 2 combined files, 2 files of rows not kept, the choices, the log. Check the combined files with 'Prepare and check files' before HOME if you have not." (to be reworded to the order E wording above); look-alike sentence and kinds-of-values sentence: TB-W writes them again from `data_matching.md` and step A.

### Slices (build order TB1, TB2, TB-W, TB3, TB-D; task TL-BATCH-CONCAT-BUILD)

| # | Slice | What it builds | Tests that can fail | Model | After |
|---|---|---|---|---|---|
| TB1 | step A, headless | `test_lab.batches`: propose types, `stack` with the checks above, the `batch` column, empty rows, step A's log | the tests: columns and order, kinds, exact file name, Excel refused, missing file, empty rows, batch column, no id column, originals and determinism, no Shiny | [sonnet/high] | TL4 (reading) |
| TB2 | step B, headless | the repeated ids on cleaned combined files, the look-alike listing (strong "same", weak "possible, check"), the choices, `apply`, the summary, `write`, the one log, the file of rows not kept, reuse of a record; the end-to-end order E test with the existing cleaning tool | repeated ids, look-alikes, the choice, summary/log/rows not kept, order E end to end | [sonnet/medium] | TB1, TL5b (writer) |
| TB-W | the words | Eve reads the words and the PROPOSAL points (batch name, folder boxes, hand-over of files between the steps, weak-kind wording, other-script listing, step A log) and confirms or corrects | her corrections written in | Eve | TB2 |
| TB3 | the screen | in `app/testlab` after "Prepare and check files": file boxes, grid to confirm, step A result, step B input, the choice, summary, Write; entry and help text | a few browser tests; the gating test | [sonnet/medium] | TB-W, TL9 |
| TB-D | records | this section kept current, `current_limits.md` (no look-up tables, D-1231), `@deps`, the documentation with the order of work (D-1224) and the guideline for the user's own metadata (D-1219) | the document audits | [sonnet/low] | TB3 |

### What this design cannot show

How many repeated ids a real run has, whether the screen is easy to use (TB-W, after TB3), and the real output types of the pipeline (same names in every batch is assumed from D-1230). The order E numbers come from one synthetic data set and a simulated user.

---

## Non-Goals

- TEST_LAB does not run the main analysis — that is HOME.
- TEST_LAB does not build or edit data analysis recipes beyond generating a boilerplate scaffold — that is BLUEPRINT.
- TEST_LAB does not curate or share id transformations — that is GALLERY.
- TEST_LAB does not permanently store anonymised data on behalf of the user — it produces files the user downloads. Session state (in-progress reconciliation, unsaved config) is held in memory for the duration of the browser session only. If the user closes the tab, work is lost. Named test scenarios are the exception — these are saved as YAML files and persist across sessions.

---

## Key Design Constraints

- **Stateless tools**: each TEST_LAB utility runs to completion and returns a file (or several files), or displays a result in the UI (e.g. ID reconciliation match table before the user downloads the id transformation). No persistent session state between tool invocations, except named test scenarios (saved as YAML files) and id transformation (saved as YAML files). New tools can be added later by adding a new panel to the left sidebar accordion — the architecture is open for extension.

- **No data leaves the server**: anonymisation and synthetic generation happen server-side; the user downloads the result. Raw data is never sent to an external service.
- **Pattern helper shared with BLUEPRINT**: the ID/column pattern matching logic should be the same component. Design for reuse from the start.
- **Positive inclusion** (ADR-071): TEST_LAB panel is only mounted when `test_lab_enabled` is true in app features config.
- **Audit trail**: file-generation operations should log what was produced (filename, schema, row count, generation parameters) to the session audit log.

---

## Code Modules

| Code module | Role |
|---|---|
| `test_lab_studio.py` | UI and server handlers for all TEST_LAB tools |
| `libs/test_lab/` | Existing library — `aqua_synthesizer.py`, `bootstrapper.py` are the foundations to build on. `reconciler.py` (`KeyReconciler`) is migrated wholesale into `libs/id_reconciliation/` and deleted after TL-IDLIB-TESTS-1 passes. |
| `libs/id_reconciliation/` | New library (to be created) — pure ID matching logic, pattern detection, id transformation generation. Tier 1 only (utils + polars). See `.claude/design/outdated/id_reconciliation_module_sketch.md` (outdated, history). |

---

> **HISTORICAL (checked 2026-11-07):** everything from here to the end of this file —
> "Current State" and "Build Tasks (Phase 34)" — describes TEST_LAB as it was *before* Phase
> 34 was executed. None of the `TL-*` task IDs below remain in `.claude/tasks/tasks.md`; all
> six tools they describe are now built, wired, and tested (see the corrected Status line at
> the top of this file). Kept here as the design record of how the library was planned and
> built, not as a current task list.

## Current State (historical — see banner above)

- `test_lab_studio.py` exists as a module stub.
- Synthetic data generation: early experiment exists (referenced in recent commits as "test lab for synthetic data generation").
- Reformatting utilities: not yet built.
- Data analysis recipe scaffolding: not yet built.
- Pattern matching helper: not yet built.
- Named test scenarios: not yet built.

---

## Open Questions

All design questions resolved 2026-05-22. No open items.

| Question | Decision |
|---|---|
| Pattern helper placement | `libs/utils/src/utils/id_patterns.py` — shared by `libs/id_reconciliation/` and `libs/blueprint_arch/` without peer import (TL-UTILS-PATTERN-1) |
| Fuzzy matching algorithm | `rapidfuzz` token-set ratio (handles rearranged ID segments); dep added to `libs/id_reconciliation/pyproject.toml` |
| Id transformation reuse caching | No auto-detection — always fresh. Manual id transformation load if user wants to reapply a saved id transformation. Keeps the tool stateless and predictable. |
| `reconciler.py` fate | All logic (`KeyReconciler.calculate_intersection_score`, `.suggest_regex`, `.reconcile`) migrates to `libs/id_reconciliation/`. `reconciler.py` deleted after TL-IDLIB-TESTS-1 passes. |
| Anonymisation fidelity | Plausible ranges sufficient (same types + realistic value ranges). Full distributional matching deferred. |
| Test scenario storage | YAML in `libs/test_lab/scenarios/`. Root key `synthetic_data_config:` — not processed by the data engine. |
| Boilerplate scope | Structure + inferred types + PK hints + ID cleaning id transformations only. All analysis wrangling belongs in BLUEPRINT. |
| UI structure | Left sidebar accordion, one panel per tool category. Matches HOME and BLUEPRINT sidebar pattern. |

---

## Build Tasks (Phase 34)

Task IDs mirror the tasks.md entries. Dependencies within the phase are noted.

### 34-A — ID Reconciliation Library (`libs/id_reconciliation/`)

New Tier 1 library. Zero imports from other domain libs — only `polars` + `utils`.

- **TL-IDLIB-1** `[haiku/low]`: Scaffold `libs/id_reconciliation/` — `pyproject.toml` (deps: `polars`, `utils`), module structure (`__init__.py`, empty module files), editable install, empty `tests/conftest.py`. Gate: `from id_reconciliation import IDReconciliationEngine` succeeds.

- **TL-IDLIB-MATCH-1** `[sonnet/high]`: Core matching engine — `data_structures.py` (`IDPair`, `MatchResult`, `PatternSuggestion`, `IdTransformation` dataclasses) + `matcher.py` (exact string match → certainty 1.0; `rapidfuzz` token-set ratio fuzzy → certainty 0.0–0.99; unmatched → certainty 0.0). Port all logic from `reconciler.py` (`KeyReconciler.calculate_intersection_score`, `.reconcile`) — do not duplicate, delete `reconciler.py` after TL-IDLIB-TESTS-1 passes. Add `rapidfuzz` to `libs/id_reconciliation/pyproject.toml`. Gate: `test_exact_match` passes; `test_fuzzy_match` passes (rapidfuzz scoring); boundary-aware match confirmed.

- **TL-IDLIB-PATTERN-1** `[sonnet/high]`: Pattern detector — `pattern_detector.py` (prefix/suffix removal, delimiter extraction, case normalisation, substring extraction, regex; patterns ranked by `(expected_matches DESC, expected_certainty DESC, simplicity ASC)`). Port `suggest_regex` from `reconciler.py`; the underlying primitive will be extracted to `libs/utils/src/utils/id_patterns.py` in TL-UTILS-PATTERN-1. Gate: `test_pattern_suggestion` passes (prefix `"sample_"` detected and ranked first).

- **TL-IDLIB-ID-TRANSFORMATION-1** `[sonnet/medium]`: Recode workflow + id transformation persistence — `steps.py` (`apply_recode_step` for actions: `regex_replace`, `mutate` via Polars expression, `drop_duplicates`, `null_if`, `drop_nulls`; `IdTransformation.to_yaml` / `from_yaml`). Gate: `test_transformation_persistence` passes (save + load round-trip); `test_recode_workflow` passes (prefix removal + delimiter extraction).

- **TL-IDLIB-CORE-1** `[sonnet/high]`: IDReconciliationEngine orchestrator — `core.py` (`precheck_compatibility`, `match_pair`, `suggest_patterns`, `apply_pattern`, `generate_transformation`, `detect_many_to_many`, `format_match_table`). Progressive matching: full file via Polars LazyFrame, display in sorted chunks (default 50 rows, configurable in app features config). Multi-file sequencing: suggest matching order based on format compatibility. Recode threshold: 50 unmatched IDs triggers "clean first" suggestion (configurable). Gate: `test_many_to_many_detection` passes; progressive chunking unit test passes; `format_match_table` returns parseable string.  
  Depends: TL-IDLIB-MATCH-1, TL-IDLIB-PATTERN-1, TL-IDLIB-ID-TRANSFORMATION-1.

- **TL-IDLIB-TESTS-1** `[sonnet/medium]`: Full test suite for `libs/id_reconciliation/tests/` — unit tests per module + `id_reconciliation_integrity_suite.py` orchestrator. Include: exact match, pattern suggestion, many-to-many detection, id transformation round-trip, recode step (all 5 action types), multi-file sequencing suggestion. Gate: `pytest libs/id_reconciliation/tests/ -q` all pass.  
  Depends: TL-IDLIB-CORE-1.

### 34-B — Pattern Helper in `libs/utils/`

Shared component; both `id_reconciliation` and `blueprint_arch` import from here to avoid duplication.

- **TL-UTILS-PATTERN-1** `[sonnet/low]`: Extract ID pattern matching primitives (prefix/suffix detection, delimiter extraction, regex generalisation) into `libs/utils/src/utils/id_patterns.py`. Update `libs/id_reconciliation/` to import from there. Update `libs/blueprint_arch/` Join Designer (`join_designer.py`) to also use this helper where applicable. Gate: both libs import cleanly; no duplication of pattern logic between the two.  
  Depends: TL-IDLIB-PATTERN-1 (to know what to extract).

### 34-C — DataAnalysisRecipeBootstrapper Fixes (`libs/test_lab/`)

Three known bugs + new capability.

- **TL-BOOTSTRAP-FIX-1** `[sonnet/low]`: Fix `libs/test_lab/src/test_lab/bootstrapper.py`:
  1. `"plotting"` key → `"analysis_groups"` (wrong key name)
  2. Remove hardcoded spurious `metadata_schema:` entry in output
  3. Add `joins: {}` stub (empty placeholder for BLUEPRINT)
  4. Accept optional `id_cleaning_steps: dict` param — when provided (from ID reconciliation output), bake valid cleaning actions (`regex_replace`, `mutate`, `drop_duplicates`, `null_if`, `drop_nulls`) into `tier1:` wrangling of the relevant `data_schemas:` entry.
  Gate: `debug_sdk.py` (or new headless test) generates a valid data analysis recipe that matches the boilerplate example in this design doc. Verified by running `debug_assembler.py` on the output.  
  Depends: TL-IDLIB-ID-TRANSFORMATION-1 (to know the id transformation format to inject).

### 34-D — Data analysis recipe Scaffolding ZIP

End-to-end output from files → verified IDs → boilerplate ZIP.

- **TL-SCAFFOLD-1** `[sonnet/medium]`: Implement data analysis recipe scaffolding ZIP output in `libs/test_lab/src/test_lab/bootstrapper.py` (or a new `scaffolder.py`). Input: list of TSV paths + `IdTransformation` objects from ID reconciliation. Output: ZIP archive following basename mirroring standard — master YAML with `!include` tags + `input_fields/`, `wrangling/`, `assembly/` fragment files. Master data analysis recipe: `data_schemas:` per file + `joins:` with one entry per verified file pair (pre-filled join key from id transformation) + `analysis_groups: {}`. Fragment `wrangling/` files include ID cleaning steps from id transformation.
  Gate: unzip output → `debug_assembler.py` runs without error on the generated data analysis recipe (no plot specs needed — `analysis_groups: {}` is valid). Verify `data_schemas:` key (not `input_schemas:`), `ingredients:` format (not `left_ingredient:`), quoted `'on':` join key.  
  Depends: TL-BOOTSTRAP-FIX-1, TL-IDLIB-CORE-1.

### 34-E — Synthetic Data Upgrade

Upgrade `AquaSynthesizer` — do not rewrite; extend.

- **TL-SYNTH-1** `[sonnet/high]`: Upgrade `libs/test_lab/src/test_lab/aqua_synthesizer.py`:
  - **Two-step flow**: `propose_config(source)` → returns `SynthConfig` dict (inferred from schema or real data); `generate(config)` → produces TSV + `synthetic_data_config.yaml` (archive record, NOT a pipeline data analysis recipe — add prominent header comment).
  - **Two modes**: `mode: demo` (clean output) vs `mode: stress_test` (with error injection block).
  - **Error injection block** (stress_test only): `missing_values` (per column, rate), `wrong_type` (per column, rate), `duplicate_ids` (column + rate), `pk_mismatches` (rate), `schema_errors` (missing_column / wrong_column_name / extra_column), `malformed_fields` (out-of-range, unparseable dates, rate).
  - **Named scenarios**: `save_scenario(config, name, description)` → writes to `libs/test_lab/scenarios/<name>.yaml`; `load_scenario(name)` → returns `SynthConfig`; `list_scenarios()` → list of names.
  - **YAML config output**: saved alongside generated TSV. Add prominent comment header: `# synthetic_data_config.yaml — Archive record. NOT a pipeline data_analysis_recipe. NOT processed by the SPARMVET data engine.`
  Gate: demo mode generates clean TSV matching schema; stress_test injects stated error rate ±2%; scenario round-trip (save → load → generate produces same schema); `pytest libs/test_lab/tests/test_aqua_synthesizer.py -q` passes.

### 34-F — Anonymisation Tool

- **TL-ANON-1** `[sonnet/medium]`: Implement `libs/test_lab/src/test_lab/anonymiser.py`:
  - `anonymise(filepath, id_column, personal_columns, pattern)` → writes anonymised TSV + mapping TSV.
  - `anonymise_batch(filepaths, id_column, ...)` → multi-file consistency (same original_id always maps to same anon_id).
  - ID patterns: sequential (`ANON_{:05d}`), hash-based (SHA256 truncated), custom prefix.
  - Mapping TSV columns: `original_id`, `anon_id` + any stripped personal columns.
  - Output summary: instructions for de-anonymisation via BLUEPRINT join.
  Gate: round-trip test (anonymise → de-anonymise via join → original IDs restored); multi-file consistency test (same original_id maps identically across two files); personal column stripping verified.

### 34-G — Reformatting Tools

- **TL-REFORMAT-1** `[haiku/low]`: Wire `ExcelHandler` (already exists in `libs/ingestion/`) into a TEST_LAB-accessible function in `libs/test_lab/src/test_lab/reformatter.py`. Add CSV→TSV. Add bulk folder processing. Output: TSV files + summary of sheets/files converted. Gate: multi-sheet XLSX converts to N TSV files; CSV with non-tab delimiter converts correctly.

### 34-H — UI (gates on library tasks)

- **TL-UI-SHELL-1** `[sonnet/medium]`: TEST_LAB UI shell in `test_lab_studio.py` — left sidebar accordion with panels for each tool (ID Reconciliation, Data Analysis Recipe Scaffolding, Synthetic Data, Anonymisation, Reformatting). View title banner. Gated by `test_lab_enabled` app features flag (ADR-071). Sidebar slot type: `test_lab` — add to sidebar registry. Gate: app starts with `test_lab_enabled: true`; accordion panels render; `test_lab_enabled: false` shows no TEST_LAB nav.

- **TL-UI-REFORMAT-1** `[haiku/low]`: Reformatting panel — file upload (XLSX/CSV), sheet assignment UI for XLSX (sheet → TSV name), convert button, download TSVs.  
  Depends: TL-REFORMAT-1, TL-UI-SHELL-1.

- **TL-UI-RECONCILE-1** `[sonnet/high]`: ID Reconciliation panel — multi-file upload (2–6 files), PRE-CHECK result display (compatibility groups, suggested matching order), pairwise match table (side-by-side, sorted by certainty descending, chunked 50 rows, bulk-accept 100% button, per-row verify/reject), pattern suggestion panel (ranked suggestions with expected match count, apply button), recode workflow (action picker, cleaned ID preview, re-run matching), many-to-many flag dialog (mandatory written reason), id transformation download (YAML).  
  Depends: TL-IDLIB-CORE-1, TL-UI-SHELL-1.

- **TL-UI-SCAFFOLD-1** `[sonnet/medium]`: Data analysis recipe Scaffolding panel — file upload, "Continue from ID Reconciliation" mode (uses session-held reconciliation output), join key selection, boilerplate ZIP download. Displays what was baked in (ID cleaning steps, join keys, file count).  
  Depends: TL-SCAFFOLD-1, TL-UI-RECONCILE-1.

- **TL-UI-SYNTH-1** `[sonnet/medium]`: Synthetic Data panel — schema/file upload, proposed config review table (per-column editable params), mode toggle (Demo / Stress test), error injection config block (shown only in stress_test mode), n_rows input, generate button, scenario save/load controls, download TSV + YAML config.  
  Depends: TL-SYNTH-1, TL-UI-SHELL-1.

- **TL-UI-ANON-1** `[sonnet/medium]`: Anonymisation panel — file upload (multi-file), ID column selector, personal column selector (to strip), pattern picker (sequential/hash/custom), generate button, download anonymised TSV(s) + mapping TSV + de-anonymisation instructions.  
  Depends: TL-ANON-1, TL-UI-SHELL-1.
