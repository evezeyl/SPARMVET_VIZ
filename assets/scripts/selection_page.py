# @deps
# provides: module:selection_page
# consumed_by: assets/scripts/select_browser_tests.py, assets/scripts/build_browser_map.py, app/tests/test_select_browser_tests.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""selection_page.py - what the browser test selection knows about page files, the style sheet and pyproject.toml (ledger D-1937). Pure functions, no git.

Every function answers "I do not know" (None or False) when in doubt: the caller then takes the whole list.
"""
import re
import tomllib
from pathlib import Path, PurePosixPath
from typing import List, Optional, Sequence, Tuple

PAGE_FOLDER = "app/src/www"


def is_page_script(path: str) -> bool:
    """A script of the app itself, directly in the web folder (a vendored file is not one)."""
    return str(PurePosixPath(path).parent) == PAGE_FOLDER and path.endswith(".js")


def function_lines(source: str, spans: Sequence[Sequence[int]]) -> List[List[int]]:
    """Chromium offsets (UTF-16 units) as [first line, last line], 1-based, sorted, without doubles."""
    raw = source.encode("utf-16-le")

    def line(offset: int) -> int:
        return raw[: 2 * offset].decode("utf-16-le", errors="ignore").count("\n") + 1
    return [list(x) for x in sorted({(line(a), line(max(a, b - 1))) for a, b in spans})]


def function_holding(functions: Sequence[Sequence[int]], first: int, last: int) -> Optional[List[int]]:
    """The smallest function that holds the lines first..last strictly inside it (neither its first nor its last line: those also hold the code around it), or None."""
    inside = [list(f) for f in functions if f[0] < first and last < f[1]]
    return min(inside, key=lambda f: (f[1] - f[0], -f[0])) if inside else None


# ---------------------------------------------------------------- the style sheet

# Properties that paint and nothing else: they cannot hide, move, resize or cover an element.
PAINT_ONLY = frozenset({
    "color", "background-color", "border-color", "border-top-color", "border-right-color", "border-bottom-color", "border-left-color", "outline-color",
    "outline", "outline-offset", "box-shadow", "text-decoration-color", "caret-color", "accent-color", "border-radius",
})
_TOKEN = re.compile(r"/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|[{};()]|/|[^{};()\"'/]+|.", re.S)


# A value that may make something vanish, or that cannot be judged here: transparent, a colour with alpha (rgba, hsla, a slash, 4 or 8 hex digits), a variable.
_MAY_VANISH = re.compile(r"transparent|rgba|hsla|/|var\(|#(?:[0-9a-f]{4}){1,2}(?![0-9a-f])")


def _paint(declaration: str) -> bool:
    name, colon, value = declaration.partition(":")
    name, value = name.strip().lower(), value.strip().lower()
    if not colon or name not in PAINT_ONLY:
        return False
    return not _MAY_VANISH.search(value)


def css_without_paint(text: str) -> Optional[list]:
    """The style sheet as [(enclosing selectors, declaration or statement), ...] in order, without comments, spacing and paint-only declarations; None when it cannot be
    read (unbalanced braces or parentheses, an open comment or string)."""
    out: List[Tuple[tuple, str]] = []
    stack: List[str] = []
    piece: List[str] = []
    depth = 0

    def flush() -> str:
        said = " ".join("".join(piece).split())
        piece.clear()
        return said

    for token in _TOKEN.findall(text):
        if token.startswith("/*") and len(token) > 3:
            piece.append(" ")
            continue
        if token in ('"', "'"):
            return None
        if token.startswith("*") and piece and piece[-1] == "/":
            return None                 # a comment that is never closed
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
        if depth or token not in "{};":
            piece.append(token)
        elif token == "{":
            stack.append(flush())
        else:
            said = flush()
            if said and not _paint(said):
                out.append((tuple(stack), said))
            if token == "}":
                if not stack:
                    return None
                stack.pop()
    if stack or depth or "".join(piece).strip():
        return None
    return out


def css_bare(text: str) -> str:
    """The text without comments and with single spaces: equal for two files that differ only in them."""
    return " ".join(re.sub(r"/\*.*?\*/", " ", text, flags=re.S).split())


# A browser test that reads geometry or computed style: what a change of the style sheet can reach even when it only paints.
LAYOUT_READERS = re.compile(r"getComputedStyle|to_have_css|screenshot|bounding_box|getBoundingClientRect|elementFromPoint|checkVisibility|"
                            r"offset(?:Width|Height|Top|Left)|client(?:Width|Height)|scroll(?:Width|Height)")
_HELPER = re.compile(r"^\s*(?:from\s+app\.tests(?:\.(\w+))?\s+import\s+([\w, ()]+)|import\s+app\.tests\.(\w+))", re.M)


def reads_layout(root: Path, test: str) -> bool:
    """True when the test file, or a helper of app/tests it imports (directly or through another helper), reads geometry or computed style; True when it cannot be read."""
    seen, waiting = set(), [root / test]
    while waiting:
        path = waiting.pop()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return True
        if LAYOUT_READERS.search(text):
            return True
        for module, names, direct in _HELPER.findall(text):
            for name in [module or direct] if (module or direct) else re.findall(r"\w+", names):
                helper = root / "app" / "tests" / f"{name}.py"
                if helper not in seen and helper.is_file():
                    seen.add(helper)
                    waiting.append(helper)
    return False


# ---------------------------------------------------------------- pyproject.toml

# Keys that reach neither the installed packages, the pytest run nor the build.
_PROJECT_TEXT = ("description", "readme", "authors", "maintainers", "license", "license-files", "keywords", "classifiers", "urls")


def pyproject_only_text(old: Optional[str], new: Optional[str]) -> bool:
    """True when both parse and differ only in descriptive keys of [project] or in [tool.ruff] (or only in comments); anything else, known or not, is False."""
    if old is None or new is None:
        return False
    stripped = []
    for text in (old, new):
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError:
            return False
        for key in _PROJECT_TEXT:
            data.get("project", {}).pop(key, None)
        data.get("tool", {}).pop("ruff", None)
        stripped.append(data)
    return stripped[0] == stripped[1]
