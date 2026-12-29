"""FROM-KEYWORD-FORMAT S2 (study 7.3, D-1472, D-1473): the keys of named T2 and named T3 places, and of the plots that read them.

A key hashes a place and its parents: T1 `E.rC.dC[.a1]`, a named T2 `<T1 key>.s2[.a2]`, a named T3 `<key of its named T2>.s3[.a3]`. A place with no steps holds no part, so its key is
its parent's. A plot has no key of its own: it takes the key of the place its `from:` names. Key version 7.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_keys.py -q
"""
from __future__ import annotations

import copy
from types import SimpleNamespace

import pytest

from utils import table_keys
from utils.table_keys import (ENGINE_CACHE_VERSION, data_analysis_recipe_keys, place_key, table_definition_for_key, table_key_parts, tier1_material)

HASHES = {"T": "h-t", "U": "h-u"}
STEP_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
STEP_B = {"action": "polars_sort", "by": ["group"], "descending": [False], "maintain_order": True}
STEP_C = {"action": "polars_head", "n": 3}


def _table(**extra) -> dict:
    return {"ui_label": "x", "source": {"type": "local_tsv"}, "input_fields": {"sample_id": {"type": "Categorical", "is_entity_id": True}}, "tier1": {"steps": []}, **extra}


def _raw() -> dict:
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "data_schemas": {
            "T": _table(tier2={"t2a": {"ui_label": "A", "from": "T", "steps": [STEP_A]}, "t2b": {"ui_label": "B", "from": "T", "steps": [STEP_B]}},
                        tier3={"t3a": {"ui_label": "3A", "from": "t2a", "steps": [STEP_C]}, "t3b": {"ui_label": "3B", "from": "t2b", "steps": [STEP_C]}}),
            "U": _table(),
        },
        "joins": {"J": {"ui_label": "J", "from": ["T", "U"], "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p_t": {"ui_label": "p", "from": "T"}, "p_a": {"ui_label": "p", "from": "t2a"}, "p_3": {"ui_label": "p", "from": "t3a"},
                                                              "p_j": {"ui_label": "p", "from": "J"}}}},
    }


def _keys(raw: dict, hashes=HASHES):
    parts, coarse = table_key_parts(raw)
    loaded = SimpleNamespace(raw=raw, table_parts=parts, coarse_parts=coarse, data_analysis_recipe_sha256="sha")
    return data_analysis_recipe_keys(loaded, hashes)


def _edit(raw: dict, path: list, value) -> dict:
    out = copy.deepcopy(raw)
    node = out
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = value
    return out


def test_the_cache_version_is_10():
    assert ENGINE_CACHE_VERSION == "10"


def test_a_named_t2_key_is_its_tier1_key_then_s2():
    keys = _keys(_raw())
    t1 = keys.tier1_key_of("T")
    assert keys.place_key_of("t2a").startswith(t1 + ".s2-") or keys.place_key_of("t2a").startswith(t1 + ".s2")
    assert keys.place_key_of("t2a") != keys.place_key_of("t2b")


def test_a_named_t3_key_is_the_key_of_its_named_t2_then_s3():
    keys = _keys(_raw())
    assert keys.place_key_of("t3a").startswith(keys.place_key_of("t2a") + ".s3")
    assert ".s3" not in keys.place_key_of("t2a")


def test_steps_moved_from_a_plots_old_tier3_into_a_named_t2_have_the_key_with_s2_and_the_same_hashes():
    """D-1472: the label `s3` becomes `s2`; the hashes of the steps and the engine are the same ones, so the old stored table of label `s3` is NOT served for the new key."""
    raw = _raw()
    t1 = _keys(raw).tier1_key_of("T")
    new = _keys(raw).place_key_of("t2a")
    old = table_keys.tier3_key(t1, [STEP_A], "python-polars")           # what the old form made for the same steps: label s3
    assert new.split(".s2")[1] == old.split(".s3")[1]                    # the same hashes behind another label
    assert new != old and ".s2" in new and ".s3" in old


def test_adding_a_named_place_does_not_change_the_t1_key_or_the_table_definition():
    raw = _raw()
    more = copy.deepcopy(raw)
    more["data_schemas"]["T"]["tier2"]["t2c"] = {"ui_label": "C", "from": "T", "steps": [STEP_C]}
    more["data_schemas"]["T"]["tier3"]["t3c"] = {"ui_label": "3C", "from": "t2c", "steps": [STEP_A]}
    a, b = _keys(raw), _keys(more)
    assert a.tier1_key_of("T") == b.tier1_key_of("T") and a.tier1_key_of("J") == b.tier1_key_of("J") and a.coarse_tier1_key == b.coarse_tier1_key
    assert a.place_key_of("t2a") == b.place_key_of("t2a")


