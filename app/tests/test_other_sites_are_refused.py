"""app/tests/test_other_sites_are_refused.py
The two corrections of Shiny the release must hold, seen on the app itself (`app.src.main.app`, the object every way to start it serves):

- a page of another web site cannot open the app's connection (GHSA-xw4g-jm23-rc4c, PSA-2026-0006); the app's own page, a proxy that says the public host and a
  program that is no browser can;
- the page cannot name a file of the server as if it had uploaded it (GHSA-74pg-mp2r-j78f, PSA-2026-0008).

Both fail with Shiny 1.9.0 and earlier. A real web server on 127.0.0.1; no browser.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_other_sites_are_refused.py -q
"""
from __future__ import annotations

import asyncio
import json

import pytest
from shiny import App, reactive, ui
from shiny._connection import MockConnection
from websockets.exceptions import InvalidStatus
from websockets.sync.client import connect

from app.tests.test_page_stays_connected import _served


def _opens(url: str, headers: dict) -> bool:
    try:
        with connect(url, additional_headers=headers, ping_interval=None) as page:
            return "sessionId" in json.loads(page.recv(timeout=20))["config"]
    except InvalidStatus as refused:
        assert refused.response.status_code == 403, refused.response.status_code
        return False


def test_only_the_apps_own_page_opens_its_connection(monkeypatch):
    from app.src.main import app

    for name in ("SHINY_WEBSOCKET_ALLOWED_ORIGINS", "SHINY_WEBSOCKET_CHECK_ORIGIN", "RS_SERVER_URL"):
        monkeypatch.delenv(name, raising=False)
    with _served(app, "auto") as url:
        host = url.split("/")[2]
        assert _opens(url, {"Origin": f"http://{host}"})
        assert _opens(url, {})      # a program, or Posit Connect's own proxy: no Origin header
        assert _opens(url, {"Origin": "https://lab.example.org", "X-Forwarded-Host": "lab.example.org"})
        assert not _opens(url, {"Origin": "http://elsewhere.example.org"})
        assert not _opens(url, {"Origin": "null"})
        monkeypatch.setenv("SHINY_WEBSOCKET_ALLOWED_ORIGINS", "http://elsewhere.example.org")
        assert _opens(url, {"Origin": "http://elsewhere.example.org"})


@pytest.mark.filterwarnings("ignore")
def test_a_page_cannot_name_a_file_of_the_server_as_its_upload(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("not for the page", encoding="utf-8")
    read: list[str] = []

    def server(input, output, session):
        @reactive.effect
        def _read():
            for info in input.files() or []:
                read.append(secret.read_text(encoding="utf-8") if info["datapath"] == str(secret) else info["datapath"])

    async def scene():
        page = MockConnection()
        session = App(ui.page_fluid(ui.input_file("files", "Files")), server)._create_session(page)
        running = asyncio.create_task(session._run())
        page.cause_receive(json.dumps({"method": "init", "data": {}}))
        page.cause_receive(json.dumps({"method": "update", "data": {"files": [{"name": "a.tsv", "size": 1, "type": "", "datapath": str(secret)}]}}))
        await asyncio.sleep(1)
        page.cause_disconnect()
        await asyncio.wait([running], timeout=5)

    asyncio.run(scene())
    assert read == []
