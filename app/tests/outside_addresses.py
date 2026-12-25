"""Find the addresses that a browser loads by itself from an HTML page or a style sheet (no test of its own).

Counted: script (also the svg `href`), image (also the svg `feImage`), frame, media, object, style-linking and preconnecting `link`
elements, `srcset`, `imagesrcset`, `meta refresh`, `url()`, `image-set()` and `@import` in style elements, style attributes and CSS, also inside `data:` style sheets and scripts that a
self-contained page carries. A link that a person clicks (`a href`, `area href`, `form action`) is not counted.
What this finder cannot see: an address that a script builds or asks for while it runs (`fetch`, `new Image`, `createElement`);
the `.js` files of a site (only import statements of scripts inside a page are read); a CSS address written with escapes, or after
a `/*` inside a CSS string; what is inside a `data:` picture or page and inside `srcdoc`; the old `background` attribute; a scheme
written with a tab or a single slash. The browser check of the release smoke test sees what a page really asks for when it opens.
One known exception: Quarto puts its accessibility checker in every page. The checker imports one fixed address of `axe-core`, and
only when the page has the element `quarto-axe-checker-options`; without that element the address is never asked for.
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
_CSS_IMAGE_SET = re.compile(r"image-set\(((?:[^()]|\([^()]*\))*)\)", re.IGNORECASE)
_CSS_STRING = re.compile(r"\"[^\"]*\"|'[^']*'")
_SCRIPT_IMPORT = re.compile(r"(?:\bimport\s*\(?|\bfrom\s*|\bimportScripts\s*\()\s*[\"']((?:https?:)?//[^\"']+)[\"']")
_AXE = "https://cdn.skypack.dev/pin/axe-core@v4.10.3-aVOFXWsJaCpVrtv89pCa/mode=imports,min/optimized/axe-core.js"
_AXE_FILE = re.compile(r"\bclass QuartoAxeChecker\b|\bQuartoAxeChecker = class\b")      # as Quarto ships it, and as it embeds it in one file
_CHECKER_IMPORT = "the import of Quarto's checker"
_AXE_SWITCH = "quarto-axe-checker-options"
_LOADING_LINKS = {"stylesheet", "icon", "preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch", "manifest", "apple-touch-icon", "mask-icon"}      # "manifest" is the rel value of HTML; audit:allow-old-word
_SOURCE_ATTRIBUTES = {
    "script": ("src", "href", "xlink:href"), "feimage": ("href", "xlink:href"), "img": ("src", "srcset"), "iframe": ("src",), "frame": ("src",), "source": ("src", "srcset"),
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
    for image_set in _CSS_IMAGE_SET.finditer(css):
        for string in _CSS_STRING.findall(image_set.group(1)):
            found += _address(string.strip("\"'"), "css")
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
            return in_script(text)
    return []


def in_script(text: str) -> List[str]:
    """The addresses the import statements of a script name, without the one of Quarto's checker inside the checker itself."""
    checker = bool(_AXE_FILE.search(text)) and _AXE_SWITCH in text
    return [_CHECKER_IMPORT if checker and address == _AXE else address for address in _SCRIPT_IMPORT.findall(text)]


def _candidates(value: str) -> List[str]:
    """The addresses of a `srcset` or `imagesrcset` value."""
    return [part.split()[0] for part in value.split(",") if part.split()]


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
            values = _candidates(given.get(name, "")) if name == "srcset" else [given.get(name, "")]
            for value in values:
                self.found += _address(value, tag)
        if tag == "link" and _LOADING_LINKS & set(given.get("rel", "").lower().split()):
            for value in [given.get("href", ""), *_candidates(given.get("imagesrcset", ""))]:
                self.found += _address(value, "link")
        if tag == "meta" and given.get("http-equiv", "").lower() == "refresh":
            self.found += _address(given.get("content", "").partition("=")[2].strip().strip("\"'"), "meta")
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
            self.found += in_script(data)


def in_html(html: str) -> List[str]:
    page = _Page()
    page.feed(html)
    page.close()
    return sorted({_AXE if a == _CHECKER_IMPORT else a for a in page.found if page.axe_switched_on or a != _CHECKER_IMPORT})
