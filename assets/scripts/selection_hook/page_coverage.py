"""page_coverage.py - pytest plugin of the map run: which functions of the page scripts each browser test file ran (ledger D-1937).

Loaded by `assets/scripts/build_browser_map.py` with `-p page_coverage`; it does nothing unless SPARMVET_SELECTION_DIR names a folder. It wraps the sync Playwright
classes: every new page gets a Chromium DevTools session with precise coverage (function level), and what ran is read BEFORE the document can go away (goto, reload, back,
forward, set_content, close of the page, context or browser) and at the end of each test. Written at the end to `<folder>/js.<pid>.json`:
  {"pages": n, "ran": {url path: [[start, end], ...]}, "all": {the same, every function}, "problems": [...]}   (offsets as Chromium gives them)
A record that may be short is never silent: a document loaded by anything but the calls above (a click on a link, a script reload), a popup, a page closed without a read
and a failed DevTools call each add a line to "problems", and the test file then counts as not recorded (the selection always selects it for a page change).
"""
import json
import os
from urllib.parse import urlsplit

_OUT = os.environ.get("SPARMVET_SELECTION_DIR")
_PAGES = {}             # page -> {"cdp": session, "expected": int, "read_at_close": bool}
_RAN: dict = {}
_ALL: dict = {}
_PROBLEMS: list = []
_STARTED = [0]


def _problem(text: str) -> None:
    if text not in _PROBLEMS:
        _PROBLEMS.append(text)


def _take(page) -> None:
    state = _PAGES.get(page)
    if state is None or page.is_closed():
        return
    try:
        for script in state["cdp"].send("Profiler.takePreciseCoverage")["result"]:
            path = urlsplit(script["url"]).path
            if not path.endswith(".js"):
                continue
            for f in script["functions"]:
                first = f["ranges"][0]
                if not f["functionName"] and first["startOffset"] == 0:
                    continue                    # the script itself: its top level runs in every page that loads it
                span = (first["startOffset"], first["endOffset"])
                _ALL.setdefault(path, set()).add(span)
                if first["count"]:
                    _RAN.setdefault(path, set()).add(span)
    except Exception as e:                      # a recorder must never break a test
        _problem(f"coverage could not be read: {type(e).__name__}")


def _start(page) -> None:
    try:
        cdp = page.context.new_cdp_session(page)
        cdp.send("Profiler.enable")
        cdp.send("Profiler.startPreciseCoverage", {"callCount": False, "detailed": False})
    except Exception as e:
        _problem(f"coverage could not be started: {type(e).__name__}")
        return
    state = {"cdp": cdp, "expected": 0, "read_at_close": False}
    _PAGES[page] = state
    _STARTED[0] += 1

    def loaded(_page):
        if not state["expected"]:
            _problem("a document was loaded by something that is not goto, reload, back, forward or set_content")

    def closed(_page):
        if not state["read_at_close"]:
            _problem("a page was closed without its coverage being read")

    page.on("domcontentloaded", loaded)
    page.on("close", closed)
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
    if _OUT:
        install()


def pytest_runtest_teardown(item):
    for page in list(_PAGES):
        _take(page)


def pytest_unconfigure(config):
    if _OUT:
        with open(os.path.join(_OUT, f"js.{os.getpid()}.json"), "w", encoding="utf-8") as fh:
            json.dump(record(), fh)
