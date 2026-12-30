"""The recipe a view works on is ONE value, written only when it changes (HOME-TABS-DRAWN-TWICE).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_open_recipe_value.py -q

The selector is mounted after HOME's first draw: its input goes from "not there" to the recipe the app already used. A reader of the input was run again by that step, so HOME drew
its tabs twice and undid a click made in between. These tests run the real effect of `open_recipe_handlers` with real reactive values and count the runs of a reader.

# @deps
# consumes: app/handlers/open_recipe_handlers.py (define_server), app/handlers/*.py and app/src/server.py (read as text)
# @end_deps
"""
import asyncio
import re
from collections import Counter
from pathlib import Path

import pytest
from shiny import reactive

from app.handlers.open_recipe_handlers import define_server
from app.modules.orchestrator_helpers import safe_input

ROOT = Path(__file__).resolve().parents[2]


class View:
    """The selector as an input (None: not on the page), the shared value, the real writer and one reader."""

    def __init__(self, default):
        self.selector = reactive.Value(None)
        self.chosen = reactive.Value(default)
        self.seen: list = []
        inputs = type("Inputs", (), {"data_analysis_recipe_id": lambda _self: self.selector()})()
        define_server(inputs, None, None, safe_input=safe_input, chosen_recipe=self.chosen)

        @reactive.Effect
        def _reader():
            self.seen.append(self.chosen())

        self.reader = _reader

    async def report(self, value):
        with reactive.isolate():
            # a new string object each time, as the browser sends it: a reactive value compares by identity, so the same object would hide a write without a guard
            self.selector.set(value if value is None else "".join([value[:1], value[1:]]))
        await reactive.flush()


def run(default, *reports) -> list:
    """What the reader saw, run by run: at the start, then after each report of the selector."""
    async def play():
        view = View(default)
        await reactive.flush()
        for value in reports:
            await view.report(value)
        view.reader.destroy()
        return view.seen
    return asyncio.run(play())


@pytest.mark.parametrize("default, reports, seen", [
    ("recipe_a", ["recipe_a"], ["recipe_a"]),                                  # the selector arrives with the recipe already used: no second run
    (None, [""], [None]),                                 # no recipe named, the selector arrives on the empty choice: no second run
    ("recipe_a", [], ["recipe_a"]),                                     # a hidden selector never reports: the deployment's recipe stays
    ("recipe_a", ["recipe_b"], ["recipe_a", "recipe_b"]),                             # the selector arrives with another recipe (the named one is not offered)
    (None, ["", "recipe_a"], [None, "recipe_a"]),
    ("recipe_a", ["recipe_a", "recipe_b", "recipe_a"], ["recipe_a", "recipe_b", "recipe_a"]),              # a quick change there and back
    ("recipe_a", ["recipe_a", ""], ["recipe_a", None]),                        # back to the empty choice
    ("recipe_a", ["recipe_b", None], ["recipe_a", "recipe_b"]),                       # the selector leaves the page: the value stays
])
def test_a_reader_runs_again_only_when_the_recipe_changes(default, reports, seen):
    assert run(default, *reports) == seen


def test_a_reader_registered_before_the_writer_never_meets_the_recipe_that_was_left():
    """The writer runs before the other effects of the same message (its priority). Without it, or with a low one, a reader that was registered before the writer
    runs first: it sees the new choice of the selector beside the recipe that was just left, and would act on that one."""
    async def play():
        selector = reactive.Value(None)
        chosen = reactive.Value("recipe_a")
        seen: list = []

        @reactive.Effect
        def _early_reader():
            if selector() is not None:
                seen.append((selector(), chosen()))

        inputs = type("Inputs", (), {"data_analysis_recipe_id": lambda _self: selector()})()
        define_server(inputs, None, None, safe_input=safe_input, chosen_recipe=chosen)
        await reactive.flush()
        with reactive.isolate():
            selector.set("recipe_b")
        await reactive.flush()
        _early_reader.destroy()
        return seen

    assert asyncio.run(play()) == [("recipe_b", "recipe_b")]


def test_only_the_server_asks_for_the_deployments_recipe_and_only_the_writer_follows_the_selector():
    """A reader that reads the selector with the deployment's recipe as fallback brings the second draw back."""
    handlers = list((ROOT / "app" / "handlers").glob("*.py"))
    asks = {p.name for p in [*handlers, ROOT / "app" / "src" / "server.py"] if "get_default_data_analysis_recipe" in p.read_text()}
    assert asks == {"server.py"}
    reads = {p.name for p in handlers if re.search(r"\brecipe_choice\(", p.read_text())}
    assert reads == {"open_recipe_handlers.py"}


def test_no_new_place_reads_the_recipe_selector():
    """The open recipe is the value `chosen_recipe`. These places read the selector itself on purpose (the writer, the recipe gate which judges the page's choice, the export which compares with the
    page, the tie key of the chooser); one more direct read, in any file of the app, must be looked at."""
    read = re.compile(r"""(?:safe_input\(\s*(?:input_obj\s*=\s*)?(?:session\.)?input,\s*(?:key\s*=\s*)?|getattr\(\s*(?:session\.)?input,\s*|\binput\.|\binput\[\s*)["']?(?:data_analysis_recipe_id\b|EXPORT_RECIPE_SELECTOR\b)""")
    found = Counter()
    for path in (ROOT / "app").rglob("*.py"):
        if "tests" not in path.parts:
            found[path.name] += len(read.findall(path.read_text()))
    assert +found == {"open_recipe_handlers.py": 1, "recipe_gate_handlers.py": 4, "export_handlers.py": 1, "home_theater.py": 1}
