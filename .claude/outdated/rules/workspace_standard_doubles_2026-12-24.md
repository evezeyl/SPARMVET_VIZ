> Replaced on 2026-12-24 in `.claude/rules/workspace_standard.md`: these rules were written in a second place too (or disagreed with it). The live file points to the one place; nothing here is a rule.

---

Two segregated temporary directories exist at the project root. Their use is **strictly non-interchangeable** (see `rules_verification_testing.md` §6 for full protocol):

- **`./tmpAI/`** — Agent-exclusive scratch space. Agents read and write here freely, without halting for user consent. Used for exploratory runs, import checks, intermediate debug artifacts, and headless CI-style validation not yet ready for user review.
- **`./tmp/`** — User-review outputs only. Reserved exclusively for `@verify` evidence that the agent declares to the user as ready for inspection. Writing agent-internal scratch here is a protocol violation.

Both directories are persistent and ignored by the embedding engine. When an agent-internal result is promoted to `@verify` status, the artifact is copied from `./tmpAI/` to `./tmp/` before the halt declaration.

---

- **Emoji Scope Rule:** Emojis are FORBIDDEN in Python docstrings, inline comments, exception messages, and decorator arguments. ALLOWED in `print()` terminal output of debug/test scripts (status icons serve a functional role), YAML `label:` values, `.md` files, and `.qmd` docs. See `rules_code_quality.md §1` for the full table.

---

requires an explicit `@verify` from the user.
