"""
@deps
provides: function:plain_markdown, function:plain_markdown_html
consumes: shiny.ui.markdown, markdown_it
consumed_by: app/src/render/pipeline_error_renderers.py, app/handlers/home_theater.py, app/handlers/gallery_handlers.py, app/modules/help_registry.py, app/tests/test_safe_markdown.py
doc: .claude/design/home_guardrails.md (the guardrail on text shown in a page)
@end_deps

The one place that turns text into page markup. A text of a recipe, a data file, a gallery note or an error message is shown as plain
formatted text: bold, lists, tables, links and code work; HTML written in the text is switched off and shown as text; a link whose
scheme is not a web, mail or relative address does not become a link; a picture is never loaded: one named by a web address is
shown as a link, any other shows its alt text. Every `ui.markdown` call of the app goes through this module
(`app/tests/test_safe_markdown.py` walks the source and fails on a direct call elsewhere).
"""
from __future__ import annotations

import re
from typing import Callable

from shiny import ui


_WEB_ADDRESS = re.compile(r"^(https?:)?//", re.IGNORECASE)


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


def _make_renderer() -> Callable[[str], str]:
    # The same parser and rules as Shiny's default (commonmark, links found in text, tables, strikethrough, task lists), with raw HTML off.
    from markdown_it import MarkdownIt

    parser = MarkdownIt("commonmark", {"linkify": True, "html": False})
    parser.enable(["table", "linkify", "strikethrough"])
    parser.core.ruler.push("pictures_as_links", _pictures_as_links)
    try:
        from mdit_py_plugins.tasklists import tasklists_plugin

        parser.use(tasklists_plugin)
    except ModuleNotFoundError:
        pass
    return lambda text: parser.render(text)


_RENDER = _make_renderer()


def plain_markdown(text: str) -> ui.HTML:
    """Markdown to page markup with raw HTML switched off (the only call of `ui.markdown` in the app)."""
    return ui.markdown(str(text), render_func=_RENDER)


def plain_markdown_html(text: str) -> str:
    """The same as a string, for code that post-processes the markup (the links of a guidance note)."""
    return str(plain_markdown(text))
