"""A reader of HOME that answers "nothing" tells a fault of the app instead of hiding it (BROAD-EXCEPT-IN-READERS; D-0050: no silent error).

Before: about twenty readers of the recipe or of a table caught `Exception` and went on with an empty list, a missing badge or a step "with no place". The case that is told elsewhere (a recipe that cannot
be opened now, `RECIPE_CANNOT_OPEN`; a table that cannot be built because of the recipe or its data) is still silent here. Any other fault is now told once, in one plain line (`app/modules/reader_fault.py`),
or, for a render that stands on its own, it shows at its output (the session lives).

Each case: the recipe case (`recipe_file` raises `CopyError`) answers the same as before and says nothing; an unexpected fault (`recipe_file` raises `ValueError`) answers the same AND one line is told.

MUTATION (seen failing, then restored): a reader without its `_reader_fault` call (the unexpected-fault test of that reader fails); `NoRecipeChosen` made a plain `RuntimeError` again (the no-recipe test fails).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_reader_faults.py -q
"""
import ast
from pathlib import Path
from types import SimpleNamespace

import polars as pl
import pytest
from shiny import reactive

import app.handlers.home_theater as home_theater
from app.modules import plot_issue_reporter, reader_fault
from app.modules.recipe_copy import CopyError
from app.modules.recipe_open import RECIPE_CANNOT_OPEN, NoRecipeChosen
from app.tests.home_harness import Home, ViewWorld
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
HANDLERS = Path(__file__).resolve().parents[1] / "handlers"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def reports(monkeypatch):
    """What the readers tell: the reporter of every handler is a list (the real one writes after the flush and removes a repeated line)."""
    told = []
    monkeypatch.setattr(plot_issue_reporter, "make_issue_reporter", lambda session, issues, log: (lambda entry, message, kind="error": told.append((entry, message, kind))))
    return told


def _recipe_fault(world, monkeypatch, make):
    def raises(_recipe_id):
        raise make()
    monkeypatch.setattr(world.orch, "recipe_file", raises)


THE_RECIPE = lambda: CopyError("several sessions")      # noqa: E731 - told by the session panel and the gate
A_FAULT = lambda: ValueError("boom")                    # noqa: E731 - a fault of the code


def closure(home, name):
    """A function or value of `define_server` by its name, found through the closures of what HOME registered (no change of the production code)."""
    seen, queue = set(), list(home.outputs.values()) + list(home.effects.values()) + [v for v in home.readers.values() if callable(v)] + [v for v in home.lineage_kw.values() if callable(v)]
    while queue:
        fn = queue.pop()
        code = getattr(fn, "__code__", None)
        if code is None or id(fn) in seen:
            continue
        seen.add(id(fn))
        if fn.__name__ == name:
            return fn
        for var, cell in zip(code.co_freevars, fn.__closure__ or ()):
            try:
                value = cell.cell_contents
            except ValueError:
                continue
            if var == name:
                return value
            if hasattr(value, "__code__"):
                queue.append(value)
    raise LookupError(name)


def _home(tmp_path, monkeypatch, **kw):
    kw.setdefault("flags", AUDIT)
    kw.setdefault("home_state", {"audit_pipeline": [{"id": "n1", "place": "T1:T"}]})
    return Home(ViewWorld(tmp_path), monkeypatch, **kw)


# ---- the readers of the graph: (the name, how it is called, what it answers when the recipe cannot be read)

def _call_place_words(h):
    return closure(h, "_place_words_of")("T1:J")


def _call_plot_reads(h):
    return closure(h, "_plot_reads")("p_join")


def _call_upstream(h):
    return closure(h, "_upstream_step_count")("subtab_p_join")


def _call_badge_words(h):
    return closure(h, "_badge_words")("T3", "T2:J")


def _call_held_files(h):
    return str(closure(h, "_held_files_ui")("tiny"))


def _call_view_offer(h):
    return closure(h, "_view_offer")()


def _call_picked_table(h):
    closure(h, "table_pick").set("T")
    return closure(h, "_picked_table")()


def _call_audit_nodes(h):
    return closure(h, "_audit_nodes_for")("subtab_p_join")


