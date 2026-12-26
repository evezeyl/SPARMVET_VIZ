"""
@deps
provides: function:plain_markdown, function:plain_markdown_html, function:external_links_new_tab, function:without_relative_links
consumes: shiny.ui.markdown, markdown_it, libs/utils/src/utils/word_spans.py
consumed_by: app/src/render/pipeline_error_renderers.py, app/handlers/home_theater.py, app/handlers/gallery_handlers.py, app/shared/guide_page.py, app/modules/help_registry.py, app/tests/test_safe_markdown.py
doc: .claude/design/home_guardrails.md (the guardrail on text shown in a page)
@end_deps

The one place that turns text into page markup. A text of a recipe, a data file, a gallery note or an error message is shown as plain
formatted text: bold, lists, tables, links and code work; HTML written in the text is switched off and shown as text; a link is a link
only when it is a web address (it opens in a new tab), a mail address or a place in the page, any other is shown as its text; a picture is never loaded: one named by a web address is
shown as a link, any other shows its alt text. Every `ui.markdown` call of the app goes through this module
(`app/tests/test_safe_markdown.py` walks the source and fails on a direct call elsewhere).
"""
from __future__ import annotations

import re
from typing import Callable, Optional, Tuple

from shiny import ui

from utils.word_spans import word_spans

_WEB_ADDRESS = re.compile(r"^(https?:)?//", re.IGNORECASE)
# PROVISIONAL. The search for bare web addresses in running text takes a time that grows with the square of the length of one paragraph, so a paragraph (a heading, a table cell) longer than
# this many characters is drawn without it. A link written as `[words](address)` or `<address>` is a link whatever the length.
SEARCHED_PARAGRAPH = 5_000


def _search_short_texts(state) -> None:
    """markdown-it's rule that finds bare addresses, run on the texts that are short enough only."""
    from markdown_it.rules_core import linkify

    every = state.tokens
    state.tokens = [t for t in every if t.type != "inline" or len(t.content) <= SEARCHED_PARAGRAPH]
    try:
        linkify(state)
    finally:
        state.tokens = every


def _search_at_the_colon(state, silent: bool) -> bool:
    """markdown-it's inline rule for a bare address with a scheme, in texts that are short enough only."""
    from markdown_it.rules_inline import linkify

    return False if len(state.src) > SEARCHED_PARAGRAPH else linkify(state, silent)


def _alt_text(token) -> str:
    """The words of a picture as plain text (its alt text, formatting dropped)."""
    parts = []
    for child in token.children or []:
        if child.type == "image":
            parts.append(_alt_text(child))
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
        elif child.type in ("text", "code_inline"):
            parts.append(child.content)
    return "".join(parts).strip()


def _pictures_as_links(state) -> None:
    """A picture in a text is never loaded. A picture named by a web address becomes a link (its alt text, or the address when
    the alt text is empty); inside a link it is only its text; a picture with any other address shows its alt text only."""
    from markdown_it.token import Token

    for block in state.tokens:
        if block.type != "inline" or not block.children:
            continue
        out: list = []
        depth = 0
        for tok in block.children:
            if tok.type == "link_open":
                depth += 1
            elif tok.type == "link_close":
                depth -= 1
            if tok.type != "image":
                out.append(tok)
                continue
            src = str(tok.attrGet("src") or "")
            alt = _alt_text(tok)
            if not _WEB_ADDRESS.match(src):
                if alt:
                    text = Token("text", "", 0)
                    text.content = alt
                    out.append(text)
                continue
            text = Token("text", "", 0)
            text.content = alt or src
            if depth > 0:
                out.append(text)
                continue
            opener = Token("link_open", "a", 1)
            opener.attrs = {"href": src}
            title = tok.attrGet("title")
            if title:
                opener.attrs["title"] = str(title)
            out.extend([opener, text, Token("link_close", "a", -1)])
        block.children = out


# the block of a text that can carry the frame: a paragraph, a heading, a row of a table, a list item, a block of code
_MARKED_BLOCKS = ("paragraph_open", "heading_open", "tr_open", "list_item_open", "fence", "code_block")
MARK_CLASS = "spv-guide-here"


_LINES, _SPANS = "lines", "mark_spans"


def _backticks(state, silent: bool) -> bool:
    """markdown-it's rule for a code span, which also notes how many line breaks the span holds: they are turned into spaces, so they could not be counted later."""
    from markdown_it.rules_inline import backtick

    start, before = state.pos, len(state.tokens)
    done = backtick(state, silent)
    if done and not silent and len(state.tokens) > before and state.tokens[-1].type == "code_inline":
        state.tokens[-1].meta = {_LINES: state.src[start:state.pos].count("\n")}
    return done


def _code_inline(renderer, tokens, index, options, env) -> str:
    """A code span as markdown-it writes it, with the marked parts in `<mark>`; every piece of the text is escaped."""
    from markdown_it.common.utils import escapeHtml

    token, done, out = tokens[index], 0, []
    for first, last in token.meta.get(_SPANS, []):
        out += [escapeHtml(token.content[done:first]), "<mark>", escapeHtml(token.content[first:last]), "</mark>"]
        done = last
    return f"<code{renderer.renderAttrs(token)}>{''.join(out)}{escapeHtml(token.content[done:])}</code>"


