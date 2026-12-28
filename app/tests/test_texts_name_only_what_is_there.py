"""A sentence of the app's code that names "Data Import", the "Session panel", "Blueprint" or "Test Lab" stands behind the switch of that control, offers the other way in the
same sentence, or is in a short list with a reason. The sources are read with `ast`, so that a sentence written anew in a handler is found too.

A sentence is behind a switch when it is the "on" branch of an `if` (or `x if c else y`) whose condition asks the switch of that control (by its name, or by a name the same
function assigns from it), or an argument of `upload_way` (which picks by the switch of each table). An entry of the list names ONE sentence, by its file, its function and a
part of its words; it may say which flag brings the user to it: then every shipped app features file with that flag on must have the control too.
"""
import ast
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]

# control -> (what it is called in a sentence, what a condition that asks its switch names, the flags of which one creates the control)
CONTROLS = {
    "Data Import": (r"Data Import", r"\buploads\b|import_offered|data_ingestion_enabled|metadata_ingestion_enabled|can_replace",
                    ("data_ingestion_enabled", "metadata_ingestion_enabled")),
    "Session panel": (r"[Ss]ession panel", r"sessions_offered|session_management_enabled", ("session_management_enabled",)),
    "Blueprint": (r"Blueprint|BLUEPRINT", r"blueprint_enabled", ("blueprint_enabled",)),
    "Test Lab": (r"Test Lab|TEST_LAB|TEST LAB", r"test_lab_enabled|test_lab_offered", ("test_lab_enabled",)),
}
# words that give the user another way when the control is not there; each form answers for its own control only
OTHER_WAY = {
    "Session panel": r"WHERE_NO_SESSION_PANEL|[Ss]ession panel; where this app has none|no Session panel|an app that has a Session panel",
    "Blueprint": r"(Blueprint|BLUEPRINT),? or (by )?the person who runs this app",
}
# folders of one screen: their sentences are read only where that screen exists
SCREENS = {"app/blueprint/": "blueprint_enabled", "libs/blueprint_arch/": "blueprint_enabled", "app/testlab/": "test_lab_enabled",
           "libs/test_lab/": "test_lab_enabled"}
