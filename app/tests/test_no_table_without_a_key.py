"""With no recipe open, HOME reads no stored table (ANCHOR-READ-WITHOUT-KEY): every read of a table goes through the key of its data and recipe (ADR-089).

Before, a reader with no plot and no table took the last first table the app had followed, read by its file name alone: the rows of the recipe open before.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_table_without_a_key.py -q
"""

# @deps
# consumes: app/handlers/home_theater.py, app/modules/recipe_open.py (NoRecipeChosen), app/tests/home_harness.py
# @end_deps
from types import SimpleNamespace

import pytest
from shiny import reactive

from app.modules.recipe_open import NoRecipeChosen
from app.tests.home_harness import Home, ViewWorld


def test_with_no_recipe_open_no_table_is_handed_over(tmp_path, monkeypatch):
    home = Home(ViewWorld(tmp_path), monkeypatch)
    with reactive.isolate():
        spec = home.readers["_resolve_active_spec"]("p_join")
        assert home.readers["_resolve_active_lf"](spec).collect().height > 0      # the recipe open: the table of its plot
        home.cfg = SimpleNamespace(raw_config={})      # what `active_cfg` is while no recipe can be read
        with pytest.raises(NoRecipeChosen):
            home.readers["_resolve_active_lf"](None)
        assert home.outputs["home_data_preview"]() is None
