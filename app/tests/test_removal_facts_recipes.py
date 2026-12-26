"""What a removal takes away from a figure, on small real recipes: the cases where a sentence would be false (a plot filter, a step after the grouping, an applied step at the grouped place, two
conditions, two tables, an added line the recipe leaves out). Built by the engine of "Try", as HOME does.

# @deps
# consumes: app/modules/audit_trial.py, app/modules/removal_facts.py
# @end_deps
"""
import contextlib
import io

import pytest
import yaml

from app.modules import audit_trial as AT
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.removal_facts import trial_lines
from app.modules.session_manager import make_audit_step
from app.shared.build import tier1_path_for
from utils.entity_words import entity_words
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROWS = [("s1", "X", 99), ("s1", "X", 80), ("s2", "X", 99), ("s3", "X", 99), ("s4", "R", 99), ("s5", "X", 50)]


def _schema(label):
    return {"ui_label": label, "source": {"type": "local_tsv"}, "null_values": [""], "strip": True, "completion": {"marker": f"{label}_not_in_original_data", "meaning": "an added line"},
            "input_fields": {"sample_id": {"original_name": "sample_id", "type": "String", "ui_label": "Sample", "is_entity_id": True},
                             "gene": {"original_name": "gene", "type": "String", "ui_label": "Gene"},
                             "identity": {"original_name": "identity", "type": "Float64", "ui_label": "Identity"}},
            "tier1": {"steps": []}}


def _count(table, *extra, before=()):
    return {"ui_label": f"Counts {table} {len(extra)}", "from": table,
            "steps": [*before, {"action": "polars_group_by", "by": ["gene"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}, *extra]}


def _plot(label, table, **more):
    return {"ui_label": label, "from": table, "mapping": {"x": "gene"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}], **more}


