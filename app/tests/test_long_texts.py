"""A long formatted text is drawn quickly, and a guide is drawn once for a text."""
from __future__ import annotations

from app.shared import guide_page, safe_markdown

BARE = "see https://example.org/page now"


def _long(unit: str) -> str:
    return unit * (safe_markdown.SEARCHED_PARAGRAPH // len(unit) + 1)


def test_a_bare_address_is_a_link_in_an_ordinary_paragraph():
    assert '<a href="https://example.org/page">' in safe_markdown.plain_markdown_html(BARE)


def test_a_long_paragraph_is_drawn_without_the_search_for_bare_addresses_and_written_links_stay_links():
    text = _long("word ") + BARE + " [written](https://example.org/w) <https://example.org/a>"
    html = safe_markdown.plain_markdown_html(text)
    assert 'href="https://example.org/page"' not in html and "https://example.org/page" in html
    assert 'href="https://example.org/w"' in html and 'href="https://example.org/a"' in html


def test_a_short_paragraph_beside_a_long_one_is_searched():
    html = safe_markdown.plain_markdown_html(_long("word ") + "\n\n" + BARE)
    assert '<a href="https://example.org/page">' in html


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
