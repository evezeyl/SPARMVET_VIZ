"""The metadata file that is uploaded where the data tables name no id column (D-1877, D-1878, D-1911, D-1912).

What each test expects is said in its name. Everything runs through the real upload (`apply_import`) on small recipes under pytest's `tmp_path`.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_metadata_link.py -q
"""
import contextlib
import io
from pathlib import Path

import pytest

from app.modules import metadata_link
from app.modules.data_import_check import Candidate, apply_import
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager
from app.shared.build import SourceFile
from app.tests.test_data_import_session import Panel
from utils.errors import IngestionError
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
    """A recipe `w`: data tables named in `tables` (those in `ids` name an id column; True: all), the metadata, one join of each table with the metadata (and, for a table in
    `second`, another joined table with that key). `listed` are the tables that have a file."""

    def __init__(self, root: Path, tables=("A",), listed=None, steps_before=(), data=None, meta=META, columns=None, join=JOIN, meta_columns=None,
                 ids=False, key_type="String", strip=False, guide=False, second=()):
        self.root = root
        folder = root / "data"
        folder.mkdir(parents=True)
        listed = (*tables, "metadata_schema") if listed is None else listed
        data = data or {}
        for table in tables:
            (folder / f"{table}.tsv").write_text(data.get(table, DATA))
        (folder / "meta.tsv").write_text(meta)
        columns = columns or {"isolate": key_type, "value": "Float64"}
        schemas = {t: minimal_schema(columns, table_id=t, strip=strip, entity_key="isolate" if ids is True or (ids and t in ids) else None) for t in tables}
        joins = {f"{t}M": minimal_join([t, "metadata_schema"], [*steps_before, join]) for t in tables}
        joins.update({f"{t}N": minimal_join([t, "metadata_schema"], [{**JOIN, "on": [key]}]) for t, key in second})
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
    assert "'study_b.tsv'" in error and "'farm'" in error and "'A'" in error and "(in the data: 'f1', 'f2'; in the file: 'x9')" in error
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
    assert one(outcome).warnings == ("0 of 1 value of 'isolate' in 'B' is in the metadata. Not in the metadata: q1.",)
    assert one(outcome).notes == ("3 of 3 values of 'isolate' in 'A' are in the metadata.",)


def test_no_table_matching_refuses_and_names_each_table(tmp_path):
    w = World(tmp_path, tables=("A", "B"), listed=("A", "B"))
    error = one(w.apply(w.upload(OTHER))).error
    assert "'A'" in error and "'B'" in error


@pytest.mark.parametrize("number,shown", [(3, "'z001', 'z002', 'z003')"), (4, "'z001', 'z002', 'z003', and 1 more)"),
                                          (6, "'z001', 'z002', 'z003', and 3 more)"),
                                          (100, "'z001', 'z002', 'z003', and 97 more)")])
def test_the_refusal_says_the_true_number_of_values_of_the_file(tmp_path, number, shown):
    w = World(tmp_path, listed=("A",))
    rows = "".join(f"z{n:03d}\tNO\n" for n in range(1, number + 1))
    error = one(w.apply(w.upload("isolate\tcountry\n" + rows))).error
    assert f"in the file: {shown}" in error, error


def test_a_refusal_names_the_table_that_could_not_be_compared(tmp_path):
    w = World(tmp_path, tables=("A", "B"), listed=("A",))
    error = one(w.apply(w.upload(OTHER))).error
    assert error.startswith("The metadata file 'new.tsv' matches nothing in the data that could be compared: none of the 3 values of 'isolate' in 'A' ")
    assert ("The values of the table 'B' could not be compared with the metadata: the table 'B' has no data file yet. "
            "It is compared when the data file is uploaded.") in error


def test_a_refusal_where_every_table_was_compared_does_not_speak_of_what_could_be_compared(tmp_path):
    w = World(tmp_path, listed=("A",))
    error = one(w.apply(w.upload(OTHER))).error
    assert "matches nothing in the data: " in error and "could" not in error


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


def test_a_value_of_only_spaces_is_no_value(tmp_path):
    w = World(tmp_path, listed=("A",), data={"A": "isolate\tvalue\ns1\t1\n   \t2\n"})
    assert one(w.apply(w.upload("isolate\tcountry\ns1\tNO\n"))).notes == ("1 of 1 value of 'isolate' in 'A' is in the metadata.",)


