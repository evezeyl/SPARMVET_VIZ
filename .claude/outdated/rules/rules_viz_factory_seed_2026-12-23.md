Replaced on 2026-12-23 by the three corrected sentences of `.claude/rules/rules_viz_factory.md` section 8 (Eve, item 329; D-1603: an exact random layer has its seed written in the recipe, a `modif_` component has its own default seed). Archive, not a rule.

Old wording of section 8:

- "Every random component (jitter in all its forms) is seeded:"
- "`DEFAULT_RANDOM_STATE = 0` in `viz_factory.py` is the default seed."
- "`VizFactory(random_state=...)` changes the default for the whole factory. This is the way to fix or vary the seed in tests."
