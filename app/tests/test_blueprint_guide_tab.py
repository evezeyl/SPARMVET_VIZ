"""BLUEPRINT's tab "Guide" on a real draft session (item 634): the page HOME shows, the file name, the sentence framed where the list says it, and the list and the tab agreeing after an edit.

# @deps
# consumes: app/blueprint/guide_tab.py, app/blueprint/used_lists.py, app/shared/guide_page.py, app/shared/safe_markdown.py, app/tests/test_blueprint_used_lists.py (the draft of the demo recipe)
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
import html
import re

from app.blueprint import guide_tab, used_lists, words
from app.shared.guide_page import NO_GUIDE, WHY_A_GUIDE
from app.shared.safe_markdown import plain_markdown_html
from app.tests.test_blueprint_used_lists import _raise_limit, model  # noqa: F401 - `model` is a fixture
from utils.recipe_guide import find_guide, guide_name

HERE = "spv-guide-here"


def _text(model, key=""):
    content, framed = guide_tab.guide_tab_ui(model, key)
    return str(content), framed


def _framed(markup):
    """The markup of the framed part (from its opening tag to the end of that element)."""
    found = re.search(rf'<(\w+)[^>]*class="[^"]*{HERE}[^"]*"[^>]*>.*?</\1>', markup, re.DOTALL)
    return found.group(0) if found else ""


def test_the_tab_says_the_file_name_and_shows_the_guide_without_a_path(model):
    markup, framed = _text(model)
    name = guide_name(model.session.recipe_id)
    assert not framed and HERE not in markup and name in markup
    assert html.escape(words.GUIDE_HOW.format(name=name), quote=False) in markup and words.GUIDE_COPY in markup
    assert str(model.session.folder) not in markup and words.GUIDE_AS_HOME in markup


def test_a_sentence_of_the_list_is_framed_and_its_word_marked(model):
    _raise_limit(model)
    said = [t for t in used_lists.old_texts(model).texts if t.in_guide]
    assert said
    for text in said:
        markup, framed = _text(model, text.key)
        assert framed and markup.count(HERE) == 1, text.sentence
        assert "<mark>90" in _framed(markup), _framed(markup)
        assert words.GUIDE_AT.format(line=text.line, word=text.word) in markup


def test_after_an_edit_the_list_and_the_tab_agree(model):
    _raise_limit(model)
    text = [t for t in used_lists.old_texts(model).texts if t.in_guide][0]
    model.session.undo()
    assert not [t for t in used_lists.old_texts(model).texts if t.in_guide]
    markup, framed = _text(model, text.key)
    assert not framed and HERE not in markup and words.GUIDE_AT_GONE in markup


def test_without_a_guide_the_tab_says_so_why_it_matters_and_the_name_it_needs(model):
    find_guide(model.session.recipe_file).unlink()
    markup, framed = _text(model)
    name = guide_name(model.session.recipe_id)
    assert not framed and NO_GUIDE in markup and WHY_A_GUIDE in markup
    assert words.GUIDE_ADD.format(name=name).split(",")[0] in markup and name in markup and words.GUIDE_COPY not in markup
    assert "The places and steps, read from the recipe" in markup


def test_the_frame_falls_on_the_line_in_every_kind_of_block():
    text = "# Head 90\n\nfirst 90 line\nsecond 90 line\n\n- item 1\n- item 90\n\n| a | b |\n|---|---|\n| 90 | x |\n| 190 | 90.0 |\n\n```\nlimit 90\n```\n\n> quoted 90\n"
    for line, tag, marked in ((1, "h1", 1), (4, "p", 1), (7, "li", 1), (11, "tr", 1), (12, "tr", 1), (15, "pre|code", 0), (18, "p", 1)):
        markup = plain_markdown_html(text, mark=(line, "90"))
        assert markup.count(HERE) == 1 and markup.count("<mark>") == marked, (line, markup)
        assert re.search(rf'<({tag})[^>]*class="[^"]*{HERE}', markup), (line, markup)
    assert "<mark>90</mark> line\n" not in plain_markdown_html(text, mark=(4, "90")).split("second")[0], "only the line asked for is marked"
    assert "<mark>90.0</mark>" in plain_markdown_html(text, mark=(12, "90"))


def test_a_hostile_guide_stays_text_with_the_mark():
    markup = plain_markdown_html('<img src=x onerror=alert(1)> limit 90 <script>bad()</script>\n\n![p](https://example.org/p.png) 90', mark=(1, "90"))
    assert "<img" not in markup and "<script" not in markup and "<mark>90</mark>" in markup
    hostile_word = plain_markdown_html("say <b>x</b> here", mark=(1, "<b>x</b>"))
    assert "<b>" not in hostile_word


def test_a_line_that_makes_no_block_frames_nothing_and_loses_nothing():
    assert HERE not in plain_markdown_html("text\n\n[ref]: https://example.org/90\n", mark=(3, "90"))


def test_a_value_in_a_one_line_code_span_is_marked_and_stays_text():
    markup = plain_markdown_html("keep above `90` <b>\nand `<i>90</i>` here", mark=(1, "90"))
    assert "<code><mark>90</mark></code>" in markup
    second = plain_markdown_html("first\nand `<i>90</i>` here", mark=(2, "90"))
    assert "<code>&lt;i&gt;<mark>90</mark>&lt;/i&gt;</code>" in second and "<i>" not in second


def test_a_code_span_over_two_lines_does_not_shift_the_mark():
    text = "a `code\nspan` here\nlimit 90 first\nlimit 90 second"
    third = plain_markdown_html(text, mark=(3, "90"))
    assert "<mark>90</mark> first" in third and "<mark>90</mark> second" not in third
    assert third.count("<mark>") == 1


def test_a_line_break_the_count_cannot_see_gives_the_frame_and_no_mark():
    text = 'see [the page](https://example.org "a title\nover two lines")\nlimit 90 first\nlimit 90 second'
    markup = plain_markdown_html(text, mark=(3, "90"))
    assert HERE in markup and "<mark>" not in markup
