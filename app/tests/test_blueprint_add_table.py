"""BLUEPRINT: "Add a table from a data file" on an open recipe (D-1381, task BP-ADD-TABLE; design BLUEPRINT.md 8.2 and 14.2).

Headless: the same call the screen makes (`ScreenModel.add_table`). One edit, one undo; a bad file or a clash of ids writes nothing; the new-recipe path is not changed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_add_table.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/scaffold.py, app/blueprint/new_recipe_flow.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 8.2, 14.2)
# @end_deps
"""
from pathlib import Path

import yaml

from utils.recipe_edit import EditRefused
from app.blueprint.scaffold import KIND_METADATA, TableChoice, scaffold_tables
from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.shared.gate import checker_problems
from blueprint_arch.draft_session import DraftStore

from app.tests.blueprint_recipe_fixture import CLEAN, write_source


def _model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _tsv(tmp_path, name="lookup.tsv", text="code\tweight\tzip\nA\t1.5\t00123\nB\t2.5\t00456\n"):
    path = tmp_path / "up" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _snapshot(model):
    folder = model.session.recipe_folder
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_a_good_file_adds_a_table_with_schema_data_file_and_listing(tmp_path):
    m = _model(tmp_path)
    before_tables = set(m.tables())
    result = m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup", types={"weight": "Float64"}))
    assert isinstance(result, Done), getattr(result, "text", result)
    assert "lookup" in m.tables() and set(m.tables()) == before_tables | {"lookup"}
    schema = m.raw()["data_schemas"]["lookup"]
    assert schema["input_fields"]["code"]["is_entity_id"] is True
    assert schema["input_fields"]["weight"]["type"] == "Float64"
    assert schema["input_fields"]["zip"]["type"] == "String"            # leading zeros keep text (D-1188)
    assert schema["tier1"] == {"steps": []}
    copied = m.session.recipe_folder / "data" / "lookup.tsv"
    assert copied.read_bytes() == _tsv(tmp_path).read_bytes()
    listing = yaml.safe_load(m.session.example_data_file.read_text(encoding="utf-8"))
    assert "data/lookup.tsv" in str(listing)
    assert m.table_file("lookup") == copied
    assert m.check_line().startswith("0 errors")                         # the check ran after the edit (it may advise, it never blocks)


def test_the_new_table_is_in_the_tree_and_one_undo_takes_the_recipe_part_back(tmp_path):
    m = _model(tmp_path)
    before = _snapshot(m)
    m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup"))
    assert any(n.kind == "table" and n.label == "lookup" or "lookup" in n.key for n in m.tree())
    assert isinstance(m.undo(), Done)
    assert "lookup" not in m.tables()
    after = _snapshot(m)
    assert set(after) - set(before) == {"data/lookup.tsv"}               # only the copied data file stays: a data file is not part of undo
    assert {k: v for k, v in after.items() if k != "data/lookup.tsv"} == before
    assert isinstance(m.redo(), Done) and "lookup" in m.tables()


def test_a_file_that_is_not_utf8_is_refused_and_nothing_is_written(tmp_path):
    m = _model(tmp_path)
    before = _snapshot(m)
    bad = tmp_path / "up" / "bad.tsv"
    bad.parent.mkdir()
    bad.write_bytes(b"code\tname\nA\tcaf\xe9\n")
    result = m.add_table(TableChoice(bad, "code", table_id="bad"))
    assert isinstance(result, Refused) and result.text.endswith("Nothing was changed.")
    assert _snapshot(m) == before and not m.can_undo()


def test_an_id_that_is_used_or_not_portable_is_refused_and_nothing_is_written(tmp_path):
    m = _model(tmp_path)
    used = m.tables()[0]
    before = _snapshot(m)
    for bad_id in (used, "metadata_schema", "bad id!", "-lead"):
        assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code", table_id=bad_id)), Refused), bad_id
    assert _snapshot(m) == before


