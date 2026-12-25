"""A sentence of the app's code that names "Data Import", the "Session panel", "Blueprint" or "Test Lab" stands behind the switch of that control, offers the other way in the
same sentence, or is in a short list with a reason. The sources are read with `ast`, so that a sentence written anew in a handler is found too.

A sentence is behind a switch when it is the "on" branch of an `if` (or `x if c else y`) whose condition names the switch, or an argument of `upload_way` (which picks by the
switch of each table). An entry of the list may say which flag brings the user to the sentence: then every shipped app features file with that flag on must have the control too.
"""
import ast
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]

# control -> (what it is called in a sentence, what a condition that asks its switch names, the flags of which one creates the control)
CONTROLS = {
    "Data Import": (r"Data Import", r"upload|import_offered|data_ingestion_enabled|metadata_ingestion_enabled|can_replace",
                    ("data_ingestion_enabled", "metadata_ingestion_enabled")),
    "Session panel": (r"[Ss]ession panel", r"sessions_offered|session_management_enabled|\bsessions\b", ("session_management_enabled",)),
    "Blueprint": (r"Blueprint|BLUEPRINT", r"blueprint", ("blueprint_enabled",)),
    "Test Lab": (r"Test Lab|TEST_LAB|TEST LAB", r"test_lab", ("test_lab_enabled",)),
}
# words that give the user another way when the control is not there
OTHER_WAY = ("WHERE_NO_SESSION_PANEL", "an app that has a Session panel", "where this app has none", "no Session panel", "person who runs this app")
# folders of one screen: their sentences are read only where that screen exists
SCREENS = {"app/blueprint/": "blueprint_enabled", "libs/blueprint_arch/": "blueprint_enabled", "app/testlab/": "test_lab_enabled",
           "libs/test_lab/": "test_lab_enabled"}
# (file, function) -> (flag that brings the user there, or None; why the sentence is right)
LISTED = {
    ("app/modules/app_features_validator.py", None): (None, "start messages about the setup itself, read by who writes it"),
    ("app/modules/renamed_keys.py", None): (None, "start messages about a setup file with an old key, read by who writes it"),
    ("app/modules/app_root.py", None): (None, "start messages and the README of the app's folder about drafts"),
    ("app/modules/testlab_work.py", None): (None, "a start message about the working folder"),
    ("app/src/bootloader.py", None): (None, "start messages about the setup itself"),
    ("app/modules/sidebar_registry.py", None): (None, "the titles of panels, each created only with its flag"),
    ("app/modules/frame_widths.py", None): (None, "the names of the user spaces for the frame, not shown as a sentence"),
    ("libs/utils/src/utils/engine_boundary.py", None): (None, "the list of engine places, read by developers"),
    ("libs/utils/src/utils/contract_migration.py", None): (None, "a message of a command line script"),
    ("libs/utils/src/utils/recipe_check.py", None): (None, "advice to who writes a recipe, after the way through the example-data file"),
    ("libs/utils/src/utils/recipe_fault.py", None): (None, "the check of a recipe names where its maker runs it"),
    ("libs/utils/src/utils/recipe_edit.py", "_restore"): ("blueprint_enabled", "only BLUEPRINT edits a recipe"),
    ("app/shared/file_check.py", None): (None, "TEST_LAB is added only where test_lab_offered; 'Data Import does not convert' is said by Data Import"),
    ("libs/utils/src/utils/data_folders.py", None): (None, "the sentence with Data Import is chosen only where this app has it (`refusal_line`)"),
    ("app/modules/import_switch.py", None): (None, "the sentence `upload_way` picks only when a table of it can be uploaded here"),
    ("app/modules/id_warning.py", None): (None, "D-1287: kept only where TEST_LAB is offered"),
    ("app/modules/session_register.py", None): ("data_ingestion_enabled", "says where a file of the session came from"),
    ("app/modules/data_import_session.py", None): ("metadata_ingestion_enabled", "said after an upload"),
    ("app/handlers/data_import_handlers.py", "_finish"): ("metadata_ingestion_enabled", "said after an upload"),
    ("app/handlers/example_data_handlers.py", "_answer"): ("data_ingestion_enabled", "the answer 'Replace it' exists only with both uploads"),
    ("app/handlers/session_handlers.py", "_continue_from_list"): ("session_management_enabled", "the list of sessions is shown only with the panel"),
    ("app/handlers/session_handlers.py", "_copy_run_for"): ("session_management_enabled", "Restore is a button of the panel"),
    ("app/modules/session_choice.py", None): ("session_management_enabled", "the list of sessions is shown only with the panel"),
    ("app/handlers/home_theater.py", "_tell_steps_set_aside"): ("t3_sandbox_enabled", "audit steps need the audit, which needs sessions"),
}


