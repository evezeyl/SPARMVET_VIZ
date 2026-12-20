"""
@deps
provides: test:text_shown_as_plain_formatted_text
consumes: app/shared/safe_markdown.py, app/src/render/pipeline_error_renderers.py, app/modules/gallery_listing.py
@end_deps

Text from a recipe, a data file, a gallery note or an error message is shown as plain formatted text: bold, lists, tables and
links work, HTML is switched off, and no source file calls `ui.markdown` directly.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest
from shiny import ui

from app.modules.gallery_listing import external_links_new_tab
from app.shared.safe_markdown import plain_markdown, plain_markdown_html
from app.src.render.pipeline_error_renderers import render_audit_panel_row, render_blueprint_inline, render_data_import_panel, render_plot_overlay

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = ROOT / "app" / "shared" / "safe_markdown.py"
MARKER = "<b id='mk1'>marker</b>"


def _calls_of_ui_markdown(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    lines = []
    imported = any(
        isinstance(n, ast.ImportFrom) and (n.module or "").startswith("shiny") and any(a.name == "markdown" for a in n.names)
        for n in ast.walk(tree)
    )
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Attribute) and f.attr == "markdown" and isinstance(f.value, ast.Name) and f.value.id in {"ui", "shiny_ui"}:
            lines.append(n.lineno)
        elif imported and isinstance(f, ast.Name) and f.id == "markdown":
            lines.append(n.lineno)
    return lines


def test_no_direct_ui_markdown_outside_the_shared_function():
    hits = []
    for folder in ("app", "libs", "assets/scripts"):
        for p in (ROOT / folder).rglob("*.py"):
            if p == ALLOWED or "/tests/" in p.as_posix() or "/.venv/" in p.as_posix() or "/build/" in p.as_posix():
                continue
            hits += [f"{p.relative_to(ROOT)}:{n}" for n in _calls_of_ui_markdown(p)]
    assert hits == [], f"call plain_markdown (app/shared/safe_markdown.py) instead of ui.markdown: {hits}"


def test_the_walk_can_fail(tmp_path):
    f = tmp_path / "x.py"
    f.write_text("from shiny import ui\nui.markdown('a')\n", encoding="utf-8")
    assert _calls_of_ui_markdown(f) == [2]


def test_html_in_text_is_shown_as_text_not_as_markup():
    out = plain_markdown_html(f"hello {MARKER} <!-- hidden --> <script>x</script>")
    assert "<b" not in out and "<script" not in out and "<!--" not in out
    assert "&lt;b id=" in out


def test_a_block_of_html_is_shown_as_text():
    out = plain_markdown_html("<div onclick='f()'>\nblock\n</div>\n")
    assert "<div" not in out and "&lt;div" in out


def test_formatting_still_works():
    out = plain_markdown_html("**bold** and `code`\n\n- one\n- two\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\nSee https://example.org/x\n\n~~old~~\n")
    for needle in ("<strong>bold</strong>", "<code>code</code>", "<li>one</li>", "<table>", "<td>1</td>", '<a href="https://example.org/x">', "<s>old</s>"):
        assert needle in out, needle


@pytest.mark.parametrize("target", ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "vbscript:x", "data:text/html;base64,AAAA", "file:///etc/passwd"])
def test_a_link_with_a_script_scheme_does_not_become_a_link(target):
    out = plain_markdown_html(f"[click]({target}) and ![pic]({target})")
    assert "<a " not in out and "<img" not in out and "href=" not in out and "src=" not in out


def test_web_mail_and_relative_links_stay_links():
    out = plain_markdown_html("[a](https://example.org) [b](mailto:x@example.org) [c](#part) [d](docs/x.md)")
    assert out.count("<a href=") == 4


def test_the_marker_is_shown_as_text_in_every_error_renderer():
    payload = {"severity": "error", "title": "T", "body_md": f"Column {MARKER} is missing", "evidence_md": f"seen {MARKER}", "fix_md": f"fix {MARKER}", "timestamp": ""}
    for html in (str(f(payload)) for f in (render_audit_panel_row, render_blueprint_inline, render_data_import_panel, render_plot_overlay)):
        assert "<b id=" not in html and "&lt;b id=" in html


def test_a_gallery_note_shown_as_text_keeps_its_links_in_a_new_tab():
    note = f"# Title\n\n{MARKER}\n\nSee [the method](https://example.org/m).\n"
    html = external_links_new_tab(plain_markdown_html(note))
    assert "<b id=" not in html and "&lt;b id=" in html
    assert 'target="_blank"' in html and "<h1>Title</h1>" in html


def test_the_gallery_and_home_handlers_use_the_shared_function():
    gal = (ROOT / "app/handlers/gallery_handlers.py").read_text(encoding="utf-8")
    home = (ROOT / "app/handlers/home_theater.py").read_text(encoding="utf-8")
    assert "plain_markdown_html(f.read())" in gal
    assert "plain_markdown(f\"**Data Assembly Failed**: {e}\")" in home


def test_plain_markdown_returns_markup_for_the_page():
    assert isinstance(plain_markdown("x"), ui.HTML)
