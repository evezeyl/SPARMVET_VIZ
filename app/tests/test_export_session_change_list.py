"""Every handler that can change the session tells the Export panel at its start, or is named here with the reason why it need not (D-0050, D-1799).

The Export fields are locked from the message `export_session_changing`, which the server sends for the inputs of `EXPORT_SESSION_CHANGE_INPUTS`. An action that changes the
session and is not in that list lets a value typed during it be lost without a word, or be stored for the session that is left. This file reads the handlers: a reactive effect
that reaches one of the calls of `CHANGES` must wait only for listed inputs (`reactive.event`), or stand in `NOT_ANNOUNCED` with its reason.

What the reading cannot see: a call made through a stored callback (the yes of the question before a Restore, the last test) and a handler that changes the session by a
call that `CHANGES` does not name.

# @deps
# consumes: app/handlers/*.py, app/handlers/export_handlers.py (EXPORT_SESSION_CHANGE_INPUTS), app/handlers/session_handlers.py (CARD_RESTORE_INPUT)
# @end_deps
"""
import ast
import importlib
import re
from functools import lru_cache
from pathlib import Path

from app.handlers.export_handlers import EXPORT_SESSION_CHANGE_INPUTS
from app.handlers.session_handlers import CARD_RESTORE_INPUT

APP = Path(__file__).resolve().parents[1]

# The calls by which a handler moves the view to another session, or may do so: it writes HOME's state, asks every reader to look again, or acts on the stored sessions.
CHANGES = {"data_refresh_trigger.set", "recipe_run_version.set", "home_state.set", "_restore_session", "delete_session", "delete_all_sessions", "choose_new_session",
           "start_new_session", "take_pipeline_data", "set_recipe_run", "import_session_zip"}

# "module.function" of each effect that reaches such a call and is not announced, with the reason. An entry that no effect needs any more fails the test.
NOT_ANNOUNCED = {
    "audit_stack._handle_delete": "removes audit steps and saves them in the same session",
    "audit_stack._queue_measurement": "measures the steps that wait after a removal and saves them in the same session",
    "home_theater._handle_reshuffle": "a seed of the same session",
    "home_theater._handle_unpin": "a seed of the same session",
    "home_theater._plot_slots_follow_recipe": "the view's plot slots; the same session",
    "home_theater._sync_open_plot": "the open plot; the same session",
    "home_theater._sync_session_provenance": "no input of its own starts it: it follows a recipe switch, which the page sees itself, or new data, whose action is listed",
    "home_theater._track_active_home_subtab": "the open tab; the same session",
    "home_theater._track_plot_collapse": "a folded plot; the same session",
    "metadata_update_handlers._apply_steps_again_on_new_metadata": "follows Apply of Data Import, which is listed; the same session",
    "pipeline_data_handlers._take_pipeline_data": "no action of the user starts it: the pipeline's data for a view that holds none",
    "session_handlers._continue_own_copy_restore": "goes on with a Restore that moved the recipe selector: the page locks at the switch",
    "session_handlers._handle_import_cancel": "Cancel writes nothing",
    "session_handlers._handle_session_actions": "a card's Restore button sends CARD_RESTORE_INPUT itself; Delete only asks; a label is a name of the same session",
    "template_notice_handlers._keep_my_copy": "Keep my copy keeps the session",
    "trial_handlers._add": "Confirm and add saves the step in the same session",
}