def test_empty_values_are_no_values(tmp_path):
    w = World(tmp_path, listed=("A",), data={"A": "isolate\tvalue\ns1\t1\n\t2\n"})
    assert one(w.apply(w.upload("isolate\tcountry\ns1\tNO\n\tSE\n"))).notes == ("1 of 1 value of 'isolate' in 'A' is in the metadata.",)


@pytest.mark.parametrize("bad", [{"action": "polars_select", "exprs": ["isolate", "nowhere"]},
                                 {"action": "modif_filter", "column": "nowhere", "op": "eq", "value": "x", "na": "remove"}])
def test_a_step_that_fails_before_the_join_is_said_in_one_plain_line_and_refuses_nothing(tmp_path, bad):
    w = World(tmp_path, listed=("A",), steps_before=(bad,))
    outcome = w.apply(w.upload(OTHER))
    assert outcome.ok, one(outcome).error
    (note,) = one(outcome).notes
    assert note.startswith("The values of the table 'A' could not be compared with the metadata: ")
    assert "\n" not in note and "plan" not in note.lower() and str(tmp_path) not in note
    assert not one(outcome).ask


@pytest.mark.parametrize("error", [OSError(2, "No such file or directory", "/home/somebody/my folder/A.tsv"),
                                   IngestionError("The file /home/somebody/my folder/A.tsv is not readable")])
def test_a_reason_names_no_folder_of_the_computer(error):
    reason = metadata_link._plain_reason(error, [SourceFile(Path("/home/somebody/my folder/A.tsv"), "mine.tsv")])
    assert "/home" not in reason and "somebody" not in reason and reason


def test_a_reason_without_a_known_file_names_no_folder_either():
    reason = metadata_link._plain_reason(ValueError("cannot read /srv/app/data/x1/table.tsv here"), [])
    assert reason == "cannot read table.tsv here"


# ── tables with ids count too ───────────────────────────────────────────────

def test_a_table_with_ids_that_matches_counts_beside_a_table_without_that_matches_nothing(tmp_path):
    w = World(tmp_path, tables=("A", "B"), listed=("A", "B"), ids=("A",), data={"B": "isolate\tvalue\nq1\t1\n"})
    outcome = w.apply(w.upload(META))
    assert outcome.ok, one(outcome).error
    assert one(outcome).warnings == ("0 of 1 value of 'isolate' in 'B' is in the metadata. Not in the metadata: q1.",)
    assert "3 of 3 values of 'isolate' in 'A' are in the metadata." in one(outcome).notes
    assert one(outcome).ask


def test_the_lines_the_completion_of_the_ids_adds_are_not_values_of_the_data(tmp_path):
    w = World(tmp_path, tables=("A", "B"), ids=("A",), data={"A": "isolate\tvalue\ns1\t1\ns2\t2\n"})
    outcome = w.apply(w.upload(META.replace("SE", "FI")))
    assert outcome.ok, one(outcome).error
    assert "2 of 2 values of 'isolate' in 'A' are in the metadata." in one(outcome).notes


def test_a_file_that_matches_no_table_is_refused_and_names_the_table_with_ids_too(tmp_path):
    columns = {"isolate": "String", "farm": "String"}
    w = World(tmp_path, tables=("A", "B"), listed=("A", "B"), ids=("A",), columns=columns, join={**JOIN, "on": ["farm"]},
              data={t: "isolate\tfarm\ns1\tf1\n" for t in ("A", "B")}, meta="isolate\tfarm\ns1\tf1\n", meta_columns=columns)
    error = one(w.apply(w.upload("isolate\tfarm\ns1\tx9\n"))).error
    assert "matches nothing" in error and "the only value of 'farm' in 'A'" in error and "the only value of 'farm' in 'B'" in error
    assert "none of the 1" not in error


# ── every join that brings the metadata in ──────────────────────────────────

FARM = {"isolate": "String", "farm": "String", "value": "Float64"}
FARM_DATA = {"A": "isolate\tfarm\tvalue\ns1\tf1\t1\ns2\tf2\t2\n"}
FARM_META = {"isolate": "String", "farm": "String", "country": "String"}


def _farm_world(tmp_path, **kwargs):
    meta = "isolate\tfarm\tcountry\ns1\tx1\tNO\ns2\tx2\tSE\n"
    return World(tmp_path, listed=("A",), columns=FARM, data=FARM_DATA, meta=meta, meta_columns=FARM_META, **kwargs), meta


