"""What the boxes of a step offer in BLUEPRINT (item 464): the columns of the table BEFORE the step, the columns of the joined table for `right_on`, and typed values that the
check takes are not marked. A walk over every shipped recipe and Gallery example: no value of a valid recipe is shown as "not a column here" or "not in the list".

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_column_offers.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/form_text.py, libs/utils/src/utils/recipe_uses.py, app/tests/test_every_recipe_follows_the_spec.py (recipe folders)
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from pathlib import Path

import pytest

import transformer.actions  # noqa: F401
from app.blueprint.form_text import NOT_A_COLUMN, NOT_IN_LIST, UNKNOWN_COLUMN, param_control
from app.blueprint.preview_service import PreviewFailed
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.data_analysis_recipe_validator import find_data_analysis_recipes
from app.modules.name_budget import name_problem
from app.shared.catalogues import checker_catalogs
from app.tests.blueprint_recipe_fixture import JOIN_META, KEEP_ALL, SORT_IDS, write_source
from app.tests.test_every_recipe_follows_the_spec import GALLERY, GALLERY_RECIPE, recipe_folders
from blueprint_arch.draft_session import DraftStore, SessionRefused
from utils.recipe_uses import RIGHT_TABLE_PARAMS, RecipeUses, whole_table_actions

RENAME = {"action": "polars_rename", "mapping": {"score": "points"}}
DROP_GROUP = {"action": "polars_drop", "columns": ["group"]}


def _model(tmp_path, source):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(source, name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _tier(model, ident, tier="tier1"):
    for node in model.tree():
        sel = model.selection(node.key)
        if sel is not None and sel.kind == "tier" and sel.ident == ident and sel.tier == tier:
            return sel
    raise AssertionError(f"no {tier} of {ident}")


def _offered(model, sel, action, index, key):
    control = model.step_controls(sel, action, index)[2][key]
    assert control.widget == "selectize", control
    return [v for v in control.choices if v], control


def test_the_columns_offered_are_those_before_the_step(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(t1=[RENAME, DROP_GROUP], c1=[JOIN_META])))
    sel = _tier(model, "T")
    at_first, _ = _offered(model, sel, "polars_drop", 0, "columns")
    assert {"sample_id", "group", "score"} <= set(at_first) and "points" not in at_first
    at_second, control = _offered(model, sel, "polars_drop", 1, "columns")
    assert {"sample_id", "group", "points"} <= set(at_second) and "score" not in at_second
    assert control.choices["group"] == "group"      # the value of the step is a column here: no mark
    at_new, _ = _offered(model, sel, "polars_drop", None, "columns")
    assert "points" in at_new and "group" not in at_new and control.typed


def test_the_columns_come_from_the_recipe_when_there_is_no_data(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(t1=[RENAME, DROP_GROUP], c1=[JOIN_META])))
    for data in model.session.recipe_folder.rglob("*.tsv"):
        data.unlink()
    sel = _tier(model, "T")
    at_second, _ = _offered(model, sel, "polars_drop", 1, "columns")
    assert {"sample_id", "group", "points"} <= set(at_second) and "score" not in at_second
    at_first, _ = _offered(model, sel, "polars_drop", 0, "columns")
    assert "score" in at_first


# a name that a step only reads is not a column (MUTATION: `_Table.known` returns every name)
MISSPELLED = {"list": {"action": "polars_sort", "by": ["nope"], "maintain_order": True},
              "formula": {"action": "polars_with_columns", "named_exprs": {"twice": "pl.col('nope') * 2"}},
              "filter": {"action": "modif_filter", "column": "nope", "op": "ne", "value": "x", "na": "keep"}}


@pytest.mark.parametrize("data", [True, False], ids=["with data", "without data"])
@pytest.mark.parametrize("step", list(MISSPELLED.values()), ids=list(MISSPELLED))
def test_a_misspelled_column_of_an_earlier_step_is_not_offered(tmp_path, step, data):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(t1=[step], c1=[JOIN_META])))
    if not data:
        for file in model.session.recipe_folder.rglob("*.tsv"):
            file.unlink()
    for ident in ("T", "C"):                                    # the table, and the join that reads it
        offered, _ = _offered(model, _tier(model, ident), "polars_drop", None, "columns")
        assert "nope" not in offered and {"sample_id", "group"} <= set(offered), ident
    own, control = _offered(model, _tier(model, "T"), step["action"], 0, "by") if step["action"] == "polars_sort" else (None, None)
    if control is not None:
        assert control.choices["nope"] != "nope", "the step that holds the name still shows it, marked"


def test_a_misspelled_column_keeps_its_uses(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(t1=[MISSPELLED["list"]])))
    uses = RecipeUses(model.raw(), whole_table_actions(model.catalogs["actions"]))
    assert [(u.node, u.step) for u in uses.column("T1:T", "nope").uses] == [("T1:T", 1)]
    assert "nope" in uses.columns_at("T1:T") and "nope" not in uses.columns_of("T").names


def test_right_on_offers_the_columns_of_the_joined_table_and_on_those_of_the_table(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(c1=[JOIN_META])))
    sel = _tier(model, "C")
    right, _ = _offered(model, sel, "polars_join", 0, "right_on")
    assert "country" in right and "group" not in right
    left, _ = _offered(model, sel, "polars_join", 0, "on")
    assert "group" in left and "country" not in left


def test_the_joined_table_is_chosen_from_the_tables_of_the_recipe(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(c1=[JOIN_META])))
    sel = _tier(model, "C")
    control = model.step_controls(sel, "polars_join", 0)[2]["right_ingredient"]
    assert control.widget == "select" and control.choices["metadata_schema"] == "metadata_schema"
    assert set(control.choices) - {""} == {"metadata_schema", "T"}
    assert "C" not in control.choices, "a joined table is not a table a join brings in"


def test_right_columns_before_a_table_is_chosen_are_those_of_the_other_tables(tmp_path):
    model = _model(tmp_path, write_source(tmp_path / "src", dict(c1=[JOIN_META])))
    known = model.right_columns(_tier(model, "C"), None)
    assert not known.complete and {"country", "group"} <= set(known.names)


@pytest.mark.parametrize("value", ["*", "^s.*$", "pl.col('score') * 2"])
def test_a_value_the_check_takes_is_not_marked(value):
    control = param_control("column_selector", True, [value], columns=("a",))
    assert control.choices[value] == value


def test_an_unknown_column_is_marked_and_the_words_say_whether_the_app_knows_the_columns():
    assert param_control("column_selector", True, ["zz"], columns=("a",)).choices["zz"] == f"zz {NOT_A_COLUMN}"
    assert param_control("column_selector", True, ["zz"], columns=("a",), complete=False).choices["zz"] == f"zz {UNKNOWN_COLUMN}"


def test_every_column_parameter_of_a_join_action_says_which_table_it_reads():
    left_or_both = {"on", "left_on", "by", "by_left"}
    seen = []
    for action, entry in checker_catalogs()["actions"].items():
        params = entry.get("params") or {}
        if "right_ingredient" not in params:
            continue
        for key, definition in params.items():
            if definition.get("widget") == "column_selector":
                seen.append(key)
                assert key in left_or_both or key in RIGHT_TABLE_PARAMS, f"{action}.{key}: does it read the table or the joined one? Add it to the right set"
    assert "right_on" in seen


def _every_recipe():
    files = [p for folder in recipe_folders() for p in find_data_analysis_recipes(folder)]
    files += sorted(GALLERY.glob(f"*/{GALLERY_RECIPE}"))
    return files


@pytest.mark.parametrize("data", [True, False], ids=["with data", "from the recipe only"])
@pytest.mark.parametrize("source", _every_recipe(), ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_no_value_of_a_shipped_recipe_is_shown_as_wrong(tmp_path, monkeypatch, source, data):
    from app.tests.test_every_recipe_follows_the_spec import declared_refusals
    if any(path == source for path, _ in declared_refusals()):
        pytest.skip("a recipe that exists to be refused")
    try:
        model = _model(tmp_path, source)
    except SessionRefused as error:
        pytest.fail(str(error))
    if not data:      # no table can be shown: only what the recipe declares is offered
        monkeypatch.setattr(model.preview_service, "preview", lambda place: PreviewFailed(place, "no data", "", "recipe"))
    wrong = []
    for node in model.tree():
        sel = model.selection(node.key)
        if sel is None or sel.kind != "tier":
            continue
        for index, step in enumerate(model.steps(sel)):
            action = step.get("action")
            for key, control in model.step_controls(sel, action, index)[2].items():
                for value, label in (control.choices or {}).items():
                    held = value in (control.shown if control.multi else (control.shown,))
                    if held and (NOT_A_COLUMN in label or NOT_IN_LIST in label):
                        wrong.append(f"{sel.ident} {sel.tier} step {index + 1} {action}.{key}: {label}")
    assert not wrong, "\n".join(wrong)
