"""The window of "Open larger" in the page shell (item 321): the dialog exists once in the page, its script is loaded, the script is our own and loads nothing, and the old pop-up path of the button is gone.

# @deps
# provides: test:recipe_guide_window
# consumes: app/handlers/recipe_guide_handlers.py (guide_window_ui), app/src/ui.py, app/src/www/guide_window.js
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md (the guide of the recipe)
# @end_deps
"""
from __future__ import annotations

import re
from pathlib import Path

from app.handlers import recipe_guide_handlers
from app.src.ui import app_ui

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT / "app" / "src" / "www" / "guide_window.js").read_text(encoding="utf-8")


def test_the_dialog_stands_once_in_the_shell_with_its_slot_and_its_script():
    html = str(app_ui.tagify())
    assert html.count('id="recipe_guide_window"') == 1
    assert 'id="recipe_guide_window_ui"' in html
    assert '"/guide_window.js"' in (ROOT / "app" / "src" / "ui.py").read_text(encoding="utf-8"), "the script is loaded in the head"
    window = str(recipe_guide_handlers.guide_window_ui())
    assert window.startswith("<dialog") and 'aria-labelledby="recipe_guide_window_title"' in window and "spv-guide-win-close" in window


def test_the_script_is_our_own_small_script_with_no_outside_address():
    assert len(SCRIPT.splitlines()) <= 150
    assert not re.search(r"https?://|import\(|\bfetch\(|XMLHttpRequest", SCRIPT), "no address, no request: ADR-071"
    assert "dlg.show()" in SCRIPT and ".showModal(" not in SCRIPT, "non-modal: the page stays usable"


def test_open_larger_no_longer_opens_the_blocking_pop_up():
    source = Path(recipe_guide_handlers.__file__).read_text(encoding="utf-8")
    assert "def _open_larger" not in source and "recipe_guide_larger)" not in source
