"""A dialog must take a click as soon as it is seen: Bootstrap ignores a hide while a dialog fades in, so no dialog of the app fades (DIALOG-CLICK-LOST)."""
from __future__ import annotations

import ast
from pathlib import Path

from shiny import ui

from app.shared import dialogs

APP = Path(__file__).resolve().parents[1]


def _calls_of_shiny_modal() -> list:
    found = []
    for path in sorted(APP.rglob("*.py")):
        relative = path.relative_to(APP)
        if relative.parts[0] == "tests" or relative.as_posix() == "shared/dialogs.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute) and node.attr == "modal" and isinstance(node.value, ast.Name) and node.value.id == "ui":
                found.append(f"{relative.as_posix()}:{node.lineno}")
            if isinstance(node, ast.ImportFrom) and node.module == "shiny.ui" and any(a.name == "modal" for a in node.names):
                found.append(f"{relative.as_posix()}:{node.lineno}")
    return found


def test_every_dialog_of_the_app_is_made_by_the_one_function():
    assert _calls_of_shiny_modal() == []


def test_the_dialog_does_not_fade():
    shown = str(dialogs.modal("words", title="title", footer=ui.modal_button("Close")))
    assert 'class="modal"' in shown and "fade" not in shown and "words" in shown
    assert "fade" in str(ui.modal("words"))      # the control: shiny's own dialog fades unless it is told not to