def test_an_id_column_that_is_not_in_the_file_is_refused(tmp_path):
    m = _model(tmp_path)
    before = _snapshot(m)
    result = m.add_table(TableChoice(_tsv(tmp_path), "nope", table_id="lookup"))
    assert isinstance(result, Refused) and "nope" in result.text
    assert _snapshot(m) == before


def test_a_table_with_no_id_column_is_a_stated_choice(tmp_path):
    m = _model(tmp_path)
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), None, table_id="lookup")), Done)
    assert not any(f.get("is_entity_id") for f in m.raw()["data_schemas"]["lookup"]["input_fields"].values())


def test_the_same_file_name_with_other_bytes_gets_another_name_(tmp_path):
    m = _model(tmp_path)
    m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="one"))
    other = _tsv(tmp_path, text="code\tx\nZ\t1\n")
    assert isinstance(m.add_table(TableChoice(other, "code", table_id="two")), Done)
    assert (m.session.recipe_folder / "data" / "lookup_2.tsv").is_file()


def _refuse_commit(monkeypatch, m, exc):
    def boom(change):
        raise exc
    monkeypatch.setattr(m.session, "commit", boom)


def test_a_refusal_after_the_copy_removes_the_copy_this_call_made(tmp_path, monkeypatch):
    for exc in (EditRefused("No."), OSError(28, "No space left")):
        m = _model(tmp_path / type(exc).__name__)
        _refuse_commit(monkeypatch, m, exc)
        copy = m.session.recipe_folder / "data" / "lookup.tsv"
        result = m.add_table(TableChoice(_tsv(tmp_path / type(exc).__name__), "code", table_id="lookup"))
        assert isinstance(result, Refused)
        assert not copy.exists()


def test_a_file_with_identical_bytes_is_reused_and_a_refusal_does_not_remove_it(tmp_path, monkeypatch):
    m = _model(tmp_path)
    src = _tsv(tmp_path)
    existing = m.session.recipe_folder / "data" / "lookup.tsv"
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_bytes(src.read_bytes())
    _refuse_commit(monkeypatch, m, EditRefused("No."))
    assert isinstance(m.add_table(TableChoice(src, "code", table_id="lookup")), Refused)
    assert existing.read_bytes() == src.read_bytes()
    assert not (m.session.recipe_folder / "data" / "lookup_2.tsv").exists()
    monkeypatch.undo()
    assert isinstance(m.add_table(TableChoice(src, "code", table_id="lookup")), Done)
    assert not (m.session.recipe_folder / "data" / "lookup_2.tsv").exists()


# ---- the three kinds (D-1404, BP-ADD-TABLE-KINDS) --------------------------------------------------------------------------------------------------------
NO_META = "a recipe of one table, no metadata and no join (made by the scaffold, as the screen makes a new recipe)"


def _model_of(tmp_path, recipe):
    from app.blueprint.new_recipe_flow import UploadedFiles, create_session
    assert recipe == NO_META
    up = UploadedFiles()
    up.add("isolates.tsv", ("isolate\tweight\n" + "".join(f"{i:03d}\t{i}\n" for i in range(1, 6))).encode())
    try:
        created = create_session(DraftStore(tmp_path / "bp"), "iso", "Isolates", [TableChoice(up.folder / "isolates.tsv", "isolate")])
    finally:
        up.close()
    return ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def test_additional_data_lands_in_its_own_section_with_no_completion_and_undo_removes_it(tmp_path):
    m = _model_of(tmp_path, NO_META)
    result = m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup"), "additional")
    assert isinstance(result, Done), getattr(result, "text", result)
    raw = m.raw()
    assert "lookup" in raw["additional_datasets_schemas"] and "lookup" not in raw["data_schemas"]
    schema = raw["additional_datasets_schemas"]["lookup"]
    assert "completion" not in schema                                     # E07: a look-up is never completed
    assert not any(f.get("is_entity_id") for f in schema["input_fields"].values())
    assert not any("E07" in line for line, _, _ in m.alert_lines())
    assert isinstance(m.undo(), Done)
    assert "additional_datasets_schemas" not in m.raw() or "lookup" not in m.raw()["additional_datasets_schemas"]


