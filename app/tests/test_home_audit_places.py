"""The places of Audit mode hold the place the audit made for a step "this plot only" (D-1514, D-1612; FROM-ONEPLOT-TRIAL, second finding of the browser tests).

After a step for one plot is added, the place the audit made for it was nowhere: the band said "No audit step changes this table", the preview listed the dropped column, and the place was no
line of "Path of the data". D-1514 and D-1612 decide that it is a place with its own id and label, shown in the lineage and exported like a named place, and that the plot reads it. So, in Audit mode:
- the lineage and the graph of HOME are those of the recipe PLUS the places the audit made (`audit_places.audited_shape`); in Exploration the originals stay as they are;
- the new place is a line and a dot of the path of the data, with the mark that it holds an audit step, on the place of the plot and not on the shared place the step started from;
- it can be shown, and its table is the one with the step; the plot reads it, so the table the open plot's preview shows is the one the figure is drawn from;
- the place the step started from and the other plots are as they were.

The harness is `home_harness.Home`: the real `home_theater.define_server`, run headless. World: T (read by p_table and, in the join J, by every plot of J), so a step for p_table only makes a place.

Mutation index (each seen failing): MUTATION H1 `_audited_raw` returns the original recipe in Audit mode (the place is not in the graph); MUTATION H2 `effective_place` returns the node's own place (the mark goes to
the shared place); MUTATION H3 `reaches_places` ignores `for_plot` (the shared place and the other plots are said to change).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_audit_places.py -q
"""
import pytest
from shiny import reactive

from app.modules.audit_places import effective_place, reaches_places, steps_changing_place, nodes_reaching_plot
from app.tests.audit_nodes import audit_state, filter_nodes
from app.tests.home_harness import Home, ViewWorld
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
MADE = "T2:audit_for_p_table"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return ViewWorld(tmp_path)


def home_with(world, monkeypatch, nodes, mode="audit", subtab="subtab_p_table"):
    state = audit_state("p_table", nodes, place="T1:T", for_plot=True)
    home = Home(world, monkeypatch, view="T3", mode=mode, flags=AUDIT, subtab=subtab, home_state=state)
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    return home


DROP_SCORE = filter_nodes([], drops=["score"])
KEEP_BIG = filter_nodes([{"column": "score", "op": "ge", "value": 3, "dtype": "Int64", "na": "remove"}])


def lineage_and_graph(home):
    with reactive.isolate():
        lineage, problem = home.lineage_kw["lineage_calc"]()
        return lineage, home.lineage_kw["open_graph"](), problem


def preview_columns(home):
    with reactive.isolate():
        return home.outputs["home_data_preview"]().data.columns


def test_the_place_the_audit_made_is_a_place_of_the_path_of_the_data_in_audit_mode(world, monkeypatch):
    home = home_with(world, monkeypatch, DROP_SCORE)
    lineage, graph, problem = lineage_and_graph(home)
    assert lineage is not None, problem
    node = lineage.node(MADE)
    assert node.n_steps == 1 and node.tier == 2 and node.choosable
    assert (("T1:T", MADE) in lineage.edges) and ((MADE, "P:p_table") in lineage.edges) and not (("T1:T", "P:p_table") in lineage.edges)
    assert graph.plot_from("p_table") == MADE and graph.plot_from("p_join") == "T2:j_t2"


def test_in_exploration_the_originals_stay(world, monkeypatch):
    home = home_with(world, monkeypatch, DROP_SCORE, mode="exploration")
    lineage, graph, _ = lineage_and_graph(home)
    assert MADE not in [n.id for n in lineage.nodes] and not graph.has_node(MADE) and graph.plot_from("p_table") == "T1:T"


