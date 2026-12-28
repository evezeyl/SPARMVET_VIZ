"""The metadata file that is uploaded where the data tables name no id column (D-1877, D-1878, D-1911, D-1912).

What each test expects is said in its name. Everything runs through the real upload (`apply_import`) on small recipes under pytest's `tmp_path`.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_metadata_link.py -q
"""
import contextlib
import io
from pathlib import Path

import pytest

from app.modules.data_import_check import Candidate, apply_import
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager
from app.tests.test_data_import_session import Panel
from utils.recipe_factory import minimal_join, minimal_plot, minimal_recipe, minimal_schema, write_recipe
from utils.table_keys import clear_data_analysis_recipe_cache

RECIPE = "w"
DATA = "isolate\tvalue\ns1\t1\ns2\t2\ns3\t3\n"
META = "isolate\tcountry\ns1\tNO\ns2\tSE\ns3\tDK\n"
OTHER = "isolate\tcountry\nz1\tNO\nz2\tSE\n"
JOIN = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["isolate"], "how": "left", "maintain_order": "left_right"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class World:
    """A recipe `w`: data tables named in `tables` (none names an id), the metadata, one join of each table with the metadata. `listed` are the tables that have a file."""

    def __init__(self, root: Path, tables=("A",), listed=None, steps_before=(), data=None, meta=META, columns=None, join=JOIN, meta_columns=None,
                 ids=False, key_type="String", strip=False, guide=False):
        self.root = root
        folder = root / "data"
        folder.mkdir(parents=True)
        listed = (*tables, "metadata_schema") if listed is None else listed
        data = data or {}
        for table in tables:
            (folder / f"{table}.tsv").write_text(data.get(table, DATA))
        (folder / "meta.tsv").write_text(meta)
        columns = columns or {"isolate": key_type, "value": "Float64"}
        schemas = {t: minimal_schema(columns, table_id=t, strip=strip, entity_key="isolate" if ids else None) for t in tables}
        joins = {f"{t}M": minimal_join([t, "metadata_schema"], [*steps_before, join]) for t in tables}
        recipe = minimal_recipe(RECIPE, schemas=schemas, joins=joins, plots={"p": minimal_plot(f"{tables[0]}M", {"x": "country"})})
        recipe["metadata_schema"] = minimal_schema(meta_columns or {"isolate": key_type, "country": "String"}, entity_key="isolate",
                                                   table_id="metadata_schema", strip=strip)
        self.recipes = root / "recipes"
        self.recipes.mkdir()
        write_recipe(self.recipes / f"{RECIPE}.yaml", recipe,
                     data={t: f"../data/{'meta' if t == 'metadata_schema' else t}.tsv" for t in listed})
        if guide:
            (self.recipes / f"{RECIPE}_guide.md").write_text("# guide\n")
        self.orch = DataOrchestrator(self.recipes, example_base=root)
        self.store = root / "store"
        self.uploads = root / "uploads"
        self.uploads.mkdir()

    def upload(self, text: str, table: str = "metadata_schema", name: str = "new.tsv") -> Candidate:
        path = self.uploads / f"{len(list(self.uploads.iterdir()))}_{name}"
        path.write_text(text)
        return Candidate(name=name, tmp_path=path, ds_id=table)

    def apply(self, *candidates):
        with contextlib.redirect_stdout(io.StringIO()):
            return apply_import(self.orch, RECIPE, list(candidates), self.store)

    def mapped(self) -> set:
        return set(self.orch.session_files(RECIPE))


def one(outcome):
    (verdict,) = outcome.verdicts
    return verdict


# ── every order ──────────────────────────────────────────────────────────────

def test_metadata_is_taken_by_a_view_that_has_data_and_no_metadata_yet(tmp_path):
    w = World(tmp_path, listed=("A",))
    outcome = w.apply(w.upload(META))
    assert outcome.ok, one(outcome).error
    assert one(outcome).notes == ("3 of 3 values of 'isolate' in 'A' are in the metadata.",)
    assert one(outcome).warnings == ()


def test_metadata_before_any_data_is_taken_and_told_why_it_was_not_compared(tmp_path):
    w = World(tmp_path, listed=())
    outcome = w.apply(w.upload(OTHER))
    assert outcome.ok, one(outcome).error
    assert one(outcome).notes == ("The values of the table 'A' could not be compared with the metadata: the table 'A' has no data file yet. "
                                  "It is compared when the data file is uploaded.",)


def test_data_uploaded_after_the_metadata_is_compared_and_never_refused(tmp_path):
    w = World(tmp_path, listed=())
    assert w.apply(w.upload(OTHER)).ok
    outcome = w.apply(w.upload(DATA, "A", "data.tsv"))
    assert outcome.ok, one(outcome).error
    assert one(outcome).warnings == ("0 of 3 values of 'isolate' in 'A' are in the metadata. Not in the metadata: s1, s2, s3.",)


