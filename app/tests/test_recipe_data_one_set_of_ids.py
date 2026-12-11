"""Every dataset of a shipped recipe uses ids of ONE common set (DATA-IDS-FIX-1, Eve 2026-11-17, ledger D-0205).

Her words: "The same set of ids is used across all the datasets of the recipes, so there is a logical correspondence:
the datasets reflect analyses on the same samples". Before this test nothing compared the ids of the tables of a recipe:
the demo MLST table held 13 repeated rows (one sample with six sequence types under one scheme) and 2 samples that the
metadata did not know, and the recipe check, the data check and the build said nothing.

What is checked, on the raw files with plain text reading (not through the engine), for every shipped recipe that reads
two or more datasets that have a sample id:
1. the common set is the ids of one table: `metadata_schema`, or the table named in COMMON_SET_TABLE;
2. every id of every other table is in that set (the metadata's own lines without an id are the one allowed exception:
   the demo recipe has a visible step that removes them, D-0167); ALLOWED_OUTSIDE names, with a reason, ids that a recipe
   keeps outside the set on purpose (none today);
3. a table that is meant to have one row per sample, or per sample and scheme, has no repeat (UNIQUE_BY); the table of
   the common set has one row per sample. A long table (ResFinder, PlasmidFinder, VirulenceFinder) may repeat an id.

A test that fails names the file and the ids. The checker is also run on a broken copy of the demo data, to prove it can fail.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_data_one_set_of_ids.py -q
"""
import contextlib
import csv
import io
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

from utils.config_loader import ConfigManager

csv.field_size_limit(sys.maxsize)

ROOT = Path(__file__).resolve().parents[2]
RECIPE_DIRS = ["", "retest"]
NO_ID = {"", "-", '""'}

# The table that holds the samples of a recipe, when it is not `metadata_schema`.
COMMON_SET_TABLE = {}   # figshare_integration declares its metadata as `metadata_schema` since D-0636

# Ids a recipe keeps outside the set on purpose: {(recipe, table): (ids, reason)}.
# Empty since the template `left_join_lesson` was deleted (D-0625); a new exception is named here with its reason.
ALLOWED_OUTSIDE = {}

# Tables meant to have one row per sample (and scheme): {(recipe, table): key columns of the file}.
UNIQUE_BY = {
    ("1_test_data_ST22_dummy", "MLST"): ("sample_id", "Scheme"),
    ("1_test_data_ST22_dummy", "Summary"): ("sample_id",),
    ("1_test_data_ST22_dummy", "Quality_metrics"): ("sample_id",),
    ("1_test_data_ST22_dummy", "FastP"): ("sample_id",),
    ("1_test_data_ST22_dummy", "Quast"): ("sample_id",),
    ("1_test_data_ST22_dummy", "Bracken"): ("sample_id",),
}

EXPECTED_CHECKED = {
    "1_test_data_ST22_dummy", "figshare_integration",
}


def read_file(path):
    """Header and rows of a TSV, every value as text (quotes read as a spreadsheet would)."""
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle, delimiter="\t"))
    return rows[0], rows[1:]


def id_column_of(table):
    """The file column that holds the sample id: the field declared `is_entity_id`, else the field `sample_id`."""
    fields = table.get("input_fields") or {}
    for key, spec in fields.items():
        if isinstance(spec, dict) and spec.get("is_entity_id"):
            return spec.get("original_name", key)
    for key, spec in fields.items():
        name = spec.get("original_name", key) if isinstance(spec, dict) else key
        if str(name).lower() == "sample_id":
            return name
    return None


def listed_paths(recipe_file):
    """{table: path from the project root} of the example-data file of a recipe (W5: the recipe names no data file, D-0967; its files are listed in `<id>.data.yaml`, D-1022,
    with paths from the recipe's folder, D-1148)."""
    from utils.example_data import example_data_file_of
    import yaml
    listing = example_data_file_of(Path(recipe_file))
    if not listing.is_file():
        return {}
    tables = (yaml.safe_load(listing.read_text(encoding="utf-8")) or {}).get("tables") or {}
    return {t: os.path.relpath((listing.parent / str(e["path"])).resolve(), ROOT) for t, e in tables.items() if isinstance(e, dict) and e.get("path")}


