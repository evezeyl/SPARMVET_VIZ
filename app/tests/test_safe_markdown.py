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

from app.shared.safe_markdown import external_links_new_tab, without_relative_links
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
    for needle in ("<strong>bold</strong>", "<code>code</code>", "<li>one</li>", "<table>", "<td>1</td>", f'<a href="https://example.org/x"{NEW_TAB}>', "<s>old</s>"):
        assert needle in out, needle


NEW_TAB = ' target="_blank" rel="noopener noreferrer"'       # every web link of a formatted text


@pytest.mark.parametrize("target", ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "vbscript:x", "data:text/html;base64,AAAA", "file:///etc/passwd"])
def test_a_link_with_a_script_scheme_does_not_become_a_link(target):
    out = plain_markdown_html(f"[click]({target}) and ![pic]({target})")
    assert "<a " not in out and "<img" not in out and "href=" not in out and "src=" not in out


@pytest.mark.parametrize("title", ["href=#", "href=//example.org", "see href=mailto:x"])
def test_the_title_of_a_link_does_not_decide_whether_it_is_a_link(title):
    out = plain_markdown_html(f'see [words](docs/x.md "{title}").')
    assert "<a " not in out and "see words." in out


def test_only_the_address_of_a_tag_decides_whatever_its_quotes_and_order():
    assert without_relative_links("<a title='href=#' href='docs/x.md'>w</a>") == "w"
    kept = "<a title='href=docs' href='#part'>w</a>"
    assert without_relative_links(kept) == kept and external_links_new_tab(kept) == kept
    assert external_links_new_tab("<a title='href=//x' href='docs/x.md'>w</a>").count("target=") == 0
    web = external_links_new_tab('<a href="https://example.org" title="a target=b rel=c" target=x>w</a>')
    assert web == '<a href="https://example.org" title="a target=b rel=c" target="_blank" rel="noopener noreferrer">w</a>'


def test_web_mail_and_in_page_links_stay_links_and_a_web_link_opens_in_a_new_tab():
    out = plain_markdown_html("[a](https://example.org) [b](mailto:x@example.org) [c](#part)")
    assert out.count("<a href=") == 3 and out.count('target="_blank"') == 1


@pytest.mark.parametrize("target", ["docs/x.md", "https:example.org", "https:/example.org", "ftp://example.org/f", "/?x", "?x"])
def test_a_link_that_would_leave_the_page_is_shown_as_its_text(target):
    for out in (plain_markdown_html(f"see [words]({target})."), str(plain_markdown(f"see [words]({target})."))):
        assert "<a " not in out and "href" not in out and "see words." in out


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


# A picture in a text is never loaded: one named by a web address is shown as a link (Eve, 2026-12-20, N4).


@pytest.mark.parametrize("address", ["https://example.org/p.png", "http://example.org/p.png", "//example.org/p.png", "HTTPS://example.org/p.png", "HtTp://example.org/p.png"])
def test_a_picture_named_by_a_web_address_is_a_link_not_an_image(address):
    out = plain_markdown_html(f"![the plot]({address})")
    assert "<img" not in out and "src=" not in out
    assert f'<a href="{address}"{NEW_TAB}>the plot</a>' in out


def test_a_picture_with_no_alt_text_shows_its_address_as_the_link_text():
    out = plain_markdown_html("![](https://example.org/p.png)")
    assert f'<a href="https://example.org/p.png"{NEW_TAB}>https://example.org/p.png</a>' in out and "<img" not in out


def test_a_picture_with_a_title_keeps_the_title_on_the_link():
    out = plain_markdown_html('![alt](https://example.org/p.png "the title")')
    assert "<img" not in out and 'href="https://example.org/p.png"' in out and 'title="the title"' in out and ">alt</a>" in out


def test_a_reference_style_picture_is_a_link():
    out = plain_markdown_html("![alt][1]\n\n[1]: https://example.org/p.png\n")
    assert "<img" not in out and f'<a href="https://example.org/p.png"{NEW_TAB}>alt</a>' in out


def test_a_picture_inside_a_link_gives_one_link_to_the_outer_address():
    out = plain_markdown_html("[![alt](https://a.example.org/p.png)](https://b.example.org/page)")
    assert out.count("<a ") == 1 and "<img" not in out
    assert 'href="https://b.example.org/page"' in out and "a.example.org" not in out and ">alt</a>" in out


def test_a_picture_in_a_table_cell_is_a_link():
    out = plain_markdown_html("| h |\n|---|\n| ![c](https://example.org/p.png) |\n")
    assert f'<td><a href="https://example.org/p.png"{NEW_TAB}>c</a></td>' in out and "<img" not in out


def test_a_picture_in_code_stays_code():
    out = plain_markdown_html("`![a](https://example.org/p.png)`\n\n```\n![a](https://example.org/p.png)\n```\n")
    assert "<a " not in out and "<img" not in out and out.count("![a](https://example.org/p.png)") == 2


@pytest.mark.parametrize("address", ["preview.png", "../x/preview.png", "/abs/preview.png", "data:image/png;base64,AAAA"])
def test_a_picture_with_a_local_or_other_address_shows_its_alt_text_only(address):
    out = plain_markdown_html(f"before ![the alt]({address}) after")
    assert "<img" not in out and "<a " not in out and "src=" not in out and "href=" not in out
    assert "before the alt after" in out


@pytest.mark.parametrize("address", ["javascript:alert(1)", "JaVaScRiPt:alert(1)", "vbscript:x", "file:///etc/x.png"])
def test_a_picture_with_a_refused_address_is_no_link_and_no_image(address):
    out = plain_markdown_html(f"![alt]({address})")
    assert "<img" not in out and "<a " not in out and "href=" not in out and "src=" not in out


def test_empty_text_and_text_without_pictures_are_unchanged():
    assert plain_markdown_html("").strip() == ""
    assert plain_markdown_html("plain *text*").strip() == "<p>plain <em>text</em></p>"


def test_a_picture_link_of_a_gallery_note_opens_in_a_new_tab():
    html = external_links_new_tab(plain_markdown_html("![fig](https://example.org/p.png)"))
    assert "<img" not in html
    assert 'href="https://example.org/p.png"' in html and 'target="_blank"' in html and 'rel="noopener noreferrer"' in html
