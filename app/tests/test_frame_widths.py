"""The named widths of the app frame and the rule for the right panel, without a browser (D-0375, D-0384, D-0385, D-0386).

# @deps
# consumes: app/modules/frame_widths.py, app/src/www/panel_widths.js
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_frame_widths.py -q
"""
import subprocess
import sys
from pathlib import Path

import pytest

from app.modules import frame_widths as fw
from app.tests.subprocess_env import app_env

ROOT = Path(__file__).resolve().parents[2]

WINDOWS = (1100, 1280, 1366, 1600, 1920)


def test_floors_are_below_ceilings_and_shares_are_sane():
    for panel in (fw.LEFT, fw.RIGHT):
        assert 0 < panel.floor < panel.ceiling
        assert 0 < panel.share < fw.MAIN_MIN_SHARE
    assert fw.STORED_SHARE_MIN < fw.STORED_SHARE_MAX <= fw.MAIN_MIN_SHARE


@pytest.mark.parametrize("window", WINDOWS)
def test_default_widths_leave_the_main_panel_about_two_thirds(window):
    both = fw.default_px(fw.LEFT, window) + fw.default_px(fw.RIGHT, window)
    main = 1 - both / window
    assert main >= fw.MAIN_MIN_SHARE, f"main panel under half at {window} px"
    assert main >= 0.65, f"main panel {main:.2f} at {window} px: about two thirds was decided (D-0375)"


def test_css_width_is_a_clamp_of_the_named_values():
    assert fw.css_width(fw.LEFT) == f"clamp({fw.LEFT.floor}px, {fw.LEFT.share * 100:g}vw, {fw.LEFT.ceiling}px)"
    # the same numbers the CSS clamp gives, computed in Python
    assert fw.default_px(fw.LEFT, 100) == fw.LEFT.floor
    assert fw.default_px(fw.LEFT, 100_000) == fw.LEFT.ceiling


def test_the_page_receives_every_number_as_data_attributes():
    attrs = fw.data_attributes()
    for side, panel in fw.PANELS.items():
        assert float(attrs[f"data-{side}-share"]) == panel.share
        assert int(attrs[f"data-{side}-floor"]) == panel.floor
        assert int(attrs[f"data-{side}-ceiling"]) == panel.ceiling
    assert float(attrs["data-main-min-share"]) == fw.MAIN_MIN_SHARE


def test_the_script_holds_no_copy_of_the_numbers():
    """The script reads the named values from the page: none of them is written in it (D-0386: one place)."""
    text = (Path(__file__).resolve().parents[1] / "src" / "www" / "panel_widths.js").read_text(encoding="utf-8")
    for number in (str(fw.LEFT.floor), str(fw.RIGHT.floor), str(fw.LEFT.ceiling), "0.17", "0.15"):
        assert number not in text, number
    assert "localStorage" in text and "try" in text


@pytest.mark.parametrize("space,mode,audit,expected", [
    ("Home", "exploration", True, False),     # closed in Exploration (D-0375)
    ("Home", "audit", True, True),            # open in Audit mode
    ("Home", "audit", False, False),          # no audit in the app features: the mode is always Exploration
    ("Home", "exploration", False, False),
    ("Wrangle Studio", "exploration", True, True),   # the other user spaces keep it open (D-0381)
    ("Gallery", "exploration", True, True),
    ("Test Lab", "exploration", False, True),
    ("Gallery", "audit", True, True),         # the HOME mode does not matter elsewhere
])
def test_right_panel_open(space, mode, audit, expected):
    assert fw.right_panel_open(space, mode, audit) is expected


def test_leaving_audit_mode_closes_the_panel_again():
    assert fw.right_panel_open("Home", "audit", True) is True
    assert fw.right_panel_open("Home", "exploration", True) is False


def test_the_guide_of_the_recipe_keeps_the_panel_open_in_both_modes():
    assert fw.right_panel_open("Home", "exploration", True, guide_open=True) is True
    assert fw.right_panel_open("Home", "exploration", False, guide_open=True) is True      # a setup without the audit
    assert fw.right_panel_open("Home", "audit", True, guide_open=True) is True
    assert fw.GUIDE_MODAL_SIZE in ("s", "m", "l", "xl")


def test_help_modal_size_is_one_shiny_accepts():
    import re
    from shiny import ui
    annotation = str(ui.modal.__annotations__["size"])
    allowed = re.findall(r"'(\w+)'", annotation)
    assert allowed, annotation
    assert fw.HELP_MODAL_SIZE in allowed
    assert "lg" not in allowed


def test_every_space_has_a_label_and_the_navigation_and_help_use_it():
    assert set(fw.SPACE_LABELS) == {fw.HOME, fw.BLUEPRINT, fw.GALLERY, fw.TEST_LAB}
    assert "Wrangle Studio" not in fw.SPACE_LABELS.values()
    src = Path("app/handlers/home_theater.py").read_text(encoding="utf-8")
    assert "frame_widths.SPACE_LABELS[frame_widths.BLUEPRINT]" in src
    assert 'title=f"{frame_widths.SPACE_LABELS.get(ws, ws)} — Help"' in src
    assert "frame_widths.HELP_MODAL_SIZE" in src and 'size="lg"' not in src


def test_both_side_panels_are_asides_in_the_page():
    """`panel_widths.js` finds the panel of a drag as `aside.sidebar`, and a screen reader lists the two panels as landmarks. Since Shiny 1.9 `ui.sidebar()` makes a plain `div`
    unless it is given `role="complementary"` with a name (a fresh process: the page is built at import time from the app features)."""
    probe = "import re\nfrom app.src.ui import app_ui\nfor t in re.findall(r'<\\w+[^>]*\\bid=\"(?:nav_sidebar|audit_sidebar)\"[^>]*>', str(app_ui)):\n    print(t)\n"
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, cwd=ROOT, timeout=300, env=app_env(SPARMVET_APP_FEATURES="qa"))
    assert done.returncode == 0, done.stderr[-2000:]
    tags = [line for line in done.stdout.splitlines() if line.startswith("<")]
    assert len(tags) == 2, done.stdout[-2000:]
    for tag in tags:
        assert tag.startswith("<aside ") and 'class="sidebar' in tag and "aria-label=" in tag, tag
