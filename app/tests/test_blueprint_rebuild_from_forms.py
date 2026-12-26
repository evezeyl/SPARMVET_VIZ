"""BLUEPRINT's forms are enough to write a shipped recipe again (item 464): one Gallery recipe, its table and its plot, is written from the data file alone through the
objects behind the forms (no recipe text is typed), and the loaded recipe is compared with the shipped one.

What the forms cannot write is listed in NOT_OFFERED and nowhere else: a key added to that list, or a form that writes something else, fails the test.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_rebuild_from_forms.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/form_model.py, app/blueprint/new_recipe_flow.py, assets/gallery_data/bar_grouped
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from pathlib import Path

from app.blueprint.new_recipe_flow import UploadedFiles, create_session
from app.blueprint.scaffold import TableChoice
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore
from utils.config_loader import ConfigManager

EXAMPLE = Path(__file__).resolve().parents[2] / "assets" / "gallery_data" / "bar_grouped"
# the two keys of a Gallery submission have no box, so the recipe is not seen as a Gallery recipe and the axes of its plot are not offered
NOT_OFFERED = (("info", "submission_date"), ("info", "source_url"), ("analysis_groups", "example", "plots", "bar_grouped", "taxonomy"))


def _done(result):
    assert type(result).__name__ == "Done", result


def _save(model, key, got, part=None, layer=None):
    sel = model.selection(key)
    chosen = model.keys_part(sel) if part is None else next(p for p in model.parts(sel, layer=layer) if p.ident == part)
    assert set(got) <= {row.name for row in chosen.rows}, f"{key} has no box for {set(got) - {row.name for row in chosen.rows}}"
    _done(model.save_part(chosen, got))


def test_a_shipped_table_and_plot_are_written_through_the_forms(tmp_path):
    target = ConfigManager(str(EXAMPLE / "data_analysis_recipe.yaml")).raw_config
    table = target["data_schemas"]["example"]
    plot = target["analysis_groups"]["example"]["plots"]["bar_grouped"]
    files = UploadedFiles()
    try:
        files.add("example.tsv", (EXAMPLE / "example_data.tsv").read_bytes())
        files.read()
        session = create_session(DraftStore(tmp_path), "bar_grouped", None, [TableChoice(files.folder / "example.tsv", None)]).session
    finally:
        files.close()
    model = ScreenModel(session, BlueprintSettings(tmp_path, name_check=name_problem))

    _save(model, "info", {k: target["info"][k] for k in ("ui_label", "description", "contact")})
    _save(model, "table:example", {"ui_label": table["ui_label"], "description": table["description"], "strip": "true"})
    for name in table["input_fields"]:
        part = model.field_part(model.selection("fields:example"), name)
        _done(model.save_part(part, {"field.ui_label": "", "field.original_name": ""}))
    _save(model, "defaults", {"theme": target["plot_defaults"]["theme"]})

    _done(model.branch(model.selection("tier:schema:example:tier1"), "new_plot", new_id="bar_grouped", group="example", group_label="Example"))
    chosen = "plot:bar_grouped"
    _save(model, "group:example", {"description": target["analysis_groups"]["example"]["description"]})
    _save(model, chosen, {"ui_label": plot["ui_label"], "description": plot["description"]})
    for aesthetic, column in plot["mapping"].items():
        _done(model.add_entry(model.selection(chosen), "mapping", aesthetic, column))
    for index in reversed(range(len(model.layers_of(model.selection(chosen))))):
        _done(model.remove_layer(model.selection(chosen), index))
    for index, layer in enumerate(plot["layers"]):
        _done(model.add_layer(model.selection(chosen), layer["name"]))
        _save(model, chosen, {f"arg.{k}": v for k, v in layer["params"].items()}, "layer", layer=index)

    written = ConfigManager(str(session.recipe_file)).raw_config
    for path in NOT_OFFERED:
        holder = target
        for key in path[:-1]:
            holder = holder[key]
        del holder[path[-1]]
    target.pop("plots", None)       # the list the loader makes from the groups
    written.pop("plots", None)
    assert written == target
    assert list(written["data_schemas"]["example"]["input_fields"]) == list(table["input_fields"])      # the columns stay in the order of the file