class Recipe:
    def __init__(self, root, tables: dict, places: dict, plots: dict):
        self.root = root
        schemas = {name: _schema(name) for name in tables}
        for name, (table, spec) in places.items():
            schemas[table].setdefault("tier2", {})[name] = spec
        recipe = {"id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "r", "contact": "x", "version": "1.0"},
                  "data_schemas": schemas, "analysis_groups": {"g": {"ui_label": "g", "plots": plots}}}
        for name, rows in tables.items():
            (root / f"{name}.tsv").write_text("sample_id\tgene\tidentity\n" + "".join("\t".join("" if v is None else str(v) for v in row) + "\n" for row in rows))
        (root / "r.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False))
        (root / "r.data.yaml").write_text(yaml.safe_dump({"recipe_id": "r", "tables": {name: {"path": f"{name}.tsv"} for name in tables}}))

    def say(self, tried, applied=()):
        clear_data_analysis_recipe_cache()
        orch = DataOrchestrator(self.root)
        loaded = load_data_analysis_recipe(self.root / "r.yaml")
        with contextlib.redirect_stdout(io.StringIO()):
            for table in loaded.raw["data_schemas"]:
                orch.materialize_tier1("r", table, tier1_path_for(self.root / "a", "r", table)).collect()
            plans = compose_plan_book(orch, "r", loaded, build_graph(loaded.raw))
            trial = AT.PlaceTrial(orch, PlaceAudit(orch, self.root / "a", self.root / "aa"), self.root / "audit_trial")
            step = lambda place, params: make_audit_step("filter_row", params, reason="r", place=place, started_from="x")
            result = trial.try_step("r", [step(*a) for a in applied], [step(*a) for a in tried], plans)
        assert result.error is None, result.error
        said = [line.text for line in trial_lines(result.figures, result.no_value, entity_words(loaded.raw).short(), lambda node: node[2:])]
        return result, {f.plot: f for f in result.figures}, said


def cond(column, op, value, na="remove", dtype="String"):
    return {"column": column, "op": op, "value": value, "na": na, "dtype": dtype}


@pytest.fixture
def one(tmp_path):
    rare = {"action": "modif_filter", "column": "n", "op": "ge", "value": 2, "na": "remove"}
    return Recipe(tmp_path, {"hits": ROWS}, {"common": ("hits", _count("hits", rare)), "allg": ("hits", _count("hits"))},
                  {"common_fig": _plot("c", "common"), "plot_filtered": _plot("f", "hits", filters=[{"column": "identity", "op": "ge", "value": 90}]), "all_fig": _plot("a", "allg")})


def test_the_plots_own_filters_are_applied_and_the_number_of_all_is_of_what_it_draws(one):
    _, figures, _ = one.say([("T1:hits", cond("sample_id", "ne", "s5"))])
    assert "plot_filtered" not in figures, "s5 (identity 50) is not drawn in the filtered figure: it cannot stop being counted there"
    assert (figures["all_fig"].before, figures["all_fig"].gone) == (5, ("s5",))
    _, figures, _ = one.say([("T1:hits", cond("sample_id", "ne", "s2"))])
    assert (figures["plot_filtered"].before, figures["plot_filtered"].after, figures["plot_filtered"].gone) == (4, 3, ("s2",)), "of the four the filtered figure draws"


def test_after_a_step_that_keeps_only_some_groups_no_id_is_told_as_no_longer_counted(one):
    _, figures, said = one.say([("T1:hits", cond("sample_id", "ne", "s4"))])      # s4 has only the rare gene, which this figure never showed
    assert "common_fig" not in figures and not any("common_fig" in s for s in said), "the figure does not change: nothing is said of it"
    assert figures["all_fig"].gone == ("s4",), "the figure with no such step is still counted"
    _, figures, said = one.say([("T1:hits", cond("sample_id", "ne", "s2"))])
    assert figures["common_fig"].why == "rows_after" and not figures["common_fig"].gone
    assert any("cannot tell" in s and "common_fig" in s for s in said) and not any("no longer" in s and "common_fig" in s for s in said)


def test_an_applied_step_at_the_grouped_place_is_a_step_after_the_grouping(one):
    _, figures, _ = one.say([("T1:hits", cond("sample_id", "ne", "s4"))], applied=[("T2:allg", cond("gene", "ne", "R"))])
    assert "all_fig" not in figures or not figures["all_fig"].gone, "s4 was already not shown"


def test_the_hint_of_the_box_is_not_about_a_line_another_condition_removes(tmp_path):
    recipe = Recipe(tmp_path, {"hits": [("s1", "X", 99), ("s2", None, 50), ("s3", "R", 99)]}, {}, {"p": _plot("p", "hits")})
    result, _, said = recipe.say([("T1:hits", cond("gene", "ne", "R", na="keep")), ("T1:hits", cond("identity", "ge", 90, dtype="Float64"))])
    assert all(number == 0 for _, number in result.no_value) and not any("no value in gene" in s for s in said)


def test_the_lines_without_a_value_of_two_tables_are_added_up(tmp_path):
    recipe = Recipe(tmp_path, {"hits": [("s1", None, 99), ("s2", None, 99), ("s3", "X", 99)], "other": [("s1", None, 99), ("s2", None, 99), ("s3", None, 99), ("s4", "X", 99)]}, {},
                    {"p1": _plot("1", "hits"), "p2": _plot("2", "other")})
    result, _, _ = recipe.say([("T1:hits", cond("gene", "eq", "X")), ("T1:other", cond("gene", "eq", "X"))])
    real = result.no_value
    assert dict(real) == {"gene": 6}, "3 lines of hits (one added for s4) and 3 of other"


def test_an_added_line_the_recipe_leaves_out_before_counting_is_not_in_the_number_of_all(tmp_path):
    only_real = {"action": "modif_filter", "column": "hits_not_in_original_data", "op": "eq", "value": False, "na": "remove"}
    recipe = Recipe(tmp_path, {"hits": [("s1", "X", 99), ("s2", "R", 99)], "other": [("s1", "X", 99), ("s2", "X", 99), ("s4", "X", 99)]},
                    {"real": ("hits", _count("hits", before=(only_real,)))}, {"p": _plot("p", "real")})
    _, figures, _ = recipe.say([("T1:hits", cond("sample_id", "ne", "s1"))])
    assert (figures["p"].before, figures["p"].gone) == (2, ("s1",)), "s4 has only an added line in hits, which this figure never counts"
