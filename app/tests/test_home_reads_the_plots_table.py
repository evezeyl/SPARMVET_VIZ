"""HOME reads the table of a plot through the place its `from:` names (a named T3, a named T2 or a table; D-1425, D-1426): `DataOrchestrator.materialize_plot_table`.

The real `home_theater.define_server` is run with every part a fake except the recipe, the orchestrator and the keys; the two readers
HOME hands to the filter handlers (`_resolve_active_lf`, `_table_identity`) are captured and called, so the wiring of HOME's reader is
run without a browser (the plot render itself is run by the browser tests).

What is proved: the data choice T2:c_t2 shows the stored named T2 for every plot; T3 and the plot read the plot's table (the named T3 it reads, its steps
applied); a plot that reads no named T3 is untouched in both; the filter form's table identity holds the key of the file of the place on T3 only; an entry
that is not a plot of the open recipe is refused with a plain error and never read as another table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_reads_the_plots_table.py -q
"""
import copy

import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.t3_audit_engine import dialog_rows_signature, stored_table_identity
from app.tests.home_harness import Home as _Home
from app.tests.plot_table_world import KEEP_FROM_2, T2_ID, Tier3World, ids

T2V = f"T2:{T2_ID}"      # the data choice of the named T2 of C


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def Home(tmp_path, monkeypatch, view: str, tier2=()):
    """The real HOME with the data choice `view` (a plot "p_steps" that reads the named T3 `p_steps_t3` and "p_plain" that reads the table before it, both on the join C)."""
    return _Home(Tier3World(tmp_path, tier2=tier2), monkeypatch, view=view, subtab="subtab_p_steps")


def test_t3_and_the_plot_read_the_plots_table_and_t2_still_reads_the_stored_tier2(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch, "T3")
    steps_table = home.read("p_steps")                  # the data choice T3: the default tier is the choice's
    assert ids(steps_table) == ["s3", "s4", "s5"] and "group" not in steps_table.columns
    assert ids(home.read("p_steps", tier="T3")) == ["s3", "s4", "s5"], "a plot asks for T3 explicitly: the table the plot reads"
    result = home.read("p_steps", tier=T2V)
    assert ids(result) == ["s1", "s2", "s3", "s4", "s5"] and "group" in result.columns, "T2 is the stored Tier 2"
    assert ids(home.read("p_plain", tier="T3")) == ["s1", "s2", "s3", "s4", "s5"] and "group" in home.read("p_plain", tier="T3").columns


def test_the_default_tier_follows_the_data_choice_and_t1_is_not_changed(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch, T2V)
    assert ids(home.read("p_steps")) == ["s1", "s2", "s3", "s4", "s5"], "the choice is T2: the Tier 2 of the table, whatever the plot's steps"
    home = Home(tmp_path / "t1", monkeypatch, "T1")
    t1 = home.read("p_steps")
    assert ids(t1) == ["s1", "s2", "s3", "s4", "s5"] and "group" in t1.columns, "the choice is T1: the table after tier 1, whatever the plot's steps"


def test_an_entry_that_is_not_a_plot_of_the_open_recipe_is_refused_not_read_as_another_table(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch, "T3")
    stranger = copy.deepcopy(home.entry("p_steps"))
    with pytest.raises(RuntimeError, match="is not a place of the open data analysis recipe"):
        with reactive.isolate():
            home.readers["_resolve_active_lf"](stranger, "T3")


def test_the_table_identity_of_the_filter_form_holds_the_plots_key_only_for_a_plot_with_tier3_steps(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch, "T3", tier2=[KEEP_FROM_2])
    with reactive.isolate():
        for plot_id in ("p_steps", "p_plain"):
            home.read(plot_id, tier="T3")                # builds and stores the tables the identity reads
        mine = home.readers["_table_identity"](home.entry("p_steps"), "T3")
        result = home.readers["_table_identity"](home.entry("p_steps"), T2V)
        plain = home.readers["_table_identity"](home.entry("p_plain"), "T3")
        plain_result = home.readers["_table_identity"](home.entry("p_plain"), T2V)
    assert mine[-2] == home.world.keys().plot_key_of("p_steps"), "a plot that reads a named T3: the key of the file of that named T3 is in the identity"
    assert result[-2] is not None and result[-2] != mine[-2], "the named T2 has its own stored file and key, not the key of the named T3 on it"
    assert mine[:2] == result[:2] and mine[3] == result[3], "the Tier 1 file they read is the same"
    assert mine != result, "the named T3 is another table than the named T2"
    assert plain[-2] == result[-2], "a plot that reads the named T2 carries the key of its file"
    assert plain == plain_result, "B1: the same table read through T2 and through T3 has the same identity (the form is not mounted again)"
    assert mine != plain, "two plots on one table, one with the steps of a named T3, are two tables"


