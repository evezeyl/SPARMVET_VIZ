# SPARMVET-VIZ: overview for the demo (Tuesday 2026-12-08)

Source: Eve's introduction in `FOR_EVE/202611_demo_requirement.md` (kept as written).
Rewording marked **[reviewer wording, check]** is a suggestion from the three reviews
(`tmpAI/panel/demo_plan/`). Nothing marked like that is decided. Eve decides.

---

## 1. What it is and what it is for

SPARMVET-VIZ is a Shiny app for showing results that come back regularly, in the same way
every time. Examples: results from a pipeline, or data that is updated at intervals and must
be visualised.

- **Built for tabular results (TSV) from any field.** The examples here are bacterial genomics.
  Non-tabular data (for example trees, maps) is planned, not done.
  **[reviewer wording, check]** Her draft says "data agnostic" and "currently only tabular":
  the suggested wording is "built for tabular results from any field; the examples are
  bacterial genomics; non-tabular data is planned".
- **Built once, reused.** The app is installed once on a system. Each dataset is described by a
  **data analysis recipe**: the file that says how to load, clean, reshape and plot the data.
  The app builds its screens from the recipe when it reads it. Installing a new app for each
  new visualisation is not needed.
- **The same recipe on new data.** The same recipe with new data gives the same steps and the
  same figures. **[reviewer wording, check]** Her draft says "in a consistent manner"; the
  suggested wording is "with the same recipe every time".
- **Runs on different systems.** Galaxy, a server, a home computer. The app is started with a
  deployment configuration file, and the deployment and the app features file decide what the
  user sees (see section 4).
- **Possible uses of one installed app:**
  - a static page that shows the results of one dataset, updated at intervals or at the end of a pipeline;
  - the same page with its own branding (logo, colours);
  - a page with plots and tables and a minimum of exploration;
  - an interactive mode where a sample can be kept in the quality results and removed from the
    other analyses. A removal is only applied after a reason is given. Each removal is written
    with its reason in a copy of the recipe, and that copy can be exported.
- **Combining results.** Results of different pipelines can be combined into one view, as long
  as the analyses are done on the same set of samples. **[reviewer wording, check]** The app
  completes the ids across tables and warns when they do not match. It does not block.
- **Reuse of steps.** Recipe steps can be reused and changed for similar but specific cases.

## 2. Goals

- **Good data science, and results you can check.** Her draft says "results you can trust".
  **[reviewer wording, check]** The app cannot make a result true. What it gives is: every step is
  visible, every removal has a reason, and the same data and recipe give the same result.
  Trust is the user's, after checking.
- **Transparency and reproducibility.** These are critical, so errors can be found and corrected.
  **[reviewer wording, check]** "supports transparency and reproducibility". The export holds the
  steps. The same data, the same recipe and the same app version give the same result. **OPEN:**
  is the app version stored with an export? (see `README.md`, Open for Eve)
- **Documented adjustments (audit).** Small changes to the analysis, for example removing a
  poor-quality sample, that stay transparent and reproducible. Each one is documented.
  **[reviewer wording, check]** "A reason is required. The app does not judge the reason."
- **Clear choices.** The app explains its choices and gives the information needed to choose well.
- **The app does not choose for the user.** The app gives the tool, the reproducibility, the
  transparency and the checks. The choices stay with the person who builds the recipe and the
  person who makes the adjustments. Choices depend on context, so the app cannot prevent bad
  choices. This is her own wording and it is accurate.
- **A visualisation app, not a data exploration app.** Small changes and checks are allowed.
  It is not a new statistics program, and it is not practical to explore new kinds of data
  every time.

**Warning (her words, kept):** SPARMVET-VIZ is still in development. There may be bugs.

## 3. Major rules

- **No silent errors.**
- **Inform. Do not decide for the user.**
- **One source of truth for rules and code.**

## 4. The modules

- **HOME**: where the data and the visualisations are viewed, explored and adjusted.
  What is shown depends on the deployment configuration.
- **GALLERY**: inspiration. Shows what the app can currently draw, with a taxonomy filter
  to find what you are looking for.
- **BLUEPRINT** (needs redesign): a visual helper for writing recipes, manually, with AI, or
  with Claude.
- **LAB** (needs redesign): tools to prepare data for analysis. Conversion to TSV, simple data and
  metadata, synthetic datasets made from real data (for tests).