def test_a_second_join_of_the_metadata_in_one_joined_table_counts(tmp_path):
    w, meta = _farm_world(tmp_path, steps_before=({**JOIN, "on": ["farm"]},))
    outcome = w.apply(w.upload(meta.replace("SE", "FI")))
    assert outcome.ok, one(outcome).error
    assert one(outcome).warnings == ("0 of 2 values of 'farm' in 'A' (joined table 'AM') are in the metadata. Not in the metadata: f1, f2.",)
    assert "2 of 2 values of 'isolate' in 'A' (joined table 'AM') are in the metadata." in one(outcome).notes


def test_a_second_joined_table_counts_and_each_line_names_its_joined_table(tmp_path):
    w, meta = _farm_world(tmp_path, join={**JOIN, "on": ["farm"]}, second=(("A", "isolate"),))
    outcome = w.apply(w.upload(meta.replace("SE", "FI")))
    assert outcome.ok, one(outcome).error
    assert "(joined table 'AM')" in one(outcome).warnings[0] and "(joined table 'AN')" in " ".join(one(outcome).notes)


def test_a_refusal_of_a_repeated_id_names_the_file_once(tmp_path):
    w = World(tmp_path, listed=("A",))
    error = one(w.apply(w.upload("isolate\tcountry\ns1\tNO\ns1\tSE\n", name="twice.tsv"))).error
    assert error.startswith("The metadata file 'twice.tsv' has ") and error.count("metadata file") == 1


# ── a data table that names an id column and holds no id ────────────────────

def test_a_data_table_whose_id_column_is_blank_does_not_let_any_metadata_in_without_a_word(tmp_path):
    w = World(tmp_path, listed=("A",), ids=True, data={"A": "isolate\tvalue\n\t1\n\t2\n"})
    outcome = w.apply(w.upload(OTHER))
    assert not outcome.ok and "would change the set of ids" in one(outcome).error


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


# ── the user decides when only some values match ────────────────────────────

def _panel(w, monkeypatch, *candidates):
    w.manager = SessionManager(w.root / "user")
    w.orch.intake_dir = w.manager.new_intake_dir()
    panel = Panel(w, monkeypatch, "")
    panel.values["data_analysis_recipe_id"] = RECIPE
    panel.choose(*candidates)
    panel.apply()
    return panel


SOME = "isolate\tcountry\ns1\tNO\nz9\tSE\n"


def test_a_partial_match_asks_and_keeps_nothing_until_the_user_says_yes(tmp_path, monkeypatch):
    w = World(tmp_path, listed=("A",))
    panel = _panel(w, monkeypatch, w.upload(SOME))
    (question,) = panel.modals
    assert "1 of 3 values of" in question and "s2, s3" in question and "Nothing has been kept yet" in question
    assert "Cancel: change nothing" in question and "Apply: take the file" in question
    assert w.mapped() == set() and panel.triggered() == 0 and not list(w.orch.intake_dir.glob("*"))
    assert not any("imported and kept" in t for t in panel.texts)
    panel.yes()
    assert w.mapped() == {"metadata_schema"} and panel.triggered() == 1
    assert any("imported and kept" in t and "s2, s3" in t for t in panel.texts)


@pytest.mark.parametrize("text", [META, DATA.replace("value", "country")])
def test_a_full_match_asks_nothing(tmp_path, monkeypatch, text):
    w = World(tmp_path, listed=("A",))
    panel = _panel(w, monkeypatch, w.upload(text))
    assert panel.modals == [] and w.mapped() == {"metadata_schema"}


def test_a_comparison_that_cannot_be_made_asks_nothing(tmp_path, monkeypatch):
    w = World(tmp_path, listed=())
    panel = _panel(w, monkeypatch, w.upload(SOME))
    assert panel.modals == [] and w.mapped() == {"metadata_schema"}


def test_new_data_that_opens_the_new_session_dialog_has_the_numbers_in_that_one_dialog(tmp_path, monkeypatch):
    w = World(tmp_path)
    new_data = "isolate\tvalue\ns1\t1\nz1\t2\n"
    panel = _panel(w, monkeypatch, w.upload(new_data, "A", "data.tsv"))
    (dialog,) = panel.modals
    assert "1 of 2 values of" in dialog and "z1" in dialog and "Your audit stays in" in dialog
    assert w.mapped() == set()
    panel.yes()
    assert w.mapped() == {"A"} and len(panel.modals) == 1
