"""BLUEPRINT in two windows on one draft (item 665 family): a form of a table, a field or a plot never writes over what the other window changed since the form was drawn.
It says the same sentence as the step and layer forms, writes nothing and shows the part as it is now.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_two_windows_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/open_forms.py, app/blueprint/screen.py, app/blueprint/form_panels.py
# @end_deps
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.tests.test_blueprint_form_on_element_browser import STEPS, _opacity, _recipes, page  # noqa: F401 - the fixture: a fresh draft in window A
from app.tests.test_blueprint_new_forms_browser import _box, _choose, _node, _part, _save
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _recipe() -> dict:
    return next(r for r in _recipes() if "data_schemas" in r)


def _click(page: Page, locator) -> None:
    locator.click()
    _wait(page)


def _refused(page: Page) -> None:
    expect(page.locator("body")).to_contain_text(CHANGED_MEANWHILE, timeout=30000)


@pytest.fixture
def window_b(browser, screen_app):
    """Opens a second window on the draft of window A, on demand (window A has drawn its form by then)."""
    opened = []

    def open_it(*nodes) -> Page:
        other = browser.new_page(viewport={"width": 1500, "height": 1000})
        opened.append(other)
        other.goto(screen_app.url)
        _click(other, other.locator("button:text-is('Open')").first)
        for key in nodes:
            _to(other, key)
        return other
    yield open_it
    for other in opened:
        other.close()


def _to(page: Page, key: str) -> None:
    if key == "plot":
        _click(page, page.locator("button[onclick*='\"plot:']").first)
    else:
        _node(page, key)


def _key(page: Page, name: str):
    return page.locator(f"#bp-ef_{name}")


def _field_input(page: Page, part: str, label: str):
    return _box(_part(page, part), label).locator("input, textarea").first


def _save_key(page: Page, value: str) -> None:
    _key(page, "ui_label").fill(value)
    _wait(page)
    _click(page, page.locator("#bp-elem_save"))


def _save_part(page: Page, part: str, label: str, value: str) -> None:
    _field_input(page, part, label).fill(value)
    _wait(page)
    _save(page, part)


def _field_keys(page: Page, name: str) -> None:
    _click(page, page.locator(f"#bp-fields_table tr:has-text('{name}') button:has-text('All keys')"))


def test_a_key_of_a_table_is_not_written_over(page: Page, window_b):
    _to(page, "table:T")
    _key(page, "ui_label").fill("from A")
    other = window_b("table:T")
    _save_key(other, "from B")
    _click(page, page.locator("#bp-elem_save"))
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["ui_label"] == "from B"
    expect(_key(page, "ui_label")).to_have_value("from B")           # shown again as it is now
    _save_key(page, "from A after B")                                 # and what is done after seeing it is written
    assert _recipe()["data_schemas"]["T"]["ui_label"] == "from A after B"


def test_a_part_of_a_table_is_not_written_over(page: Page, window_b):
    _to(page, "table:T")
    _field_input(page, "completion", "meaning").fill("from A")
    other = window_b("table:T")
    _save_part(other, "completion", "meaning", "from B")
    _save(page, "completion")
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["completion"]["meaning"] == "from B"


def test_a_change_of_another_part_is_no_reason_to_refuse(page: Page, window_b):
    _to(page, "table:T")
    _key(page, "ui_label").fill("from A")
    other = window_b("table:T")
    _save_part(other, "completion", "meaning", "from B")
    _click(page, page.locator("#bp-elem_save"))
    table = _recipe()["data_schemas"]["T"]
    assert (table["ui_label"], table["completion"]["meaning"]) == ("from A", "from B")


def test_the_keys_of_a_field_are_not_written_over(page: Page, window_b):
    _to(page, "fields:T")
    _field_keys(page, "group")
    _field_input(page, "field:group", "description").fill("from A")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _save(page, "field:group")
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["group"]["description"] == "from B"


def test_the_type_of_a_field_is_not_written_over(page: Page, window_b):
    _to(page, "fields:T")
    other = window_b("fields:T")
    other.locator("#bp-fields_table select[aria-label='Type of score']").select_option("String")
    _wait(other)
    page.locator("#bp-fields_table select[aria-label='Type of score']").select_option("Int64")
    _wait(page)
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["score"]["type"] == "String"
    expect(page.locator("#bp-fields_table select[aria-label='Type of score']")).to_have_value("String")


def test_a_field_changed_in_the_other_window_is_not_deleted(page: Page, window_b):
    _to(page, "fields:T")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _click(page, page.locator("#bp-fields_table tr:has-text('group') button:text-is('Delete')"))
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["group"]["description"] == "from B"


def _plot() -> dict:
    return next(iter(_recipe()["analysis_groups"]["g"]["plots"].values()))


def test_a_key_of_a_plot_is_not_written_over(page: Page, window_b):
    _to(page, "plot")
    _key(page, "ui_label").fill("from A")
    other = window_b("plot")
    _save_key(other, "from B")
    _click(page, page.locator("#bp-elem_save"))
    _refused(page)
    assert _plot()["ui_label"] == "from B"


@pytest.mark.parametrize("button", ["save", "remove"])
def test_the_mapping_of_a_plot_is_not_written_over_or_removed(page: Page, window_b, button):
    _to(page, "plot")
    other = window_b("plot")
    _choose(_box(_part(other, "mapping"), "x"), "score")
    _wait(other)
    _save(other, "mapping")
    if button == "save":
        _choose(_box(_part(page, "mapping"), "x"), "sample_id")
        _wait(page)
        _save(page, "mapping")
    else:
        _click(page, _part(page, "mapping").locator("button:text-is('Remove x')"))
    _refused(page)
    assert _plot()["mapping"] == {"x": "score"}


# --- each form compares what it writes: another part changed is written, my part changed is refused (the typed text kept) ------------------------------------------

def _table() -> dict:
    return _recipe()["data_schemas"]["T"]


def _not_refused(page: Page) -> None:
    expect(page.locator("body")).not_to_contain_text(CHANGED_MEANWHILE)


def _kept(page: Page, text: str) -> None:
    expect(page.locator("#bp-kept_text")).to_contain_text(text, timeout=30000)


def _type_of(page: Page, name: str):
    return page.locator(f"#bp-fields_table select[aria-label='Type of {name}']")


def _row_button(page: Page, name: str, label: str):
    return page.locator(f"#bp-fields_table tr:has-text('{name}') button:text-is('{label}')")


def _layer_row(page: Page, i: int):
    return page.locator(f"#bp-right_view [data-layer='{i}']")


def _add_layer(page: Page, name: str) -> None:
    _choose(_box(_part(page, "layers"), "Component to add"), name)
    _wait(page)
    _click(page, page.locator("button:text-is('Add layer')"))


def _layer_names() -> list:
    return [layer["name"].rsplit("_", 1)[-1] for layer in _plot()["layers"]]


def _step_row(page: Page, i: int):
    return page.locator(".spv-bp-steps .spv-bp-row").nth(i)


def _add_field(page: Page, name: str) -> None:
    form = page.locator("[data-part='new field']")
    form.locator("input[type=text]").fill(name)
    form.locator("select").select_option("String")
    _wait(page)
    _click(page, form.locator("button:text-is('Add field')"))


def test_a_part_of_a_table_is_written_after_another_key_was_changed(page: Page, window_b):
    _to(page, "table:T")
    _field_input(page, "completion", "meaning").fill("from A")
    _save_key(window_b("table:T"), "from B")
    _save(page, "completion")
    _not_refused(page)
    assert (_table()["ui_label"], _table()["completion"]["meaning"]) == ("from B", "from A")


def test_a_refused_key_keeps_the_typed_text(page: Page, window_b):
    _to(page, "table:T")
    _key(page, "ui_label").fill("Ola Nordmann")
    _save_key(window_b("table:T"), "from B")
    _click(page, page.locator("#bp-elem_save"))
    _refused(page)
    _kept(page, "Ola Nordmann")


@pytest.mark.parametrize("act", ["type", "delete", "keys"])
def test_a_field_is_written_after_another_field_was_changed(page: Page, window_b, act):
    _to(page, "fields:T")
    if act == "keys":
        _field_keys(page, "score")
        _field_input(page, "field:score", "description").fill("from A")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    if act == "type":
        _type_of(page, "score").select_option("String")
        _wait(page)
    elif act == "delete":
        _click(page, _row_button(page, "score", "Delete"))
    else:
        _save(page, "field:score")
    _not_refused(page)
    fields = _table()["input_fields"]
    assert fields["group"]["description"] == "from B"
    if act == "delete":
        assert "score" not in fields
    else:
        assert fields["score"]["type" if act == "type" else "description"] == ("String" if act == "type" else "from A")


def test_refused_keys_of_a_field_keep_the_typed_text(page: Page, window_b):
    _to(page, "fields:T")
    _field_keys(page, "group")
    _field_input(page, "field:group", "description").fill("Jane Doe")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _save(page, "field:group")
    _refused(page)
    _kept(page, "Jane Doe")


def test_a_new_field_is_added_after_another_window_added_one(page: Page, window_b):
    _to(page, "fields:T")
    _add_field(window_b("fields:T"), "from_b")
    _add_field(page, "from_a")
    _not_refused(page)
    assert {"from_a", "from_b"} <= set(_table()["input_fields"])


def test_a_new_field_of_the_name_the_other_window_added_is_not_written_over(page: Page, window_b):
    _to(page, "fields:T")
    other = window_b("fields:T")
    _add_field(other, "from_b")
    _save_part(other, "field:from_b", "description", "from B")
    _add_field(page, "from_b")
    expect(page.locator("body")).to_contain_text("from_b already", timeout=30000)
    assert _table()["input_fields"]["from_b"]["description"] == "from B"


def _upload(page: Page, folder: Path, name: str) -> None:
    given = folder / name
    given.write_text("sample_id\tgroup\tscore\ns1\tA\t1.0\n")
    page.set_input_files("#bp-table_file", str(given))
    page.wait_for_timeout(1500)
    _wait(page)


def _listed() -> str:
    return next(BLUEPRINT_FOLDER.rglob("messy.data.yaml")).read_text()


def test_a_data_file_is_taken_after_another_window_changed_the_table(page: Page, window_b, tmp_path):
    _to(page, "fields:T")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _upload(page, tmp_path, "from_a.tsv")
    _not_refused(page)
    assert "from_a.tsv" in _listed()


def test_a_data_file_listed_by_the_other_window_is_not_replaced(page: Page, window_b, tmp_path):
    _to(page, "fields:T")
    _upload(window_b("fields:T"), tmp_path, "from_b.tsv")
    _upload(page, tmp_path, "from_a.tsv")
    _refused(page)
    assert "from_b.tsv" in _listed() and "from_a.tsv" not in _listed()


def test_a_key_of_a_plot_is_written_after_its_mapping_was_changed(page: Page, window_b):
    _to(page, "plot")
    _key(page, "ui_label").fill("from A")
    other = window_b("plot")
    _choose(_box(_part(other, "mapping"), "x"), "score")
    _wait(other)
    _save(other, "mapping")
    _click(page, page.locator("#bp-elem_save"))
    _not_refused(page)
    assert (_plot()["ui_label"], _plot()["mapping"]) == ("from A", {"x": "score"})


def test_the_mapping_is_written_after_another_key_of_the_plot_was_changed(page: Page, window_b):
    _to(page, "plot")
    _save_key(window_b("plot"), "from B")
    _choose(_box(_part(page, "mapping"), "x"), "score")
    _wait(page)
    _save(page, "mapping")
    _not_refused(page)
    assert (_plot()["ui_label"], _plot()["mapping"]) == ("from B", {"x": "score"})


def test_a_layer_is_added_after_the_other_window_added_the_same_component(page: Page, window_b):
    _to(page, "plot")
    _add_layer(window_b("plot"), "plotnine_geom_point")
    _add_layer(page, "plotnine_geom_point")
    _not_refused(page)
    assert _layer_names() == ["bar", "point", "point"]


def test_a_layer_is_removed_after_another_layer_was_changed(page: Page, window_b):
    _to(page, "plot")
    _add_layer(page, "plotnine_geom_point")
    other = window_b("plot")
    _click(other, _layer_row(other, 1).locator("button:text-is('Arguments')"))
    _opacity(other).fill("0.4")
    _wait(other)
    _save(other, "layer")
    _click(page, _layer_row(page, 0).locator("button:text-is('Remove')"))
    _not_refused(page)
    assert _layer_names() == ["point"] and str(_plot()["layers"][0]["params"]["alpha"]) == "0.4"


def test_a_layer_changed_in_the_other_window_is_not_removed(page: Page, window_b):
    _to(page, "plot")
    other = window_b("plot")
    _click(other, _layer_row(other, 0).locator("button:text-is('Arguments')"))
    _opacity(other).fill("0.4")
    _wait(other)
    _save(other, "layer")
    _click(page, _layer_row(page, 0).locator("button:text-is('Remove')"))
    _refused(page)
    assert _layer_names() == ["bar"]


@pytest.mark.parametrize("changed", ["another", "mine"])
def test_the_arguments_of_a_layer(page: Page, window_b, changed):
    _to(page, "plot")
    _click(page, _layer_row(page, 0).locator("button:text-is('Arguments')"))
    _opacity(page).fill("0.3")
    other = window_b("plot")
    if changed == "another":
        _save_key(other, "from B")
    else:
        _click(other, _layer_row(other, 0).locator("button:text-is('Arguments')"))
        _opacity(other).fill("0.9")
        _wait(other)
        _save(other, "layer")
    _save(page, "layer")
    alpha = str(_plot()["layers"][0]["params"]["alpha"])
    if changed == "another":
        _not_refused(page)
        assert alpha == "0.3"
    else:
        _refused(page)
        _kept(page, "0.3")
        assert alpha == "0.9"


def test_a_step_is_deleted_after_another_step_was_changed(page: Page, window_b):
    _to(page, STEPS)
    second = _table()["tier1"]["steps"][1]["action"]
    other = window_b(STEPS)
    _click(other, _step_row(other, 1).locator("button:text-is('Edit')"))
    other.locator("#bp-sp_comment").fill("from B")
    _wait(other)
    _click(other, other.locator("#bp-step_save"))
    _click(page, _step_row(page, 0).locator("button:text-is('Delete')"))
    _not_refused(page)
    assert [(s["action"], s.get("comment")) for s in _table()["tier1"]["steps"]] == [(second, "from B")]


def test_a_step_that_the_other_window_moved_is_not_deleted_by_its_number(page: Page, window_b):
    _to(page, STEPS)
    other = window_b(STEPS)
    _click(other, _step_row(other, 1).locator("button:text-is('Up')"))
    before = _table()["tier1"]["steps"]
    _click(page, _step_row(page, 0).locator("button:text-is('Delete')"))
    _refused(page)
    assert _table()["tier1"]["steps"] == before


@pytest.mark.parametrize("changed", ["another", "mine"])
def test_the_form_of_a_step(page: Page, window_b, changed):
    _to(page, STEPS)
    _click(page, _step_row(page, 1).locator("button:text-is('Edit')"))
    page.locator("#bp-sp_comment").fill("from A")
    _wait(page)
    other = window_b(STEPS)
    _click(other, _step_row(other, 0 if changed == "another" else 1).locator("button:text-is('Edit')"))
    other.locator("#bp-sp_comment").fill("from B")
    _wait(other)
    _click(other, other.locator("#bp-step_save"))
    _click(page, page.locator("#bp-step_save"))
    comments = [s.get("comment") for s in _table()["tier1"]["steps"]]
    if changed == "another":
        _not_refused(page)
        assert comments == ["from B", "from A"]
    else:
        _refused(page)
        _kept(page, "from A")
        assert comments[1] == "from B"


# --- one window: a second Save from the drawing before is not refused because of the first ---------------------------------------------------------------------------

def test_two_quick_saves_of_two_forms_of_a_table_are_both_written(page: Page):
    _to(page, "table:T")
    _key(page, "ui_label").fill("from keys")
    _field_input(page, "completion", "meaning").fill("from completion")
    _wait(page)
    page.evaluate("() => { document.querySelector('#bp-elem_save').click(); document.querySelector(\"button[data-part='completion']\").click(); }")
    page.wait_for_timeout(1500)
    _wait(page)
    _not_refused(page)
    assert (_table()["ui_label"], _table()["completion"]["meaning"]) == ("from keys", "from completion")


def test_a_type_and_the_keys_of_the_same_field_are_both_written_quickly(page: Page):
    """The two forms write into one field: the second is judged against what the first wrote."""
    _to(page, "fields:T")
    _field_keys(page, "score")
    _field_input(page, "field:score", "description").fill("from keys")
    _wait(page)
    page.evaluate("""() => { const t = document.querySelector("#bp-fields_table select[aria-label='Type of score']");
                             t.value = 'String'; t.dispatchEvent(new Event('change', {bubbles: true}));
                             document.querySelector("button[data-part='field:score']").click(); }""")
    page.wait_for_timeout(1500)
    _wait(page)
    _not_refused(page)
    score = _table()["input_fields"]["score"]
    assert (score["type"], score["description"]) == ("String", "from keys")
