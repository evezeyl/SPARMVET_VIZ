"""HOME's T1 and T2 views in Audit mode show the AUDITED tables (D-0622), the same tables the export writes (D-0619).

Proved headless on the demo `1_test_data_ST22_dummy` and its real data (the engine builds the tables), through `PlaceAudit.place_lazy` (the one function HOME's views of a place call):
- a filter written at the tier 1 of ResFinder: the T1 view of ResFinder is the audited table (the sample is gone, the original has it) and equals what the export writes as `T1_data_audited.tsv`;
  its T2 view is the audited tier 2; a table built from ResFinder (ResFinder_with_metadata, which has no tier-2 steps) shows the audited T1 as its T2 (its T2 is its T1);
- a table no step reaches (MLST, and ResFinder_with_metadata for a step at the tier 2 of ResFinder, which it does not read) is None: the view shows the original, and the badge says so;
- a filter written at the tier 2 of ResFinder: the T1 view stays the original, the T2 view is audited;
- a step at the tier 3 of a plot changes no table: both views are the original;
- nothing committed (Exploration, or no step): None everywhere; a step that cannot run is not the error of a table it does not reach;
- the badge of the view says in words whether the table shown is audited or the original.

Mutation index (each seen failing): MUTATION W1 `place_lazy` returns None (the views show the originals); MUTATION W2 `audited_table_lazy` returns the T1 table for T2 (the T2 view of ResFinder is wrong);
MUTATION W3 `nodes_reaching_node` accepts every place (MLST is not None for a step at ResFinder).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_tier_views.py -q
"""
import polars as pl
import pytest

from app.modules.audit_run import AuditRunError
from app.modules.view_badge import view_badge
from app.tests.test_audit_view import RECIPE_ID, World
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    yield World(tmp_path_factory.mktemp("audit_tier_views"))
    clear_data_analysis_recipe_cache()


def view(world, node, nodes):
    """The table `node` (a place id: `T1:<table>`, `T2:<id>`, `T3:<id>`) shows in Audit mode, or None when no step reaches it (the original is shown)."""
    lazy = world.audit().place_lazy(RECIPE_ID, node, nodes, world.plans)
    return None if lazy is None else lazy.collect()


T2_OF_RESFINDER = "T2:hits_by_gene_count"
T3_OF_RESFINDER = "T3:hits_no_hit_labelled"


def test_a_filter_at_tier1_of_resfinder_shows_the_audited_tier1_and_the_named_tier2_and_equals_the_export_files(world):
    nodes = [world.node(place="T1:ResFinder", value=world.victim)]
    t1, t2 = view(world, "T1:ResFinder", nodes), view(world, T2_OF_RESFINDER, nodes)
    assert world.victim not in t1["sample_id"].to_list() and world.victim not in t2["sample_id"].to_list()
    frames = world.audit().run_of(RECIPE_ID, nodes, world.plans).audited_place_frames()
    assert t1.equals(frames["T1:ResFinder"]) and t2.equals(frames[T2_OF_RESFINDER]), "the view is the table the export writes"
    # the original has the sample: the audited view is a different table, and the original is untouched
    assert world.victim in world.orch.materialize_tier1(RECIPE_ID, "ResFinder", world.anchors / "ResFinder.parquet").collect()["sample_id"].to_list()


def test_a_table_built_from_the_place_shows_the_audited_table(world):
    nodes = [world.node(place="T1:ResFinder", value=world.victim)]
    built = view(world, "T1:ResFinder_with_metadata", nodes)
    # the table starts from the list of samples (item 528): the sample whose hits the step removed keeps one line with no hit
    assert built is not None
    line = built.filter(pl.col("sample_id") == world.victim)
    assert line.height == 1 and line["status"].to_list() == ["no hit"] and line["gene"].to_list() == [None]
    assert "T1:ResFinder_with_metadata" in world.audit().run_of(RECIPE_ID, nodes, world.plans).audited_place_frames(), "the export writes it too"


