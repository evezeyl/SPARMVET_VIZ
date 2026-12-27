"""A very long word for what is counted is cut on screen only, and there the full word is on hover. A file (report, notes, audit log) gets the full word: its reader has no hover text.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_entity_word_in_full.py -q

# @deps
# consumes: libs/utils/src/utils/entity_words.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/handlers/audit_stack.py, app/handlers/trial_handlers.py, app/tests/home_harness.py
# @end_deps
"""
import dataclasses
import re

import pytest
from shiny import reactive

import app.handlers.trial_handlers as trial_handlers
from app.modules.audit_sections import AuditFolds
from app.modules.session_manager import make_audit_step
from app.modules.step_counts import GroupCount
from app.tests.home_harness import Home, ViewWorld
from app.tests.test_audit_bin_check import OTHER, setup, world  # noqa: F401
from app.tests.test_figure_lines import exported, facts_of
from app.tests.test_kept_colours_home_export import _fresh_cache, home, without_group_a, world_of  # noqa: F401
from app.tests.test_trial_panel_dependencies import _html, _record, _set, _world
from utils.table_keys import clear_data_analysis_recipe_cache

LONG = "y" * 80
SHORT = "farms"


def _with_word(world_, plural):
    recipe = world_.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text() + f"\nentity: {{noun: farm, plural: {plural}, population: T}}\n")
    clear_data_analysis_recipe_cache()


def _title_of(html, cls, tag="div"):
    """The opening tag of the first `tag` of class `cls`."""
    found = re.search(rf'<{tag} class="{cls}"[^>]*>', html)
    assert found, html
    return found.group(0)


def test_the_report_and_the_notes_file_hold_the_whole_word(tmp_path, monkeypatch):
    world_ = world_of(tmp_path)
    _with_word(world_, LONG)
    report, notes = exported(world_, monkeypatch, [without_group_a()])
    for text in (report.replace("\\", ""), notes):
        line = re.search(r"1 audit step changes this figure\.[^\n<]+", text).group(0)
        assert LONG in line and "\u2026" not in line, line


def test_the_audit_log_record_holds_the_whole_word(tmp_path, monkeypatch):
    h = Home(ViewWorld(tmp_path), monkeypatch, mode="audit")
    h.cfg.raw_config["entity"] = {"noun": "farm", "plural": LONG, "population": "T"}
    step = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "s1", "na": "remove"}, reason="why", place="T1:T", node_id="d1")
    with reactive.isolate():
        records = h.open_recipe["figures_now"]([step])
    assert records and {r["entity"] for r in records} == {LONG}, records


@pytest.mark.parametrize("plural", [SHORT, LONG])
def test_the_line_under_a_figure_has_the_whole_word_on_hover(tmp_path, monkeypatch, plural):
    h = home(tmp_path, monkeypatch, [without_group_a()])
    h.cfg.raw_config["entity"] = {"noun": "farm", "plural": plural, "population": "T"}
    h.plot("p_table")
    html = facts_of(h, "plot_facts_p_table")
    item = re.search(r"<li[^>]*>(?=1 audit step changes)", re.sub(r">\s+", ">", html))
    assert item, html
    assert (f'title="farm / {LONG}"' in item.group(0)) == (plural == LONG), item.group(0)
    assert ("title=" in item.group(0)) == (plural == LONG), item.group(0)


@pytest.mark.parametrize("plural", [SHORT, LONG])
def test_the_counts_beside_the_recipe_steps_have_the_whole_word_on_hover(world, monkeypatch, plural):  # noqa: F811
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    assert '"value": 4, "na": "remove"}' in text
    recipe.write_text(text.replace('"value": 4, "na": "remove"}', '"value": 4, "na": "remove", "ui_label": "Scores"}'))
    clear_data_analysis_recipe_cache()
    monkeypatch.setattr(AuditFolds, "is_open", lambda self, key: True)      # the counts are asked only while the part is open
    home_, _, _ = setup(world, monkeypatch, [OTHER])
    home_.cfg.raw_config["entity"] = {"noun": "farm", "plural": plural, "population": "T"}
    home_.open_recipe["step_counts"] = lambda place, groups: ({g.start: GroupCount(5, 4, 5, 4) for g in groups if g.heading}, True, None)
    with reactive.isolate():
        home_.home_state.set({**home_.home_state.get(), "audit_shown_place": "T1:T"})
        html = str(home_.outputs["audit_nodes_tier3"]())
    count = _title_of(html, "spv-step-count")
    assert (f'title="farm / {LONG}"' in count) == (plural == LONG) and ("title=" in count) == (plural == LONG), count


@pytest.mark.parametrize("plural", [SHORT, LONG])
def test_who_reads_a_place_in_the_trial_panel_has_the_whole_word_on_hover(monkeypatch, plural):
    real = trial_handlers.panel_model
    monkeypatch.setattr(trial_handlers, "panel_model", lambda *a, **k: dataclasses.replace(real(*a, **k), readers=(f"a line that names {k['entity'].plural}",)))
    w = _world(monkeypatch, recipe_raw=lambda: {"entity": {"noun": "farm", "plural": plural}})
    _set(w, _record(w))
    box = _title_of(_html(w), "spv-trial-readers")
    assert (f'title="farm / {LONG}"' in box) == (plural == LONG) and ("title=" in box) == (plural == LONG), box