def _mark_line(state) -> None:
    """Frames the smallest block of the text that holds line `env["mark"][0]` (from 1) and marks the word `env["mark"][1]` where that line says it. Only a class and `<mark>` elements are
    added, from constants: nothing of the text becomes markup."""
    from markdown_it.token import Token

    mark = state.env.get("mark")
    if not mark:
        return
    line, word = mark[0] - 1, mark[1]
    held = [(token.map[1] - token.map[0], number) for number, token in enumerate(state.tokens)
            if token.type in _MARKED_BLOCKS and token.map and not token.hidden and token.map[0] <= line < token.map[1]]
    if not held:
        return
    start = min(held)[1]
    block = state.tokens[start]
    block.attrJoin("class", MARK_CLASS)
    for token in state.tokens[start:]:
        if token is not block and token.level == block.level and token.nesting < 0:
            break
        if token.type != "inline" or not token.map or not token.children:
            continue
        seen = sum(1 if child.type in ("softbreak", "hardbreak") else child.meta.get(_LINES, 0) for child in token.children)
        if seen != token.content.count("\n"):
            continue      # a line break inside something that is not counted (a link title): the line of a word is not known, so no word is marked (the frame stays)
        at, out = token.map[0], []
        for child in token.children:
            if child.type in ("softbreak", "hardbreak"):
                at += 1
            lines = child.meta.get(_LINES, 0)
            if child.type == "code_inline" and not lines and at == line:
                child.meta[_SPANS] = word_spans(child.content, word)
            spans = word_spans(child.content, word) if child.type == "text" and at == line else []
            at += lines
            if not spans:
                out.append(child)
                continue
            done = 0
            for first, last in spans:
                for kind, content in (("text", child.content[done:first]), ("mark_open", ""), ("text", child.content[first:last]), ("mark_close", "")):
                    piece = Token(kind, "" if kind == "text" else "mark", {"text": 0, "mark_open": 1, "mark_close": -1}[kind])
                    piece.content = content
                    out.append(piece)
                done = last
            rest = Token("text", "", 0)
            rest.content = child.content[done:]
            out.append(rest)
        token.children = out


def _make_renderer() -> Callable[..., str]:
    # The same parser and rules as Shiny's default (commonmark, links found in text, tables, strikethrough, task lists), with raw HTML off.
    from markdown_it import MarkdownIt

    parser = MarkdownIt("commonmark", {"linkify": True, "html": False})
    parser.enable(["table", "linkify", "strikethrough"])
    parser.core.ruler.at("linkify", _search_short_texts)
    parser.inline.ruler.at("linkify", _search_at_the_colon)
    parser.core.ruler.push("pictures_as_links", _pictures_as_links)
    parser.inline.ruler.at("backticks", _backticks)
    parser.add_render_rule("code_inline", _code_inline)
    parser.core.ruler.push("mark_line", _mark_line)      # last: it reads the text as it will be shown
    try:
        from mdit_py_plugins.tasklists import tasklists_plugin

        parser.use(tasklists_plugin)
    except ModuleNotFoundError:
        pass
    return lambda text, mark=None: parser.render(text, {"mark": mark})


_MARKUP = _make_renderer()


def _render(source: str, mark: Optional[Tuple[int, str]]) -> str:
    """The markup of a text with the rule for its links: what every formatted text of the app is drawn with."""
    return without_relative_links(external_links_new_tab(_MARKUP(source, mark)))



def plain_markdown(text: str, *, mark: Optional[Tuple[int, str]] = None) -> ui.HTML:
    """Markdown to page markup with raw HTML switched off (the only call of `ui.markdown` in the app). `mark`: (line, word), see `_mark_line`."""
    return ui.markdown(str(text), render_func=lambda source: _render(source, mark))


def plain_markdown_html(text: str, *, mark: Optional[Tuple[int, str]] = None) -> str:
    """The same as a string, for code that post-processes the markup (the links of a guidance note)."""
    return str(plain_markdown(text, mark=mark))


_ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.IGNORECASE | re.DOTALL)
_A_OPEN = re.compile(r"<a\b([^>]*)>", re.IGNORECASE)
# one attribute of a tag with its value; read one after the other, so that what a value says (a title) is never taken for an attribute
_ATTRIBUTE = re.compile(r"""\s*([^\s"'=<>/]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'<>]+))?""")
_WEB = re.compile(r"(?:https?:)?//", re.IGNORECASE)      # `//host/x` is a web address too (the page's own scheme): it opens in a new tab, never in the app's tab
_KEPT = re.compile(r"(?:https?:)?//|#|mailto:", re.IGNORECASE)


def _href(attributes: str) -> Optional[str]:
    """The address of a link, from the attributes of its tag; None when it has none."""
    for name, value in _ATTRIBUTE.findall(attributes):
        if name.lower() == "href":
            return value.strip("\"'").strip()
    return None


def external_links_new_tab(html: str) -> str:
    """Make every external (http, https or `//host`) link of a guidance text open in a new tab, so the user keeps the app page.

    An internal anchor (``#section``) or a relative link is left as it is. Any target or rel the
    text already had on an external link is replaced by ``_blank`` and ``noopener noreferrer``.
    """

    def _fix(m: "re.Match[str]") -> str:
        attrs = m.group(1)
        if not _WEB.match(_href(attrs) or ""):
            return m.group(0)
        attrs = "".join(a.group(0) for a in _ATTRIBUTE.finditer(attrs) if a.group(1).lower() not in ("target", "rel"))
        return f'<a{attrs} target="_blank" rel="noopener noreferrer">'

    return _A_OPEN.sub(_fix, html)


def without_relative_links(html: str) -> str:
    """A link that is not a web address, a mail address or a place in the page leads nowhere in the app (a text is shown in a page, it is not a folder of files), and a click would leave the page:
    it is shown as its text, with no link."""
    def _fix(m: "re.Match[str]") -> str:
        address = _href(m.group(1))
        return m.group(0) if address is None or _KEPT.match(address) else m.group(2)

    return _ANCHOR.sub(_fix, html)
