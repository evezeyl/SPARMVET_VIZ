"""The one comparison that closes a download of Dummy data or Anonymise (item 469): every control of the two tools is known, and a change of any setting is seen.

# @deps
# consumes: app/testlab/outdated.py, app/handlers/test_lab_handlers.py (the controls, read from the source)
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
import ast
import re
from pathlib import Path

import pytest

from app.testlab import outdated
from app.testlab.choices import upload_token

HANDLERS = Path(__file__).resolve().parents[1] / "handlers" / "test_lab_handlers.py"
TOOL_PREFIXES = ("tl_dummy_", "tl_anon_")


def _control_id(node: ast.AST) -> str:
    """The id of a control as written: a string, or an f-string whose numbers are read as `{file}` and `{group}` (the names the handlers use: `i` and `k`)."""
    if isinstance(node, ast.Constant):
        return node.value
    assert isinstance(node, ast.JoinedStr), ast.dump(node)
    return "".join(v.value if isinstance(v, ast.Constant) else {"u": "{upload}", "i": "{file}", "k": "{group}"}[v.value.id] for v in node.values)


def _controls() -> set:
    """Every input control the two tools create, read from the handler's source (`ui.input_*` and `ui.download_button` is no input)."""
    found = set()
    for node in ast.walk(ast.parse(HANDLERS.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr.startswith("input_") and node.args:
            name = _control_id(node.args[0])
            if name.startswith(TOOL_PREFIXES):
                found.add(name)
    return found


def test_every_control_of_the_two_tools_is_a_setting_a_run_button_or_view_only():
    listed = {n for names in outdated.SETTINGS.values() for n in names}
    controls = _controls()
    assert controls - listed - set(outdated.RUN_BUTTONS) - set(outdated.VIEW_ONLY) == set(), "a control that nothing watches: a download made before its change stays open"
    assert listed - controls == set(), "a listed setting that is no control"


def test_the_handlers_read_no_control_that_is_not_listed():
    """A value read by the run that is not compared would not close the download."""
    text = HANDLERS.read_text(encoding="utf-8")
    read = {n.replace("{u}", "{upload}").replace("{i}", "{file}").replace("{k}", "{group}") for n in re.findall(r'(?:input\.|_control_value\(f?")(tl_(?:dummy|anon)_[a-z_{}]*[a-z}])', text)}
    listed = {n for names in outdated.SETTINGS.values() for n in names} | set(outdated.RUN_BUTTONS)
    assert read and read <= listed, read - listed


TWO = [{"datapath": "/u/1"}, {"datapath": "/u/2"}]


def _two_names(tool: str) -> list:
    return outdated._names(tool, 2, upload_token(TWO))


def _values(tool: str) -> dict:
    values = {name: "a" for name in _two_names(tool)}
    values[outdated.SETTINGS[tool][0]] = TWO
    return values


@pytest.mark.parametrize("tool, name", [(tool, name) for tool in outdated.SETTINGS for name in _two_names(tool)])
def test_a_change_of_any_setting_of_either_file_is_seen_and_putting_it_back_gives_the_run_again(tool, name):
    values = _values(tool)
    made_from = outdated.snapshot(tool, values.get)
    changed = dict(values)
    changed[name] = [{"datapath": "/u/3"}, {"datapath": "/u/2"}] if name == outdated.SETTINGS[tool][0] else "b"
    assert outdated.snapshot(tool, changed.get) != made_from
    assert outdated.snapshot(tool, values.get) == made_from


def test_a_control_with_nothing_chosen_is_one_thing_however_the_page_says_it():
    empty = {"tl_anon_personal_cols": (), "tl_anon_prefix": "", "tl_anon_file": []}
    assert outdated.snapshot("anonymise", empty.get) == outdated.snapshot("anonymise", {}.get)
    assert outdated.snapshot("dummy", {"tl_dummy_keep_map": False}.get) != outdated.snapshot("dummy", {"tl_dummy_keep_map": True}.get)


def test_the_number_of_files_decides_which_file_controls_are_compared():
    one = [n for n, _ in outdated.snapshot("dummy", {"tl_dummy_files": [{"datapath": "/u/1"}]}.get)]
    u = upload_token([{"datapath": "/u/1"}])
    assert f"tl_dummy_id_{u}_0" in one and f"tl_dummy_id_{u}_1" not in one and f"tl_dummy_g_{u}_0_2" in one