class _PlainLoader(yaml.SafeLoader):
    """Reads the flags; the `!include` of the sidebar files is not followed."""


_PlainLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


def _setups() -> dict:
    return {p.stem: yaml.load(p.read_text(encoding="utf-8"), Loader=_PlainLoader)["flags"] for p in sorted((REPO / "config" / "app_features").glob("*.yaml"))}


def _sources():
    for path in sorted([*(REPO / "app").rglob("*.py"), *(REPO / "libs").glob("*/src/**/*.py")]):
        if "tests" not in path.relative_to(REPO).parts:
            yield path


def _guarded(node, parents, switch: str) -> bool:
    child = node
    while child in parents:
        parent = parents[child]
        if isinstance(parent, ast.Call) and switch is CONTROLS["Data Import"][1] and getattr(parent.func, "id", "") == "upload_way":
            return True
        if isinstance(parent, (ast.If, ast.IfExp)) and child is not parent.test:
            negated = isinstance(parent.test, ast.UnaryOp) and isinstance(parent.test.op, ast.Not)
            branch = parent.orelse if negated else parent.body
            inside = child in branch if isinstance(branch, list) else child is branch
            if inside and re.search(switch, ast.unparse(parent.test)):
                return True
        child = parent
    return False


def _function_of(node, parents):
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node.name
    return None


def sentences(text: str, rel: str):
    """`(control, function, line, sentence, node, parents)` for every string of the source that names a control. Docstrings and bare labels are left out."""
    tree = ast.parse(text)
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or isinstance(parents.get(node), ast.Expr):
            continue
        whole = node
        while isinstance(parents.get(whole), ast.JoinedStr):
            whole = parents[whole]
        for control, (name, _switch, _flags) in CONTROLS.items():
            found = re.search(name, node.value)
            if found and node.value.strip() != found.group(0):
                yield control, _function_of(node, parents), node.lineno, ast.unparse(whole), whole, parents


def _unexplained(text: str, rel: str, setups: dict, used: set) -> list[str]:
    faults = []
    for control, function, line, sentence, node, parents in sentences(text, rel):
        _name, switch, flags = CONTROLS[control]
        if any(words in sentence for words in OTHER_WAY) or _guarded(node, parents, switch):
            continue
        screen = next((flag for folder, flag in SCREENS.items() if rel.startswith(folder)), None)
        key = next((k for k in ((rel, function), (rel, None)) if k in LISTED), None)
        if key:
            used.add(key)
        reached_by = screen or (LISTED[key][0] if key else None)
        if reached_by:
            if all(any(s.get(f) for f in flags) for s in setups.values() if s.get(reached_by)):
                continue
            faults.append(f"{rel}:{line} names {control}, and a setup with {reached_by} on has no {control}: {sentence[:160]}")
        elif not key:
            faults.append(f"{rel}:{line} ({function}) names {control} whatever the setup: {sentence[:200]}")
    return faults


def test_every_sentence_that_names_a_control_is_behind_its_switch_or_listed():
    setups, used, faults = _setups(), set(), []
    for path in _sources():
        rel = path.relative_to(REPO).as_posix()
        faults += _unexplained(path.read_text(encoding="utf-8"), rel, setups, used)
    assert not faults, "\n".join(faults)
    assert not set(LISTED) - used, f"listed and not needed any more: {sorted(set(LISTED) - used, key=str)}"


@pytest.mark.parametrize("source, found", [
    ('def f():\n    return "see the Session panel"\n', 1),
    ('def f(sessions_offered):\n    return "see the Session panel" if sessions_offered else ""\n', 0),
    ('def f(sessions_offered):\n    return "see the Session panel" if not sessions_offered else ""\n', 1),
    ('def f(x):\n    if x:\n        return f"in the Session panel {WHERE_NO_SESSION_PANEL}."\n', 0),
    ('def f(up):\n    return "Upload it in Data Import."\n', 1),
    ('def f(t, u):\n    return upload_way(t, u, every="Upload it in Data Import.", none="", some="")\n', 0),
])
def test_the_reading_tells_a_guarded_sentence_from_a_bare_one(source, found):
    assert len(_unexplained(source, "app/modules/x.py", _setups(), set())) == found
