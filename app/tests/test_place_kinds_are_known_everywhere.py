"""One list of the kinds of place, known everywhere (FROM-ONE-PLOT, item 3). The graph has the kinds `recipe_tiers.PLACE_KINDS` (T1, T2, T3 and PS, the place "steps for this plot");
every list of kinds elsewhere (the words of the report, the layout of the lineage, the level of a kind, the file names of an export, the record of the engines) must know each of them. When a kind
is added to the graph and one of these lists does not know it, this test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_kinds_are_known_everywhere.py -q
MUTATION: delete the "PS" entry of `place_names._TIERS_OF_NAMED` -> the test of the names fails.
"""
import pytest

from app.modules import export_names
from utils import lineage_layout, lineage_walk, place_names, recipe_tiers


def test_the_kinds_of_place_are_the_ones_the_graph_names():
    assert recipe_tiers.PLACE_KINDS == ("T1",) + recipe_tiers.NAMED_KINDS and recipe_tiers.PLOT_STEPS in recipe_tiers.PLACE_KINDS
    assert set(recipe_tiers.TIER_OF_KIND) == set(recipe_tiers.PLACE_KINDS)


def test_the_name_of_a_place_knows_every_kind():
    """`place_names.place_name` (HOME's form, D-1766) gives a name, never the node id, for a place of every kind."""
    raw = {"data_schemas": {"T": {"tier2": {"two": {"ui_label": "Two", "steps": []}}, "tier3": {"three": {"ui_label": "Three", "steps": []},
                                                                                              "audit_for_p": {"ui_label": "steps for this plot", "steps": []}}}}}
    names = {"T1": "T", "T2": "two", "T3": "three", "PS": "audit_for_p"}
    assert set(names) == set(recipe_tiers.PLACE_KINDS)
    for kind, name in names.items():
        assert place_names.place_name(raw, f"{kind}:{name}") != f"{kind}:{name}", kind


def test_the_layout_of_the_lineage_has_words_for_every_kind_of_table():
    for kind in recipe_tiers.PLACE_KINDS:
        for table_kind in ("original", "joined"):
            assert (kind, table_kind) in lineage_layout._KIND_WORDS, (kind, table_kind)


def test_the_level_of_a_kind_is_known_for_every_kind():
    for kind in recipe_tiers.PLACE_KINDS:
        assert kind in lineage_walk.LEVEL_OF_KIND, kind


@pytest.mark.parametrize("kind", recipe_tiers.PLACE_KINDS)
def test_a_file_name_is_made_for_every_kind(kind):
    name = export_names.place_file_name(kind, "T", None if kind == "T1" else "some_place")
    assert name.endswith(".tsv") or "." in name


def test_a_kind_the_graph_does_not_name_is_refused_by_the_file_names():
    with pytest.raises(ValueError):
        export_names.place_file_name("XX", "T", "p")
