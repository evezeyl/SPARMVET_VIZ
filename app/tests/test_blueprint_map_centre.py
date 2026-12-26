"""BP-MAP-CENTRE (D-1383, D-1385, D-1386): where the map is, where the problems go, where the shared map script lives. Headless.

The map is a foldable block of the CENTRAL panel above the tabs, the recipe tree stays in the left panel (design 8.1); BLUEPRINT's own left sidebar is its own Alerts panel (D-1412) and nothing
else; the script that draws the map is in a shared folder of `app/src/www/` and every page that needs it points there.

# @deps
# consumes: app/blueprint/screen.py, app/src/ui.py, config/ui/sidebars/blueprint_standard_left.yaml, app/src/www/lineage_view.js
# doc: .claude/design/spaces/BLUEPRINT.md (section 8.1)
# @end_deps
"""
import re
from pathlib import Path

import yaml

from app.blueprint.screen import blueprint_ui

REPO = Path(__file__).resolve().parents[2]
SHARED = REPO / "app" / "src" / "www" / "lineage_view.js"


def _split(html: str):
    left = html.index('class="spv-bp-left"')
    centre = html.index('class="spv-bp-centre"')
    right = html.index('class="spv-bp-right"')
    return html[left:centre], html[centre:right]


def test_the_map_is_in_the_central_panel_above_the_tabs_and_the_tree_is_left():
    left, centre = _split(str(blueprint_ui("bp")))
    assert "spv-bp-map" not in left and "map_view_ui" not in left and "map_menu" not in left
    assert "bp-tree_view" in left
    assert "spv-bp-map" in centre
    assert centre.index("spv-bp-map") < centre.index("nav-tabs")            # a block above the work tabs
    assert "<details" in centre[centre.index("spv-bp-map") - 40:centre.index("spv-bp-map") + 40]     # foldable
    assert "bp-map_menu" in centre and centre.index("bp-map_view_ui") < centre.index("bp-map_menu")    # the action bar stays under the map


def test_the_left_sidebar_of_blueprint_is_the_alerts_panel_only():
    cfg = yaml.safe_load((REPO / "config" / "ui" / "sidebars" / "blueprint_standard_left.yaml").read_text(encoding="utf-8"))
    assert [p["type"] for p in cfg["panels"]] == ["notification_log"]       # the Alerts panel (D-1383, D-1412), no new panel


def test_the_home_theater_builds_the_blueprint_left_sidebar_from_the_registry():
    text = (REPO / "app" / "handlers" / "home_theater.py").read_text(encoding="utf-8")
    assert ('if active_sidebar == frame_widths.BLUEPRINT:\n            return panel_of_space(frame_widths.BLUEPRINT, '
            '_build_left_sidebar("blueprint", open_panels=[]))') in text


def test_the_map_script_is_in_www_and_every_page_points_there():
    """D-1396: the shared map script lives directly in app/src/www/, not in a shared folder."""
    assert SHARED.is_file() and SHARED.stat().st_size > 1000
    assert not (REPO / "app" / "src" / "www" / "shared").exists(), "the old folder must be gone (no copy)"
    assert '_versioned("/lineage_view.js")' in (REPO / "app" / "src" / "ui.py").read_text(encoding="utf-8")
    for name in ("blueprint_map_app.py", "blueprint_screen_app.py"):
        assert '"www" / "lineage_view.js"' in (REPO / "app" / "tests" / name).read_text(encoding="utf-8")


def test_no_file_still_names_the_old_place_of_the_script():
    old = re.compile(r"www/shared/lineage_view\.js|/shared/lineage_view\.js|\"www\" / \"shared\"")
    hits = []
    for root in ("app", "libs", "config", "assets", "docs/deployment", ".claude/rules", ".claude/design/spaces", ".claude/design/uml_model_plan.md"):
        base = REPO / root
        files = [base] if base.is_file() else [f for f in base.rglob("*") if f.is_file() and f.suffix in (".py", ".js", ".css", ".md", ".qmd", ".toml", ".yaml")]
        for f in files:
            if "__pycache__" in f.parts or f.name == Path(__file__).name:
                continue
            if old.search(f.read_text(encoding="utf-8", errors="ignore")):
                hits.append(str(f.relative_to(REPO)))
    assert hits == []


def test_blueprint_has_no_problems_tab_and_no_problems_output():
    """D-1394: the problems of the check are in BLUEPRINT's Alerts panel only (D-1412)."""
    from app.blueprint.screen import blueprint_ui
    html = str(blueprint_ui("bp"))
    assert 'data-value="Problems"' not in html and "problems_view" not in html
