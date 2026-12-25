"""app/tests/test_after_flush_writes_reach_the_page.py
What the app relies on in Shiny (D-0768, D-1412): a callback given to `session.on_flushed` runs after the outputs are
sent, and what it writes or queues there reaches the page by itself. Two places lean on it: the plot issue reporter
(a `reactive.Value` written after a render, `plot_issue_reporter.py`) and the filter form (the choices of a long list
sent after the box is on the page, `filter_and_audit_handlers.py`). With Shiny 1.6.0 nothing left without one more
flush that the app had to ask for itself (the removed module `flush_now.py`); this test fails there.

A real Shiny session over an in-memory connection: no browser, and no flush asked for by the test.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_after_flush_writes_reach_the_page.py -q
"""
from __future__ import annotations

import asyncio
import json

from shiny import App, reactive, render, ui
from shiny._connection import MockConnection


class Page(MockConnection):
    """The connection of one page: what the app sends is kept, what the page sends is put in by the test."""

    def __init__(self):
        super().__init__()
        self.sent: list[dict] = []

    async def send(self, message: str) -> None:
        self.sent.append(json.loads(message))


def _server(input, output, session):
    late = reactive.value("early")
    asked: list[bool] = []

    @render.text
    def drawn():
        if input.go() and not asked:
            asked.append(True)

            def after():
                late.set("written after the flush")
                ui.update_text("box", value="queued after the flush", session=session)

            session.on_flushed(after, once=True)
        return "drawn"

    @render.text
    def reader():
        return late.get()


async def _what_the_page_got() -> list[dict]:
    app = App(ui.page_fluid(ui.input_checkbox("go", "go"), ui.input_text("box", "box"), ui.output_text("drawn"), ui.output_text("reader")), _server)
    page = Page()
    session = app._create_session(page)
    running = asyncio.create_task(session._run())
    outputs = {".clientdata_output_drawn_hidden": False, ".clientdata_output_reader_hidden": False}
    page.cause_receive(json.dumps({"method": "init", "data": {"go": False, "box": "", **outputs}}))
    await asyncio.sleep(0.5)      # the page is up and quiet
    page.cause_receive(json.dumps({"method": "update", "data": {"go": True}}))
    for _ in range(100):      # up to 5 s; nothing else wakes the app
        await asyncio.sleep(0.05)
        if _values(page, "reader")[-1:] == ["written after the flush"] and _input_messages(page):
            break
    page.cause_disconnect()
    await asyncio.wait_for(running, 5)
    return page.sent


def _values(page, name: str) -> list:
    sent = page.sent if isinstance(page, Page) else page
    return [m["values"][name] for m in sent if name in m.get("values", {})]


def _input_messages(page) -> list:
    sent = page.sent if isinstance(page, Page) else page
    return [x for m in sent for x in m.get("inputMessages", [])]


def test_a_value_written_and_a_message_queued_after_a_flush_reach_the_page_by_themselves():
    sent = asyncio.run(_what_the_page_got())
    assert _values(sent, "reader") == ["early", "written after the flush"]
    assert [(m["id"], m["message"]["value"]) for m in _input_messages(sent)] == [("box", "queued after the flush")]