GRAPH_READERS = [
    pytest.param(_call_place_words, "", "_place_words_of", id="place-words"),
    pytest.param(_call_plot_reads, "", "_plot_reads", id="plot-reads"),
    pytest.param(_call_upstream, 0, "_upstream_step_count", id="upstream-step-count"),
    pytest.param(_call_badge_words, ("", ""), "_badge_words", id="badge-words"),
    pytest.param(_call_held_files, str(__import__("shiny").ui.div()), "_held_files_ui", id="held-files"),
    pytest.param(_call_view_offer, (None, "T3"), "_view_offer", id="view-offer"),
    pytest.param(_call_picked_table, None, "_picked_table", id="picked-table"),
    pytest.param(_call_audit_nodes, [], "_audit_nodes_for", id="audit-nodes-for"),
]


@pytest.mark.parametrize("call, default, where", GRAPH_READERS)
def test_a_recipe_that_cannot_be_opened_is_answered_with_nothing_and_no_line(tmp_path, monkeypatch, reports, call, default, where):
    home = _home(tmp_path, monkeypatch)
    monkeypatch.setattr(home_theater, "place_nodes", lambda steps: [{"id": "n1", "place": "T1:T"}])
    _recipe_fault(home.world, monkeypatch, THE_RECIPE)
    with reactive.isolate():
        assert call(home) == default
    assert reports == []


@pytest.mark.parametrize("call, default, where", GRAPH_READERS)
def test_a_fault_of_the_app_is_answered_the_same_and_told_once(tmp_path, monkeypatch, reports, call, default, where):
    home = _home(tmp_path, monkeypatch)
    monkeypatch.setattr(home_theater, "place_nodes", lambda steps: [{"id": "n1", "place": "T1:T"}])
    _recipe_fault(home.world, monkeypatch, A_FAULT)
    with reactive.isolate():
        assert call(home) == default
    assert len(reports) == 1, reports
    entry, message, kind = reports[0]
    assert kind == "error" and entry["location"] == where
    assert "A fault of the app, not of your recipe" in message and "ValueError: boom" in message


def test_no_recipe_chosen_is_the_empty_choice_and_not_a_fault(tmp_path, monkeypatch, reports):
    home = _home(tmp_path, monkeypatch, inputs={"data_analysis_recipe_id": ""})
    with reactive.isolate():
        assert closure(home, "_place_words_of")("T1:J") == ""
    assert reports == []
    assert issubclass(NoRecipeChosen, RECIPE_CANNOT_OPEN) and not issubclass(RuntimeError, RECIPE_CANNOT_OPEN)      # MUTATION: NoRecipeChosen as a plain RuntimeError


def test_a_plot_area_of_a_picked_table_shows_a_fault_at_its_output_and_not_a_false_no_plot(tmp_path, monkeypatch, reports):
    """(a): `_pick_holder_ui` catches only the recipe case; a fault of the code leaves the render and shows at that output (the session lives), instead of "No plot for this table"."""
    home = _home(tmp_path, monkeypatch)
    holder = closure(home, "_pick_holder_ui")
    _recipe_fault(home.world, monkeypatch, THE_RECIPE)
    with reactive.isolate():
        assert "No plot for this table" in str(holder("T"))
    _recipe_fault(home.world, monkeypatch, A_FAULT)
    with reactive.isolate(), pytest.raises(ValueError, match="boom"):
        holder("T")
    assert reports == []


# ---- the readers of a table

class _Lazy:
    def __init__(self, error):
        self.error = error

    def collect_schema(self):
        raise self.error


def test_the_columns_of_a_table_that_fails_because_of_its_data_are_not_told_but_a_fault_is(tmp_path, monkeypatch, reports):
    home = _home(tmp_path, monkeypatch)
    shown = closure(home, "_shown_columns")
    assert shown(_Lazy(pl.exceptions.ComputeError("bad data"))) == [("?", "error")]
    assert reports == []
    assert shown(_Lazy(ValueError("boom"))) == [("?", "error")]
    assert len(reports) == 1 and reports[0][0]["location"] == "_shown_columns"


def test_the_audit_view_is_none_for_a_recipe_that_cannot_be_read_and_a_fault_is_told(tmp_path, monkeypatch, reports):
    home = _home(tmp_path, monkeypatch, mode="audit")
    safe = closure(home, "_audit_viewed_safe")
    _recipe_fault(home.world, monkeypatch, THE_RECIPE)
    with reactive.isolate():
        assert safe() is None
    assert reports == []
    clear_data_analysis_recipe_cache()
    _recipe_fault(home.world, monkeypatch, A_FAULT)
    with reactive.isolate():
        assert safe() is None
    assert [r[0]["location"] for r in reports] == ["_audit_viewed_safe"]


