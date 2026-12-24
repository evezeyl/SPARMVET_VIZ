"""The layout of TEST_LAB (slice TL9b, Eve 2026-12-20): the menu of tools in the frame's left panel, only the open tool in the centre, only the decisions in the right panel.

What is asserted without a browser: the three module UIs and the earlier tools' panels carry the names the other files rely on; the sidebar files list what the layout says (the alerts on the left, the
decisions on the right, no Info placeholder, no list of the five earlier tools); every earlier tool of the menu has the output that the earlier handlers fill; the frame's sidebar file mounts the slot
of the decisions by the page id the screen defines. The behaviour is in `test_testlab_layout_browser.py`.

# @deps
# consumes: app/testlab/screen.py, app/testlab/words.py, app/handlers/test_lab_handlers.py, app/handlers/home_theater.py, app/modules/sidebar_registry.py, config/ui/sidebars/testlab_standard_*.yaml
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
import html
import re
from pathlib import Path

import yaml

from app.modules.sidebar_registry import PANEL_REGISTRY
from app.testlab import screen, words

RIGHT_SLOT = screen.RIGHT_SLOT

ROOT = Path(__file__).resolve().parents[2]


def _html(tag) -> str:
    return html.unescape(str(tag))


def test_the_three_module_uis_carry_the_ids_the_frame_relies_on():
    assert 'id="tl-menu"' in _html(screen.testlab_menu_ui("tl"))
    assert f'id="{RIGHT_SLOT}"' in _html(screen.testlab_right_ui("tl"))
    centre = _html(screen.testlab_ui("tl"))
    assert 'id="tl-files"' in centre and "spv-tl-screen" in centre
    assert 'id="tl-menu"' not in centre and RIGHT_SLOT not in centre, "the centre holds neither the menu nor the decisions"


def test_the_frame_mounts_the_decisions_slot_by_the_id_the_screen_defines():
    source = (ROOT / "app/handlers/home_theater.py").read_text(encoding="utf-8")
    assert f'ui.tags.div(id="{RIGHT_SLOT}", class_="shiny-html-output")' in source


def test_the_sidebar_files_say_what_the_layout_says():
    left = yaml.safe_load((ROOT / "config/ui/sidebars/testlab_standard_left.yaml").read_text(encoding="utf-8"))
    right = yaml.safe_load((ROOT / "config/ui/sidebars/testlab_standard_right.yaml").read_text(encoding="utf-8"))
    assert [p["type"] for p in left["panels"]] == ["notification_log"]
    assert [p["type"] for p in right["panels"]] == ["test_lab_decisions"]
    assert PANEL_REGISTRY["test_lab_decisions"]["gate_flag"] == "test_lab_enabled"
    assert "test_lab_right_info" not in PANEL_REGISTRY and "test_lab_info" not in PANEL_REGISTRY


def test_every_tool_of_the_menu_has_its_output_and_the_keys_are_distinct():
    handlers = (ROOT / "app/handlers/test_lab_handlers.py").read_text(encoding="utf-8")
    keys = [t[0] for t in words.EARLIER_TOOLS] + [words.TOOL_PREPARE]
    assert len(set(keys)) == len(keys)
    for key, name, note, output_id in words.EARLIER_TOOLS:
        assert re.search(rf"def {output_id}\(", handlers), f"{name}: no handler fills {output_id}"
        assert name and note


def test_each_earlier_tool_is_one_conditional_panel_on_the_menu_choice():
    panels = screen.earlier_tools_ui()
    assert len(panels) == len(words.EARLIER_TOOLS)
    for panel, (key, name, _note, output_id) in zip(panels, words.EARLIER_TOOLS):
        text = _html(panel)
        assert f"input['tl-tool'] == '{key}'" in text and name in text and f'id="{output_id}"' in text


def test_nothing_of_the_old_list_is_left_in_the_frame_code():
    source = (ROOT / "app/handlers/home_theater.py").read_text(encoding="utf-8")
    assert "test_lab_right_info" not in source and "render_ui()" not in source


def test_the_bulk_line_names_the_kind_and_how_many_items_share_it(tmp_path):
    """Answer 289.5: the words "Apply to every item of this kind" stay, and the line says which kind and how many."""
    from app.testlab.model import PrepareModel
    m = PrepareModel(tmp_path / "s", clock=lambda: "2026-01-01T00:00:00")
    m.add("a.tsv", b"id\tv\nS001\t1\nT001\t2\nU001\t3\nS002\t4\n")
    m.add("b.tsv", b"id\tw\ns001\t1\nt001\t2\nu001\t3\nS002\t4\n")
    for f in m.files:
        m.use_proposal(f.name)
    m.read_files()
    m.set_id("a.tsv", "id")
    m.set_id("b.tsv", "id")
    m.check()
    view = next(m.item_view(i.id) for i in m.run.open_items() if m.item_view(i.id).bulk)
    assert view.bulk.title == view.title and view.bulk.title and view.bulk.count == 3
    line = words.bulk_summary(view.bulk.title, view.bulk.count)
    assert line.startswith(words.BULK_TITLE) and view.bulk.title in line and "3 items" in line
    assert words.bulk_summary("Only capitals differ", 7) != words.bulk_summary("Only capitals differ", 3)
    m.close()


def _banner_lines(tag) -> tuple:
    """(the title line, the grey line) of a banner, as text: the two rows the shared form draws."""
    text = _html(tag)
    title = re.search(r'<div class="spv-tl-row spv-tl-titleline">(.*?)</div>', text, re.S)
    grey = re.search(r'<div class="spv-tl-row spv-tl-greyline">(.*?)</div>', text, re.S)
    assert title and grey, "a banner has a title line and a grey line"
    assert title.start() < grey.start(), "the title line comes first"
    return re.sub(r"<[^>]+>", " ", title.group(1)).split(), re.sub(r"<[^>]+>", " ", grey.group(1)).strip()


def test_the_banner_of_every_tool_is_test_lab_alone_then_one_grey_line():
    """Items 343, 347 and 385: line 1 is "TEST LAB" with nothing beside it, line 2 is the grey line that names the tool, for ALL tools (one shared form, `tool_banner`)."""
    banner = screen.tool_banner("a grey sentence", below=("x",))
    assert _banner_lines(banner) == (["TEST", "LAB"], "a grey sentence")
    assert len(re.findall(r"<span", re.search(r'spv-tl-titleline">(.*?)</div>', _html(banner), re.S).group(1))) == 1, "nothing beside the title"
    for panel, (key, name, note, _out) in zip(screen.earlier_tools_ui(), words.EARLIER_TOOLS):
        title, grey = _banner_lines(panel)
        assert title == ["TEST", "LAB"], name
        assert _html(panel).index("spv-tl-bar") < _html(panel).index("spv-tl-centre"), "the banner is its own card above the work, as in Prepare and check files"
        assert html.unescape(grey) == f"{name}: {note[0].lower()}{note[1:]}", name
    assert words.PREPARE_LINE == "Prepare and check files for HOME"
    source = (ROOT / "app/testlab/screen.py").read_text(encoding="utf-8")
    assert "return tool_banner(words.PREPARE_LINE, below=" in source, "Prepare and check files uses the same form"


def test_the_help_page_describes_only_tools_that_are_in_the_menu():
    """Item 385 (1): a tool removed from the lab must leave the help too. Every section of the help page is a tool of the menu, except "Access"."""
    text = (ROOT / "app/src/help/test_lab.md").read_text(encoding="utf-8")
    described = set(re.findall(r"^### (.+)$", text, re.M)) - {"Access"}
    assert described == {words.ENTRY, *(name for _key, name, _note, _out in words.EARLIER_TOOLS)}
