"""
@deps
provides: function:plain_markdown, function:plain_markdown_html
consumes: shiny.ui.markdown, markdown_it
consumed_by: app/src/render/pipeline_error_renderers.py, app/handlers/home_theater.py, app/handlers/gallery_handlers.py, app/modules/help_registry.py, app/tests/test_safe_markdown.py
doc: .claude/design/home_guardrails.md (the guardrail on text shown in a page)
@end_deps

The one place that turns text into page markup. A text of a recipe, a data file, a gallery note or an error message is shown as plain
formatted text: bold, lists, tables, links and code work; HTML written in the text is switched off and shown as text; a link whose
scheme is not a web, mail or relative address does not become a link. Every `ui.markdown` call of the app goes through this module
(`app/tests/test_safe_markdown.py` walks the source and fails on a direct call elsewhere).
"""
from __future__ import annotations

from typing import Callable

from shiny import ui


def _make_renderer() -> Callable[[str], str]:
    # The same parser and rules as Shiny's default (commonmark, links found in text, tables, strikethrough, task lists), with raw HTML off.
    from markdown_it import MarkdownIt

    parser = MarkdownIt("commonmark", {"linkify": True, "html": False})
    parser.enable(["table", "linkify", "strikethrough"])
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