# ONE sentence: (file, function, a part of its words) -> (flag that brings the user there, or None; why the sentence is right)
LISTED = {
    ("app/handlers/data_import_handlers.py", "_session_words", "This data is a session of its own"): ("metadata_ingestion_enabled", "said after an upload"),
    ("app/handlers/example_data_handlers.py", "_answer", "The example data was not used"): ("data_ingestion_enabled", "the answer 'Replace it' exists only with both uploads"),
    ("app/handlers/home_theater.py", "_tell_steps_set_aside", "are not applied to the data now loaded"): ("t3_sandbox_enabled", "audit steps need the audit, which needs sessions"),
    ("app/handlers/session_handlers.py", "_continue_from_list", "if it keeps failing, delete the session"): ("session_management_enabled", "the list of sessions is shown only with the panel"),
    ("app/handlers/session_handlers.py", "_copy_run_for", "never moved to the template file"): ("session_management_enabled", "Restore is a button of the panel"),
    ("app/handlers/session_handlers.py", "_copy_run_for", "if you do not know where the save comes from"): ("session_management_enabled", "Restore is a button of the panel"),
    ("app/modules/audit_log_use.py", None, "in the Session panel: the new session"): ("t3_sandbox_enabled", "only an audit step writes its line first, and the audit needs sessions"),
    ("app/modules/data_import_session.py", "dialog_lines", "Apply opens it"): ("metadata_ingestion_enabled", "the question of an upload"),
    ("app/modules/data_import_session.py", "dialog_lines", "You can come back to any session"): ("metadata_ingestion_enabled", "the question of an upload"),
    ("app/modules/session_choice.py", None, "of this template cannot be opened"): ("session_management_enabled", "the list of sessions is shown only with the panel"),
    ("app/modules/app_features_validator.py", None, "brings its right panel"): (None, "a start message about the setup, read by who writes it"),
    ("app/modules/app_root.py", "blueprint_folder_inside_home", "is inside HOME"): (None, "a start message that stops the app: the folders of the setup are wrong"),
    ("app/modules/app_root.py", None, "This folder belongs to the SPARMVET-VIZ app"): (None, "the README of the app's folder, about drafts"),
    ("app/modules/renamed_keys.py", "_way_out", "Delete Session in the Session panel"): ("session_management_enabled", "a stored session is read only where the app keeps sessions"),
    ("app/modules/renamed_keys.py", None, "their own API key"): (None, "a start message about an old setup file"),
    ("app/modules/renamed_keys.py", None, "`raw_data` is removed"): (None, "a start message about an old setup file"),
    ("app/modules/renamed_keys.py", None, "it now controls the Blueprint Architect tab"): (None, "a start message about an old setup file"),
    ("app/modules/renamed_keys.py", None, "test_lab_enabled for the Test Lab"): (None, "a start message about an old setup file"),
    ("app/modules/testlab_work.py", "sweep", "working folder"): (None, "a start message about the working folder"),
    ("app/src/bootloader.py", "__init__", "leftover working copies"): (None, "a start message"),
    ("app/modules/sidebar_registry.py", None, "Test Lab decisions"): ("test_lab_enabled", "the title of a panel of TEST_LAB"),
    ("app/modules/sidebar_registry.py", None, "Test Lab Tools"): ("test_lab_enabled", "the title of a panel of TEST_LAB"),
    ("app/modules/frame_widths.py", None, "Blueprint Architect"): (None, "the name of a user space for the frame, not a sentence"),
    ("app/modules/id_warning.py", None, "set check lists these"): (None, "D-1287: kept only where TEST_LAB is offered"),
    ("app/modules/import_switch.py", None, "you can upload a file for"): (None, "`upload_way` picks it only when a table of it can be uploaded here"),
    ("app/modules/session_register.py", None, "uploaded in Data Import"): ("data_ingestion_enabled", "says where a file of the session came from"),
    ("app/shared/file_check.py", None, "converts it to UTF-8: use it"): (None, "TEST_LAB is added only where test_lab_offered (D-1190)"),
    ("app/shared/file_check.py", None, "writes a copy with usual line ends"): (None, "TEST_LAB is added only where test_lab_offered (D-1882)"),
    ("app/shared/file_check.py", None, "Prepare and check files"): (None, "TEST_LAB is added only where test_lab_offered (D-1190)"),
    ("app/shared/file_check.py", "_format_refusal", "does not convert files"): (None, "said by Data Import and TEST_LAB about an upload"),
    ("libs/utils/src/utils/contract_migration.py", "_read_utf8", "is not UTF-8 text"): (None, "a message of a command line script"),
    ("libs/utils/src/utils/data_folders.py", None, "load it with Data Import"): (None, "`refusal_line` chooses it only where this app has Data Import"),
    ("libs/utils/src/utils/engine_boundary.py", None, "completes its ids"): (None, "the list of engine places, read by developers"),
    ("libs/utils/src/utils/engine_boundary.py", None, "runs a plan on one row"): (None, "the list of engine places, read by developers"),
    ("libs/utils/src/utils/engine_boundary.py", None, "for the TEST_LAB tools"): (None, "the list of engine places, read by developers"),
    ("libs/utils/src/utils/engine_boundary.py", None, "writes the Data Import test files"): (None, "the list of engine places, read by developers"),
    ("libs/utils/src/utils/recipe_check.py", None, "exists only inside a session"): (None, "a rule told to who writes a recipe: where such a recipe may not be"),
    ("libs/utils/src/utils/recipe_check.py", "source", "delete source.path"): (None, "advice to who writes a recipe, after the way through the example-data file"),
    ("libs/utils/src/utils/recipe_edit.py", "_restore", "was changed outside"): ("blueprint_enabled", "only BLUEPRINT edits a recipe"),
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


def _condition(test, scope) -> str:
    """The source of a condition, with what the names in it stand for in the same function (`sessions = is_enabled("session_management_enabled")`)."""
    names = {n.id for n in ast.walk(test) if isinstance(n, ast.Name)}
    assigned = [ast.unparse(a.value) for a in ast.walk(scope) if isinstance(a, ast.Assign) and any(getattr(t, "id", None) in names for t in a.targets)]
    return " ".join([ast.unparse(test), *assigned])


def _guarded(node, parents, switch: str) -> bool:
    scope = node
    while scope in parents and not isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        scope = parents[scope]
    child = node
    while child in parents:
        parent = parents[child]
        if isinstance(parent, ast.Call) and switch is CONTROLS["Data Import"][1] and getattr(parent.func, "id", "") == "upload_way":
            return True
        if isinstance(parent, (ast.If, ast.IfExp)) and child is not parent.test:
            test, negated = parent.test, False
            if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
                test, negated = test.operand, True
            branch = parent.orelse if negated else parent.body
            inside = child in branch if isinstance(branch, list) else child is branch
            either = isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or)      # `a or switch` does not say that the switch is on
            if inside and not either and re.search(switch, _condition(test, scope)):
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


