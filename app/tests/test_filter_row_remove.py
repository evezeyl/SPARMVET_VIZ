"""Every bin of the staged filter rows works, whatever the number of rows (D-1799: a control that is shown does something) - the REAL handler.

The bins are drawn for every row and share ONE input, `filter_remove`: the click says which row, and how many rows the list it was drawn in held.
The script of each button is read from the drawn list, so the test follows the page: what the button sends is what the handler is given.
(The table follows in the browser: `test_shiny_filter_types.py`.)

MUTATION R1 (only the first 50 bins act): the 51st test fails. MUTATION R2 (no check of the number of rows): the old-list test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_row_remove.py -q
"""
import json
import re
from unittest import mock

import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.home_harness import Home, ViewWorld

N = 53


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _row(k: int) -> dict:
    return {"column": "score", "op": "ne", "value": 1000 + k, "dtype": "Int64", "na": "remove"}


class Page:
    def __init__(self, tmp_path, monkeypatch):
        self.home = Home(ViewWorld(tmp_path), monkeypatch)
        self.input = mock.MagicMock()
        self.effect = self.home.filter_handlers(monkeypatch, input_=self.input)["_filter_remove"]
        with reactive.isolate():
            self.home.filters_pending.set([_row(k) for k in range(N)])
            self.home.filters_applied.set([_row(k) for k in range(N)])

    def bins(self) -> dict:
        """{row index: the value its button sends}, read from the drawn list."""
        with reactive.isolate():
            drawn = str(self.home.outputs["filter_rows_ui"]())
        found = re.findall(r'id="filter_remove_(\d+)"[^>]*onclick="[^"]*?\{row: (\d+), of: (\d+)\}', drawn)
        return {int(i): {"row": int(r), "of": int(n)} for i, r, n in found}

    def click(self, value: dict):
        self.input.filter_remove.return_value = json.loads(json.dumps(value))
        with reactive.isolate():
            self.effect()

    def values(self):
        with reactive.isolate():
            return ([r["value"] - 1000 for r in self.home.filters_pending.get()], [r["value"] - 1000 for r in self.home.filters_applied.get()])


@pytest.fixture
def page(tmp_path, monkeypatch):
    return Page(tmp_path, monkeypatch)


@pytest.mark.parametrize("row", [0, 26, 50, N - 1])
def test_the_bin_of_any_row_removes_that_row_and_no_other(page, row):
    bins = page.bins()
    assert sorted(bins) == list(range(N)), "a bin for every row, each sending its own row"
    page.click(bins[row])
    left = [k for k in range(N) if k != row]
    assert page.values() == (left, left)


def test_a_second_click_on_a_list_that_has_changed_removes_nothing(page):
    old = page.bins()[10]
    page.click(old)
    after = page.values()
    page.click(old)          # before the list was drawn again: row 10 is another filter now
    assert page.values() == after and 11 in after[0]