def test_a_second_additional_table_joins_the_same_section(tmp_path):
    m = _model_of(tmp_path, NO_META)
    m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="one"), "additional")
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path, name="b.tsv"), "code", table_id="two"), "additional"), Done)
    assert set(m.raw()["additional_datasets_schemas"]) == {"one", "two"}


def test_the_metadata_lands_at_the_top_as_metadata_schema_and_the_check_says_what_is_missing(tmp_path):
    m = _model_of(tmp_path, NO_META)
    assert not m.has_metadata()
    result = m.add_table(TableChoice(_tsv(tmp_path, name="meta.tsv"), "code", table_id="ignored"), "metadata")
    assert isinstance(result, Done), getattr(result, "text", result)
    raw = m.raw()
    assert m.has_metadata() and "metadata_schema" in raw and "ignored" not in raw["data_schemas"]
    assert raw["metadata_schema"]["completion"]["marker"] == "metadata_schema_not_in_original_data"
    assert any("left join" in n for n in result.notes) and any("needs another table" in n for n in result.notes)
    listing = yaml.safe_load(m.session.example_data_file.read_text(encoding="utf-8"))
    assert "metadata_schema" in str(listing) and "data/meta.tsv" in str(listing)
    assert not any("metadata table and no table under data_schemas" in line for line, _, _ in m.alert_lines())   # data tables exist: no S10
    assert not any("S11" in line or "J17" in line for line, _, _ in m.alert_lines())                          # S11 and J17 are HOME's gate and a listed join only


def test_the_metadata_without_another_table_is_added_and_the_check_shows_s10(tmp_path):
    store = DraftStore(tmp_path / "bp")
    from utils.recipe_factory import minimal_recipe, write_recipe
    folder = tmp_path / "empty"
    folder.mkdir()
    write_recipe(folder / "empty.yaml", minimal_recipe("empty", label="Empty", schemas={}, joins=None, plots={}), data={})
    session = store.import_recipe(folder / "empty.yaml", name="E", copy_outside=True).session
    m = ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code"), "metadata"), Done)
    assert any("metadata table and no table under data_schemas" in line for line, _, _ in m.alert_lines())   # S10 in BLUEPRINT's Alerts


def test_a_second_metadata_is_refused_and_nothing_is_written(tmp_path):
    m = _model(tmp_path)                                                   # the demo recipe has a metadata table
    assert m.has_metadata()
    before = _snapshot(m)
    result = m.add_table(TableChoice(_tsv(tmp_path), "code"), "metadata")
    assert isinstance(result, Refused) and "only one" in result.text
    assert _snapshot(m) == before and not m.can_undo()


def test_the_metadata_undo_takes_the_recipe_part_back_and_the_choice_is_open_again(tmp_path):
    m = _model_of(tmp_path, NO_META)
    m.add_table(TableChoice(_tsv(tmp_path), "code"), "metadata")
    assert m.has_metadata()
    assert isinstance(m.undo(), Done) and not m.has_metadata()
    assert "metadata_schema" not in m.raw()
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code"), "metadata"), Done)


def test_an_unknown_kind_is_refused(tmp_path):
    m = _model(tmp_path)
    before = _snapshot(m)
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="x"), "nonsense"), Refused)
    assert _snapshot(m) == before


def _keys(m):
    return list(m.raw())


