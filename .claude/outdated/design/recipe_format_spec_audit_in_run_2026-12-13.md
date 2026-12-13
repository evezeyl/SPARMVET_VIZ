Replaced by D-1290 (2026-12-13), live file `.claude/design/recipe_format_spec.md` (AU05; an audit recipe is a recipe of profile `audit` only). The old wording below said that a recipe of `run` or `build` with `info.audit_of` text is read as an audit recipe, so that the exported audit recipe opens in HOME's gate (an agent's choice, question 198).

- an `id` on a step is an error, except the audit id in an audit recipe, ST08)

- **PROVISIONAL (agent choice): how the checker tells an audit recipe (profile `audit`, or `run` or `build` with `info.audit_of`), question 198.** 

-  A recipe of profile `run` or `build` that names its original in `info.audit_of` (the audit recipe of an export, opened in HOME) is read the same way.

-  **PROVISIONAL (agent choice, not stated by D-1280; question 198):** that a recipe of `run` or `build` that names its original in `info.audit_of` is read as an audit recipe, so that the exported audit recipe opens in HOME's `run` gate.

- The key `info.audit_of` is legal only in an audit recipe and refused in every other recipe (section 7.9).

- | `audit_of` | (audit only) | the id of the original recipe, written by the APP in the audit recipe of an export, never by hand (section 7.9). The check cannot tell an audit recipe from another except by this key, so it checks the value (I04: text, the form of a recipe id, not the recipe's own id); the Gallery profile refuses the key (GP07).

- (1) `id` is accepted only as the audit id of an audit step in an audit recipe; it is text

- An audit recipe is a recipe of profile `audit`, or a recipe of `run` or `build` that names its original in `info.audit_of` (the one the export writes); only such a recipe may hold a step with an audit id (ST08; **PROVISIONAL, agent choice**: D-1280 does not say how the checker tells an audit recipe; question 198).

- refused in a Gallery example (GP07) | D-0328, D-0339, D-0354 |

- | I04 | E | `info.audit_of` is not text, is empty, is not the form of a recipe id, or is the recipe's own id (PROVISIONAL words) | remove it: the app writes it in an audit recipe |

- (`audit_<8 hex>_<k>`) on a step of an audit recipe (profile `audit`, or `run` or `build` with `info.audit_of` text; D-1280): any other `id` (authors write none); an audit id in a recipe that is not an audit recipe; an audit id used twice

- **PROVISIONAL (agent choice, question 198):** which recipe counts as an audit recipe (profile `audit`, or `run` or `build` with `info.audit_of` text) | remove it
