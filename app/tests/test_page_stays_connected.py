"""A page keeps its connection while the app works longer than the web server's keepalive limit (TEMPLATE-CHANGE-STALL, 2026-12-19; app/modules/page_connection.py).

What the design expects: an opening that takes long ends with the theater on the page, never with a page that lost its connection. The scene is the one recorded in
the browser (a ping sent, 22 inputs waiting, the pong unread for 27 s), made short: a real uvicorn server with a keepalive of a fraction of a second, a small Shiny
app whose every input takes longer than that, and a client that answers each ping at once, as a browser does.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_page_stays_connected.py -q
"""
from __future__ import annotations

import asyncio
import json
import logging
import socket
import threading
import time
from contextlib import contextmanager

import pytest
import uvicorn
from shiny import App, reactive, ui
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from app.modules.page_connection import PageStaysConnected, keep_pages_connected

INPUTS = 6
WORK_S = 0.4            # one input, longer than the limit below
PING_EVERY_S, PONG_LIMIT_S = 0.1, 0.2


def _slow_app(keep: bool) -> App:
    def server(input, output, session):
        @reactive.effect
        async def _work():
            n = input.n()
            time.sleep(WORK_S)                               # the event loop is blocked, as by a build or a plot
            await session.send_custom_message("done", {"n": n})

    app = App(ui.page_fluid(), server)
    if keep:
        keep_pages_connected(app)
    return app


@contextmanager
def _served(app, ws: str):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, ws=ws, loop="asyncio", log_level="error",
                                           ws_ping_interval=PING_EVERY_S, ws_ping_timeout=PONG_LIMIT_S))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    end = time.monotonic() + 20
    while not server.started:
        assert thread.is_alive() and time.monotonic() < end, "the server did not start"
        time.sleep(0.02)
    try:
        yield f"ws://127.0.0.1:{port}/websocket/"
    finally:
        server.should_exit = True
        thread.join(timeout=20)
        assert not thread.is_alive(), "the server did not stop"


def _answers(url: str) -> list[int]:
    """Send all inputs at once, as a page that was drawn again does; return the inputs the app answered. Raises ConnectionClosed when the server ends the connection."""
    done: list[int] = []
    with connect(url, ping_interval=None) as page:
        page.send(json.dumps({"method": "init", "data": {"n": 0}}))
        for n in range(1, INPUTS + 1):
            page.send(json.dumps({"method": "update", "data": {"n": n}}))
        while INPUTS not in done:
            message = json.loads(page.recv(timeout=20))
            if "done" in message.get("custom", {}):
                done.append(message["custom"]["done"]["n"])
    return done


@pytest.mark.parametrize("ws", ["auto", "websockets-sansio", "websockets"])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_the_page_gets_every_answer_although_the_work_is_longer_than_the_keepalive_limit(ws):
    with _served(_slow_app(keep=True), ws) as url:
        assert _answers(url) == list(range(INPUTS + 1))


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_without_the_middleware_the_server_ends_the_connection():
    """The control: the scene above really is the fault. With Shiny 1.10 it shows with uvicorn's `websockets` implementation; the default one (`auto`, which is `websockets-sansio`) keeps
    such a page, because Shiny now reads the page's messages while the app works (with 1.6.0 every implementation closed it). When no implementation closes such a page any more this
    test fails, and `page_connection.py` can be removed."""
    with _served(_slow_app(keep=False), "websockets") as url:
        with pytest.raises(ConnectionClosed) as closed:
            _answers(url)
    assert closed.value.rcvd.code == 1011 and "keepalive ping timeout" in closed.value.rcvd.reason


class _Connection:
    """The server's side of one page: it holds the limit and gives the app its `receive`."""

    def __init__(self):
        self.ping_timeout = 20.0
        self.messages = [{"type": "websocket.connect"}, {"type": "websocket.disconnect", "code": 1001}]

    async def receive(self):
        return self.messages.pop(0)

    async def send(self, message):
        pass


def test_the_app_itself_switches_the_limit_off():
    """`app/src/main.py` is what every way to start the app serves (`shiny run`, the release, the container, a hosting service)."""
    from app.src.main import app

    page = _Connection()
    scope = {"type": "websocket", "path": "/websocket/", "raw_path": b"/websocket/", "query_string": b"", "root_path": "", "headers": [], "subprotocols": [],
             "scheme": "ws", "client": ("127.0.0.1", 1), "server": ("127.0.0.1", 2), "asgi": {"version": "3.0"}}
    asyncio.run(app(scope, page.receive, page.send))
    assert page.ping_timeout is None


def test_other_requests_are_untouched_and_a_server_without_the_limit_is_told_once(caplog):
    seen = []

    async def inner(scope, receive, send):
        seen.append((scope["type"], receive, send))

    async def receive():
        return {}

    kept = PageStaysConnected(inner)
    connection = _Connection()
    with caplog.at_level(logging.WARNING):
        asyncio.run(kept({"type": "http"}, connection.receive, connection.send))
        assert connection.ping_timeout == 20.0 and not caplog.records
        for _ in range(2):
            asyncio.run(kept({"type": "websocket"}, receive, connection.send))
    assert [kind for kind, _, _ in seen] == ["http", "websocket", "websocket"]
    assert seen[1][1] is receive
    assert len(caplog.records) == 1 and "keepalive" in caplog.text
