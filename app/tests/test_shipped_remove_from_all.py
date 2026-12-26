"""Remove from all the data, offered over every shipped pipeline, template and retest recipe and over the demo recipe.

Moved from libs/utils/tests/test_remove_from_all.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
import copy
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest import mock
import polars as pl
import pytest
from utils import audit_copy, remove_from_all as rfa
from utils.audit_copy import AuditCopyError, add_step, start_audit
from utils.recipe_graph import build_graph
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]


def _shipped():
    base = ROOT / "testing" / "recipes"
    return sorted(p for folder in (base, base / "retest") for p in folder.glob("*.yaml"))


@pytest.mark.parametrize("path", _shipped(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_on_every_shipped_recipe_the_option_is_a_list_or_not_offered_with_a_reason(path):
    raw, _problems = load_recipe(path)
    if raw is None:
        pytest.skip("the recipe does not load (a recipe that is broken on purpose)")
    for column in ("sample_id", "id", "no_such_column"):
        option = rfa.describe(raw, column)
        if option.offered:
            assert option.not_offered is None and (option.places or option.unsure), "offered: a list of tables, or the doubts that stop one (names only, no engine)"
            assert all(p.place == f"T1:{p.table}" and p.column for p in option.places)
            assert [p.place for p in option.places] == sorted({p.place for p in option.places}, key=[p.place for p in option.places].index), "no table twice"
        else:
            assert option.not_offered is not None and option.not_offered.code in rfa.NOT_OFFERED_CODES and option.places == ()
            assert rfa.not_offered_sentence(option.not_offered)


def test_the_demo_recipe_without_the_engine_reaches_what_the_names_prove_and_lists_the_rest_as_unsure():
    """Names only (no engine plan): 13 of the 30 tables that hold the key (27 until Virulence_by_ST, 2026-12-21, which reads MLST, whose step polars_fill_null the names-only walk does not read) (the metadata table, 17th, is not an audit place and is listed as left alone, D-0632) are proved by the declared columns and the steps the walk reads; the 17 behind a step it does not
    read are listed as unsure with the engine's missing plan as the reason, never guessed (the engine's plan reaches all 30: `app/tests/test_remove_from_all_demo.py`).
    The two look-up tables (`APEC_STEC_virulence_genes`, `AMR_phenotype_reference`) have no sample column and are not mentioned."""
    raw, _ = load_recipe(ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml")
    option, graph = rfa.describe(raw, "sample_id"), build_graph(raw)
    assert option.offered and len(graph.collections()) == 33
    assert len(option.places) == 13 and len(option.unsure) == 17 and {n.code for n in option.unsure} == {rfa.PLAN_FAILED}
    assert [n.table for n in option.not_reached if n.code == rfa.METADATA_LEFT_ALONE] == ["metadata_schema"], "the metadata is named as left alone, with its reason"
    assert {p.table for p in option.places} | {n.table for n in option.not_reached} == set(graph.collections()) - {"APEC_STEC_virulence_genes", "AMR_phenotype_reference"}
    assert not rfa.describe(raw, "Gene_name").offered and not rfa.describe(raw, "VF_gene").offered, "join columns that are not the declared key are not offered"
