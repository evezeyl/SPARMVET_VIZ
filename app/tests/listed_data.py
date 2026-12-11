"""Test helper (slice W5): a recipe a test wrote with data paths in its sources is turned into what the app reads now.

A recipe names no data file (D-0967): its files are listed in the example-data file next to it (`<file stem>.data.yaml`, D-1022), with paths relative
to the recipe's own folder (D-1148; an example-data path is never absolute, PA01). Many tests build a small world in a temporary folder and wrote the file of each
table into the recipe; `list_data(recipe_file)` takes those paths out of the recipe text (the same text edit as `assets/scripts/move_data_paths.py`), lists
them in the example-data file relative to the recipe's folder, and returns the folder that holds all the files: the orchestrator of the test reads the files with
`DataOrchestrator(..., example_base=<it>)`, the project the listed paths may lie inside (D-1156).
"""
import importlib.util
import os
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _mover():
    spec = importlib.util.spec_from_file_location("move_data_paths", ROOT / "assets" / "scripts" / "move_data_paths.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def list_data(recipe_file, base=None) -> Path:
    """Move the data paths of `recipe_file` into its example-data file (relative to the recipe's folder); returns the project folder of the test world (`base` when given,
    else the deepest folder that holds every file). A relative path in the recipe is taken relative to `base` (default: the current folder)."""
    from utils.example_data import example_data_file_of, example_data_text
    mover = _mover()
    recipe_file = Path(recipe_file)
    text = recipe_file.read_text(encoding="utf-8")
    raw = yaml.load(text, Loader=mover._Loader)
    found = mover.paths_of(raw)
    resolved = {table: (Path(p) if Path(p).is_absolute() else Path(base or ".") / p).resolve() for table, p in found.items()}
    if base is None:
        base = Path(os.path.commonpath([str(p.parent) for p in resolved.values()])) if resolved else recipe_file.parent
    base = Path(base).resolve()
    listed = {table: Path(os.path.relpath(p, recipe_file.resolve().parent)).as_posix() for table, p in resolved.items()}
    recipe_file.write_text(mover.without_paths(text), encoding="utf-8")
    example_data_file_of(recipe_file).write_text(example_data_text(str(raw.get("id") or recipe_file.stem), listed), encoding="utf-8")
    return base


def copy_listing(listing, target, recipe_id: str | None = None) -> Path:
    """Copy an example-data file to `target` (a file) with every path written again from the new folder, so that it names the same data files as before
    (paths start at the recipe's folder, D-1148). `recipe_id` replaces the `recipe_id:` line when given. Returns `target`."""
    from utils.example_data import rebased_text
    listing, target = Path(listing), Path(target)
    text = rebased_text(listing.read_text(encoding="utf-8"), listing.parent, target.parent)
    if recipe_id is not None:
        text = re.sub(r"^recipe_id: .*$", f"recipe_id: {recipe_id}", text, count=1, flags=re.M)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def copy_recipes(source_dir, folder) -> Path:
    """Copy a recipe folder (`shutil.copytree`) to `folder`, and write the paths of every example-data file in it again from the new folder, so that they name the same data
    files as before (paths start at the recipe's folder, D-1148). Returns `folder`."""
    import shutil
    from utils.example_data import rebased_text
    source_dir, folder = Path(source_dir), Path(folder)
    shutil.copytree(source_dir, folder)
    for listing in folder.rglob("*.data.yaml"):
        original = source_dir / listing.relative_to(folder)
        listing.write_text(rebased_text(listing.read_text(encoding="utf-8"), original.parent, listing.parent), encoding="utf-8")
    return folder


def copy_template(source_dir, folder, recipe_id: str) -> Path:
    """Copy a shipped template into `folder` as a test's recipe folder: its file, its folder of included files and its example-data file (W5: the template's data is
    listed there; the paths are written again from the new folder, so that they name the same files as in the shipped folder, D-1148). Returns the path of the copied recipe file."""
    import shutil
    from utils.example_data import example_data_file_of
    source_dir, folder = Path(source_dir), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(source_dir / f"{recipe_id}.yaml", folder / f"{recipe_id}.yaml")
    if (source_dir / recipe_id).is_dir():
        shutil.copytree(source_dir / recipe_id, folder / recipe_id, dirs_exist_ok=True)
    listing = example_data_file_of(source_dir / f"{recipe_id}.yaml")
    if listing.is_file():
        copy_listing(listing, folder / listing.name)
    return folder / f"{recipe_id}.yaml"


def take_example(view, recipe_id: str) -> dict:
    """What "Continue" does in HOME (W4b): the view copies the example data of the template into its intake folder and reads those copies. A view of HOME reads only the
    session (W5: the recipe names no data file); a test of a session starts from its example data this way. Returns {table: SessionFile}."""
    import contextlib
    import io
    from app.modules.example_data_use import take_example_data
    with contextlib.redirect_stdout(io.StringIO()):
        taken = take_example_data(view, recipe_id)
    assert taken.imported and not taken.not_imported and not taken.problems, (taken.not_imported, taken.problems)
    return taken.imported


def relist(recipe_file, base, replace: dict) -> Path:
    """Give one or more tables of a copied template other data files (W5: the data is named in the example-data file, never in the recipe). Every file the
    example-data file lists is copied under `base` at its path from the project root, the files of `replace`
    ({table: file}) are copied in their place, and the example-data file is written again relative to the recipe's folder. Returns `base` (the `example_base` of the test)."""
    import shutil
    from utils.example_data import example_data_file_of, example_data_text, read_example_data
    recipe_file, base = Path(recipe_file), Path(base)
    listing = example_data_file_of(recipe_file)
    rid = str((yaml.safe_load(listing.read_text(encoding="utf-8")) or {}).get("recipe_id"))
    read = read_example_data(listing, rid, None, project=ROOT)
    listed = {}
    for table, entry in read.entries.items():
        rel = Path(entry.from_project)
        target = base / (Path("replaced") / table / Path(replace[table]).name if table in replace else rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy(replace.get(table, entry.path), target)
        listed[table] = Path(os.path.relpath(target, listing.parent.resolve())).as_posix()
    listing.write_text(example_data_text(rid, listed), encoding="utf-8")
    return base
