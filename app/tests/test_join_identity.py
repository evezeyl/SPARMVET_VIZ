"""Join identity of the shipped recipes before and after slice W5 (the recipe holds no data path; D-0967, D-0968, D-0969, D-0970).

`app/tests/golden/join_identity.json` was recorded on `dev` at 37a19997, BEFORE W5, when every recipe named its data files (`source.path`), by
`assets/scripts/join_identity.py --out`. After W5 the recipes name no file; the files come from the example-data file of each template
(`<template id>.data.yaml`, D-1022) and, for a Gallery example, from its bundle's `example_data.tsv`. This test rebuilds everything and asks that
nothing that matters moved:

- the joins (ingredients in order, the join steps);
- which tables read one file (the groups of tables whose files have the same content, D-0969);
- the rows of the Tier 1 and Tier 2 table of every table and join, and of the table of every plot (rows, columns, types, content hash);
- the parts of every key except `rC` (the recipe text of a table: its `source` lost its `path`, so this part moves once; the stored tables are
  rebuilt once) and `E` (the engine versions);
- no key holds "NOFILE" (D-0970: there is no "table with no file" state).

Mutation index (each was made once by hand and this test failed; then restored):
  J1  `same_file_groups` grouped by path instead of content            -> no change on the shipped recipes (path and content agree there, checked
                                                                           on dev); the rule itself is tested in test_w5_no_data_path.py
  J2  the example-data file of the demo lists Summary_quality's file wrong -> rows and same_file differ
  J3  `tier1_key` writes "NOFILE" for a table with no file again          -> covered by test_w5_no_data_path.py (no shipped table lacks a file)
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_join_identity.py -q
"""
import importlib.util
import json
from pathlib import Path

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "app" / "tests" / "golden" / "join_identity.json"


def _script():
    spec = importlib.util.spec_from_file_location("join_identity", ROOT / "assets" / "scripts" / "join_identity.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def found(tmp_path_factory):
    import os
    clear_data_analysis_recipe_cache()
    here = os.getcwd()
    os.chdir(ROOT)      # the folder the app runs from is the project root (the origin record of a copy is from it)
    try:
        return _script().build()
    finally:
        os.chdir(here)
        clear_data_analysis_recipe_cache()


def test_the_joins_the_shared_files_the_rows_and_the_keys_are_those_of_before_w5(found):
    expected = json.loads(BASELINE.read_text(encoding="utf-8"))
    diff = _script().differences(expected, found)
    assert diff == [], "\n".join(diff)


def test_no_key_holds_nofile(found):
    assert _script().nofile_keys(found) == []
    assert all("raw" in (rec.get("keys") or {}) for rec in found["templates"].values() if "load" not in rec), "a template has no keys at all"


def test_the_demo_has_its_two_groups_of_tables_that_read_one_file(found):
    # the demo template reads the Summary file for two tables, and the metadata file for the metadata and two QA tables: told by the content (D-0969)
    groups = found["templates"]["testing/recipes/1_test_data_ST22_dummy"]["same_file"]
    assert ["Summary", "Summary_quality"] in groups
    assert ["QA_aggregated_no_key", "QA_year_types", "metadata_schema"] in groups