def tables_of(raw, listed, root=ROOT, redirect=None):
    """{table name: (path, id column)} for the datasets of a recipe that have a readable file and a sample id. `listed` is {table: path} of its example-data file.

    `redirect` maps a file name to another path (used to run the checker on a broken copy).
    """
    found = {}
    sections = [(n, t) for sec in ("data_schemas", "additional_datasets_schemas") for n, t in (raw.get(sec) or {}).items()]
    if raw.get("metadata_schema"):
        sections.append(("metadata_schema", raw["metadata_schema"]))
    for name, table in sections:
        source = listed.get(name)
        column = id_column_of(table)
        if not source or column is None:
            continue
        path = Path(root) / source
        if redirect and path.name in redirect:
            path = Path(redirect[path.name])
        if path.exists():
            found[name] = (path, column)
    return found


def problems_of(recipe_id, tables, set_table, allowed_outside=None, unique_by=None):
    """The inconsistencies of the ids of one recipe, as sentences that name the file and the ids."""
    allowed_outside = ALLOWED_OUTSIDE if allowed_outside is None else allowed_outside
    unique_by = UNIQUE_BY if unique_by is None else unique_by
    found = []
    if set_table not in tables:
        return [f"{recipe_id}: the table that holds the samples ({set_table}) has no readable file or no sample id column: "
                f"name the right table in COMMON_SET_TABLE"]
    read = {name: read_file(path) for name, (path, _) in tables.items()}

    def ids(name):
        header, rows = read[name]
        column = header.index(tables[name][1])
        return [row[column] for row in rows]

    set_ids = [i for i in ids(set_table) if i not in NO_ID]
    common = set(set_ids)
    repeated = sorted(i for i, n in Counter(set_ids).items() if n > 1)
    if repeated:
        found.append(f"{recipe_id}: {tables[set_table][0].name} (the table of the samples) repeats ids: {repeated}")
    for name in tables:
        if name == set_table:
            continue
        outside = {i for i in ids(name)} - common
        allowed = allowed_outside.get((recipe_id, name), (set(), ""))[0]
        outside -= allowed
        if outside:
            found.append(f"{recipe_id}: {tables[name][0].name} ({name}) has {len(outside)} ids that are not in the set of "
                         f"{tables[set_table][0].name}: {sorted(outside)}")
    for (rec, name), key in unique_by.items():
        if rec != recipe_id or name not in tables:
            continue
        header, rows = read[name]
        positions = [header.index(k) for k in key]
        counts = Counter(tuple(row[p] for p in positions) for row in rows)
        again = sorted(k for k, n in counts.items() if n > 1)
        if again:
            found.append(f"{recipe_id}: {tables[name][0].name} ({name}) should have one row per {' and '.join(key)}, "
                         f"repeated: {again}")
    return found


def _load(recipe_file):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return ConfigManager(str(recipe_file)).raw_config


def _shipped_recipes_with_several_id_tables():
    checked = {}
    for sub in RECIPE_DIRS:
        for recipe_file in sorted((ROOT / "testing" / "recipes" / sub).glob("*.yaml")):
            try:
                raw = _load(recipe_file)
            except BaseException:  # noqa: BLE001 - a recipe that is broken on purpose is not a sample data set
                continue
            tables = tables_of(raw, listed_paths(recipe_file))
            if len(tables) >= 2:
                checked[raw["id"]] = tables
    return checked


CHECKED = _shipped_recipes_with_several_id_tables()


def test_the_known_multi_dataset_recipes_are_all_checked():
    """A recipe that fails to load or loses its id column must not drop out of the check silently."""
    assert EXPECTED_CHECKED <= set(CHECKED), sorted(EXPECTED_CHECKED - set(CHECKED))