def test_data_and_metadata_in_one_apply_are_judged_together(tmp_path):
    w = World(tmp_path, listed=())
    outcome = w.apply(w.upload(DATA, "A", "data.tsv"), w.upload(META))
    assert outcome.ok, [v.error for v in outcome.verdicts]
    assert outcome.verdicts[1].notes == ("3 of 3 values of 'isolate' in 'A' are in the metadata.",)


def test_the_new_data_of_the_same_apply_is_what_the_new_metadata_is_compared_with(tmp_path):
    w = World(tmp_path)          # the view holds s1..s3 and their metadata; both are replaced by another study
    new_data = "isolate\tvalue\nz1\t1\nz2\t2\n"
    outcome = w.apply(w.upload(OTHER), w.upload(new_data, "A", "data.tsv"))
    assert [v.error for v in outcome.verdicts] == ["", ""]


def test_a_metadata_that_matches_nothing_of_the_data_of_the_same_apply_refuses_the_whole_apply(tmp_path):
    w = World(tmp_path, listed=())
    outcome = w.apply(w.upload(DATA, "A", "data.tsv"), w.upload(OTHER))
    assert not outcome.ok and outcome.kept == [] and w.mapped() == set()
    assert "matches nothing in the data" in outcome.verdicts[1].error


# ── nothing, some, all ──────────────────────────────────────────────────────

def test_a_file_that_matches_nothing_is_refused_and_the_metadata_in_use_stays(tmp_path):
    # the join is on the farm, not on the id column: the ids of the file are those of the metadata in use, so only the linking column tells that it is another study's
    w = World(tmp_path, listed=("A",), columns={"farm": "String", "value": "Float64"}, data={"A": "farm\tvalue\nf1\t1\nf2\t2\n"},
              join={**JOIN, "on": ["farm"]}, meta="isolate\tfarm\tcountry\ns1\tf1\tNO\n",
              meta_columns={"isolate": "String", "farm": "String", "country": "String"})
    assert w.apply(w.upload("isolate\tfarm\tcountry\ns1\tf1\tSE\n")).ok
    before = w.orch.session_files(RECIPE)
    outcome = w.apply(w.upload("isolate\tfarm\tcountry\ns1\tx9\tSE\n", name="study_b.tsv"))
    error = one(outcome).error
    assert not outcome.ok and outcome.kept == [] and w.orch.session_files(RECIPE) == before
    assert "'study_b.tsv'" in error and "'farm'" in error and "'A'" in error and "f1, f2" in error
    assert "The metadata in use stays." in error and "guide" not in error


def test_an_update_that_changes_the_ids_of_the_metadata_in_use_is_still_refused_by_the_rule_of_the_ids(tmp_path):
    w = World(tmp_path)          # D-0986 holds where no data table names an id: the ids of the session are those of the metadata in use
    outcome = w.apply(w.upload(OTHER))
    assert not outcome.ok and "would change the set of ids" in one(outcome).error


def test_the_first_metadata_that_matches_nothing_is_refused_and_nothing_is_kept(tmp_path):
    w = World(tmp_path, listed=("A",))
    outcome = w.apply(w.upload(OTHER))
    assert not outcome.ok and outcome.kept == [] and not w.store.exists()
    assert "none of the 3 values of 'isolate' in 'A'" in one(outcome).error


def test_a_refusal_points_to_the_guide_when_the_recipe_has_one(tmp_path):
    w = World(tmp_path, listed=("A",), guide=True)
    assert 'button "?Recipe guide"' in one(w.apply(w.upload(OTHER))).error
    assert 'button "?Recipe guide"' in one(w.apply(w.upload("wrong\tcountry\ns1\tNO\n", name="h.tsv"))).error


def test_a_refused_file_of_the_wrong_shape_names_the_file_and_the_column(tmp_path):
    w = World(tmp_path, listed=("A",))
    error = one(w.apply(w.upload("Isolate\tcountry\ns1\tNO\n", name="caps.tsv"))).error
    assert error.startswith("The metadata file 'caps.tsv' was refused:") and "'isolate'" in error


def test_some_match_never_blocks_and_says_how_many_and_which_are_missing(tmp_path):
    w = World(tmp_path, listed=("A",))
    outcome = w.apply(w.upload("isolate\tcountry\ns1\tNO\nz9\tSE\n"))
    assert outcome.ok
    assert one(outcome).warnings == ("1 of 3 values of 'isolate' in 'A' are in the metadata. Not in the metadata: s2, s3.",)


def test_one_table_with_no_match_does_not_refuse_while_another_matches(tmp_path):
    w = World(tmp_path, tables=("A", "B"), listed=("A", "B"), data={"B": "isolate\tvalue\nq1\t1\n"})
    outcome = w.apply(w.upload(META))
    assert outcome.ok, one(outcome).error
    assert one(outcome).warnings == ("0 of 1 values of 'isolate' in 'B' are in the metadata. Not in the metadata: q1.",)
    assert one(outcome).notes == ("3 of 3 values of 'isolate' in 'A' are in the metadata.",)


