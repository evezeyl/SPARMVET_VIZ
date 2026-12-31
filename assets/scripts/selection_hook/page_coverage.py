"""page_coverage.py - pytest plugin of the map run: which functions of the page scripts each browser test file ran (ledger D-1937).

Loaded by `assets/scripts/build_browser_map.py` with `-p page_coverage`; it does nothing unless SPARMVET_SELECTION_DIR and SPARMVET_SELECTION_ROOT are set. It wraps the
sync Playwright classes: every new page gets a Chromium DevTools session with precise coverage (function level), and what ran is read BEFORE the document can go away
(goto, reload, back, forward, set_content, close of the page, context or browser) and at the end of each test. Written at the end to `<folder>/js.<pid>.json`:
  {"pages": n, "ran": {script of the repository: [[start, end], ...]}, "all": {the same, every function}, "problems": [...]}   (UTF-16 offsets in the file)
A script is placed by its CONTENT: the text of each script Chromium ran is looked up in the scripts of `app/src/www/`, so it does not matter how a page got it (a URL,
`ui.include_js`, inline, `add_script_tag`). Scripts of libraries (by their URL) are left out.

The recorder never hangs and never changes a test: every call to the browser has a time limit (a page that does not answer is given up), and no listener is added that
would change what the page does. A record that may be short is never silent: a page that does not answer or crashes, a document loaded by anything but the calls above,
a popup, a page closed without a read, a failed call and a script that cannot be placed each add a line to "problems", and the test file then counts as not recorded
(the selection always selects it for a page change).
"""
import asyncio
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

_OUT = os.environ.get("SPARMVET_SELECTION_DIR")
_ROOT = os.environ.get("SPARMVET_SELECTION_ROOT")
_LIMIT = float(os.environ.get("SPARMVET_SELECTION_CALL_SECONDS", "10"))     # seconds one call to the browser may take
PAGE_FOLDER = "app/src/www"
_PAGES = {}             # page -> {"cdp": session, "expected": int, "read_at_close": bool, "dead": bool, "placed": {(script id, url): places}}
_RAN: dict = {}
_ALL: dict = {}
_PROBLEMS: list = []
_STARTED = [0]
_SCRIPTS: dict = {}     # repository path -> text of a page script, without surrounding space


def _problem(text: str) -> None:
    if text not in _PROBLEMS:
        _PROBLEMS.append(text)


def _bounded(owner, call):
    """Run a call of Playwright's asynchronous layer from the sync one, for _LIMIT seconds at most."""
    return owner._sync(asyncio.wait_for(call, _LIMIT))


def _send(page, cdp, method: str, params=None):
    return _bounded(page, cdp.send(method, params, None))    # None: the limit is _bounded's


def load_scripts(root: str) -> None:
    _SCRIPTS.clear()
    for path in sorted(Path(root, PAGE_FOLDER).glob("*.js")):
        _SCRIPTS[f"{PAGE_FOLDER}/{path.name}"] = path.read_bytes().decode("utf-8")


def _name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _is_library(url: str) -> bool:
    """A script of a library, told by its URL: what Shiny and htmltools serve under /lib/ (but not what `ui.include_js` puts there) and vendored or installed files."""
    path = urlsplit(url).path
    if _name(path) in {_name(name) for name in _SCRIPTS}:       # the name of a script of the app: never taken for a library
        return False
    return (path.startswith("/lib/") and not path.startswith("/lib/include-js-")) or "/vendor/" in path or "/site-packages/" in path


def _units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _modified_copy(source: str) -> bool:
    """True when three long lines in a row of a page script are in the text: a changed copy of it, which cannot be placed."""
    for text in _SCRIPTS.values():
        lines = [x.strip() for x in text.splitlines() if len(x.strip()) > 25 and not x.strip().startswith(("//", "*", "/*"))]
        if any(all(x in source for x in lines[i:i + 3]) for i in range(len(lines) - 2)):
            return True
    return False


def places(url: str, source: str) -> list:
    """Where the page scripts of the repository are in the text of a script: [(path, start, end)] in UTF-16 units. A script that is run as a file (its URL ends in .js)
    or holds a changed copy of a page script, and in which none is found, is a problem: it ran and cannot be placed."""
    found = []
    for name, text in _SCRIPTS.items():
        body = text.strip()
        at = source.find(body) if body else -1
        if at >= 0:
            lead = _units(text[: len(text) - len(text.lstrip())])
            start = _units(source[:at])
            found.append((name, start, start + _units(body), lead))
    if not found:
        path = urlsplit(url).path
        if path.endswith(".js") or _modified_copy(source):
            _problem(f"a script that ran is not a script of {PAGE_FOLDER} or of a library: {_name(path) or 'evaluated text'}")
    return found


