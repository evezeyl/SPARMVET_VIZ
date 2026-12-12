Replaced on 2026-12-11 by D-0771 and D-1168 as built (task PLOT-ID-RULE-CONFLICT: the set check X5 is removed) in `.claude/rules/rules_agent_role_bioscientist.md` sections 3-D and 6. Archive, not a rule.

- `plot_id` must be **unique within its recipe** (D-0771, D-1168); the recipe-set check X5 still refuses a repeat across recipes (task PLOT-ID-RULE-CONFLICT).
- [ ] All `plot_id`s are snake_case and unique within their recipe (D-0771, D-1168; X5 still refuses across recipes, task PLOT-ID-RULE-CONFLICT).