def test_the_definition_of_a_table_and_the_coarse_material_leave_out_the_named_places():
    raw = _raw()
    assert "tier2" not in table_definition_for_key(raw["data_schemas"]["T"]) and "tier3" not in table_definition_for_key(raw["data_schemas"]["T"])
    material = tier1_material(raw)
    assert "tier2" not in material["data_schemas"]["T"] and "tier3" not in material["data_schemas"]["T"]
    assert material["data_schemas"]["T"]["tier1"] == {"steps": []}


def test_a_rename_of_a_place_changes_the_file_name_only_not_the_key():
    raw = _raw()
    renamed = copy.deepcopy(raw)
    renamed["data_schemas"]["T"]["tier2"] = {"renamed": raw["data_schemas"]["T"]["tier2"]["t2a"], "t2b": raw["data_schemas"]["T"]["tier2"]["t2b"]}
    renamed["data_schemas"]["T"]["tier3"]["t3a"]["from"] = "renamed"
    renamed["analysis_groups"]["g"]["plots"]["p_a"]["from"] = "renamed"
    assert _keys(raw).place_key_of("t2a") == _keys(renamed).place_key_of("renamed")
    assert _keys(raw).place_key_of("t3a") == _keys(renamed).place_key_of("t3a")
    from app.shared.build import tier2_path_for, tier3_path_for
    from pathlib import Path
    assert tier2_path_for(Path("x/r@T.parquet"), "t2a") != tier2_path_for(Path("x/r@T.parquet"), "renamed")
    assert tier3_path_for(Path("x"), "r", "T", "t3a").name == "r@T__T3_t3a.parquet"


def test_ui_label_why_and_description_are_not_in_a_place_key():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier2", "t2a", "ui_label"], "another")
    changed["data_schemas"]["T"]["tier2"]["t2a"]["why"] = "because"
    assert _keys(raw).place_key_of("t2a") == _keys(changed).place_key_of("t2a")


def test_a_change_of_a_named_t3_moves_only_its_own_key():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier3", "t3a", "steps"], [STEP_B])
    a, b = _keys(raw), _keys(changed)
    assert a.place_key_of("t3a") != b.place_key_of("t3a")
    for same in ("t2a", "t2b", "t3b"):
        assert a.place_key_of(same) == b.place_key_of(same)
    assert a.tier1_key_of("T") == b.tier1_key_of("T")


def test_a_change_of_a_named_t2_moves_it_and_its_named_t3_not_a_sibling_t2():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier2", "t2a", "steps"], [STEP_C])
    a, b = _keys(raw), _keys(changed)
    assert a.place_key_of("t2a") != b.place_key_of("t2a") and a.place_key_of("t3a") != b.place_key_of("t3a")
    assert a.place_key_of("t2b") == b.place_key_of("t2b") and a.place_key_of("t3b") == b.place_key_of("t3b")


def test_a_change_of_a_source_tables_named_t2_does_not_move_a_joined_table_that_reads_that_table():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier2", "t2a", "steps"], [STEP_C])
    assert _keys(raw).tier1_key_of("J") == _keys(changed).tier1_key_of("J")
    assert _keys(raw).tier1_key_of("T") == _keys(changed).tier1_key_of("T")


def test_a_change_at_a_t1_moves_the_table_its_places_and_the_joins_that_read_it():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier1", "steps"], [STEP_C])
    a, b = _keys(raw), _keys(changed)
    for moved in ("t2a", "t2b", "t3a", "t3b"):
        assert a.place_key_of(moved) != b.place_key_of(moved)
    assert a.tier1_key_of("T") != b.tier1_key_of("T") and a.tier1_key_of("J") != b.tier1_key_of("J")
    assert a.tier1_key_of("U") == b.tier1_key_of("U")


def test_the_join_identity_is_read_from_from_and_its_order_counts():
    raw = _raw()
    swapped = _edit(raw, ["joins", "J", "from"], ["U", "T"])
    assert _keys(raw).tier1_key_of("J") != _keys(swapped).tier1_key_of("J")
    only_t = _edit(raw, ["joins", "J", "from"], ["T"])
    assert _keys(raw).tier1_key_of("J") != _keys(only_t).tier1_key_of("J")
    other_file = _keys(raw, {"T": "h-t", "U": "h-other"})
    assert other_file.tier1_key_of("J") != _keys(raw).tier1_key_of("J")


def test_a_place_with_no_steps_has_the_key_of_the_place_it_reads():
    raw = _raw()
    raw["data_schemas"]["T"]["tier2"]["t2a"]["steps"] = []
    keys = _keys(raw)
    assert keys.place_key_of("t2a") == keys.tier1_key_of("T")


def test_a_plot_takes_the_key_of_the_place_its_from_names():
    keys = _keys(_raw())
    assert keys.plot_key_of("p_t") == keys.tier1_key_of("T")
    assert keys.plot_key_of("p_a") == keys.place_key_of("t2a")
    assert keys.plot_key_of("p_3") == keys.place_key_of("t3a")
    assert keys.plot_key_of("p_j") == keys.tier1_key_of("J")


