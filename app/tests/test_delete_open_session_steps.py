"""Deleting the session the view is on clears the view's audit steps (DELETE-OPEN-SESSION-STEPS).

# @deps
# consumes: app/handlers/session_handlers.py (view_after_delete, define_session_server)
# @end_deps

Without it the next sync said the steps "stay in the session of the earlier data", which a deletion makes false.
"""
import inspect

from app.handlers import session_handlers
from app.handlers.session_handlers import view_after_delete

STATE = {"session_id": "s_1", "audit_pipeline": [{"id": "a"}], "audit_saves_count": 3, "plot_overrides": {"p": {"seed": 1}},
         "t3_ghost_file": "x.json", "t3_ghost_saved_at": "t", "active_group_tab": "g"}


def test_open_session_deleted_clears_steps_and_keeps_the_rest():
    out = view_after_delete(STATE, ["s_0", "s_1"])
    assert out["session_id"] == "" and out["audit_pipeline"] == [] and out["audit_saves_count"] == 0
    assert out["plot_overrides"] == {} and out["t3_ghost_file"] is None and out["t3_ghost_saved_at"] is None
    assert out["active_group_tab"] == "g"
    assert STATE["audit_pipeline"], "the input state must not be changed"


def test_other_session_deleted_changes_nothing():
    assert view_after_delete(STATE, ["s_2"]) is None


def test_edge_cases_no_session_empty_list_none_state():
    assert view_after_delete({"audit_pipeline": [{"id": "a"}]}, ["s_1"]) is None
    assert view_after_delete(STATE, []) is None
    assert view_after_delete(None, ["s_1"]) is None


def test_every_delete_path_clears_the_view():
    src = inspect.getsource(session_handlers.define_session_server)
    for fn in ("_handle_delete_one_confirmed", "_handle_delete_all_confirmed", "_start_new_session_on_template"):
        body = src[src.index(f"def {fn}"):]
        body = body[:body.index("\n    @reactive.Effect") if "\n    @reactive.Effect" in body else len(body)]
        assert "_clear_view_of(" in body, fn
