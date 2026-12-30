# Blueprint Architect Library (blueprint_arch)

**Authority:** ADR-045, ADR-067

Pure-Python draft sessions of BLUEPRINT (the files of a draft, undo and redo, the new-recipe scaffold and the recipe helper's context). Zero Shiny imports — fully headless-safe and importable by debug scripts, test suites, and CLI tools without side effects.

## Purpose

Provides the headless core of the Blueprint Architect user space: the draft sessions its screen (`app/blueprint/`) edits. The old screen's modules (the navigator, the TubeMap mapper, the schema registry, the Joint Designer, the group manager, the old agent adapter and tools) were removed in BP-S21; the plot lineage lives in `utils.recipe_structure`. Separated from `app/` under ADR-067 so this logic can be tested and invoked independently of the Shiny runtime.

## Key Components

- **DraftStore, DraftSession (draft_session.py)** (slice S12, D-1144, D-1142): BLUEPRINT's draft sessions, headless. A session is a folder `<blueprint folder>/sessions/<session id>/` with its card (`session.yaml`), its recipe files (`recipe/`), the copies of its example data (`recipe/data/`, paths from the recipe's folder, D-1148), its edit journal (`journal/`) and the preview's tables (`preview/`, emptied when the session opens). Every change is written at once; undo and redo are byte-exact and work after the session is opened again; a file changed by hand is never overwritten by undo. The edits, their check and the journal are `utils.recipe_edit` (BP-S10); the recipe is read again with a `utils.recipe_loader.RecipeReadCache`, so only the changed file (and the main file) is parsed again.

## Draft sessions

```python
from blueprint_arch.draft_session import DraftStore, SessionRefused, OutsideIncludes
from utils.recipe_edit import SetValue, EditRefused

store = DraftStore(blueprint_folder)                      # handed in by the app (BlueprintSettings, slice S18)
session = store.new("my_recipe", "My recipe")             # or: store.import_recipe(path).session
session.apply(SetValue(("info", "ui_label"), "New name")) # computed, checked, written, journaled: one undo
session.undo(); session.redo()
raw, problems = session.recipe()                          # the recipe as it reads now, and the problems of reading it
store.rename(session.id, "Run of Monday"); store.list(); store.open(session.id)
store.export_session(session.id, "s.zip", include_data=False)   # no key, no absolute path in the zip
store.import_session("s.zip")                             # always a NEW session; a file that differs is told
store.delete(session.id)
```

Refusals are `SessionRefused` (plain sentence, nothing written); an include outside the recipe's folder at import is
`OutsideIncludes` (import again with `copy_outside=True`: the file is copied into `imported/` and the include reads the copy).
The cost of one change on the demo recipe: `libs/blueprint_arch/tests/debug_cost_per_change.py` (design of BLUEPRINT round 2, 6.1).

## Design Constraints

- **Zero Shiny imports** — Two-Category Law (ADR-045). Any file in this lib is safe to import from headless contexts.
- **No `sys.path` hacks** — must be installed editable (`pip install -e libs/blueprint_arch`).
- **Writes only in BLUEPRINT's own folder** — `DraftSession (draft_session.py)` writes the files of a draft session in the BLUEPRINT folder it is handed (D-1144) and never the file a recipe was imported from (D-0495, D-0847).

## Installation

```bash
pip install -e libs/blueprint_arch
```

## Tests

```bash
PYTHONPATH=. .venv/bin/python -m pytest libs/blueprint_arch/tests/ -v
```

| Test file | Covers |
|---|---|
| `test_draft_session.py`, `test_draft_branch.py` | The draft sessions: files, undo and redo, import and export, a branch of a draft |
| `test_new_recipe.py` | The new-recipe scaffold |
| `test_recipe_agent.py` | The recipe helper's context |
