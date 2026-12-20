"""A placeholder in angle brackets outside code vanishes in the rendered page (D2 of the from-finish gate walk).

Markdown and Quarto read "T2: <name>" as an HTML tag, so the reader of the page sees "T2: ". The pages of docs/ (.qmd) and the help pages of the app
(app/src/help/*.md, shown through the same markdown reader) write such a name in backticks, or as &lt;name&gt; inside running text.
Allowed outside code: the real HTML tags of the list HTML_TAGS and the autolinks <http://...>, <https://...>, <mailto:...>.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_docs_placeholders.py -q
Break check: write "T2: <name>" again in docs/user_guide/audit_pipeline.qmd: test_no_placeholder_vanishes_in_the_pages fails.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

HTML_TAGS = frozenset(
    "a abbr b blockquote br button center cite code dd del details dl dt em figcaption figure font h1 h2 h3 h4 h5 h6 hr i iframe img input ins "
    "kbd label li link mark meta ol option p path pre q rect s samp script section select small source span strong style sub summary sup svg "
    "table tbody td text th thead tr tt u ul var video div g".split()
)
AUTOLINK_SCHEMES = frozenset({"http", "https", "mailto"})
_TAG = re.compile(r"<(/?)([A-Za-z_][\w.-]*)([^<>]*)>")
_CODE_SPAN = re.compile(r"(`+)(.+?)\1")


def vanishing_placeholders(text: str) -> list[tuple[int, str]]:
    """The (line number, text) of every angle-bracket word outside code that is not a real HTML tag or an autolink."""
    found, fence = [], None
    for number, line in enumerate(text.split("\n"), 1):
        opening = re.match(r"\s*(```+|~~~+)", line)
        if opening:
            if fence is None:
                fence = opening.group(1)[:3]
            elif opening.group(1).startswith(fence):
                fence = None
            continue
        if fence:
            continue
        outside_code = _CODE_SPAN.sub("", line)
        for tag in _TAG.finditer(outside_code):
            name = tag.group(2).lower()
            if name in HTML_TAGS:
                continue
            if name in AUTOLINK_SCHEMES and tag.group(3).startswith(":"):
                continue
            found.append((number, tag.group(0)))
    return found


def _pages() -> list[Path]:
    return sorted((ROOT / "docs").rglob("*.qmd")) + sorted((ROOT / "app" / "src" / "help").glob("*.md"))


def test_no_placeholder_vanishes_in_the_pages():
    pages = _pages()
    assert len(pages) > 50, "the walk found the pages"
    bad = [f"{page.relative_to(ROOT)}:{n}: {text}" for page in pages for n, text in vanishing_placeholders(page.read_text(encoding="utf-8"))]
    assert not bad, "placeholders outside code vanish in the page; use backticks or &lt;name&gt;:\n" + "\n".join(bad)


def test_the_finder_sees_what_vanishes_and_spares_what_stays():
    assert vanishing_placeholders("T2: <name> and **T3: <name>**") == [(1, "<name>"), (1, "<name>")]
    assert vanishing_placeholders('"Only <plot>"') == [(1, "<plot>")]
    assert vanishing_placeholders("a `<name>` and ``### `<slug>` {#<slug>}`` and &lt;name&gt;") == []
    assert vanishing_placeholders("```\n<name>\n```\n<br> <https://x.org/y> <details>") == []
    assert vanishing_placeholders("<mailto:a@b.org>") == []