# ---- effects and renders of HOME

def test_the_anchor_effect_does_not_end_the_session_and_tells_a_fault(tmp_path, monkeypatch, reports):
    home = _home(tmp_path, monkeypatch)
    effect = home.effects["_sync_anchor_path"]
    for make, told in ((THE_RECIPE, 0), (A_FAULT, 1)):
        reports.clear()
        home.bootloader.get_app_folder.side_effect = lambda key, make=make: (_ for _ in ()).throw(make())
        with reactive.isolate():
            effect()
        assert len(reports) == told, (make, reports)


def test_the_info_panel_says_that_the_info_cannot_be_shown_for_a_fault_and_never_no_info(tmp_path, monkeypatch, reports):
    home = _home(tmp_path, monkeypatch)
    render = home.outputs["data_analysis_recipe_info_ui"]

    class Broken:
        @property
        def raw_config(self):
            raise ValueError("boom")

    good = home.cfg
    with reactive.isolate():
        assert "Tiny" in str(render())
        home.cfg = Broken()
        try:
            assert "No info" in str(render())          # the answer is the same as before (nothing to list)
        finally:
            home.cfg = good      # a real effect of HOME that is still waiting must not read the broken double
    assert len(reports) == 1 and reports[0][0]["location"] == "data_analysis_recipe_info_ui"


def test_the_info_renderer_does_not_read_a_fault_as_no_info(monkeypatch):
    from app.modules import info_view
    monkeypatch.setattr(info_view, "info_lines", lambda info: (_ for _ in ()).throw(ValueError("boom")))
    html = str(info_view.info_view_ui({"a": 1}, empty_text="No info here."))
    assert "No info here." not in html and "cannot be shown" in html and "ValueError: boom" in html


# ---- the other handlers (their readers answer "nothing" and tell a fault)

def test_the_step_bar_tells_a_fault_of_the_graph_and_not_a_recipe_that_cannot_be_opened(monkeypatch, reports):
    from shiny import render
    from app.handlers import step_bar_handlers
    from app.tests.test_session_clicks_once import LiveInput
    found = {}
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    live = LiveInput()
    for name in ("step_kind", "preview_col_selector", "lineage_chosen"):
        live.set(name, None)
    mode, graph_error = reactive.Value(True), {"make": THE_RECIPE}

    def open_graph():
        raise graph_error["make"]()

    def output(fn):
        found[fn.__name__] = fn
        return fn
    step_bar_handlers.define_step_bar_server(
        live, output, SimpleNamespace(), in_audit=lambda: mode.get(), safe_input=lambda i, k, d: d, pending_filters=reactive.Value([]),
        shown_place=lambda: "T3:p", columns_at=lambda p: None, open_graph=open_graph, recipe_raw=lambda: {}, notification_log=reactive.Value([]))
    with reactive.isolate():
        assert "<" not in str(found["step_reach_line_ui"]()).replace("<div></div>", "")
    assert reports == []
    graph_error["make"] = A_FAULT
    with reactive.isolate():
        assert "<" not in str(found["step_reach_line_ui"]()).replace("<div></div>", "")
    assert [r[0]["location"] for r in reports] == ["step_bar._graph"]


def test_the_trial_panel_tells_a_fault_of_the_graph_and_not_a_recipe_that_cannot_be_opened(monkeypatch, reports):
    from app.tests.test_trial_panel_dependencies import _html, _record, _set, _world
    state = {"make": THE_RECIPE}

    def open_graph():
        raise state["make"]()
    w = _world(monkeypatch, open_graph=open_graph)
    _set(w, _record(w))
    assert "spv-trial-panel" in _html(w)
    assert reports == []
    state["make"] = A_FAULT
    assert "spv-trial-panel" in _html(w)
    assert "trial.trial_panel_ui" in [r[0]["location"] for r in reports]


