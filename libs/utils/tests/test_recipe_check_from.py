"""The `from:` form of a recipe (FROM-KEYWORD-FORMAT slice S1): the check codes F01 to F09 and F12, N02 over places, J16 and J17 on `from:`,
and the six cases A to F of the study (`.claude/design/studies/from_keyword_2026-12/DESIGN.md` section 5.2).

Each code has a refusal and an accepted case. Every code was broken once in its source line and a test here failed (report of slice S1).
F10 is built (D-1515: a named T2 writes `from: <its table>`). F11 (a proposal of the data-science review) is dropped (DESIGN section 3.2).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_from.py -q
"""
import copy

import pytest

from utils import recipe_check
from utils.recipe_check import check_recipe

STEP = {"action": "polars_filter_demo", "columns": ["v"], "na": "keep"}
CATALOGS = {
    "actions": {
        "polars_filter_demo": {"params": {"columns": {"widget": "column_selector", "multi": True, "required": True},
                                          "na": {"widget": "enum", "options": ["keep", "remove"], "required": True}}},
        "polars_join": {"params": {"right_ingredient": {"widget": "string", "required": True},
                                   "how": {"widget": "enum", "options": ["left", "inner"], "required": True},
                                   "on": {"widget": "string", "required": False}}},
    },
    "components": {"plotnine_geom_col"}, "component_arguments": {"plotnine_geom_col": None}, "themes": set(), "old_action_names": {},
}


def table(name: str) -> dict:
    return {"ui_label": name, "description": "One row per sample.", "source": {"type": "local_tsv"},
            "null_values": [], "strip": True,
            "completion": {"marker": f"{name}_not_in_original_data", "meaning": "no result for this entity"},
            "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Float64"}},
            "tier1": {"steps": []}}


def place(label: str, **extra) -> dict:
    return {"ui_label": label, **extra, "steps": [dict(STEP)]}


def plot(source: str) -> dict:
    return {"ui_label": "P", "description": "Drawn.", "from": source, "mapping": {"x": "id", "y": "v"}, "layers": [{"name": "plotnine_geom_col"}]}


