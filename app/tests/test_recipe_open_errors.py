"""A recipe that cannot be opened now never ends the user's session: the readers inside HOME's effects answer "no place", the line that tells the user stays (D-0999, D-1339, ADR-107).

Why: `orchestrator.recipe_file` raises `recipe_copy.CopyError` (`SeveralSessions`: several stored sessions of one recipe on the same data; a damaged or other-version copy; an unreadable
template). An error that leaves a Shiny effect ends the session, so the screen froze and the notice "Several sessions ..." could not be read (found by
`test_several_sessions_notice_browser.py`, 2026-12-20). `app/modules/recipe_open.RECIPE_CANNOT_OPEN` is the one tuple of what "cannot be opened" means.

Three parts:
1. behaviour: the REAL `define_server` with a `recipe_file` that raises each kind: the view key and the effect that clears the exploration filters answer instead of raising;
2. structure: no handler lists the graph or load error by hand (a new list would forget `CopyError` again), and no reactive effect opens the graph or the recipe file outside a `try`
   that names the tuple (or `Exception`, which is told elsewhere, section 3 of the report);
3. the tuple holds what it must.

MUTATION M1: `_place_of_choice` catches only (RecipeGraphError, RecipeLoadError, KeyError): the behaviour tests of SeveralSessions and CopyError fail.
MUTATION M2: an effect calls `open_graph()` with no `try`: the structural test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_open_errors.py -q
"""
import ast
from pathlib import Path

import pytest
from shiny import reactive

from app.modules.recipe_copy import CopyError, SeveralSessions, SessionOtherVersion, TemplateUnreadable
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.tests.home_harness import Home, ViewWorld
from utils.errors import RecipeLoadError
from utils.recipe_graph import RecipeGraphError
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
HANDLERS = Path(__file__).resolve().parents[1] / "handlers"

FAULTS = [
    pytest.param(lambda: SeveralSessions("Several sessions of the recipe tiny on this data are stored."), id="several-sessions"),
    pytest.param(lambda: SessionOtherVersion("made with another version"), id="other-version-copy"),
    pytest.param(lambda: TemplateUnreadable("a missing include"), id="template-unreadable"),
    pytest.param(lambda: CopyError("the copy is damaged"), id="copy-error"),
    pytest.param(lambda: RecipeLoadError("broken yaml"), id="recipe-load-error"),
    pytest.param(lambda: RecipeGraphError([]), id="recipe-graph-error"),
]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _unopenable(world, monkeypatch, make):
    def raises(_recipe_id):
        raise make()
    monkeypatch.setattr(world.orch, "recipe_file", raises)


@pytest.mark.parametrize("make", FAULTS)
@pytest.mark.parametrize("view", ["T1", "T2", "T3"])
def test_view_key_answers_when_the_recipe_cannot_be_opened(tmp_path, monkeypatch, make, view):
    home = Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT, view=view)
    home.filter_handlers(monkeypatch)
    _unopenable(home.world, monkeypatch, make)
    with reactive.isolate():
        key = home.readers["current_view_key"]()
    assert key is not None and key[0] == "tiny"      # a plain value (the recipe, the mode, the choice, no place), never an exception


@pytest.mark.parametrize("make", FAULTS)
def test_the_clearing_effect_survives_a_recipe_that_cannot_be_opened(tmp_path, monkeypatch, make):
    home = Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT, view="T3")
    effect = home.filter_handlers(monkeypatch)["_clear_filters_on_view_change"]
    with reactive.isolate():
        effect()                                   # the first run records the view
    _unopenable(home.world, monkeypatch, make)
    home.set(view="T1")
    with reactive.isolate():
        effect()                                   # must not raise: an error here ends the user's session


def test_a_recipe_that_opens_still_gives_its_place(tmp_path, monkeypatch):
    """The other side: nothing was swallowed that should work (the key of an openable recipe names the place of the choice)."""
    home = Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT, view="T2")
    home.filter_handlers(monkeypatch)
    with reactive.isolate():
        key = home.readers["current_view_key"]()
    assert key is not None and "j_t2" in repr(key)


def test_the_tuple_holds_what_it_must():
    for kind in (SeveralSessions, SessionOtherVersion, TemplateUnreadable, CopyError, RecipeLoadError, RecipeGraphError, KeyError):
        assert issubclass(kind, RECIPE_CANNOT_OPEN), kind
    assert not issubclass(RuntimeError, RECIPE_CANNOT_OPEN)      # a fault of the code is not swallowed
    assert not issubclass(ValueError, RECIPE_CANNOT_OPEN)


# ---- structure ----

def _parents(tree):
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    return parents


def _handler_names(handler):
    if handler.type is None:
        return ["BaseException"]
    nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return [ast.unparse(n) for n in nodes]


OPENERS = {"_open_graph", "open_graph", "recipe_file", "recipe_run"}      # raise when the recipe cannot be opened; `_place_of_choice` and `current_view_key` do not


def _calls_in(statements):
    for statement in statements:
        for node in ast.walk(statement):
            if isinstance(node, ast.Call):
                yield getattr(node.func, "id", None) or getattr(node.func, "attr", None)


def test_no_handler_lists_the_graph_or_load_error_by_hand_around_an_opener():
    """A hand-written tuple around a call that opens the recipe is the fault again: it names the graph and load errors and forgets `CopyError`. The one tuple is
    `RECIPE_CANNOT_OPEN`. (A `try` around `build_graph(raw)` or `lineage_of(raw)` of a recipe already in memory opens nothing and may name `RecipeGraphError`.)"""
    offenders = []
    for path in sorted(HANDLERS.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Try) and (set(_calls_in(node.body)) & OPENERS):
                for handler in node.handlers:
                    names = _handler_names(handler)
                    if any(n in ("RecipeGraphError", "RecipeLoadError") for n in names):
                        offenders.append(f"{path.name}:{handler.lineno} {names}")
    assert offenders == [], offenders


def test_no_reactive_effect_opens_the_recipe_outside_a_try():
    """A function decorated `reactive.Effect` that calls an opener directly must do it inside a `try` whose handler names `RECIPE_CANNOT_OPEN` or `Exception`
    (the latter is told elsewhere: `_sync_session_provenance`, `usable_config`). A new effect that forgets it fails here before a user's session ends."""
    offenders = []
    for path in sorted(HANDLERS.glob("*.py")):
        tree = ast.parse(path.read_text())
        parents = _parents(tree)
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            name = getattr(call.func, "id", None) or getattr(call.func, "attr", None)
            if name not in OPENERS:
                continue
            node, covered, function = call, False, None
            while node in parents:
                up = parents[node]
                if isinstance(up, ast.Try) and node in up.body:
                    for h in up.handlers:
                        if set(_handler_names(h)) & {"RECIPE_CANNOT_OPEN", "Exception", "BaseException"}:
                            covered = True
                if isinstance(up, (ast.FunctionDef, ast.AsyncFunctionDef)) and function is None:
                    function = up
                node = up
            decorators = [ast.unparse(d) for d in function.decorator_list] if function is not None else []
            if any("reactive.Effect" in d or "reactive.effect" in d for d in decorators) and not covered:
                offenders.append(f"{path.name}:{call.lineno} {name}() in {function.name}")
    assert offenders == [], offenders
