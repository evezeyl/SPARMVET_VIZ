Replaced by: the removal of the TEST_LAB recipe scaffolding (Eve, 2026-12-23, items 347 (2) and 385 (1)); live file `.claude/rules/rules_test_lab.md`.

Prohibition 4 as it was:

4. **NEVER generate `analysis_groups:`, plot specs, or analysis wrangling from DataAnalysisRecipeBootstrapper.** Boilerplate scope only: structure + inferred types + PK hints + single-key cleaning id transformations.

Section 4 as it was:

## 4. Data analysis recipe Bootstrapper Output Scope (ADR-084 §6)

The Data analysis recipe Bootstrapper generates **boilerplate only**.

*Until D-1187's retirement is built (TL10) this part is live: the code exists. Successors: `.claude/design/spaces/TEST_LAB.md` sections 3 and 12.*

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

### 4b. Early bugs

The three early bugs (a `plotting` key instead of `analysis_groups`, a fixed `metadata_schema`, no `joins: {}` stub) are fixed: `libs/test_lab/src/test_lab/bootstrapper.py` writes `metadata_schema` only when a metadata file is given and always writes `joins: {}`. The scaffold moves to BLUEPRINT (D-1163, D-1181, D-1188).

### 4c. ID cleaning id transformation injection

When called with `id_cleaning_steps` param, the Bootstrapper may inject steps into `tier1:` wrangling. Valid actions (written by `id_reconciliation.recipe_steps`, with the prefixed names of D-0036): `polars_str_strip_chars`, `polars_cast` (String only), `polars_str_replace_all`, and `polars_with_columns` for lower case. No other wrangling is injected by the Bootstrapper.

The scaffold moves to BLUEPRINT (D-1163, D-1181, D-1188): `.claude/design/spaces/TEST_LAB.md` section 12.4, `.claude/design/spaces/BLUEPRINT.md` section 14.2.

Section 9, one point as it was:

- **Bootstrapper correctness gate:** generated boilerplate MUST pass `ConfigManager.load()` without errors. Required for TL-SCAFFOLD-1 to be done.
