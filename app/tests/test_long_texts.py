"""A long formatted text is drawn quickly, and a guide is drawn once for a text; a very long contact is not searched."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
import yaml

from app.blueprint import helper_contact
from app.blueprint.helper_tab import unread_sentence
from app.shared import guide_page, safe_markdown

BARE = "see https://example.org/page now"


def _long(unit: str) -> str:
    return unit * (safe_markdown.SEARCHED_PARAGRAPH // len(unit) + 1)


def test_a_bare_address_is_a_link_in_an_ordinary_paragraph():
    assert '<a href="https://example.org/page" ' in safe_markdown.plain_markdown_html(BARE)


def test_a_long_paragraph_is_drawn_without_the_search_for_bare_addresses_and_written_links_stay_links():
    text = _long("word ") + BARE + " [written](https://example.org/w) <https://example.org/a>"
    html = safe_markdown.plain_markdown_html(text)
    assert 'href="https://example.org/page"' not in html and "https://example.org/page" in html
    assert 'href="https://example.org/w"' in html and 'href="https://example.org/a"' in html


def test_a_short_paragraph_beside_a_long_one_is_searched():
    html = safe_markdown.plain_markdown_html(_long("word ") + "\n\n" + BARE)
    assert '<a href="https://example.org/page" ' in html


def test_the_search_is_not_run_on_a_long_paragraph(monkeypatch):
    """Counted, not timed: the search takes a time that grows with the square of the length of what it is given."""
    from linkify_it import LinkifyIt

    asked = []
    for name in ("test", "match", "match_at_start", "pretest"):
        real = getattr(LinkifyIt, name)

        def counted(self, text, _real=real):
            asked.append(len(text))
            return _real(self, text)

        monkeypatch.setattr(LinkifyIt, name, counted)
    safe_markdown.plain_markdown_html(_long("(https://x.test/") + "\n\nshort https://example.org/s")
    assert asked and max(asked) <= safe_markdown.SEARCHED_PARAGRAPH


def test_a_guide_is_drawn_once_for_a_text(monkeypatch):
    calls = []
    real = guide_page.plain_markdown_html
    monkeypatch.setattr(guide_page, "plain_markdown_html", lambda text, **kw: calls.append(text) or real(text, **kw))
    guide_page.guide_text_html.cache_clear()
    newer = guide_page.NewerGuide("note", text="the other text")
    view = guide_page.GuideView("r", "r_readme.md", text="the text of the guide", newer=newer)
    for _ in range(3):
        guide_page.guide_page_ui(view)
    assert sorted(calls) == ["the other text", "the text of the guide"]
    guide_page.guide_text_html.cache_clear()


def test_a_very_long_contact_is_not_searched_and_not_sent_and_the_person_is_told(tmp_path, monkeypatch):
    searched = []
    real = helper_contact._ADDRESS

    class Watched:
        def findall(self, text):
            searched.append(len(text))
            return real.findall(text)

    monkeypatch.setattr(helper_contact, "_ADDRESS", Watched())
    long = "a" * helper_contact.MAX_SEARCHED + "@example.test"
    recipe = tmp_path / "r.yaml"
    recipe.write_text(f"info:\n  contact:\n    - {long}\n    - Short Person\n", encoding="utf-8")
    safe = helper_contact.redact(recipe)
    assert safe.too_long and "example.test" not in safe.texts[recipe] and safe.values == ("Short Person",)
    assert searched == [len("Short Person")]
    told = unread_sentence(SimpleNamespace(recipe_folder=tmp_path, recipe_file=recipe))
    assert f"longer than {helper_contact.MAX_SEARCHED} characters" in told

    recipe.write_text("info:\n  contact: Short Person\n", encoding="utf-8")
    assert not helper_contact.redact(recipe).too_long
    assert unread_sentence(SimpleNamespace(recipe_folder=tmp_path, recipe_file=recipe)) == ""


@pytest.mark.parametrize("line_end", ["\n", "\x85", "\u2028", "\u2029"], ids=["newline", "next_line", "line_separator", "paragraph_separator"])
def test_the_lines_of_a_contact_taken_out_stay_whatever_character_ends_them(tmp_path, line_end):
    """YAML counts each of these as the end of a line, so the line number of a problem after the contact must stay."""
    recipe = tmp_path / "r.yaml"
    recipe.write_text(f'info:\n  contact: "Kari Nordmann{line_end}{line_end}second line"\nx_after: 1\n', encoding="utf-8")
    sent = helper_contact.redact(recipe).texts[recipe]
    assert "Kari" not in sent and "second line" not in sent
    assert yaml.compose(sent).value[-1][0].start_mark.line == yaml.compose(recipe.read_text(encoding="utf-8")).value[-1][0].start_mark.line