def recipe(**plots) -> dict:
    """Two source tables A and B and the joined table AB from them; the plots given (default: one plot on AB)."""
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "What it answers", "contact": "me"},
        "data_schemas": {"A": table("A"), "B": table("B")},
        "joins": {"AB": {"ui_label": "AB", "description": "A with B.", "from": ["A", "B"],
                         "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]}}},
        "analysis_groups": {"g": {"ui_label": "G", "description": "Question.", "plots": plots or {"p": plot("AB")}}},
    }


def check(raw, **kw):
    return check_recipe(raw, "run", catalogs=CATALOGS, **kw)


def codes(raw, **kw):
    return [p.code for p in check(raw, **kw).errors]


def test_the_base_recipe_passes():
    result = check(recipe())
    assert result.ok, [p.text() for p in result.errors]


# ---- the cases A to F of the study, section 5.2: a recipe written by the rule is accepted ----

def test_case_a_a_plot_on_a_named_t2_of_a_table_with_only_a_t1():
    raw = recipe(p=plot("ab_counted"))
    raw["joins"]["AB"]["tier2"] = {"ab_counted": place("Counted", why="One plot needs it.", **{"from": "AB"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_case_b_a_plot_on_a_named_t3_from_the_named_t2():
    raw = recipe(p=plot("ab_per_plot"))
    raw["joins"]["AB"]["tier2"] = {"ab_shared": place("Shared", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_per_plot": place("Per plot", **{"from": "ab_shared"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_case_c_plots_with_no_steps_read_a_table_or_its_named_t2():
    raw = recipe(p=plot("AB"), q=plot("A"), s=plot("ab_t2"))
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_case_d_shared_steps_in_a_named_t2_and_each_plot_its_own_named_t3():
    raw = recipe(p=plot("ab_country"), q=plot("ab_source"))
    raw["joins"]["AB"]["tier2"] = {"ab_unique": place("One row per sample", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_country": place("By country", **{"from": "ab_unique"}),
                                   "ab_source": place("By source", **{"from": "ab_unique"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_case_e_two_plots_read_one_shared_named_t3():   # D-1466, D-1467
    raw = recipe(p=plot("ab_both"), q=plot("ab_both"))
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_both": place("Shared by two plots", **{"from": "ab_t2"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_case_f_one_named_t2_per_plot_on_one_table():   # D-1429: several named T2s from one T1
    raw = recipe(p=plot("a_one"), q=plot("a_two"))
    raw["data_schemas"]["A"]["tier2"] = {"a_one": place("One", **{"from": "A"}), "a_two": place("Two", **{"from": "A"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


# ---- D-lines named by the brief ----

def test_d1453_a_source_table_writes_no_from():
    raw = recipe()
    assert "from" not in raw["data_schemas"]["A"]
    assert check(raw).ok


def test_d1454_a_join_from_a_list_is_accepted_and_ingredients_is_refused():
    assert check(recipe()).ok
    raw = recipe()
    del raw["joins"]["AB"]["from"]
    raw["joins"]["AB"]["ingredients"] = [{"dataset_id": "A"}, {"dataset_id": "B"}]
    found = [p for p in check(raw).errors if p.code == "F02"]
    assert found and "from" in found[0].message and "A, B" in found[0].fix
    assert "F01" not in codes(raw)   # the old key is told once, not also as a missing from


def test_d1515_a_named_t2_writes_from_its_own_table_and_a_flat_list_is_the_old_form():
    raw = recipe(p=plot("ab_t2"))
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    assert check(raw).ok
    raw["joins"]["AB"]["tier2"] = {"steps": [dict(STEP)]}
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "AB"
    assert "F02" in codes(raw)
    raw["joins"]["AB"]["tier2"] = [dict(STEP)]
    assert "F02" in codes(raw)


def test_d1515_f01_a_named_t2_without_from_is_refused():
    for table, holder in (("AB", "joins"), ("A", "data_schemas")):
        raw = recipe(p=plot("x_t2"))
        raw[holder][table]["tier2"] = {"x_t2": {"ui_label": "T2", "steps": [dict(STEP)]}}
        found = [p for p in check(raw).errors if p.code == "F01"]
        assert found and found[0].path == f"{holder}.{table}.tier2.x_t2" and f"from: {table}" in found[0].fix, table


def test_d1515_a_named_t2_from_must_be_its_own_table_f05_and_must_exist_f03():
    raw = recipe(p=plot("ab_t2"))
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "A"})}          # another table
    found = [p for p in check(raw).errors if p.code == "F05"]
    assert found and found[0].path == "joins.AB.tier2.ab_t2.from" and "from: AB" in found[0].fix
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "ab_t2"})}      # itself
    assert "F05" in codes(raw)
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"}), "ab_u": place("U", **{"from": "ab_t2"})}   # another named place
    assert "F05" in codes(raw)
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "nothing"})}
    assert "F03" in codes(raw) and "F05" not in codes(raw)
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": 3})}
    assert "F03" in codes(raw)


def test_d1515_f10_from_on_a_source_table_is_refused_and_a_source_table_without_from_is_accepted():
    raw = recipe()
    assert check(raw).ok
    raw["data_schemas"]["A"]["from"] = "B"
    found = [p for p in check(raw).errors if p.code == "F10"]
    assert len(found) == 1 and found[0].path == "data_schemas.A.from" and "source" in found[0].message
    assert "S01" not in codes(raw)                    # told once, not also as an unknown key
    raw = recipe()
    raw["metadata_schema"] = table("M")
    raw["metadata_schema"]["from"] = "A"
    assert "F10" in codes(raw)


def test_d1451_f07_a_named_place_without_ui_label_is_refused():
    for tier in ("tier2", "tier3"):
        raw = recipe()
        raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
        if tier == "tier3":
            raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t2"})}
        named = raw["joins"]["AB"][tier]
        del next(iter(named.values()))["ui_label"]
        assert "F07" in codes(raw), tier


def test_d1470_f05_a_named_t3_reads_a_named_t2_of_its_own_table():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t2"})}
    assert check(raw).ok
    raw["joins"]["AB"]["tier3"]["ab_t3"]["from"] = "AB"   # its own T1
    assert "F05" in codes(raw)


def test_d1470_f05_no_named_t3_on_a_table_with_no_named_t2():
    raw = recipe()
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "AB"})}
    found = [p for p in check(raw).errors if p.code == "F05"]
    assert found and "named T2" in found[0].text() and "tier2" in found[0].text()


def test_f05_a_named_t3_that_reads_another_tables_t2_or_another_t3_is_refused():
    raw = recipe()
    raw["data_schemas"]["A"]["tier2"] = {"a_t2": place("A T2", **{"from": "A"})}
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "a_t2"})}
    assert "F05" in codes(raw)
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t2"}), "ab_t4": place("T4", **{"from": "ab_t3"})}
    assert "F05" in codes(raw)


