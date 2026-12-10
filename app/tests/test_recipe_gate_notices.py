"""What the recipe selector's effects and notes TELL the user (rules_data_analysis_recipe_structure.md section 11a, D-0745, D-0760, D-0763, D-0764).

`test_recipe_gate_handlers.py` tests the pure helpers; here the effect `_user_picks` (the notice when the selector moves to another recipe) and the output
`recipe_gate_notes_ui` (the warnings under the selector) are run headless, with a fake bootloader and fake inputs.
"""
from pathlib import Path
from types import SimpleNamespace

from shiny import reactive

from app.handlers import recipe_gate_handlers as handlers
from app.modules.data_analysis_recipe_validator import DataStatus


class Gate:
    def __init__(self, monkeypatch, available, values, statuses=None, rejected=None):
        self.effects, self.outputs, self.told = {}, {}, []
        monkeypatch.setattr(handlers.reactive, "Effect", lambda fn: self.effects.setdefault(fn.__name__, fn) and fn)
        monkeypatch.setattr(handlers, "render", SimpleNamespace(ui=lambda fn: fn))
        monkeypatch.setattr("app.shared.notices.ui.notification_show", lambda msg, type="message", duration=5, **kw: self.told.append((type, str(msg))))
        statuses = statuses or {}
        self.boot = SimpleNamespace(available_data_analysis_recipes=dict.fromkeys(available, 1), data_analysis_recipe_gate_version=0,
                                    rejected_data_analysis_recipes=rejected or {}, data_status=lambda name, *a, **k: statuses.get(name, DataStatus()))
        self.values = values
        self.shown = reactive.Value(None)
        handlers.define_server(None, lambda fn: self.outputs.setdefault(fn.__name__, fn) and fn, None, bootloader=self.boot,
                               safe_input=lambda i, k, d: self.values.get(k, d), recipe_gate_version=reactive.Value(0), shown_recipe=self.shown)

    def run(self, name):
        with reactive.isolate():
            return self.effects[name]()

    def notes(self):
        with reactive.isolate():
            return str(self.outputs["recipe_gate_notes_ui"]())


def test_switching_recipe_after_the_open_one_was_dropped_tells_the_user_once_in_plain_words(monkeypatch):
    g = Gate(monkeypatch, ["b", "c"], {"data_analysis_recipe_id": "x"})
    g.run("_user_picks")                    # the selector held x, which the gate has dropped
    assert g.told == []
    g.values["data_analysis_recipe_id"] = "b"      # the sidebar was built again from the new list: the selector moved by itself
    g.run("_user_picks")
    assert g.told == [("warning", "'x' was open and no longer passes its checks: HOME shows 'b' instead.")]
    g.run("_user_picks")                    # the same value again: not announced a second time
    assert len(g.told) == 1
    assert "'x' was open and no longer passes its checks" in g.notes()


def test_choosing_another_recipe_by_hand_removes_the_notice_and_tells_nothing_more(monkeypatch):
    g = Gate(monkeypatch, ["b", "c"], {"data_analysis_recipe_id": "x"})
    g.run("_user_picks")
    g.values["data_analysis_recipe_id"] = "b"
    g.run("_user_picks")
    g.values["data_analysis_recipe_id"] = "c"
    g.run("_user_picks")
    assert len(g.told) == 1 and "no longer passes its checks" not in g.notes()


def test_the_warnings_of_the_data_of_the_recipe_shown_are_under_the_selector(monkeypatch):
    """D-0745: a table with no rows is valid; the warning is a plain sentence under the selector and nothing is refused."""
    sentence = "The table 'T' has no rows."
    g = Gate(monkeypatch, ["a"], {"data_analysis_recipe_id": "a"}, {"a": DataStatus(warnings=(sentence,))})
    g.run("_remember_choice")
    html = g.notes()
    assert "Warnings about the data:" in html and sentence in html


def test_a_missing_or_refused_data_file_is_never_told_under_the_selector_and_the_recipe_stays_listed(monkeypatch):
    """D-0760, D-0763, D-0764: the file is refused, not the recipe; HOME tells it in its own area, so the notes under the selector hold no data problem."""
    status = DataStatus(missing=("The file 'a.tsv' is needed for the table 'T' and is not there.",), wrong=("The file 'b.tsv' is refused.",))
    g = Gate(monkeypatch, ["a"], {"data_analysis_recipe_id": "a"}, {"a": status})
    g.run("_remember_choice")
    html = g.notes()
    assert "a.tsv" not in html and "b.tsv" not in html and "unavailable" not in html and "Warnings about the data" not in html
    assert "a" in g.boot.available_data_analysis_recipes


def test_a_recipe_that_is_not_available_has_no_data_warning_and_is_listed_with_its_reason_and_contact(monkeypatch):
    rejected = {"bad": {"problems": ["[ST02] unknown action"], "contact": "lab@example.org"}}
    g = Gate(monkeypatch, ["a"], {"data_analysis_recipe_id": "bad"}, {"bad": DataStatus(warnings=("must not show",))}, rejected)
    g.run("_remember_choice")
    html = g.notes()
    assert "1 recipe(s) unavailable" in html and "[ST02] unknown action" in html and "Contact: lab@example.org" in html and "must not show" not in html


def test_a_very_long_recipe_id_is_in_a_box_that_wraps_inside_the_side_panel():
    """R5: a recipe id of 80 characters has no place to break and widened the box beyond the side panel; the box carries the class whose rule wraps anywhere."""
    long_id = "a_very_long_recipe_identifier_" * 3
    html = str(handlers.gate_notes({long_id: {"problems": ["[ST02] unknown action"], "contact": None}}, {}, None, {long_id: ["a table has no rows"]}))
    assert html.count("spv-gate-box") >= 2 and long_id in html
    css = (Path(__file__).resolve().parents[2] / "config" / "ui" / "theme.css").read_text(encoding="utf-8")
    assert ".spv-gate-box { min-width: 0; max-width: 100%; overflow-wrap: anywhere; }" in css