def test_no_table_matching_refuses_and_names_each_table(tmp_path):
    w = World(tmp_path, tables=("A", "B"), listed=("A", "B"))
    error = one(w.apply(w.upload(OTHER))).error
    assert "'A'" in error and "'B'" in error


# ── the values as they are at the join ──────────────────────────────────────

def test_the_values_are_those_after_the_steps_before_the_join(tmp_path):
    keep = {"action": "modif_filter", "column": "value", "op": "le", "value": 2, "na": "remove"}
    w = World(tmp_path, listed=("A",), steps_before=(keep,))
    assert one(w.apply(w.upload(META))).notes == ("2 of 2 values of 'isolate' in 'A' are in the metadata.",)
    again = World(tmp_path / "again", listed=("A",), steps_before=(keep,))
    refused = one(again.apply(again.upload("isolate\tcountry\ns3\tNO\n", name="only3.tsv")))
    assert "matches nothing" in refused.error          # s3 is in the file of A and is removed before the join


def test_a_key_of_two_columns_is_compared_all_together(tmp_path):
    join = {**JOIN, "on": ["isolate", "year"]}
    w = World(tmp_path, listed=("A",), columns={"isolate": "String", "year": "Int64"}, data={"A": "isolate\tyear\ns1\t2001\ns2\t2002\n"},
              join=join, meta="isolate\tyear\tcountry\ns1\t2001\tNO\ns2\t2009\tSE\n",
              meta_columns={"isolate": "String", "year": "Int64", "country": "String"})
    outcome = w.apply(w.upload("isolate\tyear\tcountry\ns1\t2001\tDK\ns2\t2009\tSE\n"))
    assert one(outcome).warnings == ("1 of 2 combinations of values of 'isolate', 'year' in 'A' are in the metadata. Not in the metadata: (s2, 2002).",)


@pytest.mark.parametrize("strip,expected", [(False, "1 of 3"), (True, "2 of 3")])
def test_capitals_count_and_spaces_count_as_the_recipe_reads_them(tmp_path, strip, expected):
    w = World(tmp_path, listed=("A",), strip=strip)
    outcome = w.apply(w.upload("isolate\tcountry\nS1\tNO\n s2\tSE\ns3\tDK\n"))
    assert outcome.ok
    assert one(outcome).warnings[0].startswith(expected)


def test_empty_values_are_no_values(tmp_path):
    w = World(tmp_path, listed=("A",), data={"A": "isolate\tvalue\ns1\t1\n\t2\n"})
    assert one(w.apply(w.upload("isolate\tcountry\ns1\tNO\n\tSE\n"))).notes == ("1 of 1 values of 'isolate' in 'A' are in the metadata.",)


def test_a_step_that_fails_before_the_join_is_said_and_refuses_nothing(tmp_path):
    bad = {"action": "polars_cast", "columns": ["isolate"], "dtype": "Int64"}
    w = World(tmp_path, listed=("A",), steps_before=(bad,))
    outcome = w.apply(w.upload(OTHER))
    assert outcome.ok, one(outcome).error
    assert one(outcome).notes[0].startswith("The values of the table 'A' could not be compared with the metadata: ")


# ── what behaves as before ──────────────────────────────────────────────────

def test_a_recipe_with_ids_in_its_data_is_not_compared_on_the_linking_column(tmp_path):
    w = World(tmp_path, ids=True, meta="isolate\tcountry\ns1\tNO\n")
    outcome = w.apply(w.upload(META))
    assert outcome.ok and one(outcome).notes == () and one(outcome).warnings == ()


def test_a_header_written_twice_is_said(tmp_path):
    w = World(tmp_path, listed=("A",))
    outcome = w.apply(w.upload("isolate\tcountry\tcountry\ns1\tNO\tSE\n"))
    assert outcome.ok
    assert "'new.tsv' has the column(s) 'country' more than once: only the first is read." in one(outcome).warnings


# ── what the panel says ──────────────────────────────────────────────────────

def test_the_panel_says_the_line_of_the_comparison_in_its_result(tmp_path, monkeypatch):
    w = World(tmp_path, listed=("A",))
    w.manager = SessionManager(tmp_path / "user")
    w.orch.intake_dir = w.manager.new_intake_dir()
    panel = Panel(w, monkeypatch, "")
    panel.values["data_analysis_recipe_id"] = RECIPE
    panel.choose(w.upload(META, name="meta.tsv"))
    panel.apply()
    assert any("imported and kept by the app" in t and "3 of 3 values of 'isolate' in 'A' are in the metadata." in t for t in panel.texts), panel.notes
    panel.run("data_import_result_ui")      # the block of the result is drawn without a fault