def test_f05_a_join_reads_only_source_tables():   # D-0344
    raw = recipe()
    raw["joins"]["AC"] = copy.deepcopy(raw["joins"]["AB"])
    raw["joins"]["AC"]["from"] = ["AB", "A"]
    raw["joins"]["AC"]["tier1"] = {"steps": []}
    assert "F05" in codes(raw)
    raw["joins"]["AC"]["from"] = ["A"]
    assert check(raw).ok, [p.text() for p in check(raw).errors]
    raw["data_schemas"]["A"]["tier2"] = {"a_t2": place("A T2", **{"from": "A"})}
    raw["joins"]["AC"]["from"] = ["a_t2"]
    assert "F05" in codes(raw)


def test_d1463_n02_one_name_space_for_tables_joins_and_named_places():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"A": place("T2 named like a table", **{"from": "AB"})}
    assert "N02" in codes(raw)
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab": place("T2 named like the join, other capitals", **{"from": "AB"})}
    assert "N02" in codes(raw)
    raw = recipe()
    raw["data_schemas"]["A"]["tier2"] = {"same": place("A T2", **{"from": "A"})}
    raw["joins"]["AB"]["tier2"] = {"same": place("AB T2", **{"from": "AB"})}
    assert "N02" in codes(raw)
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"x_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"X_T2": place("T3", **{"from": "x_t2"})}
    assert "N02" in codes(raw)


def test_d1463_a_plot_id_may_equal_a_place_id():
    raw = recipe(ab_t2=plot("ab_t2"))
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    assert check(raw).ok, [p.text() for p in check(raw).errors]


def test_d1454_j16_reads_the_first_name_of_from():
    raw = recipe()
    raw["metadata_schema"] = table("M")
    raw["joins"]["AM"] = {"ui_label": "AM", "description": "A with the metadata.", "from": ["A", "metadata_schema"],
                          "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "metadata_schema", "on": "id", "how": "left"}]}}
    assert check(raw).ok, [p.text() for p in check(raw).errors]
    raw["joins"]["AM"]["from"] = ["metadata_schema", "A"]
    raw["joins"]["AM"]["tier1"]["steps"][0]["right_ingredient"] = "A"
    found = [p for p in check(raw).errors if p.code == "J16"]
    assert found and found[0].path.endswith(".from")


def test_d1454_j17_the_metadata_in_from_must_be_joined():
    raw = recipe()
    raw["metadata_schema"] = table("M")
    raw["joins"]["AM"] = {"ui_label": "AM", "description": "A with the metadata.", "from": ["A", "metadata_schema"],
                          "tier1": {"steps": []}}
    assert "J17" in codes(raw)


# ---- the codes, each refused and accepted ----

def test_f01_a_join_a_named_t3_or_a_plot_without_from():
    raw = recipe()
    del raw["joins"]["AB"]["from"]
    assert "F01" in codes(raw)
    raw = recipe()
    del raw["analysis_groups"]["g"]["plots"]["p"]["from"]
    assert "F01" in codes(raw)
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3")}
    assert "F01" in codes(raw)


def test_f02_the_old_forms_are_refused_with_the_new_text():
    raw = recipe()
    plot_entry = raw["analysis_groups"]["g"]["plots"]["p"]
    del plot_entry["from"]
    plot_entry["target_dataset"] = "AB"
    found = [p for p in check(raw).errors if p.code == "F02"]
    assert found and "from: AB" in found[0].fix
    assert "F01" not in codes(raw)
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"data_engine": "python-polars", "steps": [dict(STEP)]}
    assert "F02" in codes(raw)


def test_f03_from_names_nothing():
    raw = recipe(p=plot("AX"))
    found = [p for p in check(raw).errors if p.code == "F03"]
    assert found and "write A" in found[0].fix   # did you mean
    raw = recipe()
    raw["joins"]["AB"]["from"] = ["A", "C"]
    assert "F03" in codes(raw)
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "nothing"})}
    assert "F03" in codes(raw)


def test_f04_a_cycle_is_refused():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t4"}), "ab_t4": place("T4", **{"from": "ab_t3"})}
    assert "F04" in codes(raw)
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t2"})}
    assert "F04" not in codes(raw)


