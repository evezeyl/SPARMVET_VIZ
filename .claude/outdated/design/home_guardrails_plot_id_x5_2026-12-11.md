Replaced on 2026-12-11 by D-0771 and D-1168 as built (task PLOT-ID-RULE-CONFLICT: the set check X5 is removed; gap G7 is closed) in `.claude/design/home_guardrails.md`, `.claude/design/home_guardrail_gaps.md` and `.claude/design/session_register.md` (section 5g, fact 4). Archive, not a rule.

home_guardrails.md:
| The audit copy being taken for a clash of plot ids; the original named wrongly | I04 (`info.audit_of` must name an existing original), GP07 (a Gallery example may not carry it), P07 (one plot id in two groups of one recipe), X5 (one plot id in two recipes) | `recipe_check.py:334, 1336, 1189, 1394` | `libs/utils/tests/test_recipe_check.py` (I04, GP07; `test_the_same_plot_id_in_two_recipes_is_x5`, the audit recipe sets) | D-0534, D-0690 | built (X5 is not run by the app at start: G7) |
| G7 | The plot-id check across recipes (X5) is not run by the app at start (only the Gallery manager calls it) | `gallery_manager.py:114` | the check has tests, the app call has none | not decided | a known gap |

home_guardrail_gaps.md:
| G7 Plot ids unique within a recipe (D-0771, D-1168); the recipe-set check X5 still refuses across recipes (task PLOT-ID-RULE-CONFLICT): not checked at start | no (probably harmless today; not run in the app) | A: run the set check at start and reject the later recipe with the reason | 1 to 2 files, 1 session | yes (it rejects recipes that open today) |
## G7. A plot id is unique within its recipe (D-0771, D-1168); the recipe-set check X5 still refuses across recipes (task PLOT-ID-RULE-CONFLICT); the app does not run it at start

> **Superseded in the rule (D-1168, 2026-12-10, after D-0771):** a plot id is unique PER RECIPE, not over all recipes, and plots may be reused between recipes, each read from the correct recipe and table (task PLOT-ID-RULE-CONFLICT). The text of this gap below describes the old rule (D-0534) and is kept as the record of the analysis: the question "run X5 at start" no longer applies as written; what must still be checked is that nothing is keyed by plot id across recipes (point 1, "What is not known"). Check X5 still refuses a shared plot id in the code (`recipe_format_spec.md`, X5); adapting it is DECIDED, not built.

session_register.md (section 5g, fact 4):
(4) the plot-id check across recipes (X5, `check_recipe_set`) and its exemption switch `named_copies_are_copies` (off, `app/tests/test_every_recipe_follows_the_spec.py:114,307-310`);
