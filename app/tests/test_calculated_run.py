"""Whether calculated values followed a removal, measured by the engine on a written recipe (`calculated_run`). Every number is counted by hand.

The people: metadata  Norway: Ola Nordmann, Kari Nordmann, Per Hansen; Sweden: Jane Doe.   hits: Ola g1; Kari g1, g2; Per g2; Jane g1.
`n_country` is worked out in the metadata table (Norway 3), before any audit step; `counts` groups the joined lines AFTER the place a step is written at.

# @deps
# consumes: app/modules/calculated_run.py, app/modules/calculated_values.py
# @end_deps
"""
import contextlib
import io

import pytest
import yaml

from app.modules import calculated_run as CR, calculated_values as CV
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import make_audit_step
from app.shared.build import tier1_path_for
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

OLA, KARI, PER, JANE = "Ola Nordmann", "Kari Nordmann", "Per Hansen", "Jane Doe"


def _schema(label, columns, steps=()):
    fields = {c: {"original_name": c, "type": "String", **({"is_entity_id": True} if c == "sample_id" else {})} for c in columns}
    return {"ui_label": label, "source": {"type": "local_tsv"}, "null_values": [""], "strip": True, "completion": {"marker": f"{label}_not_in_original_data", "meaning": "an added line"},
            "input_fields": fields, "tier1": {"steps": list(steps)}}


def _plot(table, **mapping):
    return {"ui_label": table, "from": table, "mapping": mapping, "layers": [{"name": "plotnine_geom_point", "params": {}}]}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    root = tmp_path_factory.mktemp("calculated")
    per_country = {"action": "polars_with_columns", "named_exprs": {"n_country": "pl.len().over('country')"}}
    join = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
    counts = {"action": "polars_group_by", "by": ["country", "gene"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}
    recipe = {"id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "r", "contact": "x", "version": "1.0"},
              "data_schemas": {"hits": _schema("hits", ["sample_id", "gene"])},
              "metadata_schema": _schema("meta", ["sample_id", "country"], [per_country]),
              "joins": {"J": {"ui_label": "J", "from": ["hits", "metadata_schema"], "tier1": {"steps": [join]},
                              "tier2": {"counts": {"ui_label": "counts", "from": "J", "steps": [counts]}}}},
              "analysis_groups": {"g": {"ui_label": "g", "plots": {"lines": _plot("J", x="gene", y="n_country"), "counted": _plot("counts", x="gene", y="n", color="country")}}}}
    (root / "hits.tsv").write_text("sample_id\tgene\n" + "".join(f"{s}\t{g}\n" for s, g in [(OLA, "g1"), (KARI, "g1"), (KARI, "g2"), (PER, "g2"), (JANE, "g1")]))
    (root / "meta.tsv").write_text("sample_id\tcountry\n" + "".join(f"{s}\t{c}\n" for s, c in [(OLA, "Norway"), (KARI, "Norway"), (PER, "Norway"), (JANE, "Sweden")]))
    (root / "r.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False))
    (root / "r.data.yaml").write_text(yaml.safe_dump({"recipe_id": "r", "tables": {"hits": {"path": "hits.tsv"}, "metadata_schema": {"path": "meta.tsv"}}}))
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(root)
    loaded = load_data_analysis_recipe(root / "r.yaml")
    with contextlib.redirect_stdout(io.StringIO()):
        orch.materialize_tier1("r", "J", tier1_path_for(root / "a", "r", "J")).collect()
    yield root, orch, loaded
    clear_data_analysis_recipe_cache()


def measured(world, place, column, op, value, **kwargs):
    root, orch, _ = world
    node = make_audit_step("filter_row", {"column": column, "op": op, "value": value, "na": "remove"}, reason="r", place=place, started_from="x")
    found = CR.measure(orch, root / "a", root / "audit_trial", "r", [node], **kwargs)
    assert not list((root / "audit_trial").glob("*")), "nothing is left on the disk"
    return found


def test_a_count_worked_out_before_the_removal_did_not_follow_and_one_after_it_did(world):
    found = measured(world, "T1:J", "sample_id", "ne", OLA)
    assert found["lines"] == CV.Verdict(CV.NOT_FOLLOWED, columns=("n_country",)), "Norway still says 3 people, 2 are left"
    assert found["counted"] == CV.Verdict(CV.FOLLOWED, after=True)


def test_a_column_of_the_metadata_and_a_column_of_the_data_table_are_traced(world):
    found = measured(world, "T1:J", "country", "ne", "Sweden")
    assert found["lines"].state == CV.FOLLOWED and found["counted"].state == CV.FOLLOWED, "no Swedish line is left, the count of Norway is of Norway"
    found = measured(world, "T1:J", "gene", "ne", "g2")
    assert found["counted"] == CV.Verdict(CV.FOLLOWED, after=True)
    assert found["lines"].state == CV.FOLLOWED, "a removal of lines does not remove people: Norway keeps its 3"


def test_a_removal_written_after_the_count_did_not_follow_the_metadata_count(world):
    found = measured(world, "T2:counts", "country", "ne", "Sweden")
    assert set(found) == {"counted"} and found["counted"].state == CV.FOLLOWED


def test_the_original_table_is_not_changed_and_a_step_that_removes_nothing_says_nothing(world):
    root = world[0]
    before = {p.name: p.read_bytes() for p in (root / "a").glob("*.parquet")}
    assert measured(world, "T1:J", "sample_id", "ne", "nobody") == {}
    assert measured(world, "T1:J", "sample_id", "ne", OLA)
    assert {p.name: p.read_bytes() for p in (root / "a").glob("*.parquet")} == before


def test_the_time_limit_is_told_and_a_user_who_goes_on_gets_nothing(world):
    found = measured(world, "T1:J", "sample_id", "ne", OLA, limit=-1.0)
    assert {v.why for v in found.values()} == {CV.TOO_LONG}
    assert measured(world, "T1:J", "sample_id", "ne", OLA, stop=lambda: True) is None


def test_a_failure_of_the_run_is_told_at_the_figures_never_silent(world, monkeypatch):
    monkeypatch.setattr(CR, "reference_table", lambda *a, **k: (_ for _ in ()).throw(OSError("disk")))
    found = measured(world, "T1:J", "sample_id", "ne", OLA)
    assert {v.why for v in found.values()} == {CV.NOT_RUN} and len(found) == 2


def test_the_time_limit_is_looked_at_between_the_tables_of_one_figure(world, monkeypatch):
    """The first table of the reference takes the whole time: the figure's table is not built."""
    built, now = [], [0.0]
    real = CR.reference_table

    def slow(run, loaded, folder, node):
        built.append(node)
        now[0] += 100.0
        return real(run, loaded, folder, node)

    monkeypatch.setattr(CR, "reference_table", slow)
    monkeypatch.setattr(CR.time, "monotonic", lambda: now[0])
    found = measured(world, "T1:J", "sample_id", "ne", OLA)
    assert {v.why for v in found.values()} == {CV.TOO_LONG} and built == ["T1:J"]


def test_no_row_step_runs_nothing(world):
    root, orch, _ = world
    assert CR.measure(orch, root / "a", root / "audit_trial", "r", [{"node_type": "drop_column"}]) == {}
