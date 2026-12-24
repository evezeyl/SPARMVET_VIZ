"""Data Import follows its own switches on the server side (ADR-071: what a flag switches off is not registered; D-1322 pattern of `import_switch`).

One control (the file input of the panel) serves both kinds of upload, so its three effects (the capture of the upload, Apply, and the answer of the
new-session question) exist when `metadata_ingestion_enabled` or `data_ingestion_enabled` is on, and not at all when both are off. A kind that is off and
reaches a shared effect is refused with one plain line and nothing is kept.

What is tested: the effects that the real `home_theater.define_server` registers per flag combination (through the harness), the same on the handler
alone, the refusal of each kind, and the case with both on (as before).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_data_import_switch.py -q
"""
from types import SimpleNamespace

import pytest
from shiny import reactive, render

import app.handlers.data_import_handlers as handlers
import app.handlers.example_data_handlers as example_data_handlers
from app.handlers.example_data_handlers import notice_ui
from app.modules.data_import_check import offered_tables
from app.modules.example_data_use import can_replace
from app.modules.sidebar_registry import is_panel_active
from app.tests.home_harness import Home, ViewWorld
from app.tests.test_data_import_session import M_NEW, T_OTHER, Panel, World, _earlier_session_with_a_step
from utils.table_keys import clear_data_analysis_recipe_cache

META, DATA = "metadata_ingestion_enabled", "data_ingestion_enabled"
UPLOAD_EFFECTS = {"_handle_multi_upload", "_handle_apply", "_handle_new_session_yes"}
COMBINATIONS = [((), False), ((META,), True), ((DATA,), True), ((META, DATA), True)]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


@pytest.mark.parametrize("flags, registered", COMBINATIONS)
def test_the_upload_effects_exist_only_when_an_ingestion_flag_is_on(world, monkeypatch, flags, registered):
    panel = Panel(world, monkeypatch, "s", flags=flags)
    present = UPLOAD_EFFECTS & set(panel.functions)
    assert present == (UPLOAD_EFFECTS if registered else set()), (flags, present)
    assert "_forget_the_waiting_files_at_a_recipe_change" in panel.functions, "the effects that are not about the upload stay"


@pytest.mark.parametrize("flags, registered", COMBINATIONS)
def test_home_registers_the_upload_effects_per_flag_combination(tmp_path, monkeypatch, flags, registered):
    """The real `define_server` of HOME with the harness: the effects of the panel are in its effect list only with a flag on."""
    boot = type("Boot", (), {})()
    monkeypatch.setattr(handlers, "bootloader", boot)
    boot.is_enabled = lambda flag: flag in flags
    boot.get_default_data_analysis_recipe = lambda: "tiny"
    home = Home(ViewWorld(tmp_path), monkeypatch, flags=flags)
    present = UPLOAD_EFFECTS & set(home.effects)
    assert present == (UPLOAD_EFFECTS if registered else set()), (flags, present)


@pytest.mark.parametrize("flags, file_name, text, ds_id, flag_named", [
    ((META,), "other_T.tsv", T_OTHER, "T", "upload of data files"),
    ((DATA,), "meta.tsv", M_NEW, "metadata_schema", "upload of a metadata file"),
])
def test_a_kind_that_is_off_is_refused_in_the_shared_effects_and_nothing_is_kept(world, monkeypatch, flags, file_name, text, ds_id, flag_named):
    panel = Panel(world, monkeypatch, "s", flags=flags)
    panel.choose(world.upload(file_name, text, ds_id))
    panel.apply()
    assert world.stored() == [] and world.orch.session_files("tiny") == {}, "a kind that is switched off was kept"
    assert panel.modals == [] and panel.triggered() == 0
    assert len(panel.texts) == 1 and flag_named in panel.texts[0] and "nothing was imported" in panel.texts[0] and "ask the person who runs" in panel.texts[0] and "_enabled" not in panel.texts[0], panel.texts
    # the answer of the new-session question refuses the same way when files of that kind were asked
    panel.run("_handle_new_session_yes")
    assert world.stored() == []


def test_the_yes_of_the_question_refuses_a_kind_that_is_off(world, monkeypatch):
    """The question is asked with the flag on; the flag goes off before the yes (a deployment that locks it): the yes keeps nothing and says why."""
    flags = [META, DATA]
    panel = Panel(world, monkeypatch, _earlier_session_with_a_step(world), flags=flags)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    assert len(panel.modals) == 1, "the question was not asked"
    flags.remove(DATA)
    panel.yes()
    assert world.stored() == [] and any("nothing was imported" in t and "upload of data files" in t for t in panel.texts), panel.texts


def test_with_both_flags_on_a_file_is_kept_as_before(world, monkeypatch):
    panel = Panel(world, monkeypatch, "s", flags=(META, DATA))
    panel.choose(world.upload("meta.tsv", M_NEW, "metadata_schema"))
    panel.apply()
    assert len(world.stored()) == 1 and any("1 file(s) imported and kept by the app" in t for t in panel.texts), panel.texts


