Replaced on 2026-12-11 by D-1225 in `.claude/design/recipe_format_spec.md` (checks PA01, PA02 and the Paths paragraph). Archive, not a rule.

- PA01 (as BP-S15a built it): a path in the example-data file of a template that is absolute, contains `~`, is a URL, or whose file lies outside the project; a path starts at the recipe's own folder and may go up to a parent folder inside the project; the file it resolves to (symbolic links followed) must lie inside the project (the folder that holds `pyproject.toml` above the file, else the file's own folder, or the folder the caller names: HOME, the folder the app runs from). Code: `utils.recipe_paths` (`shape_problems`, `project_problems`).
- PA02: when the caller passes allowed roots: a path of the example-data file that resolves outside them.
