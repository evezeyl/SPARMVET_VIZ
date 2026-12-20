"""A smallest valid data analysis recipe in format 1, for the tests that need a recipe file and nothing special in it.

`tiny_recipe()` returns the recipe as a dictionary (one table `A` with one text column `a`, one group, one bar plot);
a test changes what it is about and writes it with `write_tiny()`. The recipe names no data file (W5, D-0967): `write_tiny` writes its
example-data file next to it (`<name>.data.yaml`, D-1022), naming by default the file in the repository (`testing/data/tiny/A.tsv`, three
rows), so the recipe also passes the data check when the tests run from the project root. The recipe passes `check_recipe` in profile `run`
(`test_tiny_recipe_is_valid` in `test_data_analysis_recipe_validator.py` keeps it so).
"""
import os
from pathlib import Path

import yaml
from utils.strict_yaml import dump_plain

from utils.example_data import example_data_file_of, example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema


ROOT = Path(__file__).resolve().parents[2]
TINY_DATA = "./testing/data/tiny/A.tsv"


def tiny_recipe(recipe_id: str = "m") -> dict:
    schema = minimal_schema({"a": {"type": "String", "ui_label": "A"}}, label="A")
    schema["description"] = "One row per a."
    plot = minimal_plot("A", {"x": "a"}, [{"name": "plotnine_geom_bar", "params": {}}], label="P")
    plot["description"] = "Count of rows per a."
    recipe = minimal_recipe(recipe_id, label="Tiny", schemas={"A": schema}, plots={"p": plot})
    recipe["info"]["description"] = "A smallest recipe, for a test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "G", "description": "The one group."})
    recipe["analysis_groups"] = {"g": group}
    return recipe


def write_tiny(folder: Path, recipe: dict | None = None, name: str | None = None, data_path: str | None = TINY_DATA) -> Path:
    """Write the recipe (the tiny one by default) as `<id>.yaml` in the folder, keys in the order they were written, and its example-data file naming
    `data_path` for the table `A` (a path from the project root; it is written relative to the recipe's folder, D-1148; None: no example-data file)."""
    recipe = recipe if recipe is not None else tiny_recipe()
    path = Path(folder) / (name or f"{recipe['id']}.yaml")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_plain(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    if data_path is not None:
        example_data_file_of(path).write_text(example_data_text(str(recipe.get("id")), {"A": Path(os.path.relpath(ROOT / data_path, path.parent.resolve())).as_posix()}), encoding="utf-8")
    return path

