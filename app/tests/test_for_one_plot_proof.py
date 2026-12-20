"""The proof of "this plot only" (D-1456, D-1469, D-1475, D-1514, D-1612): a step written for ONE plot, at a table (T1), a named T2 and a named T3 that other plots read too.

The world is `test_export_audited_tables.world_of(shared_t3=True)`: the join C (tier 1), its named T2 `c_t2`, the named T3 `p_steps_t3`; three plots: `p_plain` reads `c_t2`, `p_steps` and `p_other` read
`p_steps_t3`. So C and `c_t2` are read by all three plots and `p_steps_t3` by two. For a step for one plot at each of the three places it is proved that:
- the other plots read what they read before: no table of theirs changed (the original files of the export equal those of an export with no step), HOME draws them from the original;
- the table HOME shows for the plot (`PlaceAudit`) equals the table the export writes for it;
- the audit copy written out and built FRESH in another folder gives the same table;
- the bin (the step removed) gives the original recipe again, and the plot is drawn from the original;
- the step as the session stores it (JSON) is the step: the same table, and a hash that would show a change of the plot (Save, Restore and import carry `for_plot` and check the hash, D-1330).

Mutation index (each seen failing): MUTATION P1 `audit_places.audit_copy_for` ignores `for_plot` (the step is written at the shared place: the other plots change); MUTATION P2 the stored step loses
`for_plot` (the round trip test).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_for_one_plot_proof.py -q
"""
import json

import polars as pl
import pytest
import yaml

from app.modules.audit_places import audit_copy_for
from app.modules.session_manager import normalise_audit_steps
from app.tests.test_export_audited_tables import audited_names, export, home_table, step, tsv, world_of
from utils import table_keys
from utils.table_keys import audit_steps_hash, clear_data_analysis_recipe_cache

PLOTS = ["p_plain", "p_steps", "p_other"]
CASES = [("T1:C", "p_steps"), ("T2:c_t2", "p_plain"), ("T3:p_steps_t3", "p_other")]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def raw_of(world):
    return yaml.safe_load((world.data_analysis_recipes_dir / "tiny.yaml").read_text())


def plot_table(world, plot):
    return world.orch.materialize_plot_table("tiny", plot, world.anchors).collect()


def same(a: pl.DataFrame, b: pl.DataFrame) -> bool:
    return a.columns == b.columns and a.cast(pl.String).rows() == b.cast(pl.String).rows()


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:      # undone at the end of the fixture: the export harness patches reactive.Effect and render.download
        return export(tmp_path_factory.mktemp("plain"), mp, [], shared_t3=True)


@pytest.mark.parametrize("place, plot", CASES)
def test_a_step_for_one_plot_changes_that_plot_only_and_home_the_export_and_a_fresh_run_agree(tmp_path, monkeypatch, plain, place, plot):
    others = [p for p in PLOTS if p != plot]
    node = step(place, op="ne", value=4, reason="s4 failed, this plot only", for_plot=plot)
    plain_members, _ = plain
    members, world = export(tmp_path / "one", monkeypatch, [node], shared_t3=True)

    # the other plots: nothing of theirs changed (their original files are those of an export with no step) and HOME draws them from the original
    originals = [n for n in members if n.startswith(("C/", "T/")) and n.endswith(".tsv") and not n.endswith("_audited.tsv")]
    assert originals and all(members[n] == plain_members[n] for n in originals), [n for n in originals if members[n] != plain_members[n]]
    assert audited_names(members) and all(f"audit_for_{plot}" in n for n in audited_names(members)), audited_names(members)
    before = {p: plot_table(world, p) for p in others}
    for other in others:
        assert home_table(world, [node], other) is None, other
        assert same(plot_table(world, other), before[other])

    # the table HOME shows for the plot equals the table the export writes for it
    home = home_table(world, [node], plot)
    assert home is not None and "s4" not in home["sample_id"].to_list()
    exported = tsv(members, audited_names(members)[-1])
    assert exported.columns == home.columns and exported["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list()

    # the audit copy written out as a recipe and built fresh, in another folder, gives the same table
    audit = audit_copy_for(raw_of(world), [node])
    fresh = world_of(tmp_path / "fresh", shared_t3=True)
    (fresh.data_analysis_recipes_dir / "tiny.yaml").write_text(yaml.safe_dump(audit.recipe, sort_keys=False, allow_unicode=True))
    clear_data_analysis_recipe_cache()
    assert same(plot_table(fresh, plot), home)
    for other in others:
        assert same(plot_table(fresh, other), before[other]), other

    # the bin: with the step removed the copy is the original recipe and every plot is drawn from the original
    assert audit_copy_for(raw_of(world), []).recipe == raw_of(world)
    assert all(home_table(world, [], p) is None for p in PLOTS)


@pytest.mark.parametrize("place, plot", CASES)
def test_the_step_as_the_session_stores_it_is_the_step(tmp_path, monkeypatch, place, plot):
    """Save, Restore and the import of a session carry the node as JSON (`audit_pipeline`, hashed by `audit_steps_hash`). MUTATION P2: a node that loses `for_plot` on the way."""
    world = world_of(tmp_path, shared_t3=True)
    node = step(place, op="ne", value=4, for_plot=plot)
    stored = json.loads(json.dumps(normalise_audit_steps([node])))
    assert stored == [node] and stored[0]["for_plot"] == plot
    assert same(home_table(world, stored, plot), home_table(world, [node], plot))
    lost = [{k: v for k, v in node.items() if k != "for_plot"}]
    assert audit_steps_hash(lost, {}) != audit_steps_hash(stored, {}), "a change of the plot a step reaches changes the hash that Restore checks"
    assert table_keys.audit_steps_hash(stored, {}) == audit_steps_hash([node], {})