def _take(page) -> None:
    state = _PAGES.get(page)
    if state is None or state["dead"] or page.is_closed():
        return
    try:
        for script in _send(page, state["cdp"], "Profiler.takePreciseCoverage")["result"]:
            url, key = script["url"], (script["scriptId"], script["url"])
            if _is_library(url):
                continue
            if key not in state["placed"]:
                source = _send(page, state["cdp"], "Debugger.getScriptSource", {"scriptId": script["scriptId"]})["scriptSource"]
                state["placed"][key] = places(url, source)
            for name, start, end, lead in state["placed"][key]:
                _ALL.setdefault(name, set())
                _RAN.setdefault(name, set())
                for f in script["functions"]:
                    first = f["ranges"][0]
                    a, b = first["startOffset"], first["endOffset"]
                    if (not f["functionName"] and a == 0) or a < start or b > end:
                        continue        # the script itself (its top level runs in every page that loads it), or text around the page script
                    span = (a - start + lead, b - start + lead)
                    _ALL[name].add(span)
                    if first["count"]:
                        _RAN[name].add(span)
    except Exception as e:                      # a recorder must never break a test
        state["dead"] = True                    # a page that did not answer is not asked again: each further call would wait as long
        _problem(f"coverage could not be read: {type(e).__name__}")


def _start(page) -> None:
    try:
        context = page.context
        cdp = _bounded(context, context._impl_obj.new_cdp_session(page._impl_obj))
        for method, params in (("Profiler.enable", None), ("Profiler.startPreciseCoverage", {"callCount": False, "detailed": False}),
                               ("Debugger.enable", None), ("Debugger.setSkipAllPauses", {"skip": True})):
            _send(page, cdp, method, params)
    except Exception as e:
        _problem(f"coverage could not be started: {type(e).__name__}")
        return
    state = {"cdp": cdp, "expected": 0, "read_at_close": False, "dead": False, "placed": {}}
    _PAGES[page] = state
    _STARTED[0] += 1

    def loaded(_page):
        if not state["expected"]:
            _problem("a document was loaded by something that is not goto, reload, back, forward or set_content")

    def closed(_page):
        if not state["read_at_close"]:
            _problem("a page was closed without its coverage being read")

    def crashed(_page):
        state["dead"] = True
        _problem("a page crashed")

    page.on("domcontentloaded", loaded)
    page.on("close", closed)
    page.on("crash", crashed)
    page.on("popup", lambda _p: _problem("a popup was opened: it is not recorded"))


def _wrap_new_page(cls) -> None:
    original = cls.new_page

    def new_page(self, *args, **kwargs):
        page = original(self, *args, **kwargs)
        if page not in _PAGES:
            _start(page)
        return page
    cls.new_page = new_page


def _wrap_navigation(cls, name: str) -> None:
    original = getattr(cls, name)

    def navigate(self, *args, **kwargs):
        _take(self)
        state = _PAGES.get(self)
        if state:
            state["expected"] += 1
        try:
            return original(self, *args, **kwargs)
        finally:
            if state:
                state["expected"] -= 1
                state["placed"].clear()         # script ids belong to one document
    setattr(cls, name, navigate)


def _wrap_close(cls, pages_of) -> None:
    original = cls.close

    def close(self, *args, **kwargs):
        for page in pages_of(self):
            _take(page)
            if page in _PAGES:
                _PAGES[page]["read_at_close"] = True
        return original(self, *args, **kwargs)
    cls.close = close


def install() -> None:
    from playwright.sync_api import Browser, BrowserContext, Page
    load_scripts(_ROOT)
    for cls in (Browser, BrowserContext):
        _wrap_new_page(cls)
    for name in ("goto", "reload", "go_back", "go_forward", "set_content"):
        _wrap_navigation(Page, name)
    _wrap_close(Page, lambda page: [page])
    _wrap_close(BrowserContext, lambda context: [p for p in _PAGES if p.context == context])
    _wrap_close(Browser, lambda browser: [p for p in _PAGES if p.context.browser == browser])


def record() -> dict:
    return {"pages": _STARTED[0], "ran": {k: sorted(v) for k, v in sorted(_RAN.items())}, "all": {k: sorted(v) for k, v in sorted(_ALL.items())},
            "problems": list(_PROBLEMS)}


def pytest_configure(config):
    if _OUT and _ROOT:
        install()


def pytest_runtest_teardown(item):
    for page in list(_PAGES):
        _take(page)


def pytest_unconfigure(config):
    if _OUT and _ROOT:
        with open(os.path.join(_OUT, f"js.{os.getpid()}.json"), "w", encoding="utf-8") as fh:
            json.dump(record(), fh)