def test_f06_a_plot_holds_no_steps():
    raw = recipe()
    raw["analysis_groups"]["g"]["plots"]["p"]["tier3"] = {"steps": [dict(STEP)]}
    found = [p for p in check(raw).errors if p.code == "F06"]
    assert found and "named T2" in found[0].fix and "AB" in found[0].fix
    assert "under tier2:, with from: AB)" in found[0].fix and "{" not in found[0].text() and "{" not in found[0].fix      # the table's own name, no placeholder left
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["analysis_groups"]["g"]["plots"]["p"]["steps"] = [dict(STEP)]
    found = [p for p in check(raw).errors if p.code == "F06"]
    assert found and "named T3" in found[0].fix and "{" not in found[0].text() and "{" not in found[0].fix


def test_f08_an_empty_named_place_is_refused():   # D-1419
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": {"ui_label": "T2", "steps": []}}
    assert "F08" in codes(raw)


def test_f09_steps_and_data_engine_cannot_name_a_place():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"steps": place("Named steps", **{"from": "AB"})}
    assert "F09" in codes(raw)
    raw["joins"]["AB"]["tier2"] = {"data_engine": place("Named engine", **{"from": "AB"})}
    assert "F09" in codes(raw)


def test_f09_a_place_id_that_ends_with_the_word_the_export_adds_to_an_audited_file_is_refused():
    """`c_t2` and `c_t2_audited` would be written to one file by an audited export (`T2_c_t2_audited.tsv`), and the README would list one file twice."""
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("Named", **{"from": "AB"}), "ab_t2_audited": place("Other", **{"from": "AB"})}
    found = [p for p in check(raw).errors if p.code == "F09"]
    assert found and "ab_t2_audited" in found[0].text() and "_audited" in found[0].fix
    raw["joins"]["AB"]["tier2"] = {"ab_t2_Audited": place("Other", **{"from": "AB"})}
    assert "F09" in codes(raw), "capitals do not tell two files apart on every file system"
    raw["joins"]["AB"]["tier2"] = {"ab_t2_audit": place("Fine", **{"from": "AB"}), "audited_ab": place("Fine too", **{"from": "AB"})}
    assert "F09" not in codes(raw), "only the ending is reserved"


def test_st05_a_join_step_in_a_named_place_is_refused():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": {"ui_label": "T2", "steps": [
        {"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]}}
    assert "ST05" in codes(raw)


def test_a_place_nobody_reads_is_allowed():   # D-1430
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_unread": place("Read by no plot", **{"from": "AB"})}
    assert check(raw).ok


def test_a_named_place_id_has_the_form_of_a_table_id():   # D-1286 through N01
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"bad/name": place("T2", **{"from": "AB"})}
    assert "N01" in codes(raw)


# ---- the break test of the cycle guard (the other codes were broken by hand in their source line, see the report of slice S1) ----

def test_f04_can_fail(monkeypatch):
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "ab_t4"}), "ab_t4": place("T4", **{"from": "ab_t3"})}
    assert "F04" in codes(raw)
    monkeypatch.setattr(recipe_check, "_cycles", lambda reads: [])
    assert "F04" not in codes(raw)


# ---- the place "steps for this plot" (D-1612): only the audit writes it ----

def test_a_person_may_not_write_the_place_the_audit_makes_for_one_plot():
    from utils.audit_place_id import audit_place_id
    raw = recipe(p=plot("AB"))
    raw["joins"]["AB"]["tier2"] = {audit_place_id("p"): place("steps for this plot", **{"from": "AB"})}
    assert "AU05" in codes(raw), "the id of an audit place is refused in a recipe written by a person"
    raw["joins"]["AB"]["tier2"] = {"counted": place("Counted", **{"from": "AB"})}
    assert "AU05" not in codes(raw)


AUDIT_STEP = {"action": "modif_filter", "column": "v", "op": "ge", "value": 1.0, "na": "remove", "id": "audit_0a1b2c3d_1", "comment": "below the detection limit"}
AUDIT_CATALOGS = {**CATALOGS, "actions": {**CATALOGS["actions"], "modif_filter": {"params": {
    "column": {"widget": "column_selector", "required": True}, "op": {"widget": "string", "required": True}, "value": {"widget": "string", "required": True},
    "na": {"widget": "enum", "options": ["keep", "remove"], "required": True}}}}}


