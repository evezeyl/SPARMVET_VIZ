"""SPEED-TABLE-BUILD-READS-ALL-SOURCES: how often one action reads the ids of the tables, counted (never timed).

The completion of the ids needs, for every table it completes, the ids of every table that takes part. One action (one build of a join, one report of the ids) reads
those of the other tables once and hands them on (`app.shared.build.table_ids_as_read`, `held`). Here the demo recipe is used because it has 13 tables that take part
and joins of up to four of them; it is a copy in a temporary folder, so that a file can be changed.

Also: what was handed on never outlives the action, and a file that changes while a join is built is noticed as before (the table is not stored).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_table_reads.py -q
"""

# @deps
# consumes: app/shared/build.py (table_ids_as_read), app/modules/orchestrator.py
# @end_deps
import shutil
from collections import Counter
from pathlib import Path

import pytest

import app.shared.build as build
from app.modules.orchestrator import DataOrchestrator
from utils.id_completion import participants
from utils.recipe_tiers import join_from
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPE = "1_test_data_ST22_dummy"
JOIN = "QC_Reads_Anchor"      # four tables of its `from:` take part, so that a repeat per table of the join shows


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def demo(tmp_path):
    shutil.copytree(ROOT / "testing" / "recipes", tmp_path / "recipes")
    shutil.copytree(ROOT / "testing" / "data" / RECIPE, tmp_path / "data" / RECIPE)
    orch = DataOrchestrator(tmp_path / "recipes", allowed_data_folders=[tmp_path])
    raw = load_data_analysis_recipe(orch.recipe_file(RECIPE)).raw
    return orch, raw, [p.table for p in participants(raw)]


@pytest.fixture
def hashed(monkeypatch):
    """The tables whose file was hashed for the ids (`_ids_memo_key` reads the whole file), counted."""
    counts = Counter()
    real = build._ids_memo_key

    def counting(recipe, p, file):
        counts[p.table] += 1
        return real(recipe, p, file)

    monkeypatch.setattr(build, "_ids_memo_key", counting)
    return counts


def _build(orch, folder):
    return orch.materialize_tier1(RECIPE, JOIN, folder / "join.parquet")


def test_the_report_of_the_ids_hashes_each_table_twice_whatever_the_number_of_tables(demo, hashed):
    orch, raw, tables = demo
    assert len(tables) >= 10
    report = orch.id_report(RECIPE, raw)
    assert report is not None
    assert set(hashed) == set(tables)
    assert set(hashed.values()) == {2}      # once as read, once as the table being completed; before, once more for every other table


def test_a_build_of_a_join_hashes_no_table_once_per_table_of_the_join(demo, hashed, tmp_path):
    orch, raw, tables = demo
    own = [t for t in join_from(raw["joins"][JOIN]) if t in tables]
    assert len(own) >= 3
    _build(orch, tmp_path)
    assert set(hashed) == set(tables)
    assert max(hashed.values()) <= 2        # a table of the join: as another's and as itself
    assert all(hashed[t] == 1 for t in tables if t not in own)


def test_what_one_action_read_is_not_used_by_the_next(demo, hashed):
    orch, raw, tables = demo
    before = orch.id_report(RECIPE, raw)
    changed = orch.locate_dataset_file(RECIPE, "FastP", {})
    lines = changed.read_text().splitlines()
    cells = lines[1].split("\t")
    header = lines[0].split("\t")
    cells[header.index("sample_id")] = "zz_new_entity"
    changed.write_text("\n".join([*lines, "\t".join(cells)]) + "\n")
    hashed.clear()
    after = orch.id_report(RECIPE, raw)
    assert set(hashed.values()) == {2}
    assert "zz_new_entity" not in repr(before) and "zz_new_entity" in repr(after)


def test_a_second_build_of_a_join_reads_again_the_ids_of_a_table_that_is_not_in_the_join(demo, tmp_path):
    """Two builds are two actions. An id that appears between them in a table that only takes part in the completion must be in the table stored by the second one:
    it is stored under the key of the new files, so a table built from the ids of the first build would be served as right."""
    orch, raw, _tables = demo
    other = orch.locate_dataset_file(RECIPE, "Summary", {})
    assert "Summary" not in join_from(raw["joins"][JOIN])
    first = _build(orch, tmp_path).collect()
    assert "zz_new_entity" not in first["sample_id"].to_list()
    lines = other.read_text().splitlines()
    cells = lines[1].split("\t")
    cells[lines[0].split("\t").index("sample_id")] = "zz_new_entity"
    other.write_text("\n".join([*lines, "\t".join(cells)]) + "\n")
    second = _build(orch, tmp_path).collect()
    assert "zz_new_entity" in second["sample_id"].to_list()
    assert second.height == first.height + 1


def test_a_table_of_the_join_that_changes_between_two_of_its_tables_is_noticed_and_nothing_is_stored(demo, monkeypatch, tmp_path):
    orch, raw, _tables = demo
    real = orch.prepare_ingredient
    other = orch.locate_dataset_file(RECIPE, "Summary", {})     # takes part, and is no table of this join: its ids are only handed on
    assert "Summary" not in join_from(raw["joins"][JOIN])
    seen = []

    def read_then_change(*args, **kwargs):
        lf = real(*args, **kwargs)
        if not seen:
            seen.append(True)
            other.write_text(other.read_text() + other.read_text().splitlines()[1] + "\n")
        return lf

    monkeypatch.setattr(orch, "prepare_ingredient", read_then_change)
    told = []
    out = tmp_path / "join.parquet"
    orch.materialize_tier1(RECIPE, JOIN, out, on_inputs_changed=told.append)
    assert [c.text for c in told] == ["the data files changed"]
    assert not out.exists()


def test_a_table_that_is_gone_after_it_was_read_is_not_taken_from_what_was_read(demo):
    orch, raw, _tables = demo
    parts = participants(raw)
    locate = orch.locator(RECIPE)
    held = {}
    build.table_ids_as_read(raw, parts, locate, orch.read_memo, held=held)
    orch.locate_dataset_file(RECIPE, "FastP", {}).unlink()
    with pytest.raises(Exception, match="ids of the table 'FastP' could not be read"):
        build.table_ids_as_read(raw, parts, locate, orch.read_memo, held=held)


def test_a_table_whose_file_is_another_one_is_read_again(demo, hashed, tmp_path):
    """The same table read from another file within one action (the session's own copy takes the place of the intake copy) is not answered from what was read."""
    orch, raw, _tables = demo
    parts = participants(raw)
    held = {}
    build.table_ids_as_read(raw, parts, orch.locator(RECIPE), orch.read_memo, held=held)
    hashed.clear()
    moved = tmp_path / "moved.tsv"
    shutil.copy(orch.locate_dataset_file(RECIPE, "FastP", {}), moved)
    real = orch.locator(RECIPE)
    build.table_ids_as_read(raw, parts, lambda t, s: build.SourceFile(moved, "moved.tsv") if t == "FastP" else real(t, s), orch.read_memo, held=held)
    assert hashed == Counter({"FastP": 1})