def test_nothing_to_apply_and_nothing_chosen_does_nothing(world, monkeypatch):
    panel = Panel(world, monkeypatch, "s", flags=(META,))
    panel.apply()      # no file waits: no refusal, no note, nothing kept
    assert panel.texts == [] and world.stored() == []


# -- the panel itself and what it offers, per flag (the data part alone is a panel) -----------------------------------------

@pytest.mark.parametrize("flags, shown", [((), False), ((META,), True), ((DATA,), True), ((META, DATA), True)])
def test_the_panel_is_shown_when_either_kind_of_upload_is_on(flags, shown):
    boot = type("Boot", (), {"is_enabled": lambda self, flag: flag in flags})()
    assert is_panel_active("data_import", boot) is shown


@pytest.mark.parametrize("data_on, meta_on, offered", [(True, True, ["T", "U", "metadata_schema"]), (True, False, ["T", "U"]), (False, True, ["metadata_schema"]), (False, False, [])])
def test_only_the_tables_of_the_uploads_that_are_on_are_offered(data_on, meta_on, offered):
    assert offered_tables({"U": {}, "metadata_schema": {}, "T": {}}, data_on=data_on, meta_on=meta_on) == offered


@pytest.mark.parametrize("tables, data_on, meta_on, replace", [
    (["T"], True, False, True),
    (["T", "metadata_schema"], True, False, False),      # the metadata could not be uploaded after "Replace it": the question does not offer it
    (["T", "metadata_schema"], True, True, True),
    (["T", "metadata_schema"], False, True, True),       # as before
    (["T"], False, False, False),
])
def test_replace_the_example_data_is_offered_only_when_the_panel_can_take_it(tables, data_on, meta_on, replace):
    assert can_replace(tables, data_on=data_on, meta_on=meta_on) is replace


def test_without_the_metadata_upload_the_question_says_that_the_example_metadata_stays():
    """Data files uploaded after Continue are joined to the example metadata (the metadata cannot be uploaded): the question says it."""
    example = SimpleNamespace(entries={}, unlisted=[], problems=[])
    said = str(notice_ui("r", example, can_replace=False, panel=True))
    assert "the example metadata cannot be replaced in this setup" in said and "used together with the example metadata" in said
    assert "opens the Data Import panel" not in said, "a button that is not there is not explained"
    assert "opens the Data Import panel" in str(notice_ui("r", example, can_replace=True, panel=True))


# -- the handlers use the two rules (a rule that is right and not asked is no rule) ---------------------------------------

def test_the_file_picker_of_the_panel_accepts_what_the_rule_says_for_the_offered_tables(world, monkeypatch):
    seen = []
    monkeypatch.setattr(handlers, "picker_accept", lambda schemas, offered: seen.append(list(offered)) or [".from_the_rule"])
    panel = Panel(world, monkeypatch, "s", flags=(DATA,))
    handlers.bootloader.get_testing_mode = lambda: True
    html = str(panel.run("data_import_ui"))
    assert 'accept=".from_the_rule"' in html and seen == [offered_tables(world.orch.dataset_schemas("tiny"), data_on=True, meta_on=False)], (html, seen)


@pytest.mark.parametrize("flags, tables, offered", [
    ((DATA,), ["T", "metadata_schema"], False),
    ((DATA,), ["T"], True),
    ((META,), ["T", "metadata_schema"], True),
    ((META, DATA), ["T", "metadata_schema"], True),
    ((), ["T"], False),
])
def test_the_question_about_the_example_data_offers_replace_it_per_the_switches(monkeypatch, flags, tables, offered):
    functions = {}
    monkeypatch.setattr(render, "ui", lambda fn: functions.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda *a, **k: a[0] if a else (lambda fn: fn))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(example_data_handlers.sc, "pending", lambda *a: (False, None))
    example = SimpleNamespace(entries={t: SimpleNamespace(usable=True, text=f"{t}.tsv", comment="") for t in tables}, unlisted=[], problems=[])
    boot = SimpleNamespace(is_enabled=lambda flag: flag in flags, available_data_analysis_recipes=["r"], get_default_data_analysis_recipe=lambda: "r")
    view = SimpleNamespace(example_offer=lambda recipe: True, example_data_of=lambda recipe: example)
    trigger = SimpleNamespace(get=lambda: 0)
    example_data_handlers.define_server(SimpleNamespace(), lambda fn: fn, None, bootloader=boot, orchestrator=view, safe_input=lambda i, key, default: default,
                                        session_manager=None, data_refresh_trigger=trigger, recipe_run_version=None)
    html = str(functions["example_data_notice_ui"]())
    assert ('id="example_data_replace"' in html) is offered and 'id="example_data_continue"' in html, html