def with_steps_for_one_plot(**change) -> dict:
    """The recipe of the one allowed shape (D-1612): the named T3 `shared` that plots p and q read, and the place of p beside it. `change`: keys of that place to write otherwise (None: left out)."""
    raw = recipe(p=plot("audit_for_p"), q=plot("shared"))
    raw["info"]["audit_of"] = "r_original"
    mine = {"ui_label": "steps for this plot", "from": "shared", "steps": [dict(AUDIT_STEP)], **change}
    raw["joins"]["AB"]["tier2"] = {"second": place("Second", **{"from": "AB"})}
    raw["joins"]["AB"]["tier3"] = {"shared": place("Shared", **{"from": "second"}), "audit_for_p": {k: v for k, v in mine.items() if v is not None}}
    return raw


def judged(raw, profile="audit"):
    return check_recipe(raw, profile, catalogs=AUDIT_CATALOGS).errors


def test_the_steps_for_one_plot_are_accepted_between_a_shared_t3_and_one_plot_in_an_audit_recipe():
    assert judged(with_steps_for_one_plot()) == []
    both = with_steps_for_one_plot()          # each of the two plots has its own place: the T3 is still read by two plots, through them
    both["joins"]["AB"]["tier3"]["audit_for_q"] = {"ui_label": "steps for this plot", "from": "shared", "steps": [{**AUDIT_STEP, "id": "audit_0a1b2c3d_2"}]}
    both["analysis_groups"]["g"]["plots"]["q"]["from"] = "audit_for_q"
    assert judged(both) == []


@pytest.mark.parametrize("profile", ["run", "build", "gallery"])
def test_the_steps_for_one_plot_are_refused_outside_an_audit_recipe(profile):
    found = [p for p in judged(with_steps_for_one_plot(), profile) if "tier3.audit_for_p" in p.path]
    assert [p.code for p in found] == ["AU05"]


def _only_this_plot(raw):
    raw["analysis_groups"]["g"]["plots"]["q"]["from"] = "second"


def _second_plot(raw):
    raw["analysis_groups"]["g"]["plots"]["q2"] = plot("audit_for_p")


def _no_plot(raw):
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "shared"


def _other_id(raw):
    tier3 = raw["joins"]["AB"]["tier3"]
    tier3["audit_for_q"] = tier3.pop("audit_for_p")
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "audit_for_q"


def _number_for_nothing(raw):
    tier3 = raw["joins"]["AB"]["tier3"]
    tier3["audit_for_p_2"] = tier3.pop("audit_for_p")
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "audit_for_p_2"


def _reads(name):
    return lambda raw: raw["joins"]["AB"]["tier3"]["audit_for_p"].update({"from": name})


def _t3_of_another_table(raw):
    raw["data_schemas"]["A"]["tier2"] = {"a2": place("A2", **{"from": "A"})}
    raw["data_schemas"]["A"]["tier3"] = {"a3": place("A3", **{"from": "a2"})}
    _reads("a3")(raw)


def _nested(raw):
    raw["joins"]["AB"]["tier3"]["audit_for_q"] = {"ui_label": "steps for this plot", "from": "shared", "steps": [{**AUDIT_STEP, "id": "audit_0a1b2c3d_2"}]}
    raw["analysis_groups"]["g"]["plots"]["q"]["from"] = "audit_for_q"
    raw["analysis_groups"]["g"]["plots"]["q2"] = plot("shared")
    _reads("audit_for_q")(raw)


REFUSED = {
    "the parent is a table": (_reads("AB"), "F12", "is a joined table; it may read only a named T3 of its own table AB"),
    "the parent is a T3 of another table": (_t3_of_another_table, "F12", "is a named T3 of A; it may read only a named T3 of its own table AB"),
    "the parent is the place of another plot": (_nested, "F12", "is the place of another plot"),
    "only this plot reads the parent": (_only_this_plot, "F12", "is read by the plot 'p' only"),
    "a second plot reads it": (_second_plot, "F12", "is read by 2 plots: 'p', 'q2'"),
    "no plot reads it": (_no_plot, "F12", "no plot reads"),
    "the id of another plot": (_other_id, "F12", "is not the id of the place of the plot 'p'"),
    "a number with nothing in the way": (_number_for_nothing, "F12", "is not the id of the place of the plot 'p'"),
}


@pytest.mark.parametrize("name", REFUSED)
def test_every_other_shape_is_refused_with_one_plain_message(name):
    change, code, words = REFUSED[name]
    raw = with_steps_for_one_plot()
    change(raw)
    found = [p for p in judged(raw)]
    assert [p.code for p in found] == [code], [p.text() for p in found]
    assert words in found[0].message and found[0].fix