@pytest.mark.parametrize("recipe_id", sorted(CHECKED))
def test_every_table_of_a_recipe_uses_ids_of_the_one_common_set(recipe_id):
    set_table = COMMON_SET_TABLE.get(recipe_id, "metadata_schema")
    found = problems_of(recipe_id, CHECKED[recipe_id], set_table)
    assert not found, "\n".join(found)


def test_the_shipped_demo_folder_is_one_consistent_set():
    """The data folder of the demo recipe, read here without the recipe: the ResFinder, PlasmidFinder and MLST files hold only ids of the demo metadata."""
    demo = ROOT / "testing" / "data" / "1_test_data_ST22_dummy"
    tables = {
        "metadata_schema": (next(demo.glob("*_metadata_*.tsv")), "sample_id"),
        "MLST": (next(demo.glob("*MLST_results*.tsv")), "sample_id"),
        "ResFinder": (next(demo.glob("*ResFinder*.tsv")), "sample_id"),
        "PlasmidFinder": (next(demo.glob("*PlasmidFinder*.tsv")), "sample_id"),
    }
    found = problems_of("1_test_data_ST22_dummy", tables, "metadata_schema",
                        unique_by={("1_test_data_ST22_dummy", "MLST"): ("sample_id", "Scheme")})
    assert not found, "\n".join(found)


# --- the checker can fail ---------------------------------------------------------------------------------

def _demo_copy(tmp_path):
    demo = ROOT / "testing" / "data" / "1_test_data_ST22_dummy"
    for f in demo.glob("*.tsv"):
        shutil.copy(f, tmp_path / f.name)
    return {f.name: tmp_path / f.name for f in tmp_path.glob("*.tsv")}


def _demo_problems(redirect):
    recipe_file = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
    return problems_of("1_test_data_ST22_dummy", tables_of(_load(recipe_file), listed_paths(recipe_file), redirect=redirect), "metadata_schema")


def test_the_unbroken_copy_passes(tmp_path):
    assert _demo_problems(_demo_copy(tmp_path)) == []


def test_a_foreign_id_in_mlst_is_named_with_the_file(tmp_path):
    copy = _demo_copy(tmp_path)
    mlst = copy["test_data_MLST_results_20260307_105756.tsv"]
    lines = mlst.read_text(encoding="utf-8").split("\n")
    first = lines[1].split("\t")
    first[0] = "SYN_00000000"
    lines[1] = "\t".join(first)
    mlst.write_text("\n".join(lines), encoding="utf-8")
    found = _demo_problems(copy)
    assert any("SYN_00000000" in p and "test_data_MLST_results_20260307_105756.tsv" in p for p in found), found


def test_a_repeated_sample_and_scheme_in_mlst_is_named(tmp_path):
    copy = _demo_copy(tmp_path)
    mlst = copy["test_data_MLST_results_20260307_105756.tsv"]
    lines = mlst.read_text(encoding="utf-8").split("\n")
    lines.insert(2, lines[1])  # the same sample and scheme twice
    mlst.write_text("\n".join(lines), encoding="utf-8")
    sample = lines[1].split("\t")[0]
    found = _demo_problems(copy)
    assert any("one row per sample_id and Scheme" in p and sample in p for p in found), found


def test_a_repeated_id_in_the_metadata_is_named(tmp_path):
    copy = _demo_copy(tmp_path)
    meta = copy["test_metadata_20260307_105756.tsv"]
    lines = meta.read_text(encoding="utf-8").split("\n")
    lines.insert(3, lines[1])
    meta.write_text("\n".join(lines), encoding="utf-8")
    found = _demo_problems(copy)
    assert any("repeats ids" in p and lines[1].split("\t")[0] in p for p in found), found


def test_an_unreadable_set_table_is_reported_not_skipped():
    found = problems_of("x", {"MLST": (Path("a.tsv"), "sample_id")}, "metadata_schema")
    assert found and "COMMON_SET_TABLE" in found[0]


def test_no_exception_is_declared_since_the_left_join_lesson_was_deleted():
    assert ALLOWED_OUTSIDE == {}
    assert problems_of("figshare_integration", CHECKED["figshare_integration"], "metadata_schema", allowed_outside={}) == []