def test_without_a_step_for_one_plot_there_is_no_new_place(world, monkeypatch):
    state = audit_state("p_table", DROP_SCORE, place="T1:T")           # a step for every plot
    home = Home(world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table", home_state=state)
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    lineage, graph, _ = lineage_and_graph(home)
    assert all(not n.id.startswith("T2:audit_for") for n in lineage.nodes) and graph.plot_from("p_table") == "T1:T"


def test_the_new_place_can_be_shown_and_its_table_is_the_one_with_the_step(world, monkeypatch):
    home = home_with(world, monkeypatch, DROP_SCORE)
    home.show(MADE)
    assert "score" not in preview_columns(home) and "group" in preview_columns(home)
    with reactive.isolate():
        band = str(home.outputs["shown_band_ui"]())
    assert "Shown: T2: steps for this plot (of T). Audited" in band and "No audit step changes this table" not in band      # the place is the SHOWN one, not the plot's default
    home.show("T1:T")
    assert "score" in preview_columns(home)               # the shared place it started from is not changed
    with reactive.isolate():
        assert "No audit step changes this table" in str(home.outputs["shown_band_ui"]())


def test_the_open_plots_table_in_the_preview_is_the_one_the_figure_is_drawn_from(world, monkeypatch):
    home = home_with(world, monkeypatch, DROP_SCORE)
    with reactive.isolate():
        home.lineage_kw["shown_item"].set(None)
    assert "score" not in preview_columns(home)
    other = home_with(world, monkeypatch, DROP_SCORE, subtab="subtab_p_join")
    with reactive.isolate():
        other.lineage_kw["shown_item"].set(None)
    assert "score" in preview_columns(other)              # the other plot reads the table as it was


def test_a_filter_for_one_plot_shows_its_rows(world, monkeypatch):
    home = home_with(world, monkeypatch, KEEP_BIG)
    home.show(MADE)
    with reactive.isolate():
        rows = home.outputs["home_data_preview"]().data
    assert rows.height and min(rows["score"].to_list()) >= 3
    home.show("T1:T")
    with reactive.isolate():
        assert min(home.outputs["home_data_preview"]().data["score"].to_list()) == 1


def test_the_mark_is_on_the_place_of_the_plot_and_not_on_the_shared_place(world, monkeypatch):
    home = home_with(world, monkeypatch, DROP_SCORE)
    _, graph, _ = lineage_and_graph(home)
    with reactive.isolate():
        node = home.home_state.get()["audit_pipeline"][0]
    assert node["place"] == "T1:T" and effective_place(graph, node) == MADE            # MUTATION H2
    assert [n for n in steps_changing_place(graph, [node], "T1:T")] == []              # MUTATION H3: the shared place is not changed by it
    assert steps_changing_place(graph, [node], MADE) == [node] == steps_changing_place(graph, [node], "P:p_table")
    assert steps_changing_place(graph, [node], "P:p_join") == [] and nodes_reaching_plot(graph, [node], "p_join") == []
    assert nodes_reaching_plot(graph, [node], "p_table") == [node]
    assert reaches_places(graph, {**node, "for_plot": None}, {"T1:T"}) is True and reaches_places(graph, node, {"T1:T"}) is False


def test_a_step_for_every_plot_keeps_its_place(world, monkeypatch):
    node = {**DROP_SCORE[0], "place": "T1:T"}
    state = audit_state("p_table", [node], place="T1:T")
    home = Home(world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table", home_state=state)
    _, graph, _ = lineage_and_graph(home)
    assert effective_place(graph, state["audit_pipeline"][0]) == "T1:T"
    assert steps_changing_place(graph, state["audit_pipeline"], "P:p_join") == state["audit_pipeline"]      # J reads T: it changes


# -- the marks of the lineage panel and the card of the right panel (the places are those of `effective_place`)

def test_the_lineage_panel_marks_the_place_of_the_plot_and_the_card_says_where_it_was_written(world, monkeypatch):
    import asyncio
    import re
    from unittest import mock

    from app.handlers import lineage_handlers
    from app.handlers.audit_stack import _place_banner
    from app.modules.audit_places import audited_shape, plots_below
    from utils.place_names import place_name

    home = home_with(world, monkeypatch, DROP_SCORE)
    _, graph, _ = lineage_and_graph(home)
    effects = {}
    monkeypatch.setattr(reactive, "Effect", lambda fn=None, **k: (effects.setdefault(fn.__name__, fn) and fn) if fn else (lambda f: effects.setdefault(f.__name__, f) and f))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(lineage_handlers.render, "ui", lambda fn=None, **k: fn if fn is not None else (lambda f: f))
    sent = []

    class Session:
        async def send_custom_message(self, name, data):
            sent.append((name, data))

    lineage_handlers.define_server(mock.MagicMock(), mock.MagicMock(), Session(), active_cfg=lambda: home.cfg, in_audit=lambda: True, recipe_plans=lambda: None, home_state=home.home_state,
                                   safe_input=lambda i, k, d: d, lineage_calc=lambda: (None, ""), open_graph=lambda: graph)
    with reactive.isolate():
        asyncio.run(effects["_send_marks"]())
    marks = dict(sent)["lineage_marks"]
    assert marks == {MADE: 1}, marks                                  # MUTATION H2: {"T1:T": 1}

    # the card: "Written at <the place the audit made>", one plot built from there
    with reactive.isolate():
        steps = list(home.home_state.get()["audit_pipeline"])
    raw = audited_shape(home.cfg.raw_config, steps)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(_place_banner(MADE, {MADE: plots_below(graph, [MADE])}, raw)))).strip()
    assert text == f"Written at {place_name(raw, MADE, graph)} 1 plot is built from there On a table." and "T2" in text


def test_the_audited_shape_follows_the_values_of_a_step_not_only_its_id(world, monkeypatch):
    """Same id, place and plot, another value in the condition: the recipe the places are made from holds the new value (the memo key is `nodes_signature`)."""
    nodes = [{**n, "params": {**n["params"], "value": 7001}} for n in KEEP_BIG]
    home = home_with(world, monkeypatch, nodes)
    with reactive.isolate():
        assert "7001" in repr(home.open_recipe["raw"]())
        steps = [{**n, "params": {**n["params"], "value": 7002}} for n in home.home_state.get()["audit_pipeline"]]
        home.home_state.set({**home.home_state.get(), "audit_pipeline": steps})
        home.effects["_sync_shape_key"]()
        text = repr(home.open_recipe["raw"]())
    assert "7002" in text and "7001" not in text
