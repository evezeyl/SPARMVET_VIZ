Replaced on 2026-12-12 by the task NORDIC-NAMES-END-TO-END (D-1279, D-1283, D-1286): the live files `.claude/design/current_limits.md`, `.claude/design/recipe_format_spec.md` and `.claude/rules/rules_data_analysis_recipe_structure.md` hold the new wording. This is the old wording only; it is not current.

## current_limits.md (rows removed, built by NORDIC-NAMES-END-TO-END)

| The name of an export bundle keeps only the letters A to Z, digits, underscore and hyphen of the name the user types; every other character, the Norwegian letters included, becomes an underscore (and at most 40 characters). Two names that differ only in such letters give the same bundle name. | The bundle folder name has `_` where a letter was; the time stamp keeps two bundles apart. | Type a name in ASCII letters. | Open choice, not decided (reported by NORWEGIAN-CHARS-TEST-1). | RAN 2026-12-12: `app/tests/test_nordic_chars.py::test_the_export_label_is_sanitised_and_said` (pins today's behaviour). |

| A table id with a Norwegian letter is accepted by the recipe check, but the default marker `<table id>_not_in_original_data` must be ASCII (E06), so the recipe is refused with a message about the marker whose own suggestion is refused again. | E06 "the marker ... is not a column name" with an example that is itself refused. | Give the table an ASCII id (the label may hold the letters), or write an ASCII marker in `completion`. | Open choice: limit table ids to ASCII with their own message, or build the default marker from an ASCII form. | RAN 2026-12-12: `app/tests/test_nordic_chars.py` (xfail `test_a_table_id_with_a_letter_and_its_default_marker_passes_the_check`). |

## recipe_format_spec.md, the group id paragraph

**The group id** (`analysis_groups.<group id>`; rule file `rules_data_analysis_recipe_structure.md` section 8). Letters (including æ, ø, å) are allowed in every id and name (D-1279); the shape of a group id was an open point that D-1279 answers together with the other ids (question 179 folded into question 161). The key is free text: spaces, emoji and punctuation are allowed; HOME sanitises it for its internal id (`_safe_id`, `app/handlers/home_theater.py:131`) and keeps the unicode and emoji verbatim in the `ui_label`. The checker does not judge group ids (it judges plot ids: P03 snake_case, `recipe_check.py:1246`). Two other sources say a group id is snake_case with no spaces and no emoji (`rules_agent_role_bioscientist.md` 3-D and `docs/appendix/data_analysis_recipe_structure.yaml`): not a decision of Eve; the group-id shape is a build detail of task NORDIC-NAMES-END-TO-END (the browser id made from a group id gets an internal encoded form the user never sees; section 21 Settled).

## recipe_format_spec.md, E06
| E06 | E | the `marker` is not a column name (letters, digits, underscores, starting with a letter), is already a field of the table, or is the marker of another table (a join of three tables that share a marker would hold two columns of one name) | write another name, for example `<table>_not_in_original_data` |

## recipe_format_spec.md, P03
| P03 | E | plot id not snake_case. **Built differs (D-1279):** the form rule is ASCII only (`recipe_check.py:63, 65, 1246`, an agent reading, PROVISIONAL); D-1279 allows letters (æ, ø, å) in every id, so a plot id with a letter is not refused for that. Task NORDIC-NAMES-END-TO-END | |

## recipe_format_spec.md, T05
| T05 | E | `id` differs from the file name | |

## recipe_format_spec.md, the letters row
| Letters are allowed in every id, name and file name (D-1279, 2026-12-12) | recipe id, table id, plot id, group id, labels and every file and folder name the app writes may hold letters such as æ, ø, å. **Built differs:** the id form rules (`recipe_check.py:63, 65, 1246`), the completion marker pattern E06 (`recipe_spec.yaml:218`, `id_completion.py:146`), the export name filters (`export_handlers.py:1141, 1337, 2245, 2759`, `export_copy.py:30`, `lineage_diagrams.py:83`) and the browser id of a group (`home_theater.py:128-134`) are ASCII only; task NORDIC-NAMES-END-TO-END (branch `task/nordic-chars`, built 2026-12-12) | D-1279, refining D-1164, D-1177 |

## recipe_format_spec.md, O11
| O11 (179) and the id rules | The group id, and the ASCII id rules | D-1279: letters are allowed everywhere (question 161, the former 162 and 179 folded in). The group id shape and the ASCII form rules of the checker are Built differs, task NORDIC-NAMES-END-TO-END |

## rules_data_analysis_recipe_structure.md section 8
  <group_id>:                         # Snake_case, no spaces
      <plot_id>:                      # Snake_case; unique within this recipe (D-0771: two recipes may use the same ids)
- `plot_id` must be snake_case (ASCII identifier — letters, digits, underscore) and **unique within its recipe** (P07). Two recipes may use the same plot ids, and a plot may be reused between recipes; each plot is read from its own recipe and its own table (D-0771, D-1168; D-0534 is replaced). The stored files carry the recipe id, so they never mix (`rules_data_engine.md` section 1, built). There is no check across the recipes of a folder: the set check X5 (`check_recipe_set`) is removed (built 2026-12-11, task PLOT-ID-RULE-CONFLICT); the Gallery keeps two examples with the same plot id. HOME registers one plot output per plot id, and each output draws the plot of the recipe open now (`app/handlers/home_theater.py`, `_make_group_plot_handler`: `active_cfg()` is read when it draws; read in the code, not run in a browser). Tests: `app/tests/test_stored_files_per_recipe.py` (the stored and audit tables, HOME's audited plot table), `app/tests/test_same_plot_id_two_recipes.py` (the export). A known gap: the Reshuffle seed pin of a plot is kept in the view by plot id across a change of recipe (`.claude/design/current_limits.md`).
- `group_id` (the dict key) is auto-sanitised to a Shiny-safe internal ID via `_safe_id()`. **Spaces, emoji, and punctuation are allowed** — they're stripped from the internal ID but preserved verbatim in the visible label. (Updates ADR-036: previously hardcoded sanitisation; now general regex sanitisation.)

