"""The server never sends a value for an output it has just told the page is out of date (`app/modules/stale_outputs.py`).

# @deps
# consumes: app/modules/stale_outputs.py, app/src/server.py
# @end_deps

Why it matters: the page refuses such a value and with it the WHOLE message, every other output in it too. Seen in HOME: the example-data question was answered with "Continue", the answer was
processed, and the recipe never appeared (`test_filters_cleared_on_recipe_change.py`).

These tests run the real Shiny session code with a connection held in memory: the page's messages are fed in, the server's messages are read back and given to `refusals`, which follows the
page's rule for the state of an output (shiny 1.10.0, `outputProgress.ts`). No browser.

The sequence of HOME, in one message of the page: an input the output reads changes, the output's place leaves the page (it is reported hidden), and an answer is clicked whose effect changes
something the output reads.
"""
import ast
import asyncio
import json
from pathlib import Path

from shiny import App, reactive, render, req, ui
from shiny._connection import MockConnection

from app.modules.stale_outputs import send_no_stale_output

REPO = Path(__file__).resolve().parents[2]


class _Page(MockConnection):
    def __init__(self):
        super().__init__()
        self.sent: list[dict] = []

    async def send(self, message: str) -> None:
        self.sent.append(json.loads(message))


def refusals(messages: list[dict]) -> list[str]:
    """What the page would refuse: a value or an error for an output whose last word from the server was "out of date" and not "worked out"."""
    state: dict[str, str] = {}
    refused = []
    for message in messages:
        if "recalculating" in message:
            entry = message["recalculating"]
            state[entry["name"]] = "running" if entry["status"] == "recalculating" else "idle"
        elif message.get("progress", {}).get("type") == "binding":
            entry = message["progress"]["message"]
            state[entry["id"]] = "persistent" if entry.get("persistent") else "invalidated"
        elif "values" in message:
            for name in [*message["values"], *message["errors"]]:
                if state.get(name, "unscheduled") != "idle":
                    refused.append(f"{name}: a value while {state.get(name)}")
                state[name] = "value"
    return refused


def _sent_values(messages: list[dict]) -> list[dict]:
    return [m["values"] for m in messages if "values" in m]


async def _settle(page: _Page) -> None:
    """Until the server has read every message and has sent nothing more for a while."""
    quiet, seen = 0, -1
    for _ in range(2000):
        await asyncio.sleep(0.005)
        await reactive.flush()
        quiet = quiet + 1 if page._queue.empty() and len(page.sent) == seen else 0
        seen = len(page.sent)
        if quiet >= 5:
            return
    raise AssertionError("the server did not come to rest")


def _run(server_function, hidden_flags: list[str], updates: list[dict]) -> list[list[dict]]:
    """Start a session with the outputs `hidden_flags` visible, send each update; returns the messages of the start and of each update."""

    async def scenario():
        app = App(ui.page_fluid(), server_function)
        page = _Page()
        session = app._create_session(page)
        task = asyncio.create_task(session._run())
        first = {"x": 1, **{_hidden(name): False for name in hidden_flags}}
        page.cause_receive(json.dumps({"method": "init", "data": first}))
        await _settle(page)
        steps = [list(page.sent)]
        for data in updates:
            before = len(page.sent)
            page.cause_receive(json.dumps({"method": "update", "data": data}))
            await _settle(page)
            steps.append(page.sent[before:])
        page.cause_disconnect()
        await task
        return steps

    return asyncio.run(scenario())


def _hidden(name: str) -> str:
    return f".clientdata_output_{name}_hidden"


def _server(input, output, session):
    send_no_stale_output(session)
    answers = reactive.value(0)

    @render.text
    def shown():
        return f"x={input.x()} answers={answers()}"

    @render.text
    def broken():
        input.x(), answers()
        raise ValueError("no table")

    @render.text
    def stays():
        return f"x={input.x()}"

    @reactive.effect
    @reactive.event(input.answer)
    def _answer():
        with reactive.isolate():
            answers.set(answers() + 1)


NAMES = ["shown", "broken", "stays"]
# the order of the keys is the order in which HOME's page sent them: the input first, then the places that left the page, then the click
ANSWER_WHILE_LEAVING = {"x": 2, _hidden("shown"): True, _hidden("broken"): True, "answer": 1}


def test_an_output_that_left_the_page_and_went_out_of_date_is_not_sent():
    start, step = _run(_server, NAMES, [ANSWER_WHILE_LEAVING])
    assert refusals(start + step) == []
    values = _sent_values(step)
    assert not any("shown" in v for v in values)
    assert not any("broken" in m["errors"] for m in step if "values" in m)      # a queued error is as stale as a queued value
    assert any(v.get("stays") == "x=2" for v in values), "the rest of the message still reaches the page"


def test_the_output_is_worked_out_again_when_it_comes_back():
    start, step, back = _run(_server, NAMES, [ANSWER_WHILE_LEAVING, {_hidden("shown"): False}])
    assert refusals(start + step + back) == []
    assert [v["shown"] for v in _sent_values(back) if "shown" in v] == ["x=2 answers=1"]


def _cancel_server(input, output, session):
    send_no_stale_output(session)
    again = reactive.value(False)

    @render.text
    def kept():
        req(not again(), cancel_output=True)
        return f"x={input.x()}"

    @reactive.effect
    @reactive.event(input.answer)
    def _answer():
        again.set(True)


def test_the_value_of_an_output_still_on_the_page_is_not_dropped():
    """It is worked out again in the same round and may say "keep what I had": then the value of the first working out is the one the page must get."""
    start, step = _run(_cancel_server, ["kept"], [{"x": 2, "answer": 1}])
    assert refusals(start + step) == []
    assert [v["kept"] for v in _sent_values(step) if "kept" in v] == ["x=2"]


def test_the_app_installs_it():
    tree = ast.parse((REPO / "app" / "src" / "server.py").read_text(encoding="utf-8"))
    server = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "server")
    calls = [node.value.func.id for node in server.body
             if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)]
    assert "send_no_stale_output" in calls
