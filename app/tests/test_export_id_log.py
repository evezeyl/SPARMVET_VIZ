"""Every export of a recipe whose tables take part in the completion of the ids holds the log of the ids, and README.txt names it (D-0575, D-0582, D-0592, D-0613).

The real export generator is run headless (as `test_export_unread_tables.py` does) on the small recipe `Wide` of that file: three source tables `T`, `U`, `V` that declare an entity
id and have different ids, so each of them gets the lines of the others. The bundle holds `id_log.yaml` (the checks of THIS export's recipe and data, and the entries of the log of
the user folder), README.txt says in one line what it is, and the export writes nothing into the user folder. A recipe with no table that takes part has no such file and no such line.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_id_log.py -q
"""
import textwrap
from types import SimpleNamespace

import pytest
import yaml
from dataclasses import replace

from utils.table_keys import clear_data_analysis_recipe_cache
from app.handlers import export_handlers
from app.modules.id_check_run import id_log_folder
from app.tests.test_export_unread_tables import Wide, _export, _members, _source, _zip, bump


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def test_the_bundle_holds_the_log_of_the_ids_and_the_readme_names_it(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    members = _members(_zip(_export(world, monkeypatch)[0]))
    assert "EXPORT_NOT_CREATED.txt" not in members and "id_log.yaml" in members
    log = yaml.safe_load(members["id_log.yaml"])
    assert log["format"] == 1 and "must read it" in log["about"]
    (entry,) = log["entries"]
    assert entry["who"] == "automatic, no user" and entry["ids"]["check_3"] == "passed"
    tables = {t["table"]: t for t in entry["ids"]["tables"]}
    assert set(tables) == {"T", "U", "V"} and tables["U"]["ids_added"]["count"] > 0
    assert tables["U"]["marker"] == "U_not_in_original_data" and tables["U"]["meaning"] == "no result for this entity"
    # the app's own fixed words for an added line, beside the sentence of the recipe maker (the owner, 2026-11-24)
    assert tables["U"]["added_line_words"] == "missing in original table"
    readme = members["README.txt"].decode()
    assert "  id_log.yaml       — the log of the ids" in readme and "read it before you rely on the results" in readme
    assert '"missing in original table"' in readme and "sentence of the recipe maker" in readme


def test_the_bundle_says_a_marker_the_app_named_otherwise_than_the_recipe(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    assert "U_not_in_original_data" in text
    recipe.write_text(text.replace("U_not_in_original_data", "weight"))
    bump(recipe)
    members = _members(_zip(_export(world, monkeypatch)[0]))
    line = "The marker 'weight' is already a field of the table 'U', so the app used the column name 'weight_2' for the added lines of U."
    tables = {t["table"]: t for t in yaml.safe_load(members["id_log.yaml"])["entries"][0]["ids"]["tables"]}
    assert tables["U"]["marker_not_as_written"] == line and "marker_not_as_written" not in tables["T"]
    assert line in members["README.txt"].decode()


def test_the_entry_of_the_export_carries_the_fingerprints_of_the_export(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    yielded, view = _export(world, monkeypatch)
    entry = yaml.safe_load(_members(_zip(yielded))["id_log.yaml"])["entries"][0]
    assert entry["recipe_sha256"] == view.data_analysis_recipe_sha256 and entry["data_batch_hash"] == view.data_batch_hash


def test_the_export_writes_nothing_into_the_user_folder(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    _export(world, monkeypatch)
    assert not (id_log_folder(world.root / "user")).exists()


def test_the_entries_of_the_user_folder_are_in_the_export_log(tmp_path, monkeypatch):
    from app.modules.id_check_run import id_log_folder
    from utils.id_log import record_read
    world = Wide(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    sid = "s_20261201T090000_abcdef"
    state = SimpleNamespace(get=lambda: {"session_id": sid})      # the export reads the session the view is on
    record_read(id_log_folder(world.root / "user"), sid, "tiny", view.data_analysis_recipe_sha256, view.data_batch_hash, who="EZ")
    record_read(id_log_folder(world.root / "user"), "s_20261201T100000_other0", "tiny", view.data_analysis_recipe_sha256, view.data_batch_hash, who="OTHER")
    log = yaml.safe_load(_members(_zip(_export(world, monkeypatch, home_state=state)[0]))["id_log.yaml"])
    assert [e["kind"] for e in log["entries"]] == ["read", "checks"], "the click of THIS session, then the entry of this export; another session's click is not in it"
    assert [e["who"] for e in log["entries"]][0] == "EZ" and log["entries"][1]["session"] == sid


def test_an_export_with_no_open_session_says_the_session_log_cannot_be_read_and_still_holds_its_entry(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    log = yaml.safe_load(_members(_zip(_export(world, monkeypatch)[0]))["id_log.yaml"])
    assert [e["kind"] for e in log["entries"]] == ["checks"] and "could not be read" in log["note"] and "not a session id" in log["note"]


def test_a_recipe_where_no_table_takes_part_has_no_log_and_no_line(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    import re
    recipe.write_text(re.sub(r"\n    completion: \{[^\n]*\}", "", text).replace(", is_entity_id: true", ""))
    clear_data_analysis_recipe_cache()
    members = _members(_zip(_export(world, monkeypatch)[0]))
    assert "id_log.yaml" not in members and "id_log" not in members["README.txt"].decode()


def _no_table_takes_part(world):
    import re
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(re.sub(r"\n    completion: \{[^\n]*\}", "", recipe.read_text()).replace(", is_entity_id: true", ""))
    bump(recipe)


def _twice(world):
    """The last line of the file of U once more."""
    path = world.data_dir / "U.tsv"
    path.write_text(path.read_text() + "u3\t3.5\n")
    bump(path)


def _readme_line(members):
    (line,) = [x for x in members["README.txt"].decode().splitlines() if x.startswith("  id_log.yaml")]
    return line


def test_with_no_table_taking_part_the_readme_does_not_say_that_ids_are_equal(tmp_path, monkeypatch):
    """Nothing was compared: the log is there for the repeated lines only, and the line of README.txt says so."""
    world = Wide(tmp_path)
    _no_table_takes_part(world)
    _twice(world)
    clear_data_analysis_recipe_cache()
    members = _members(_zip(_export(world, monkeypatch)[0]))
    assert yaml.safe_load(members["id_log.yaml"])["entries"][-1]["ids"] is None
    line = _readme_line(members)
    assert "more than once" in line and "no ids were compared" in line and "equal" not in line and "ids that tables lack" not in line


def test_the_readme_line_names_the_repeated_lines_beside_the_ids(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    _twice(world)
    line = _readme_line(_members(_zip(_export(world, monkeypatch)[0])))
    assert "the ids that tables lack" in line and "more than once" in line


def test_the_readme_line_does_not_name_repeated_lines_when_there_are_none(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    assert "more than once" not in _readme_line(_members(_zip(_export(world, monkeypatch)[0])))


@pytest.mark.parametrize("left_out", [(), ("V",)])
def test_the_readme_line_says_equal_only_of_the_tables_that_were_compared(tmp_path, monkeypatch, left_out):
    """A check with no finding, with and without a table that takes no part."""
    real = export_handlers.run_id_checks
    monkeypatch.setattr(export_handlers, "run_id_checks", lambda *a, **k: replace(real(*a, **k), lines=(), not_compared=left_out))
    line = _readme_line(_members(_zip(_export(Wide(tmp_path), monkeypatch)[0])))
    said = "every table that was compared" if left_out else "every table"
    assert f"(the ids are equal in {said})" in line


class WithMetadata(Wide):
    """`Wide` with a metadata table that holds none of the ids of the data tables."""

    top_blocks = textwrap.dedent(_source("metadata_schema", "country", file="meta"))

    def write_data_analysis_recipe(self, **kwargs) -> None:
        (self.data_dir / "meta.tsv").write_text("sample_id\tcountry\nm1\tNO\n")
        super().write_data_analysis_recipe(**kwargs)


@pytest.mark.parametrize("flags, said, not_said", [
    (("metadata_ingestion_enabled", "t3_sandbox_enabled", "interactivity_enabled"),
     ("upload the complete metadata again in Data Import", "audit steps at every table that holds them"), "ask the person who runs the app"),
    ((), ("ask the person who runs the app",), "upload the complete metadata again"),
], ids=["upload-and-audit", "neither"])
def test_the_readme_and_the_report_name_the_remedies_of_this_setup(tmp_path, monkeypatch, flags, said, not_said):
    members = _members(_zip(_export(WithMetadata(tmp_path), monkeypatch, flags=flags)[0]))
    for name in ("README.txt", "report.qmd"):
        text = members[name].decode()
        assert "not in the metadata" in text, name
        for words in said:
            assert words in text, (name, words)
        assert not_said not in text, name