def _dotted(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return ""


def _reaches_a_change(function, functions: dict, seen: set) -> bool:
    """Whether the function, or a function of its module that it names, makes one of the calls of `CHANGES`."""
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and any(_dotted(node.func) == c or _dotted(node.func).endswith("." + c) for c in CHANGES):
            return True
        if isinstance(node, ast.Name) and node.id in functions and node.id not in seen:
            seen.add(node.id)
            if any(_reaches_a_change(f, functions, seen) for f in functions[node.id]):
                return True
    return False


def _inputs_waited_for(decorator, module: str) -> list:
    """The input ids a `reactive.event(...)` waits for; None where the id cannot be told from the code."""
    ids = []
    for argument in decorator.args:
        text = ast.unparse(argument)
        direct = re.findall(r"\binput\.(\w+)", text)
        by_name = re.findall(r"(?:safe_input\(input, |getattr\(input, |input\[)('?\w+'?)", text)
        if not direct and not by_name:
            ids.append(None)
        ids += direct
        for name in by_name:
            ids.append(name.strip("'") if name.startswith("'") else getattr(importlib.import_module(module), name, None))
    return ids


def _is_effect(decorator: str, functions: dict) -> bool:
    """`reactive.Effect`, `reactive.effect`, `reactive.event(...)` (on an effect or a calc), or a decorator of the module that makes an effect (`_effect_if_on`)."""
    if decorator.startswith(("reactive.Effect", "reactive.effect", "reactive.event(")):
        return True
    return any("reactive.Effect" in ast.unparse(f) or "reactive.effect" in ast.unparse(f) for f in functions.get(decorator, []))


@lru_cache(maxsize=1)
def _effects_that_change_the_session() -> dict:
    """"module.function" -> True when every input it waits for is listed (so the page is told), else False."""
    found = {}
    for path in sorted(APP.rglob("*.py")):
        if "tests" in path.parts or path.name == "export_handlers.py":
            continue
        tree = ast.parse(path.read_text())
        functions: dict = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.setdefault(node.name, []).append(node)
        for function in [f for group in functions.values() for f in group]:
            decorators = [ast.unparse(d) for d in function.decorator_list]
            if not any(_is_effect(d, functions) for d in decorators) or not _reaches_a_change(function, functions, {function.name}):
                continue
            module = ".".join(("app", *path.relative_to(APP).with_suffix("").parts))
            events = [d for d in function.decorator_list if isinstance(d, ast.Call) and _dotted(d.func) == "reactive.event"]
            ids = [i for event in events for i in _inputs_waited_for(event, module)]
            name = f"{path.stem}.{function.name}"
            assert name not in found, f"two effects are named {name}: give one another name"
            found[name] = bool(ids) and all(i in EXPORT_SESSION_CHANGE_INPUTS for i in ids)
    return found


def test_every_handler_that_can_change_the_session_announces_it_or_says_why_not():
    found = _effects_that_change_the_session()
    known = ("session_handlers._continue_from_list", "session_list_handlers._choice", "data_import_handlers._handle_apply")
    assert all(name in found for name in known), "the reading no longer finds the handlers it was written for"
    silent = sorted(name for name, announced in found.items() if not announced and name not in NOT_ANNOUNCED)
    assert not silent, f"these can change the session and do not tell the Export panel; add their input to EXPORT_SESSION_CHANGE_INPUTS or name them here with the reason: {silent}"


def test_no_exception_is_named_that_is_not_needed():
    found = _effects_that_change_the_session()
    unused = sorted(name for name in NOT_ANNOUNCED if found.get(name, True))
    assert not unused, f"not needed any more (gone, renamed, changes no session or is announced): {unused}"


def test_every_input_listed_as_a_change_is_an_input_a_handler_listens_to():
    handlers = "".join(p.read_text() for p in (APP / "handlers").glob("*.py") if p.name != "export_handlers.py")
    by_constant = {"session_list_choice", "example_data_answer"}      # read through CHOICE_ID and ANSWER_ID
    missing = [i for i in EXPORT_SESSION_CHANGE_INPUTS if f"input.{i})" not in handlers and f'"{i}"' not in handlers and i not in by_constant]
    assert not missing, f"no handler listens to {missing}: the list is stale"


def test_the_restores_that_the_reading_cannot_see_are_listed():
    """A card's Restore (buttons made per session) and the yes to the question before a Restore (a stored callback, D-1706)."""
    assert CARD_RESTORE_INPUT in EXPORT_SESSION_CHANGE_INPUTS
    assert "leave_pending_yes" in EXPORT_SESSION_CHANGE_INPUTS