def test_a_t2_from_is_ignored_by_the_key():
    """D-1515: a named T2 writes `from: <its table>` (the fixture does); writing it again changes nothing in the key."""
    raw = _raw()
    assert raw["data_schemas"]["T"]["tier2"]["t2a"]["from"] == "T"
    again = _edit(raw, ["data_schemas", "T", "tier2", "t2a", "from"], "T")
    assert _keys(raw).place_key_of("t2a") == _keys(again).place_key_of("t2a")


def test_a_change_of_the_data_engine_of_a_named_place_moves_it_and_the_keys_that_read_it():
    raw = _raw()
    changed = _edit(raw, ["data_schemas", "T", "tier2", "t2a", "data_engine"], "other-engine")
    a, b = _keys(raw), _keys(changed)
    assert a.place_key_of("t2a") != b.place_key_of("t2a") and a.place_key_of("t3a") != b.place_key_of("t3a")
    assert a.place_key_of("t2b") == b.place_key_of("t2b") and a.place_key_of("t3b") == b.place_key_of("t3b")
    assert a.tier1_key_of("T") == b.tier1_key_of("T")


def test_place_key_refuses_a_name_that_is_not_a_place():
    with pytest.raises(KeyError):
        place_key(_raw(), "nope", "k")


def test_an_audit_step_on_a_named_t2_adds_the_part_a2_and_not_to_s2():
    raw = _raw()
    plain = _keys(raw).place_key_of("t2a")
    audited = copy.deepcopy(raw)
    audited["data_schemas"]["T"]["tier2"]["t2a"]["steps"].append({**STEP_C, "id": "audit_0a1b2c3d_1"})
    key = _keys(audited).place_key_of("t2a")
    assert key.startswith(plain + ".a2") and _keys(audited).place_key_of("t2b") == _keys(raw).place_key_of("t2b")


# ---- the place "steps for this plot" of an audit copy (D-1612) ----

AUDIT = {"action": "modif_filter", "column": "group", "op": "ne", "value": "B", "na": "keep", "id": "audit_0a1b2c3d_1", "comment": "not of this study"}


def _shared(own=(), shared_audit=()) -> dict:
    """`_raw` with two plots on the named T3 t3a: p_3 through its own place, p_other directly."""
    raw = _raw()
    tier3 = raw["data_schemas"]["T"]["tier3"]
    tier3["t3a"]["steps"] = [STEP_C, *shared_audit]
    raw["data_schemas"]["T"]["tier3"] = {"audit_for_p_3": {"ui_label": "steps for this plot", "from": "t3a", "steps": list(own)}, **tier3}      # before its parent in the file: the order must not matter
    plots = raw["analysis_groups"]["g"]["plots"]
    plots["p_3"]["from"], plots["p_other"] = "audit_for_p_3", {"ui_label": "p", "from": "t3a"}
    return raw


def test_the_key_of_the_steps_for_one_plot_is_the_key_of_the_shared_t3_then_ap():
    keys = _keys(_shared([AUDIT]))
    shared, own = keys.place_key_of("t3a"), keys.place_key_of("audit_for_p_3")
    assert own.startswith(shared + ".ap") and keys.plot_key_of("p_3") == own and keys.plot_key_of("p_other") == shared
    assert shared == _keys(_raw()).place_key_of("t3a")                                     # the shared T3 keeps the key it had before the place was made
    assert _keys(_shared()).place_key_of("audit_for_p_3") == shared                         # no step yet: the shared T3 itself
    everyone = _keys(_shared(shared_audit=[AUDIT])).place_key_of("t3a")
    assert everyone.replace(".a3", ".ap") == own and everyone != own                        # the same step for every plot of the T3 is another key


def test_a_change_of_the_steps_for_one_plot_changes_the_key_of_that_plot_only():
    one, two = _keys(_shared([AUDIT])), _keys(_shared([{**AUDIT, "value": "C"}]))
    assert one.plot_key_of("p_3") != two.plot_key_of("p_3")
    assert all(one.plot_key_of(p) == two.plot_key_of(p) for p in ("p_other", "p_a", "p_t", "p_j"))
    assert one.place_key_of("t3b") == two.place_key_of("t3b") and one.tier1_key_of("T") == two.tier1_key_of("T")


def test_a_change_of_the_shared_t3_changes_the_key_of_the_steps_for_one_plot_too():
    one, two = _keys(_shared([AUDIT])), _keys(_shared([AUDIT], shared_audit=[{**AUDIT, "id": "audit_0a1b2c3d_2", "value": "D"}]))
    assert one.plot_key_of("p_3") != two.plot_key_of("p_3") and one.plot_key_of("p_other") != two.plot_key_of("p_other")
    assert two.plot_key_of("p_3").startswith(two.plot_key_of("p_other") + ".ap")
