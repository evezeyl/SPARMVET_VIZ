"""Whether the files of a run of Dummy data or Anonymise still belong to what is on the screen (item 469). Pure: no Shiny.

Decided: after ANY change of a setting or a file the download is closed until the next run. A download is always made from the settings on the screen, so nobody passes on a file
made with other settings. The one comparison of both tools is here: `snapshot` of the settings when the run was made against `snapshot` now. A new control of one of the two
tools is added to `SETTINGS` (or, when it changes only the view, to `VIEW_ONLY`); a test fails when a control is in neither.

# @deps
# provides: function:snapshot, constant:SETTINGS, constant:RUN_BUTTONS, constant:VIEW_ONLY
# consumes: app/testlab/choices.py (GROUP_SLOTS, upload_token)
# consumed_by: app/handlers/test_lab_handlers.py, app/tests/test_testlab_outdated.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
from __future__ import annotations

from typing import Any, Callable

from app.testlab.choices import GROUP_SLOTS, upload_token

# The controls the result of a run depends on. `{upload}` is the mark of the upload the control was drawn for (`choices.upload_token`), `{file}` is the number of an uploaded file, `{group}` the number of a group of linked columns. The file box comes first.
SETTINGS = {
    "dummy": ("tl_dummy_files", "tl_dummy_ids_from", "tl_dummy_seed", "tl_dummy_prefix", "tl_dummy_keep_map",
              "tl_dummy_id_{upload}_{file}", "tl_dummy_inv_{upload}_{file}", "tl_dummy_lines_{upload}_{file}", "tl_dummy_g_{upload}_{file}_{group}"),
    "anonymise": ("tl_anon_file", "tl_anon_id_column_{upload}", "tl_anon_personal_cols_{upload}", "tl_anon_pattern", "tl_anon_prefix", "tl_anon_custom_fmt"),
}
RUN_BUTTONS = ("tl_dummy_generate", "tl_anon_run")
VIEW_ONLY = ()      # inputs that change only what is shown. The two tools have none today: their folds and the preview table are not controls of this kind.


def _names(tool: str, files: int, upload: str = "") -> list:
    out = []
    for name in SETTINGS[tool]:
        if "{file}" not in name:
            out.append(name.format(upload=upload))
            continue
        for i in range(files):
            groups = range(GROUP_SLOTS) if "{group}" in name else (0,)
            out.extend(name.format(upload=upload, file=i, group=k) for k in groups)
    return out


def _value(value: Any) -> Any:
    """One form for a value, so that the comparison sees what the person chose: an uploaded file is its server copy (every upload gets a new one), an empty choice is one thing."""
    if isinstance(value, (list, tuple)):
        return tuple(v["datapath"] if isinstance(v, dict) else v for v in value) or None
    return None if value == "" else value


def snapshot(tool: str, read: Callable[[str], Any]) -> tuple:
    """Every setting of `tool` with its value now. `read(name)` gives the value of a control by its id, or None when it has none."""
    files = read(SETTINGS[tool][0]) or ()
    return tuple((name, _value(read(name))) for name in _names(tool, len(files), upload_token(files)))
