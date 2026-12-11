"""The data of a 1:1:1 pair (rules_data_engine.md section 2), read as the app reads it: the files the example-data file of the pair recipe lists
(`<name>_data_analysis_recipe.data.yaml`, D-1022; W5: a recipe names no data file, D-0967), relative to the recipe's own folder (D-1148), through the ingestion."""
from pathlib import Path

from ingestion.ingestor import ingest
from utils.example_data import example_data_file_of, read_example_data

DATA = Path(__file__).resolve().parent / "data"


def pair_files(action: str, recipe: dict) -> dict:
    """{table: file} the example-data file of the pair of `action` lists; a table with no usable file fails here, naming why."""
    listing = read_example_data(example_data_file_of(DATA / f"{action}_data_analysis_recipe.yaml"), str(recipe["id"]), None)
    assert listing.found and not listing.problems, f"the example-data file of the pair {action}: {listing.problems or 'missing'}"
    bad = {t: e.problem for t, e in listing.entries.items() if not e.usable}
    assert not bad, f"the pair {action} lists files that cannot be read: {bad}"
    return {t: e.path for t, e in listing.entries.items()}


def pair_tables(action: str, recipe: dict) -> dict:
    """{table: LazyFrame} of a pair: every data schema (a one-table pair is the recipe itself, its table is its id)."""
    files = pair_files(action, recipe)
    schemas = recipe.get("data_schemas") or {recipe["id"]: recipe}
    return {name: ingest(files[name], name, schema) for name, schema in schemas.items()}