def test_the_new_sections_are_written_in_the_scaffolds_order_and_the_file_stays_valid(tmp_path):
    m2 = _model_of(tmp_path, NO_META)
    assert isinstance(m2.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup"), "additional"), Done)
    assert isinstance(m2.add_table(TableChoice(_tsv(tmp_path, name="meta.tsv"), "code"), "metadata"), Done)
    keys = _keys(m2)
    assert keys.index("data_schemas") < keys.index("metadata_schema") < keys.index("additional_datasets_schemas")
    for later in ("joins", "analysis_groups"):
        if later in keys:
            assert keys.index("additional_datasets_schemas") < keys.index(later)
    text = m2.session.recipe_file.read_text(encoding="utf-8")
    assert list(yaml.safe_load(text)) == keys                               # the text on disk has the same order


def test_a_comment_above_the_next_section_stays_with_it(tmp_path):
    m = _model_of(tmp_path, NO_META)
    path = m.session.recipe_file
    text = path.read_text(encoding="utf-8")
    assert "\nanalysis_groups:" in text
    path.write_text(text.replace("\nanalysis_groups:", "\n# the plots of this recipe\nanalysis_groups:", 1), encoding="utf-8")
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup"), "additional"), Done)
    new = path.read_text(encoding="utf-8")
    assert new.index("additional_datasets_schemas:") < new.index("# the plots of this recipe") < new.index("analysis_groups:")


def test_after_the_metadata_is_added_and_joined_with_a_left_join_homes_gate_has_no_error(tmp_path):
    from app.shared.gate import validate_data_analysis_recipe
    m = _model_of(tmp_path, NO_META)
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path, name="meta.tsv", text="isolate\tcountry\n001\tNO\n002\tSE\n"), "isolate"), "metadata"), Done)
    data_table = m.tables()[0]
    sel = next(m.selection(n.key) for n in m.tree() if n.kind == "tier" and m.selection(n.key).holder == "schema"
               and m.selection(n.key).tier == "tier1" and m.selection(n.key).ident == data_table)
    made = m.branch(sel, "new_join", new_id="with_meta", others=["metadata_schema"], label="With metadata", description="The data table with its metadata")
    assert isinstance(made, Done), getattr(made, "text", made)
    step = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["isolate"], "how": "left", "maintain_order": "left_right"}
    assert m.raw()["joins"]["with_meta"]["from"] == [data_table, "metadata_schema"]      # the data table first (J04, J16)
    joins_sel = next(m.selection(n.key) for n in m.tree() if n.kind == "tier" and m.selection(n.key).holder == "join" and m.selection(n.key).ident == "with_meta")
    assert isinstance(m.add_step(joins_sel, step), Done)
    plot = m.branch(joins_sel, "new_plot", new_id="isolates_plot", group="g", group_label="Isolates", mapping={"x": "isolate"})
    assert isinstance(plot, Done), getattr(plot, "text", plot)
    problems = validate_data_analysis_recipe(m.session.recipe_file, "run", home_gate=True, name_check=name_problem)
    assert problems == []


def test_a_metadata_with_no_id_column_is_saved_in_the_draft_and_the_check_says_so(tmp_path):
    """The screens no longer offer "This table has no id column" for the metadata; a draft made before may hold such a table (D-1878 refuses it in the check). It is written and can be edited on."""
    out = tmp_path / "scaffold"
    scaffold_tables("r", [TableChoice(_tsv(tmp_path, "data.tsv"), "code", table_id="d"),
                          TableChoice(_tsv(tmp_path, "meta.tsv"), None, kind=KIND_METADATA)], out)
    store = DraftStore(tmp_path / "bp")
    m = ScreenModel(store.import_recipe(out / "r.yaml", name="Demo", copy_outside=True).session,
                    BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    assert not any(f.get("is_entity_id") for f in m.raw()["metadata_schema"]["input_fields"].values())
    assert any("[S13]" in p.problem for p in checker_problems(m.session.recipe_file, "run"))
    assert isinstance(m.add_table(TableChoice(_tsv(tmp_path), "code", table_id="lookup")), Done)      # the draft is still edited and written
    assert "lookup" in yaml.safe_load(m.session.recipe_file.read_text(encoding="utf-8"))["data_schemas"]