@pytest.mark.parametrize("change, code", [({"ui_label": None}, "F07"), ({"ui_label": "  "}, "F07"), ({"steps": []}, "F08"), ({"from": None}, "F01"), ({"from": "nowhere"}, "F03"),
                                          ({"from": ["shared"]}, "F03"), ({"steps": [dict(STEP)]}, "F12")])
def test_the_steps_for_one_plot_need_a_name_a_step_of_the_audit_and_a_parent(change, code):
    assert [p.code for p in judged(with_steps_for_one_plot(**change))] == [code]


@pytest.mark.parametrize("reader", ["a named T3", "a joined table"])
def test_no_other_place_may_read_the_steps_of_one_plot(reader):
    raw = with_steps_for_one_plot()
    if reader == "a named T3":
        raw["joins"]["AB"]["tier3"]["third"] = place("Third", **{"from": "audit_for_p"})
    else:
        raw["joins"]["AB2"] = {"ui_label": "AB2", "description": "x", "from": ["A", "audit_for_p"],
                               "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "audit_for_p", "on": "id", "how": "left"}]}}
    found = judged(raw)
    assert [p.code for p in found if "which nothing else may read" in p.message or reader == "a joined table"][:1] == ["F05"], [p.text() for p in found]


def test_the_id_with_a_number_is_accepted_when_a_table_has_the_plain_one():
    raw = with_steps_for_one_plot()
    raw["data_schemas"]["audit_for_p"] = table("audit_for_p")
    tier3 = raw["joins"]["AB"]["tier3"]
    tier3["audit_for_p_2"] = tier3.pop("audit_for_p")
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "audit_for_p_2"
    assert "F12" not in [p.code for p in judged(raw)]


def test_the_place_the_one_function_makes_is_the_place_the_check_accepts():
    """`utils.step_for_one_plot` writes it, F12 judges it: the two know the same shape."""
    from utils.recipe_tiers import named_place_index
    from utils.step_for_one_plot import with_place_for_one_plot
    raw = with_steps_for_one_plot()
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "shared"
    del raw["joins"]["AB"]["tier3"]["audit_for_p"]
    made, plan = with_place_for_one_plot(raw, "p")
    named_place_index(made)[plan.place_id][2]["steps"].append(dict(AUDIT_STEP))
    assert judged(made) == [] and made == with_steps_for_one_plot()


def test_the_advice_on_a_position_step_looks_back_through_the_shared_t3():
    """The chain of a place "steps for this plot" is tier 1, the named T2, the shared named T3, then its own steps (`_Tiers.chains`)."""
    tiers = recipe_check._Tiers("joins.AB", "AB", [{"a": 1}], {"second": ("tier2", [{"b": 1}], None), "shared": ("tier3", [{"c": 1}], "second"), "audit_for_p": ("tier3", [{"d": 1}], "shared")})
    chain, first = tiers.chains()[-1]
    assert [place for place, _path, _steps in chain] == ["T1:AB", "T2:second", "T3:shared", "PS:audit_for_p"] and first == 3


def test_the_advice_of_f01_on_a_named_t3_without_a_named_t2_can_be_followed():
    """A table with no named T2 and a named T3 without from: the advice says to write the steps as a named T2 under tier2: WITH `from:` the table (D-1515);
    a recipe written as it says passes."""
    raw = recipe()
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3")}
    found = [p for p in check(raw).errors if p.code == "F01" and "ab_t3" in p.text()]
    assert found and "with from: AB" in found[0].text(), [p.text() for p in check(raw).errors]
    assert "without from" not in found[0].text()
    followed = recipe()
    followed["joins"]["AB"]["tier2"] = {"ab_t3": place("T2", **{"from": "AB"})}
    assert not [p for p in check(followed).errors if p.code in ("F01", "F05")]


def test_f05_the_messages_name_the_table_and_leave_no_placeholder():
    raw = recipe()
    raw["joins"]["AB"]["tier2"] = {"ab_t2": place("T2", **{"from": "A"})}      # a named T2 reads the table it sits in, not another
    found = [p for p in check(raw).errors if p.code == "F05"]
    assert found and "write from: AB" in found[0].fix and "AB" in found[0].text()
    raw = recipe()
    raw["joins"]["AB"]["tier3"] = {"ab_t3": place("T3", **{"from": "AB"})}     # a named T3 on a table with no named T2
    found = [p for p in check(raw).errors if p.code == "F05"]
    assert found
    for problem in found:
        assert "{" not in problem.text() and "{" not in problem.fix, (problem.text(), problem.fix)