def test_the_trial_effects_that_open_the_graph_keep_the_session_and_tell_a_fault(monkeypatch, reports):
    """`_show` (a click on Show) and `_follow_made_place` (the item shown follows the place a step made) are effects: a fault of the graph must not leave them (that ends the session)."""
    from app.tests.test_trial_panel_dependencies import _world
    effects = {}
    monkeypatch.setattr(reactive, "Effect", lambda fn=None, **k: (effects.setdefault(fn.__name__, fn) and fn) if fn else (lambda f: effects.setdefault(f.__name__, f) and f))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    node, error = {"id": "n1", "place": "T3:p"}, {"make": THE_RECIPE}

    def open_graph():
        raise error["make"]()
    w = _world(monkeypatch, open_graph=open_graph, lineage_calc=lambda: ("lineage", ""), shown_item=reactive.Value(None), committed=lambda: [node])
    w.live.set("trial_show", {"place": "T3:p"})
    follow = closure_of(effects["_follow_made_place"], "_follow")
    for make, told in ((THE_RECIPE, 0), (A_FAULT, 2)):
        error["make"] = make
        reports.clear()
        w.notes.clear()
        with reactive.isolate():
            effects["_show"]()
            follow.set((node, "r"))
            effects["_follow_made_place"]()
        assert len(reports) == told, reports
        assert any("cannot be opened now" in n for n in w.notes) == (told == 0)
    assert [r[0]["location"] for r in reports] == ["trial._show", "trial._follow_made_place"]


def closure_of(fn, name):
    return dict(zip(fn.__code__.co_freevars, (c.cell_contents for c in fn.__closure__)))[name]


def test_the_opening_effect_tells_a_fault_of_the_keys_once_and_not_a_recipe_that_cannot_be_read(monkeypatch):
    from unittest import mock

    from app.handlers import opening_handlers
    from app.modules.recipe_copy import SeveralSessions
    effects, said = {}, []
    monkeypatch.setattr(reactive, "Effect", lambda fn=None, **k: (effects.setdefault(fn.__name__, fn) and fn) if fn else (lambda f: effects.setdefault(f.__name__, f) and f))
    monkeypatch.setattr(opening_handlers, "view_data_status", lambda *a, **k: SimpleNamespace(usable=True))
    bootloader = mock.MagicMock()
    bootloader.available_data_analysis_recipes = ["tiny"]
    bootloader.get_default_data_analysis_recipe.return_value = "tiny"
    error = {"make": lambda: SeveralSessions("several")}

    def view_keys():
        raise error["make"]()
    opening_handlers.define_server(
        mock.MagicMock(), mock.MagicMock(), mock.MagicMock(), bootloader=bootloader, orchestrator=mock.MagicMock(), viz_factory=mock.MagicMock(),
        safe_input=lambda i, k, d: "tiny" if k == "data_analysis_recipe_id" else d, view_keys=view_keys, recipe_gate_version=reactive.Value(0), opening_state=reactive.Value({}),
        notify=lambda text, **k: said.append(text))
    with reactive.isolate():
        effects["_open_recipe"]()
    assert said == []
    error["make"] = A_FAULT
    with reactive.isolate():
        effects["_open_recipe"]()
        effects["_open_recipe"]()
    assert len(said) == 1 and "the recipe was not opened" in said[0] and "ValueError: boom" in said[0]


def test_the_lineage_marks_tell_a_fault_of_the_graph_and_not_a_recipe_that_cannot_be_opened(monkeypatch, reports):
    import asyncio
    from unittest import mock

    from app.handlers import lineage_handlers
    effects, sent = {}, []
    monkeypatch.setattr(reactive, "Effect", lambda fn=None, **k: (effects.setdefault(fn.__name__, fn) and fn) if fn else (lambda f: effects.setdefault(f.__name__, f) and f))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(lineage_handlers.render, "ui", lambda fn=None, **k: fn if fn is not None else (lambda f: f))

    class Session:
        async def send_custom_message(self, name, data):
            sent.append(name)
    state, error = reactive.Value({"audit_pipeline": [{"id": "n1", "place": "T1:T"}]}), {"make": THE_RECIPE}

    def open_graph():
        raise error["make"]()
    lineage_handlers.define_server(mock.MagicMock(), mock.MagicMock(), Session(), active_cfg=lambda: None, in_audit=lambda: True, recipe_plans=lambda: None, home_state=state,
                                   safe_input=lambda i, k, d: d, lineage_calc=lambda: (None, ""), open_graph=open_graph, notification_log=reactive.Value([]))
    with reactive.isolate():
        asyncio.run(effects["_send_marks"]())
    assert reports == [] and "lineage_marks" in sent
    error["make"] = A_FAULT
    with reactive.isolate():
        asyncio.run(effects["_send_marks"]())
    assert [r[0]["location"] for r in reports] == ["lineage._send_marks"]


