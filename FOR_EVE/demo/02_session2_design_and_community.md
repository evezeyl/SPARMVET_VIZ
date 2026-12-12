# Session 2: design, mechanisms and community

Audience: people who want to understand how the app is built and how they can help.
Order: proposal from the architect review, section B (the order is Eve's to decide).
Diagrams are named by their model name. They are in `docs/UML/app.mdj` (open in StarUML);
the rendered pictures sit in `docs/UML/diagrams/`.

Timings are suggestions.

---

## 1. Goals to mechanisms (about 5 minutes, one table, no diagram)

| Goal | Mechanism | Where |
|---|---|---|
| Same data and recipe give the same result | Recipe steps only from a list of registered actions; cache keys | `libs/transformer`; `libs/utils/src/utils/table_keys.py` |
| Nothing changes silently | Id warnings, recipe checks with permanent codes, the id log | `libs/utils/src/utils/recipe_check.py`; `libs/utils/src/utils/id_log.py` |
| Adjustments are documented | Adjustment copy of the recipe; each step has a reason | `libs/utils/src/utils/audit_copy.py`; `app/modules/audit_places.py` |
| The app does not choose for the user | Informs and warns; the user writes the reason and decides | `.claude/rules/ui_implementation_contract.md` section 3 |
| The original is never changed | Input files are read only; the adjusted copy is a separate file | `.claude/design/home_guardrails.md` |
| Unfinished work can be resumed | Session register and saves | `.claude/design/session_register.md` |

## 2. One recipe, one app (about 5 minutes)

- Diagram **CTX-1** (`System_context`): the app, the deployment file, the recipes, the data, the user.
- Diagram **DM-RECIPE** (`The_recipe_data_model`): what a recipe holds: data schemas, tiers,
  joins, plots, metadata.
- Point out: the app is installed once; the recipe and the data are given at start.

## 3. Layers and Clear Lines (about 5 minutes)

- Diagram **PKG-TIERS** (`Library_tiers`), and **C4-CONT** (containers).
- Tier 1: `libs/utils`, no imports from other domain libraries.
- Tier 2: the domain libraries (transformer, viz_factory, ingestion, and others). They do not
  import each other.
- Tier 3: `app/` wires them together. The rule and its test are in `.claude/rules/rules_runtime_environment.md` section 4.
- The named exception: `libs/test_lab` may use other libraries (declared in its `pyproject.toml`).

## 4. Engines: what is chosen, what is tested, what is not moved (about 5 minutes)

- The recipe names its engine. Today there are two engine rows in `engines.py:45` (ENGINE_TABLE):
  python-polars for the transformation and plotnine (close to ggplot2) for the plots.
- Show the list in `libs/utils/src/utils/engine_boundary.py` and run its test
  (`libs/utils/tests/test_engine_boundary.py`): the test fails when engine code is not listed.
- Say honestly what is **not** done: the objects that cross the seams are still the engine's own
  (Polars LazyFrame, plotnine). A second engine has **not** been shown to work. The moves of the
  code are not decided (`.claude/design/engine_boundary_map.md`: 92 places, 16 mixed, 29 table
  library, 24 names as data).
- Suggested words (architect): "the seams are named and tested; the moves are the next stage".
  Do not say "R is a matter of adding a row": the registry imports each entry, and the checker,
  the lineage and the formula check are Polars-only today.

## 5. Reproducibility chain: the cache keys (about 5 minutes)

- Diagram **HOME-AUDIT-CACHE** (chained keys) and **SEQ-OPEN** (what happens when a recipe opens).
- Read one key aloud: the parts are labelled, for example `E` (engine and version), `rC`
  (recipe content), `dC` (data content), `a1` to `a3` (audit steps), `s2`, `s3`.
- The keys say "same state". A key never decides a rebuild by itself. The fail-safe is a coarse key:
  at worst an extra rebuild, never a wrong reuse (`libs/utils/src/utils/table_keys.py`, ADR-089, ADR-101).
- Say: "a table is served only under its key. It is not tamper-proof: there is no signature."

## 6. Audit and export (about 6 minutes)

- Diagram **HOME-AUDIT-FLOW** (how a step is tried, given a reason, and added).
- Diagram **EXP-MODES** (`Export_bundle_contents`): what is in an export.
- Open a real export (prepared before the demo). Show the adjusted recipe, the README, the
  audited table files.
- Say what is **not** built yet: the original recipe beside the adjusted one, the audit log, the
  recipe hash in the run file (`.claude/rules/ui_implementation_contract.md` section 7.2, and
  `current_limits.md`).

## 7. Guardrails and refusals (about 5 minutes)

- Diagram **HOME-AUDIT-GUARDRAILS**. Show one **refusal** (for example an action that is not
  registered, or a join type that is refused) and one **warning** (for example an id that is
  missing in a table).
- Joins: the metadata is joined only with a left join from the data table (rule J16). A cross
  join is refused. Lineage follows only the left, inner and semi joins for now (`step_effects.py:30-31`).

### Honest security slide (suggested wording, check)

- "Recipes are code. The app runs only a list of registered actions."
- "Formulas are parsed, checked against a closed allow list, and run with empty builtins
  (`formula_check.py`). Some functions are blocked (for example text formulas for statistics,
  `Expr.inspect`, shuffle and sample, deserialisation, plugins, `pl.Object`)."
- "Whether this is enough has not been re-verified. Use recipes you trust."
- Do **not** say "complex actions are blocked" or "secure" (architect review: wrong as worded;
  `current_limits.md:31`).
- A full security audit is planned before production (Eve, 2026-11-30).

## 8. Done now, vision, not decided (about 5 minutes)

Three columns, the same content as `00_overview.md` section 7:

| Done now | Partly | Vision (planned) |
|---|---|---|
| Layered libraries; engines named in the recipe (Polars, plotnine); cache keys with the engine; deployments and app features; branding; the recipe checks and id warnings; the hash-based cache keys; audit with reasons; export with the adjusted recipe; Gallery | Engine split of the code (a record only); lineage for some joins; data corruption checks (upload hash taken once); the original recipe beside the export; sessions (snapshot, metadata update); Blueprint with AI (advise only); Lab | R (ggplot2 and derived), maps, time series, alluvial plots, dplyr, non-tabular data (trees) |

Say: "Vision items are not promises of a date. The architecture gives the seams; the moves are
the next stage."

## 9. Mechanisms under the hood (her list, mapped)

From her draft, "Mechanisms under the hood". Each item points to the section above.

| Her item | Where in this page |
|---|---|
| Recipe specification: missing data has to be decided per table; controls and warnings; enforced rules and good practice | section 7 (recipe checks, id warnings); `recipe_spec.yaml:24` |
| Refused actions, guidelines and warnings: security, placement of actions and joins, allowed and recommended join types, consequences along the lineage | sections 4 and 7 |
| Integrity: hash chain, UI efficiency, prevention of changes and corruption | section 5 (keys); `session_register.md` (decision 5) |
| Transparency and reproducibility: audit export, the original recipe is never changed | section 6 |
| Sessions: unfinished work, UI efficiency | section 8 (partly done) |

## 10. Community: how others can help (about 5 minutes)

**What exists:**
- Apache-2.0 licence (`LICENSE`).
- A public repository with issues enabled and labels, including "good first issue".
- A README with installation and tests, an ADR log (`.claude/knowledge/architecture_decisions.md`),
  conventional commits, Quarto documentation, and `developer_workflow.md`.

**What is missing before the app is shown to the community:**
- `CONTRIBUTING.md`: how to run the tests, the branch rule, the ADR rule, the Clear Lines rule.
- Issue templates: bug report and feature request.
- CI: the workflows are disabled (`.github/workflows/_disabled_workflows`).
- A "what to review first" list (the README asks for a human code review, module by module).
- A statement on AI-assisted development (suggested: include it, check).
- A security reporting line.
- The licence of the app is reviewed against the licences of the libraries it uses, as part of preparing deployment (planned).
- Three or more issues look stale (last activity 2026-11-08): close or update before the demo (suggestion).

**How the community can help:** review of the code (one module at a time), bug reports with the
steps to reproduce, feature requests with a real dataset, and contributions of recipes for new
kinds of data. **OPEN:** which remote is the public home (the evezeyl fork or the upstream
repository of the institute).

---

## Open for session 2 (from the architect review)

Listed in `README.md`, section "Open for Eve".
