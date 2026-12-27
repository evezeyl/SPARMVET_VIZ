"""The figures a step takes away reach the line of the audit log (item 577): the add, the removal and the steps applied again after a metadata update hand them on, and HOME gives the handlers the
real function (headless; the figures themselves are tested in test_removal_facts*.py).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removal_figures_wiring.py -q

# @deps
# consumes: app/handlers/trial_handlers.py (figure_field), app/handlers/audit_stack.py (open_recipe figures_now), app/handlers/metadata_update_handlers.py (figures_now), app/handlers/home_theater.py
# @end_deps
"""
import asyncio
from pathlib import Path

import pytest
from types import SimpleNamespace

from shiny import reactive

import app.handlers.home_theater as home_theater
from app.modules import audit_log as L
from app.modules.app_root import app_folder
from app.modules.audit_log_use import record_steps_reapplied
from app.modules.metadata_update import SET_ASIDE, ReapplyResult
from app.modules.session_manager import make_audit_step
from app.tests import test_audit_log_first as F
from app.tests import test_metadata_update_failures as M
from app.tests import test_removed_applied_step_is_saved as S
from app.tests import test_trial_add_dependencies as T
from app.tests.home_harness import Home, ViewWorld
from app.tests.live_session import live_session

FIGURES = [{"plot": "p", "name": "Plot", "entity": "samples", "column": "sample_id", "before": 3, "after": 2, "gone": ["s1"], "fewer": []}]


def test_an_added_step_keeps_the_figures_in_its_line(monkeypatch, tmp_path):
    asked = []
    folder = tmp_path / "user"
    w = F._setup(monkeypatch, folder, F.Asked(), figure_field=lambda applied, tried, facts=None: asked.append((list(applied), list(tried))) or FIGURES)
    T._click(w, 0, 0)
    added = [r for r in F._log(folder).read() if r["event"] == L.EVENT_ADDED]
    assert [r.get("figures") for r in added] == [FIGURES]
    assert len(asked) == 1 and asked[0][0] == [] and [n["place"] for n in asked[0][1]] == [T.PLACES[0]]


def test_a_removed_step_keeps_what_the_remaining_steps_take_away(tmp_path, monkeypatch):
    async def scenario():
        asked = []
        s = S.Screen(tmp_path, monkeypatch, open_recipe={"figures_now": lambda steps: asked.append([n["id"] for n in steps]) or FIGURES})
        await S._flush()
        s.input.set("t3_delete_a_T1_ResFinder", 1)
        await S._flush()
        records = L.AuditLog(L.log_path(app_folder(tmp_path / "user", "audit_logs"), S.KEY)).read()
        assert [r.get("figures_now") for r in records if r["event"] == L.EVENT_REMOVED] == [FIGURES]
        assert asked == [["b"]], "the figures of the steps that remain"
    asyncio.run(scenario())


def test_the_steps_applied_again_after_new_metadata_are_logged_with_the_figures(monkeypatch, tmp_path):
    asked = []
    w = M.World(monkeypatch, tmp_path, [M._node("a")], {"a": (10, 7)}, figures_now=lambda steps: asked.append(list(steps)) or FIGURES)
    w.run()
    assert [k["figures_now"] for k in w.log_calls] == [FIGURES]
    assert asked == [w.nodes()], "the figures of the steps as applied again"


def test_the_line_of_the_steps_applied_again_holds_the_figures(tmp_path):
    result = ReapplyResult(nodes=[], version="m2", sha256="x")
    live_session(tmp_path, F.STATE["session_id"])
    assert record_steps_reapplied(tmp_path, F.STATE, "r", result, figures_now=FIGURES) is None
    assert F._log(tmp_path).read()[-1]["figures_now"] == FIGURES


def test_home_hands_the_handlers_the_figures_of_the_steps_in_force(tmp_path, monkeypatch):
    handed = {}
    monkeypatch.setattr(home_theater, "define_trial_server", lambda *a, **k: handed.update(figure_field=k["figure_field"]))
    monkeypatch.setattr(home_theater, "define_metadata_update_server", lambda *a, **k: handed.update(metadata=k["figures_now"]))
    step = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "s1", "na": "remove"}, reason="why", place="T1:T", node_id="d1")
    home = Home(ViewWorld(tmp_path), monkeypatch, mode="audit")
    with reactive.isolate():
        now = home.open_recipe["figures_now"]
        records = now([step])
        lost = {r["plot"]: r.get("gone") for r in records}
        assert lost["p_table"] == ["s1"], records
        assert now([{**step, SET_ASIDE: {"why": "x"}}]) == [], "a step set aside does not run, so it takes nothing away"
        assert handed["metadata"]([step]) == records
        assert handed["figure_field"]([], [step]) == records


@pytest.mark.parametrize("how", ["raises", "answers"])
def test_why_the_figures_could_not_be_computed_names_no_folder_of_this_computer(tmp_path, monkeypatch, how):
    """The words go into the line of the audit log, which goes into a bundle."""
    handed = {}
    monkeypatch.setattr(home_theater, "define_trial_server", lambda *a, **k: handed.update(figure_field=k["figure_field"]))
    words = f"cannot open {Path.home()}/lab/x.tsv"

    def fails(*a, **k):
        if how == "raises":
            raise OSError(words)
        return None, None, words

    step = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "s1", "na": "remove"}, reason="why", place="T1:T", node_id="d1")
    Home(ViewWorld(tmp_path), monkeypatch, mode="audit")
    monkeypatch.setattr(home_theater, "figures_and_every", fails)
    with reactive.isolate():
        said = handed["figure_field"]([], [step])["not_computed"]
    assert said.endswith("cannot open x.tsv") and str(Path.home()) not in said, said
