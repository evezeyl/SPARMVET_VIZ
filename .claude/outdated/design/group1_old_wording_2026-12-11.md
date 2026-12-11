Replaced on 2026-12-11 by the live files named per item (decisions D-1166, D-1158, D-1163, D-1198, D-1138, D-1168, D-0771, D-1148, D-1156). Archive: not a rule, not read as current.

## .claude/design/spaces/BLUEPRINT.md, line 4 (status)
"development deferred (D-0896, 2026-12-01; the release uses HOME and GALLERY only, D-1098); study of the refactor planned first (D-1104, D-1105, 2026-12-07)."
Replaced by: first version goes into the app now (D-1166).

## .claude/design/spaces/BLUEPRINT.md, AI assistant paragraph (Open Questions)
"this is a future idea, not a planned feature. If implemented, it must be an opt-in hook (app features config flag, off by default) -- not authorized for general deployment. The rules-based adviser (good practices, performance warnings) is the realistic near-term target; the LLM/agentic layer is exploratory and personal."
Replaced by: the Claude helper is decided (D-1138, D-1143, D-1146).

## .claude/design/spaces/TEST_LAB.md, line 4 (status)
"development deferred (D-0896, 2026-12-01; the release uses HOME and GALLERY only, D-1098); study of the refactor planned after the deployment work (D-1104, D-1105, 2026-12-07)."
Replaced by: first version goes into the app now (D-1166, D-1158, D-1185).

## .claude/design/recipe_format_spec.md
- Plot entry (line ~495): "unique over all recipes" -> per recipe (D-0771, D-1168).
- X5 (line ~640): "plot ids are unique across the recipes of a folder (a project-level check, check_recipe_set)" -> kept, marked as the old rule (D-1168).
- PA01 (line ~744): "absolute, contains `..` or `~`, or is a URL ... a path relative to the project root" -> a path starts at the recipe's folder and may go to a parent folder inside the project (D-1148, D-1156).

## .claude/design/home_guardrail_gaps.md, G7
Title and rule "a plot id is unique over all the recipes of a folder" (D-0534) -> superseded by D-0771 and D-1168; a note was added above the text. Second pass: the table row (line 19) "G7 Plot ids unique over recipes: not checked at start" and the heading (line 146) "G7. The plot id must be unique over all recipes, but the app does not check it at start" were rewritten to the per-recipe rule.

## .claude/rules/rules_agent_role_bioscientist.md (replaced 2026-12-11 by D-0771, D-1168)
- Line ~200: "`plot_id` must be **unique across ALL data analysis recipes** (globally registered at app startup)."
- Line ~326: "All `plot_id`s are snake_case and globally unique across the project."
