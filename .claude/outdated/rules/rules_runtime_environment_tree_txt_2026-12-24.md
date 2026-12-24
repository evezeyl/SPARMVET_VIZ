Replaced on 2026-12-24 (FOR_EVE item 487): the file `tree.txt` and the rules to use it instead of searching are removed. Not current. Live file: `.claude/rules/rules_runtime_environment.md`.

- **Path Map**: Use `tree.txt` in the root as the primary filesystem reference. Do not run `ls -R` or `find` commands to discover the project structure.
- **Zero-Discovery Rule**: The agent must NOT perform "exploratory" reads. If a file is not in `tree.txt` or the `Master Index`, halt and ask the user.