def test_a_table_no_step_reaches_shows_the_original(world):
    nodes = [world.node(place="T1:ResFinder", value=world.victim)]
    assert view(world, "T1:MLST", nodes) is None
    at_tier2 = [world.node(place=T2_OF_RESFINDER, value=world.victim)]
    assert view(world, "T1:ResFinder", at_tier2) is None, "a step at tier 2 leaves tier 1 as it is"
    t2 = view(world, T2_OF_RESFINDER, at_tier2)
    assert t2 is not None and world.victim not in t2["sample_id"].to_list()
    assert view(world, "T1:ResFinder_with_metadata", at_tier2) is None, "the join reads the tier 1 of ResFinder, which this step does not change"


def test_a_step_at_a_named_tier3_changes_no_table_above_it_and_nothing_committed_changes_nothing(world):
    own = [world.node(place=T3_OF_RESFINDER, value=world.victim)]
    for node in ("T1:ResFinder", T2_OF_RESFINDER, "T1:ResFinder_with_metadata"):
        assert view(world, node, own) is None, node
    assert view(world, "T1:ResFinder", []) is None and view(world, T2_OF_RESFINDER, []) is None


def test_a_step_that_cannot_run_is_not_the_error_of_a_table_it_does_not_reach(world):
    broken = [world.node(place="T1:ResFinder", params={"column": "no_such_column", "op": "ne", "value": "x", "na": "keep"})]
    assert view(world, "T1:MLST", broken) is None, "MLST is not built from ResFinder: the original is shown, the error is not its"
    with pytest.raises(AuditRunError):
        view(world, "T1:ResFinder", broken)


def test_the_badge_says_whether_the_table_shown_is_audited_or_the_original():
    audited = view_badge("T1", "", 0, mode="audit", audit_view=True)
    assert audited.label == "Viewing: T1, audited" and audited.tone == "audited" and any("after the audit steps" in n for n in audited.notes)
    plain = view_badge("T2", "", 0, mode="audit", audit_view=False)
    assert plain.label == "Viewing: T2, original" and plain.tone == "plain" and any("no audit step changes this table" in n for n in plain.notes)
    assert view_badge("T1", "", 0, mode="exploration").label == "Viewing: T1", "Exploration: the original, said as before"
    assert view_badge("SRC", "", 0, mode="audit", audit_view=None, source_table="X").label == "Viewing: Source"
    assert "T3 = T2" in view_badge("T3", "T2", 0, mode="exploration").notes, "the equality remark of a table that is the place a plot reads stays"


def test_the_badge_of_a_trial_says_trial_and_never_that_the_table_is_the_original():
    """Walk 2026-12-05, finding 7 (the ledger line of the trial: the item shown says TRIAL in words where the tried step changes it): the data of a trial is neither the original nor audited. The note
    that said "no audit step changes this table: this is the original" stood beside 52 rows of the trial while the original has 57. MUTATION T1: `trial_words` ignored -> this fails."""
    words = "TRIAL: Nothing applied, saved, nor exported."
    for view in ("T1", "T2"):
        badge = view_badge(view, "", 0, mode="audit", audit_view=False, trial_words=words, total_rows=52)
        assert badge.label == "TRIAL, not applied" and badge.tone == "trial", badge
        assert words in badge.notes and "52 rows" in badge.notes, badge.notes
        assert not any("original" in n or "audit step changes" in n for n in badge.notes), badge.notes
    t3 = view_badge("T3", "T2", 0, mode="audit", audited_steps=2, trial_words=words, total_rows=10)
    assert t3.label == "TRIAL, not applied" and not any("audited step" in n or "T3=T2" in n for n in t3.notes), t3.notes
    assert view_badge("T1", "", 0, mode="audit", audit_view=False).label == "Viewing: T1, original", "without a trial the badge is as it was"
