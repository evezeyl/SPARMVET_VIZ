Replaced 2026-12-23 (Eve: advice about a recipe belongs in BLUEPRINT and not in HOME): live text in `.claude/design/spaces/HOME.md` section 3 and `.claude/design/recipe_format_spec.md` section 11.

## HOME.md

**Information line for a tier 2 that a join does not see** (D-1367, D-1380; built 2026-12-17; PROVISIONAL words). Among the advice lines of the recipe choice, a table that has tier-2 steps and that a join reads gets one line (advice S12, once per table): "This step changes table A's own result. Joins that use table A read its T1, so they will not see it." The recipe opens as before; BLUEPRINT's Validate and tier 2 form say the same words (`utils.recipe_tiers.tier2_unseen_words`).

## recipe_format_spec.md (row S12)

| S12 | A | a table has a named T2 with steps and a joined table lists it in its `from:` (D-1367, D-1380; built 2026-12-17; an information line, never a refusal; shown in HOME's recipe choice and BLUEPRINT's Validate, and, from `recipe_tiers.tier2_unseen_words`, in BLUEPRINT's tier 2 form; one advice per table however many joins read it; PROVISIONAL words: "This step changes table A's own result. Joins that use table A read its T1, so they will not see it.") | write the step in tier 1 of the table if the joins should see it |
