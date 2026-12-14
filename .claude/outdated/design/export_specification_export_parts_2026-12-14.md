Replaced on 2026-12-14 by D-1292, D-1311, D-1315 and ADR-108 (live file: `.claude/design/export_specification.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

| Parts | **No tick (D-1315, replaces D-0298).** One Export button; every bundle holds the whole session (the session folder, data included) and the results, and can be reimported. A separate selection export (D-1316) is not reimportable; its audited files are named `_audited`. Old two-tick wording: `.claude/outdated/design/export_specification_tick_and_reproducibility_part_2026-12-13.md`. | decided (D-1315, D-1316); built state not checked (the user guide and the limits page still describe ONE tick "Also include a reproducibility/reimport bundle") |

| Raw-data warning | One short line: "The raw data files go into the zip. Check that they may be shared." The user decides; no confirmation box (D-0301; wording to be approved by Eve, PROVISIONAL). Shown always, beside the bundle export button, because every bundle holds the raw data (D-1315). Applied by the coordinator under D-0301, PROVISIONAL; Eve may move it. | applied by the coordinator under D-0301 (PROVISIONAL); built state not checked |

| `audit_recipe/<recipe id>_audit.yaml`, `audit_recipe/ERROR.txt` | Removed: no audit recipe file is written (D-1311, D-1292) and the bundle has no tick (D-1315). Old wording: `.claude/outdated/design/session_identity_and_export_rows_2026-12-13.md`. | - | removal to be built (ES-2, ES-6) |

| `data_analysis_recipes/<recipe>/` (the recipe files) | Purpose (design_t3_export_threading): a reader follows a plot from its data schema through the join steps to the plot spec. The original recipe is always in the export (D-1267; written once, in the reproducibility part when both parts are exported). | P or R | this page lists it as always included. **Built differs:** the code writes no such folder; only `data_analysis_recipes_reproducibility/` (`export_handlers.py:1805`). The purpose is served today by `lineage/lineage_graph.json` and the report diagram. The contract line is stale (documentation fix D1) |

| `data_analysis_recipes_reproducibility/<id>.yaml` | The recipe with every audit step baked in as a real step, so it can be run. | R | built per the user guide; layout to change (section 4) |

| `data_reproducibility/` | The data files the analysis read (the files themselves, not hashes). | R | built per the user guide; layout to change (section 4) |

| `seeds_per_plot`, `seed_source_per_plot` (audit, recipe, default or mixed), `seeds_per_layer`, `seeds_added_to_recipe` | The seeds really used, where each comes from, and which were written into the reproducibility recipe. |

| `session` block | Session id, audit id, metadata version, the events so far; the import records it in the event `bundle_imported`. |

**The modes are complements (ADR-097 "#45", `reproducible_export_design.md` section 2):** the Publication part never holds the raw data; the Reproducibility part never holds plots or the report; repeats between them are minimised (`effective_run.yaml` is the same in both, which lets two separately exported bundles be proven to correspond). Mode 1 is for the reader of a paper (the audit steps as human prose in Methods); Mode 2 is for someone who needs to reconstruct and verify (the replayable steps). Both can be one zip.

| **Integrity of the audit steps** (D-0784) | The export checks every step again before it writes the audit recipe; a step that fails stops that part. | `ERROR.txt` built; the re-check branch: built state not checked |

**Built (the template):** Study Context, Data Summary, Methods (written from the ACTIVE audit steps: filter, exclusion, column drop, random seed), Figures, Appendix "Decisions Considered and Discarded" (only when a deactivated step exists, which no control sets today), Raw audit steps. The section "Audit steps" is one table: Step, Written at, Action, Details, Justification, Plots built from it; it is present when an audit step or a seed pin exists. A node with `primary_key_warning` is marked "[Primary key affected]" in the Methods text. The sections of the built report are listed by D-0491 as Overview, Dataset to Plot Mapping, Provenance, About the data, Methods, Data files, Audit Trail, Processing Issues, Data Lineage and the seeds; the Data Lineage diagram is cut into parts by an estimated height (PROVISIONAL, D-1117). The report lists the warnings of the recipe (D-0079, decided; built state not checked).

| The report template | `app/assets/report_template.qmd` (the layout filter: `app/modules/report_pdf_layout.py`) |

| Tests named by the sources | `test_export_provenance.py`, `test_export_view_consistency.py`, `test_export_download.py`, `test_export_unread_tables.py`, `test_audit_places_export.py`, `test_export_audited_tables.py`, `test_audit_log.py`, `test_export_audit_coverage.py`, `test_session_import_one_reader.py`, `test_zip_limits.py` |

- Audit steps, at any tier (built for the demo, 2026-11-24, PROVISIONAL) (rules line 234): `_audited_t3_lf`, `app/tests/test_audit_places_export.py`, `audit_places.bake_place_steps`, `audit_view.PlaceAudit`, `test_audit_places_browser.py`, `written_at_words`

- 10. No independent run of the audit recipe (D-1311, 2026-12-13: the export is applied again by import into the app, on the same or another computer; no headless or automatic rerun of an audit; D-0622 second sentence dropped in part). Code pointers of the old rule still in place until the export-as-session slices: `app/tests/test_audit_recipe_runs_alone.py`, `flat_recipe.recipe_text`. Old wording: `.claude/outdated/design/export_specification_rule10_2026-12-13.md`

| 164 The original recipe in a Publication-only export | D-1267: the export always contains the original recipe; with both parts it is written once, in the reproducibility part. Replaces in part D-0192; refines D-0389 and D-0490. | section 3 (recipe folder row), section 4 (explore-only case, original recipe) |

| 165 One file or two for the audit recipe | D-1268: one file, in `final_audited/`. Refines D-0492; replaces in part D-0977. Folder names, which part opens at import and the reading of an old-layout bundle are NOT decided by it (task EXPORT-REPRODUCIBILITY-TWO-PARTS). | section 4 |

| One tick or two | D-1315 (DECIDED 2026-12-13): no tick; one bundle always whole (replaces D-0298, which replaced in part D-0295 and D-0013: two ticks, Publication and Reproducibility, old wording in the outdated file). The user guide, `current_limits.md` row 45, `spaces/HOME.md` line 59 and contract rule 10 describe one tick; the code has one tick too: a code gap, Built differs C7. The audit recipe needs no tick (this page, old rule 10, D-0192). |

| C3 | The original recipe (always, D-1267), the Reproducibility layout of D-0492 (`original/` and `final_audited/` with one audit recipe, D-1268), the hash of the audit recipe in the run file (D-0333), the explanatory line (D-0389) are not built | section 4 of this page (the audit recipe, "Not built"); `current_limits.md` export rows |

| C5 | The report structure `# Results` / `# Technical` (D-0491), tables as results exported by name (D-0485, D-0490), the `<id>_audit.data.yaml` listing (D-1051) | `app/assets/report_template.qmd`; contract; current limits |

| C7 | One tick, not two: the design has two ticks (Publication and Reproducibility, D-0298); the code has one tick, "Also include a reproducibility/reimport bundle". The user guide, `current_limits.md` row 45 and `HOME.md` line 59 describe the one tick, so they are right for the code (task EXPORT-TWO-TICKS-D0298) | `app/handlers/export_handlers.py:803`; D-0298 |

| C8 | The audit recipe is written twice (`audit_recipe/` and `data_analysis_recipes_reproducibility/`); D-1268 wants one file in `final_audited/` | `export_handlers.py:1805`; task EXPORT-REPRODUCIBILITY-TWO-PARTS |

Documentation fixes (not code): D1 this page table lists a recipe folder the code does not write; D2 this page, old rules 3 and 4 name `audited_frame` and `plot_content_rules`, which are gone; D4 `current_limits.md` row 74 (already refreshed by commit 341ce4a5); the T3 rule "audited plots only" (fixed by D-1269).