def test_the_audit_cards_tell_a_fault_of_the_graph_and_the_bin_a_click_that_cannot_be_read(tmp_path, monkeypatch, reports):
    from app.handlers import audit_stack
    from app.tests.test_audit_bin_check import DROP, setup

    home, clicks, _ = setup(ViewWorld(tmp_path), monkeypatch, [DROP])
    reports.clear()
    cards = home.outputs["audit_nodes_tier3"]

    def graph_fault(make):
        def raises():
            raise make()
        home.open_recipe["graph"] = raises
    graph_fault(THE_RECIPE)
    with reactive.isolate():
        cards()
    assert reports == []
    graph_fault(A_FAULT)
    with reactive.isolate():
        cards()
    assert "audit_stack._graph_of_open_recipe" in [r[0]["location"] for r in reports]

    reports.clear()
    name = f"t3_delete_{audit_stack._delete_suffix(DROP)}"
    monkeypatch.setattr(type(clicks), "__getattr__", lambda self, n: (lambda: (_ for _ in ()).throw(ValueError("boom"))) if n == name else (lambda: None))
    with reactive.isolate():
        home.effects["_handle_delete"]()
    assert [r[0]["location"] for r in reports] == ["audit_stack._handle_delete"]


# ---- the structure: a wide catch needs its reason

READER_HANDLERS = ["home_theater.py", "trial_handlers.py", "step_bar_handlers.py", "lineage_handlers.py", "audit_stack.py", "filter_and_audit_handlers.py", "opening_handlers.py",
                   "recipe_gate_handlers.py", "template_notice_handlers.py"]
TELLERS = {"_reader_fault", "_notify", "_notify_session", "_notify_data_changed", "_report_plot_exception", "_report_draw_error", "_report_cmp_error", "_report_issue"}


def _wide(handler):
    if handler.type is None:
        return True
    nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(ast.unparse(n) in ("Exception", "BaseException") for n in nodes)


def _wide_without_reason(path):
    """The wide `except` of the file that neither tells (a `_reader_fault`, a notifier or a report call, or a `raise`) nor carries a comment of its reason (on the `except` line, the line above or inside it)."""
    source = path.read_text()
    lines, found = source.split("\n"), []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.ExceptHandler) and _wide(node)):
            continue
        called = {getattr(c.func, "id", None) or getattr(c.func, "attr", None) for st in node.body for c in ast.walk(st) if isinstance(c, ast.Call)}
        raises = any(isinstance(x, ast.Raise) for st in node.body for x in ast.walk(st))
        commented = any("#" in line for line in lines[max(0, node.lineno - 2):node.end_lineno])
        if not (called & TELLERS or raises or commented):
            found.append(f"{path.name}:{node.lineno}")
    return found


def test_a_wide_catch_in_a_reader_handler_tells_or_says_why():
    """A new `except Exception` in the handlers that read the recipe or a table for HOME must tell the user (`_reader_fault`, a notice) or carry a comment line with its reason."""
    offenders = [o for name in READER_HANDLERS for o in _wide_without_reason(HANDLERS / name)]
    assert offenders == [], offenders


def test_the_structure_test_can_fail(tmp_path):
    bad = tmp_path / "bad_handler.py"
    bad.write_text("def f():\n    try:\n        x()\n    except Exception:\n        return None\n")
    good = tmp_path / "good_handler.py"
    good.write_text("def f():\n    try:\n        x()\n    except Exception as exc:\n        _reader_fault(exc, 'f', 'words')\n        return None\n")
    commented = tmp_path / "commented_handler.py"
    commented.write_text("def f():\n    try:\n        x()\n    except Exception:      # cosmetic fallback, the reason\n        return None\n")
    assert _wide_without_reason(bad) == ["bad_handler.py:4"] and _wide_without_reason(good) == [] and _wide_without_reason(commented) == []


def test_the_teller_is_silent_for_the_expected_case_and_for_shinys_own_signal():
    from shiny.types import SilentException
    got = []
    told = reader_fault.make_reader_fault_teller(lambda entry, message, kind: got.append(message))
    told(CopyError("x"), "w", "m")
    told(SilentException(), "w", "m", ())
    told(pl.exceptions.ComputeError("data"), "w", "m", reader_fault.TOLD_BY_THE_TABLE)
    assert got == []
    told(ValueError("boom"), "w", "the list is empty")
    assert len(got) == 1 and "the list is empty" in got[0]
