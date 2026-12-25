# @deps
# provides: class:PageStaysConnected, function:keep_pages_connected
# consumes: shiny (App.starlette_app), the web server's connection object (uvicorn: `ping_timeout`)
# consumed_by: app/src/main.py, app/tests/test_page_stays_connected.py
# @end_deps
"""app/modules/page_connection.py
A page stays connected while the app works, however long the work takes.

Why (TEMPLATE-CHANGE-STALL, 2026-12-19): uvicorn sends a "ping" to every page 20 s after the last answer and closes the connection when the "pong" is not
READ within another 20 s. The opening of a recipe (D-0326) builds every table and draws every plot in the server's one event loop, and uvicorn reads nothing from a
page while an input of that page waits for the app. So a ping that left just before a long step was judged unanswered at its end, although the browser had answered at
once. The page was then dead: grey, the cover of the opening still on it, `shiny-busy` for ever, the recipe not shown.

Since Shiny 1.9 the app reads the page's messages while effects run, and with uvicorn's default implementation (`websockets-sansio`) the scene of the test keeps the page without this module.
Its `websockets` implementation still closes it, so the module stays (`app/tests/test_page_stays_connected.py`).

What: the connection keeps sending its pings (they keep a proxy from closing a quiet connection, and let the system notice a page that is gone), but a late pong
closes nothing. A page that is closed or reloaded is told by the browser itself, as before; a computer that vanished without a word is noticed by the system's TCP
limit instead of after 20 s.

Why here and not in the start command: the app is started by `shiny run`, by the release's `launch.py`, in the container and by hosting services; `shiny run` has no option for it.
The server hands the app its `receive` as a method of the connection object, and that object holds the limit (`ping_timeout`, the same name in every web-socket class of uvicorn).
Moving the build to a thread, or giving the event loop short pauses, would not help: the pong stays unread as long as an input waits.
"""
from __future__ import annotations

import logging

_log = logging.getLogger(__name__)


class PageStaysConnected:
    """ASGI middleware: switches off the pong limit of each page's connection, before the first ping. Everything else passes unchanged."""

    def __init__(self, app):
        self.app = app
        self._told = False

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            connection = getattr(receive, "__self__", None)
            if hasattr(connection, "ping_timeout"):
                connection.ping_timeout = None
            elif not self._told:
                self._told = True
                _log.warning("The web server gives no access to the limit of its keepalive: a page can lose its connection when one step of the app takes longer than that limit.")
        await self.app(scope, receive, send)


def keep_pages_connected(app) -> None:
    """Add the middleware to a Shiny app; call it where the app is made, before it starts."""
    app.starlette_app.add_middleware(PageStaysConnected)
