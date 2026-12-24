"""Find the addresses that a browser loads by itself from an HTML page or a style sheet (no test of its own).

Counted: script, image, frame, media, object, style-linking and preconnecting `link` elements, `srcset`, `meta refresh`,
`url()` and `@import` in style elements, style attributes and CSS, also inside `data:` style sheets and scripts that a
self-contained page carries. A link that a person clicks (`a href`, `area href`, `form action`) is not counted.
Scripts are not read for the addresses they build while they run; the browser check of the release smoke test sees those.
One known exception: Quarto puts an accessibility checker in every page that would import `axe-core` from outside, but only
when the page has the element `quarto-axe-checker-options`; without that element the address is never asked for.
"""
from __future__ import annotations

import base64
import re
from html.parser import HTMLParser
from typing import List
from urllib.parse import unquote_to_bytes

_REMOTE = re.compile(r"^\s*(?:https?:)?//", re.IGNORECASE)
_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_CSS_URL = re.compile(r"url\(\s*(\"[^\"]*\"|'[^']*'|[^)\s]*)\s*\)", re.IGNORECASE)
_CSS_IMPORT = re.compile(r"@import\s*(\"[^\"]*\"|'[^']*')", re.IGNORECASE)
_SCRIPT_IMPORT = re.compile(r"(?:\bimport\s*\(|\bfrom\s+|\bimportScripts\s*\()\s*[\"']((?:https?:)?//[^\"']+)[\"']")
_AXE = "https://cdn.skypack.dev/pin/axe-core@"
_AXE_SWITCH = "quarto-axe-checker-options"
_LOADING_LINKS = {"stylesheet", "icon", "preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch", "manifest", "apple-touch-icon", "mask-icon"}
_SOURCE_ATTRIBUTES = {
    "script": ("src",), "img": ("src", "srcset"), "iframe": ("src",), "frame": ("src",), "source": ("src", "srcset"),
    "video": ("src", "poster"), "audio": ("src",), "track": ("src",), "embed": ("src",), "object": ("data",),
    "input": ("src",), "image": ("href", "xlink:href"), "use": ("href", "xlink:href"),
}


def data_text(address: str) -> tuple[str, str]:
    """(media type, decoded text) of a `data:` address."""
    head, _, body = address.partition(",")
    raw = base64.b64decode(body) if head.lower().endswith(";base64") else unquote_to_bytes(body)
    return head[5:].split(";")[0].lower(), raw.decode("utf-8", "replace")


def in_css(css: str) -> List[str]:
    css = _CSS_COMMENT.sub(" ", css)
    found: List[str] = []
    for match in [*_CSS_URL.finditer(css), *_CSS_IMPORT.finditer(css)]:
        found += _address(match.group(1).strip("\"'"), "css")
    return found


def _address(address: str, kind: str) -> List[str]:
    """`address` if a browser would ask another computer for it; what is inside it when it is a `data:` sheet or script."""
    address = address.strip()
    if _REMOTE.match(address):
        return [address]
    if address.lower().startswith("data:"):
        media, text = data_text(address)
        if media == "text/css":
            return in_css(text)
        if kind == "script" or "javascript" in media:
            return _SCRIPT_IMPORT.findall(text)
    return []


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: List[str] = []
        self._inside = ""
        self.axe_switched_on = False

    def handle_starttag(self, tag, attrs):
        given = {name: value or "" for name, value in attrs}
        self.axe_switched_on = self.axe_switched_on or given.get("id") == _AXE_SWITCH
        for name in _SOURCE_ATTRIBUTES.get(tag, ()):
            values = [part.split()[0] for part in given.get(name, "").split(",") if part.split()] if name == "srcset" else [given.get(name, "")]
            for value in values:
                self.found += _address(value, tag)
        if tag == "link" and _LOADING_LINKS & set(given.get("rel", "").lower().split()):
            self.found += _address(given.get("href", ""), "link")
        if tag == "meta" and given.get("http-equiv", "").lower() == "refresh":
            self.found += _address(given.get("content", "").partition("=")[2], "meta")
        self.found += in_css(given.get("style", ""))
        if tag in ("style", "script"):
            self._inside = tag

    def handle_endtag(self, tag):
        if tag == self._inside:
            self._inside = ""

    def handle_data(self, data):
        if self._inside == "style":
            self.found += in_css(data)
        elif self._inside == "script":
            self.found += _SCRIPT_IMPORT.findall(data)


def in_html(html: str) -> List[str]:
    page = _Page()
    page.feed(html)
    page.close()
    return sorted({a for a in page.found if page.axe_switched_on or not a.startswith(_AXE)})
