"""The tick "keep the rows with no value" belongs to one condition of the filter form (NA-RULE-63), the REAL `filter_na_ui` of the filter handlers on the real HOME readers.

After Reset, and for another column, operator, table shown or recipe, the tick starts at the default of the operator; "+ Add" leaves it as it is; a return from another user space
(HOME-RETURN-STATE) draws it again as the user left it, for the same condition only.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_na_tick_condition.py -q
"""
import asyncio

import pytest
from shiny import reactive, ui

from app.tests.home_harness import Home, ViewWorld
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class Tick:
    """The tick as the page holds it: drawn by a REAL reactive effect (so only a real dependency draws it again), reported back by the page, set by a click."""

    def __init__(self, tmp_path, monkeypatch):
        real_effect = reactive.Effect
        self.visits = reactive.Value(0)
        self.inputs = {"fb_col": reactive.Value("score"), "fb_op": reactive.Value("eq"), "fb_na": reactive.Value(None)}
        self.home = Home(ViewWorld(tmp_path), monkeypatch)
        plain = self.home.readers["safe_input"]
        self.home.readers["safe_input"] = lambda i, key, default: self._read(key, default) if key in self.inputs else plain(i, key, default)
        self.home.readers["home_visits"] = self.visits.get
        self.effects = self.home.filter_handlers(monkeypatch)
        self.drawn = []
        self.loop = asyncio.new_event_loop()
        self.live = []
        if "_signal_na_condition" in self.effects:
            self.live.append(real_effect(priority=10)(self.effects["_signal_na_condition"]))

        def draw():
            html = str(self.home.outputs["filter_na_ui"]())
            self.drawn.append("checked" in html.split('type="checkbox"')[1].split(">")[0])
        self.live.append(real_effect(draw))
        self.settle()

    def _read(self, key, default):
        value = self.inputs[key]()
        return default if value is None else value

    def settle(self):
        """Run what was invalidated; the page then reports the tick of a new draw."""
        before = len(self.drawn)
        self.loop.run_until_complete(reactive.flush())
        if len(self.drawn) > before:
            with reactive.isolate():
                self.inputs["fb_na"].set(self.drawn[-1])
            self.loop.run_until_complete(reactive.flush())

    def set(self, **inputs):
        for key, value in inputs.items():
            self.inputs[key].set(value)
        self.settle()

    def click(self):
        with reactive.isolate():
            ticked = self.inputs["fb_na"].get()
        self.set(fb_na=not ticked)

    def come_back(self):
        with reactive.isolate():
            self.visits.set(self.visits.get() + 1)
        self.settle()

    def shown(self) -> bool:
        with reactive.isolate():
            return self.inputs["fb_na"].get()

    def close(self):
        for effect in self.live:
            effect.destroy()
        self.loop.close()


@pytest.fixture
def tick(tmp_path, monkeypatch):
    made = Tick(tmp_path, monkeypatch)
    yield made
    made.close()


def _against_the_default(tick):
    assert tick.shown() is False          # "=" removes the rows with no value
    tick.click()
    assert tick.shown() is True


def test_a_click_on_the_tick_draws_nothing_and_a_return_keeps_it(tick):
    draws = len(tick.drawn)
    _against_the_default(tick)
    assert len(tick.drawn) == draws
    tick.come_back()
    assert len(tick.drawn) == draws + 1 and tick.shown() is True


@pytest.mark.parametrize("change", [
    lambda t: t.set(fb_col="sample_id"),
    lambda t: t.set(fb_op="ge"),
    lambda t: (t.home.set(view="T1"), t.settle()),
], ids=["another column, same operator", "another operator", "another table shown"])
def test_another_condition_starts_at_the_default_also_after_a_return(tick, change):
    _against_the_default(tick)
    change(tick)
    assert tick.shown() is False
    tick.come_back()
    assert tick.shown() is False
    tick.home.set(view="T3")
    tick.set(fb_col="score", fb_op="eq")
    assert tick.shown() is False          # the earlier condition again is a new one too


def test_reset_starts_the_next_condition_at_the_default(tick, monkeypatch):
    for name in ("update_selectize", "update_text"):
        monkeypatch.setattr(ui, name, lambda *a, **k: None)      # no session in a headless run
    _against_the_default(tick)
    with reactive.isolate():
        tick.effects["_filter_reset"]()
    tick.settle()
    assert tick.shown() is False
    tick.come_back()
    assert tick.shown() is False


def test_add_keeps_the_tick_while_the_form_shows_the_same_condition(tick):
    _against_the_default(tick)
    tick.home.inputs["fb_value"] = 4
    tick.home.inputs.update(tick.home.box_sent())
    with reactive.isolate():
        tick.effects["_filter_add_row"]()
    tick.settle()
    assert tick.shown() is True          # as on the row just added
    with reactive.isolate():
        tick.effects["_filter_add_row"]()
        rows = tick.home.filters_pending.get()
    tick.settle()
    assert [r["na"] for r in rows] == ["keep", "keep"]      # a second "+ Add" stages the same choice, not the opposite one
    tick.set(fb_col="sample_id")
    assert tick.shown() is False
