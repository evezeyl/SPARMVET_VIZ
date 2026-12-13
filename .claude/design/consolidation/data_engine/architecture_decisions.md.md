# Checklist: `.claude/knowledge/architecture_decisions.md (the ADR log), the entries with data-engine content`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes (the listed entries; every other entry of the log has no data-engine content, checked by the headings and the grep of the entry texts for tier, key, cache, anchor, stored, join, filter, ingest)**

The ADR log is a record, not a second source (D-1259); nothing is edited here. Each row is one entry or one decision point of an entry. Where an entry is superseded in part the row says so. ADR-099 and ADR-097 were read by decision points; their HOME and export parts belong to the HOME and export documents.

| Element of the source (lines) | Where it went |
|---|---|
| ADR-011 (lines 110-128) modular monorepo, independent packages | Not data engine: belongs to `rules_runtime_environment.md` (architecture of libraries) |
| ADR-012 (129-145) staged data assembly: layer 1 wrangler, layer 2 assembler (PROPOSED; `join_on` stale, now `on` or `left_on`/`right_on`, ADR-102) | DE section 5.2 (One registry row) and section 13 (the files) |
| ADR-013 (146-158) dual-validation manifests: `input_fields`, `output_fields`, `wrangling` (SUPERSEDED by ADR-100) | Superseded: `output_fields` and `final_contract` removed, the published columns are the last `polars_select` (D-0034): DE section 4; `input_fields` as the typed list: spec |
| ADR-014 (159-173) identity logic for wrangling (SUPERSEDED in part by ADR-100) | The identity rule (an empty tier equals the one before): DE section 4. A missing `wrangling`, `wrangling: []` and a flat list are refused: spec |
| ADR-016 (184-193) package-first authority, editable mode | Not data engine: `rules_runtime_environment.md` |
| ADR-018 (194-205) unified transformer model, one shared registry (example actions `strip_whitespace`, `split_column` no longer exist) | DE section 5.2 (One registry) |
| ADR-024 (257-285) tiered wrangling and data lifecycle: three tiers (T1 persisted as `tmp/session_anchor.parquet`, T2 as `tmp/branch_*.parquet`, T3 "interactive UI view, transient"), nested tier keys, identity logic, flat list rejection (LEGACY-FLAT-WRANGLING-1) | DE sections 4 and 6. The file names and "T3 transient" are stale (D-0343, D-0739): replaced by the stored names of DE section 6 and by T3 stored when the plot has own steps; flat list rejection: spec |
| ADR-031 (410-425) data tier, session persistence, path authority, Locations 1 to 5 (`session_anchor.parquet`), `decision_hash` in Parquet metadata (DEPRECATED by ADR-101) | Locations: belong to the deployment and runtime documents; the folders of the engine: DE section 6 (D-0739); `decision_hash`: DE section 6 Built differs |
| ADR-034 (454-464) unified diagnostic layer: `SPARMVET_Error` with a `tip`, soft note modal, Levenshtein suggestion for a missing column, fail-fast viz | DE section 9 (the error class, closest name). The modal: HOME. The viz pre-validation: plot engine (CONSOL-PLOT-ENGINE) |
| ADR-042 (733-746) YAML `on` resilience (SUPERSEDED by DEC02, check T07) | Belongs to spec (an unquoted `on` is refused by the checker) |
| ADR-089 (4303-4359) points 1 and 2: chained keys, inputs of each key (SUPERSEDED by ADR-101) | Replaced by DE section 7.1 (series key). History: the hash of the upstream key is gone |
| ADR-089 point 3: fail-safe default (the key covers everything except a short list of downstream parts) | DE section 7.1 (coarse part, `tier1_material`) |
| ADR-089 point 4: two recipe hashes (file set `manifest_sha256` vs the resolved content in the keys) | DE section 7.1 (resolved content in the keys) and 7.2 (`R`) | <!-- audit:allow-old-word -->
| ADR-089 point 5: the loaded recipe in memory is checked by content digest at the start of each session | DE section 7.1 (`files_signature`) |
| ADR-089 point 6: Tier 2 is stored, `<name>__T2.parquet`, key in the metadata, recomputed from a valid Tier 1 | DE sections 4 and 6 |
| ADR-089 point 7: every read of an anchor goes through the key check; "exists so reuse by name" removed | DE sections 1 and 6 |
| ADR-089 point 8: data fingerprint a content hash; a cheaper size-and-time option a possible later setting | DE section 7.1 (data hash bullet); the option is not decided |
| ADR-089 point 9: develop new steps in Tier 2, then move to Tier 1 | DE section 4 (Advice to a recipe maker) |
| ADR-089 point 10: cache location unchanged (`user_sessions/anchors`) | Stale: replaced by D-0739 and D-0731 (DE section 6) |
| ADR-090 (4360-4400) points 1 and 3: order rules, a new action that can reorder rows states its rule and has a test (amended by ADR-100 DEC34: a required order parameter) | DE section 5.3 |
| ADR-090 point 2: plots seeded, `DEFAULT_RANDOM_STATE = 0`, plotnine treats `random_state=0` as no seed (STALE in part: null/random now refused, D-0056) | Belongs to the plot engine (CONSOL-PLOT-ENGINE); DE section 5.3 points to it |
| ADR-090 point 4: guard `test_anchor_determinism.py`; point 5: cache version raised to 2; point 6: the docs page | DE sections 5.3, 7.1 (cache version history), 12 |
| ADR-097 (4822-5036) reproducible export and import: two export modes, seed in effect, four hash legs, T3 steps reach the engine only through a forked export-time copy, import file-based, verification warns | Belongs to `export_specification.md`. The key and hash definitions it uses: DE section 7 |
| ADR-099 (5063-5210) points 1-4, 6-11, 13-15: exploration vs audit, audit mode, no draft, levels of step, consistency shown, export, names, intended use, configuration, reason, import | Belongs to HOME and the export documents |
| ADR-099 point 5: original and audit data (original T1/T2 never changed, audit T1/T2 recomputed) | DE section 10.1 and 10.2 |
| ADR-099 point 12: where a step goes (the original recipe plus steps at the end of the lists) | DE section 10.1 |
| ADR-099 point 16: development rules (wrong recipe corrected, no shim, tests adapted) | Belongs to `.claude/workflows/agent_principles.md` (not data engine). Point 16(d) names the place of the graph: `utils.recipe_graph`: DE section 13 |
| ADR-101 (5255-5278) points 1 to 7: two families of hashes, series key, precise parts from the recipe graph, data hash full content once per session, on-demand hashes `c`, `A`, `Rec`, `AR`, identity rule, `decision_hash` retired, plot input key dropped; the note of 2026-11-26 on points with no ledger line | DE section 7 (all points); the note: DE section 7.2; its "no ledger line" is replaced by D-1276 (O5, settled) |
| ADR-102 (5279-5303) a join keeps the declared key types; no join step skipped silently; self-join form (note of 2026-11-15 superseded by D-0183) | DE section 5.4; the form of the self-join: D-0183 |
| ADR-103 (5304-5329) missing values in filters follow Polars, `na` required, counts and warnings, NaN apart, old steps `remove`, every filter and operator offers the choice | DE section 5.4 (engine rule); the counts and the tick on screen: HOME |
| ADR-104 (5330-5356) no silent error, the recipe is the scientific document, seed held, every operator usable, filter value typed | DE sections 1, 5.4, 9; the seed: plot engine; the screen side: HOME |
| ADR-107 (5407-5439) the recipe gate of HOME: structure at start, data when chosen, a wrong file refused not the recipe, plot not drawn keeps the recipe, empty choice, named default, recheck paths | DE sections 2, 9 and 11 (the engine side: file refused, plot not drawn, machine failure stops); the gate and its words: HOME; the limit (a recipe bug vs a file problem): DE O8, agent-only, task RECIPE-PRODUCTION-TESTING-STUDY |
| ADR-021 (226-237) reactive state: the Anchor (unmodified master table) vs a filtered view (SUPERSEDED by ADR-098, ADR-099, ADR-105) | Superseded: exploration filters change only the table viewed and no plot (D-0327): HOME; the anchor is the stored table: DE section 6 |
| ADR-040 (561-732), ADR-045 (852-930), ADR-051 (1383-1478) lineage navigation, server decomposition, `home_theater.py` decomposition (mention anchors and `ConfigManager`) | Not data engine: HOME, BLUEPRINT and app architecture (`rules_app_structure.md`) |
| ADR-050 (1336-1382) orchestrator three-path materialization: Path A bare data schema stored directly; Path B named assembly with an ordered ingredient dict (the first declared ingredient is the base frame, the ordering law); Path C legacy fallback to the first assembly; join-key normalisation to String (SUPERSEDED in part by ADR-102) | DE section 8 ("How tier 1 of a collection is built": Path A, the ordered join, the unknown-id error replaces Path C, checked `orchestrator.py:640-700`); the String cast is removed: DE section 5.4 |
| ADR-069 (2154-2222) complete export audit trail: provenance fields always present, `decision_hash` read from the Parquet key (partly stale) | Belongs to `export_specification.md`; `decision_hash`: DE section 6 Built differs |
| ADR-084 (4009-4092) TEST_LAB toolbox architecture | Not data engine: TEST_LAB |
| ADR-087 (4235-4260) manifest errors raise an exception, the app reports and skips, never exits (`DeploymentFailure`, `raise_if_errors`) | The engine side: a recipe error is an exception, never an exit (`DeploymentFailure`, caught in the gate): DE section 9, row "A recipe error never exits the app"; the app side (list, notice): HOME |
| ADR-094 (4585-4648) HOME gates automatically on load (SUPERSEDED on the HOME gate by ADR-107) | Replaced by ADR-107 (row above) |
| ADR-098 (5037-5062) exploration filters preview on every view | Superseded by ADR-099, ADR-105 and D-0327: HOME |
| ADR-100 (5211-5254) recipe format version 1 | Belongs to spec; the engine points (DEC34 required order parameter, DEC39 `modif_filter`, DEC37 `polars_drop`, DEC41 NaN actions): DE sections 5.2, 5.3, 5.4 |
| ADR-106 (5380-5406) the visualisation library follows the recipe standard; corrects the citation ADR-035 for the Polars parity | Plot engine (CONSOL-PLOT-ENGINE); the corrected citation: DE section 5.2 |
