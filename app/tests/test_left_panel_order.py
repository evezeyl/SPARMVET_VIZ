"""The left panel of every user space: the Alerts come first under the chooser of the workspace (item 335; one test of the shared rule, once for all four user spaces).

What is asserted without a browser: the sidebar file of each user space lists the Alerts as its first panel, and in the page the chooser (`sidebar_nav_ui`) is followed by the panels of the
sidebar file (`sidebar_tools_ui`, which holds the Alerts) and only then by anything a user space mounts of its own (TEST_LAB's menu of tools).

# @deps
# consumes: config/ui/sidebars/*_left.yaml, app/src/ui.py, app/handlers/home_theater.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
LEFT_FILES = {"HOME": "home_standard_left", "GALLERY": "gallery_focus_left", "BLUEPRINT": "blueprint_standard_left", "TEST_LAB": "testlab_standard_left"}


@pytest.mark.parametrize("space", sorted(LEFT_FILES))
def test_the_alerts_are_the_first_panel_of_the_left_sidebar_file(space):
    cfg = yaml.safe_load((ROOT / "config/ui/sidebars" / f"{LEFT_FILES[space]}.yaml").read_text(encoding="utf-8"))
    assert cfg["panels"][0]["type"] == "notification_log"


def test_in_the_page_nothing_comes_between_the_chooser_and_the_alerts_panels():
    from app.src.ui import app_ui
    page = str(app_ui)
    nav, tools, menu = page.find('id="sidebar_nav_ui"'), page.find('id="sidebar_tools_ui"'), page.find('id="tl-menu"')
    assert 0 <= nav < tools, "the chooser, then the panels of the sidebar file"
    if menu >= 0:      # TEST_LAB is mounted only with its flag
        assert tools < menu, "TEST_LAB's menu of tools comes after the Alerts"


def test_the_one_builder_of_the_left_sidebar_puts_the_alerts_before_the_accordion():
    source = (ROOT / "app/handlers/home_theater.py").read_text(encoding="utf-8")
    body = source.split("def _build_left_sidebar", 1)[1].split("if active_sidebar == \"Test Lab\":", 1)[0]
    assert body.index('ui.output_ui("notification_log_panel_ui")') < body.index("ui.accordion(")