def _unexplained(text: str, rel: str, setups: dict, used: dict) -> list[str]:
    faults = []
    for control, function, line, sentence, node, parents in sentences(text, rel):
        _name, switch, flags = CONTROLS[control]
        other = OTHER_WAY.get(control)
        if (other and re.search(other, sentence)) or _guarded(node, parents, switch):
            continue
        words = "".join(c.value for c in ast.walk(node) if isinstance(c, ast.Constant) and isinstance(c.value, str))
        screen = next((flag for folder, flag in SCREENS.items() if rel.startswith(folder)), None)
        key = next((k for k in LISTED if k[:2] == (rel, function) and k[2] in words), None)
        if key:
            used.setdefault(key, set()).add(id(node))
        reached_by = screen or (LISTED[key][0] if key else None)
        if reached_by:
            if all(any(s.get(f) for f in flags) for s in setups.values() if s.get(reached_by)):
                continue
            faults.append(f"{rel}:{line} names {control}, and a setup with {reached_by} on has no {control}: {sentence[:160]}")
        elif not key:
            faults.append(f"{rel}:{line} ({function}) names {control} whatever the setup: {sentence[:200]}")
    return faults


def test_every_sentence_that_names_a_control_is_behind_its_switch_or_listed():
    setups, used, faults = _setups(), {}, []
    for path in _sources():
        rel = path.relative_to(REPO).as_posix()
        faults += _unexplained(path.read_text(encoding="utf-8"), rel, setups, used)
    assert not faults, "\n".join(faults)
    assert not set(LISTED) - set(used), f"listed and not needed any more: {sorted(set(LISTED) - set(used), key=str)}"
    assert not [k for k, nodes in used.items() if len(nodes) > 1], f"an entry names more than one sentence: {[k for k, n in used.items() if len(n) > 1]}"


@pytest.mark.parametrize("source, found", [
    ('def f():\n    return "see the Session panel"\n', 1),
    ('def f(sessions_offered):\n    return "see the Session panel" if sessions_offered else ""\n', 0),
    ('def f(sessions_offered):\n    return "see the Session panel" if not sessions_offered else ""\n', 1),
    ('def f(x):\n    if x:\n        return f"in the Session panel {WHERE_NO_SESSION_PANEL}."\n', 0),
    ('def f(up):\n    return "Upload it in Data Import."\n', 1),
    ('def f(b):\n    sessions = b.is_enabled("session_management_enabled")\n    return "" if not sessions else "see the Session panel"\n', 0),
    ('def f(sessions_offered, x):\n    return "see the Session panel" if x or sessions_offered else ""\n', 1),
    ('def f(t, u):\n    return upload_way(t, u, every="Upload it in Data Import.", none="", some="")\n', 0),
])
def test_the_reading_tells_a_guarded_sentence_from_a_bare_one(source, found):
    assert len(_unexplained(source, "app/modules/x.py", _setups(), {})) == found


@pytest.mark.parametrize("rel, source", [
    ("app/modules/session_choice.py", 'def f():\n    return "Delete it in the Session panel."\n'),
    ("app/modules/data_import_session.py", 'def dialog_lines():\n    return "Upload it again in Data Import."\n'),
    ("app/modules/x.py", 'def f(sessions):\n    if sessions:\n        return "Delete it in the Session panel."\n'),
    ("app/modules/x.py", 'def f():\n    return "Delete it in the Session panel, or ask the person who runs this app."\n'),
])
def test_a_wrong_sentence_is_refused_wherever_it_is_planted(rel, source):
    assert len(_unexplained(source, rel, _setups(), {})) == 1