## 5. Vision

- One tool that is reusable and available to the community.
- One tool that can be improved and adjusted to other needs and other kinds of data analysis.
  The app must be able to grow.
- Planned (not done): R (ggplot2 and derived packages), maps, time series, alluvial plots,
  R tidyverse (dplyr) for the transformation layer, and non-tabular data such as phylogenetic
  trees (scope to define).

## 6. Under the hood

- A recipe uses wrapper actions around the engines. The engine is named in the recipe, so the
  right actions are used.
- **Security.** Her draft says: "some complex actions must be blocked ... a recipe is code".
  **[reviewer wording, check]** Suggested: "Recipes are code. The app runs only a list of
  registered actions. Formulas are checked against an allow list. This is not proven secure: use
  recipes you trust." Her draft also says "complex actions are blocked". That is not what the
  code does: formulas are checked and run with empty builtins, and some functions are blocked
  (see `02_session2_design_and_community.md`, section 7).

## 7. Done now, partly done, planned

Source: architect review, section A (claim check, file references as the reviewer found them).

| Item | Status | Where (file, line) |
|---|---|---|
| Layered libraries, one utility library, separation of roles | Done | `.claude/rules/rules_runtime_environment.md` section 4; `libs/` (8 libraries) |
| Engine named in the recipe, wrappers per engine | Done | `libs/transformer` and `libs/viz_factory`; `engines.py:45` (ENGINE_TABLE); `app/shared/engines.py`; checker EN02 in `recipe_check.py` |
| Engine part of the cache keys | Done | `libs/utils/src/utils/table_keys.py` (header); plot engine is in no table key (D-0240) |
| Code split by engine | Partly: a record, not a move | `libs/utils/src/utils/engine_boundary.py`; `.claude/design/engine_boundary_map.md` (92 places; the moves are not decided) |
| R (ggplot2), dplyr, maps, time series, alluvial plots | Planned | Two engine rows only; `.claude/design/maps_advanced_geo.md` (design) |
| Deployments and app features | Done | `config/deployment/` (4-level resolution); `config/app_features/*.yaml` (8 files) |
| Branding (logo, colours, CSS) | Done | `config/deployment/` template (branding block); `app/src/ui.py` |
| Recipe states what a missing id means | Done for ids; not for every value | `.claude/rules/rules_data_analysis_recipe_structure.md` section 13 (completion block); `recipe_spec.yaml:24` (`null_values`, `strip` required per table) |
| Refusals, join guidance, lineage warnings | Partly: anti, right, full and cross joins are not followed in the lineage yet | `libs/utils/src/utils/recipe_check.py`; `libs/utils/src/utils/step_effects.py:30-31` (D-0452) |
| Hash chain of cache keys | Done | `libs/utils/src/utils/table_keys.py`; ADR-089, ADR-101 |
| Prevention of changes and data corruption | Partly: a table is served only under its key. The upload hash is taken once, not checked at each read | `.claude/design/session_register.md` (decision 5, D-0744); `.claude/design/home_guardrails.md` section 1. Not tamper-proof (no signature) |
| Audit export; original recipe never changed | Partly: audit recipe built. The original beside it and an audit log are not built | `libs/utils/src/utils/audit_copy.py`; `.claude/rules/ui_implementation_contract.md` section 7.2 rule 10 |
| Sessions, unfinished work | Partly: register, save and restore built. Not built: recipe snapshot, metadata update, per-session id log | `.claude/design/session_register.md`; ghost save is off in the qa app features (`current_limits.md`) |
| Static page | Partly: the same app with interactivity off. Not a static HTML file | `config/app_features/pipeline-static.yaml` |
| Gallery | Done | `config/app_features/developer.yaml` and `standalone.yaml` (`gallery_enabled`); ADR-093 (no handoff, by design) |
| Blueprint with AI assistance | Partly: an advise-only first version; needs redesign | `libs/blueprint_arch` (`agent_adapter.py`) |
| Lab: convert, anonymise, synthetic data | Partly: `libs/test_lab` exists; the cgMLST conversion is still to do | `libs/test_lab/`; her draft, the conversion step |
| Refusal of complex actions as security | Wrong as worded (see section 6) | `formula_check.py` |

Open points of this table are in `README.md` (Open for Eve).

*Note for the demo: say aloud what is partly done. Do not show a partly done item as finished.*