def test_the_rows_signature_of_the_filter_form_is_equal_across_a_change_of_view_for_a_plot_without_tier3_steps(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch, "T3", tier2=[KEEP_FROM_2])
    with reactive.isolate():
        for plot_id in ("p_steps", "p_plain"):
            home.read(plot_id, tier="T3")
        sign = lambda plot_id, tier: dialog_rows_signature(home.readers["_table_identity"](home.entry(plot_id), tier), [])
        assert sign("p_plain", T2V) == sign("p_plain", "T3"), "no tier-3 steps: a change of view keeps the signature"
        assert sign("p_steps", T2V) != sign("p_steps", "T3"), "tier-3 steps: T3 is another table, the signature changes"
        assert sign("p_steps", "T3") != sign("p_plain", "T3")


def test_stored_table_identity_holds_the_key_of_the_place_file_and_none_without_a_place(tmp_path):
    import polars as pl
    from app.shared.build import TIER1_KEY_META, TIER3_KEY_META
    t1 = tmp_path / "t.parquet"
    pl.DataFrame({"a": [1]}).write_parquet(t1, metadata={TIER1_KEY_META: "k1"})
    t3 = tmp_path / "t3.parquet"
    pl.DataFrame({"a": [1]}).write_parquet(t3, metadata={TIER3_KEY_META: "K3"})
    plain = stored_table_identity("t", "r", "vk", t1, 0)
    placed = stored_table_identity("t", "r", "vk", t1, 0, t3, TIER3_KEY_META)
    pl.DataFrame({"a": [1]}).write_parquet(t3, metadata={TIER3_KEY_META: "K4"})
    other = stored_table_identity("t", "r", "vk", t1, 0, t3, TIER3_KEY_META)
    assert plain[-2] is None and placed[-2] == "K3" and other[-2] == "K4" and placed != other, "a place file rewritten under another key is another table"
    assert stored_table_identity("t", "r", "vk", t1, 0, tmp_path / "missing.parquet", TIER3_KEY_META)[-2] is None, "a place with no steps stores nothing: its rows are the tier 1's (D-1470)"


def test_the_plot_and_the_original_pane_of_compare_are_drawn_from_the_plots_table_in_every_data_choice(tmp_path, monkeypatch):
    """M1, the render itself (headless: the real `define_server`, the plot render functions it registers, a factory that records the rows it
    is handed). The plot with tier-3 steps is drawn from its 3 kept rows and the plot without from the 5 rows of the Tier 2, whatever the data
    choice: a plot drawn from the Tier 2 of its target (the old reader) fails here. The browser test is `test_shiny_plot_tier3.py`."""
    for view in (T2V, "T3"):
        home = Home(tmp_path / view, monkeypatch, view)
        with reactive.isolate():
            home.outputs["plot_group_p_steps"]()
            home.outputs["plot_group_p_plain"]()
            assert ids(home.drawn["p_steps"]) == ["s3", "s4", "s5"] and "group" not in home.drawn["p_steps"].columns, view
            assert ids(home.drawn["p_plain"]) == ["s1", "s2", "s3", "s4", "s5"], view
            home.drawn.clear()
            home.outputs["plot_group_p_steps_cmp_base"]()
            home.outputs["plot_group_p_plain_cmp_base"]()
            assert ids(home.drawn["p_steps"]) == ["s3", "s4", "s5"], f"Compare's original pane with the data choice {view}"
            assert ids(home.drawn["p_plain"]) == ["s1", "s2", "s3", "s4", "s5"]
