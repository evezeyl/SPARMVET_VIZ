"""FROM-KEYWORD-FORMAT S2 (study 7.6): the names of named T2 and named T3 places in the length rule.

A named place has a stored file `<recipe>@<table>__T2_<id>.parquet` or `__T3_<id>.parquet` (a named T2 in the folders `tables`, `tier2` and the audited folder; a named T3 in `tables`
only) and an export member `T2_<id>.tsv` / `T3_<id>.tsv` (the audited and error forms are open, question 265: the budget counts the longest suffix of today's forms as a reserve).
The budget is `USER_DATA_RELATIVE_BUDGET` (120) characters, 255 bytes per file name, on every system (D-1120). The ST22 demo has 4 characters of room.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_name_budget_places.py -q
"""
from __future__ import annotations

import pytest

from app.modules import export_names, name_budget
from utils import path_length, portable_names

BUDGET = path_length.USER_DATA_RELATIVE_BUDGET
STEP = {"action": "polars_head", "n": 3}


def _raw(t2: str = "a", t3: str | None = None, table: str = "T") -> dict:
    body = {"tier1": {"steps": []}, "tier2": {t2: {"ui_label": "A", "from": table, "steps": [STEP]}}}
    if t3:
        body["tier3"] = {t3: {"ui_label": "Q", "from": t2, "steps": [STEP]}}
    return {"data_schemas": {table: body}, "analysis_groups": {"g": {"plots": {"p": {"from": t3 or t2}}}}}


def _longest_for(raw: dict, recipe_id: str = "r") -> int:
    return max(len(path) for _, path in name_budget.longest_paths(raw, recipe_id))


def _largest_accepted(make, recipe_id: str = "r") -> int:
    return max(n for n in range(1, 400) if name_budget.name_problem(make("x" * n), recipe_id) is None)


@pytest.fixture(autouse=True)
def _linux(monkeypatch):
    monkeypatch.setattr(path_length, "on_windows", lambda windows=None: False)      # the rule is the same on every system (D-1120)


def test_a_named_t2_id_at_the_limit_passes_and_one_more_character_is_refused():
    top = _largest_accepted(lambda i: _raw(t2=i))
    assert name_budget.name_problem(_raw(t2="x" * top), "r") is None
    assert name_budget.name_problem(_raw(t2="x" * (top + 1)), "r") is not None
    assert _longest_for(_raw(t2="x" * top)) <= BUDGET < _longest_for(_raw(t2="x" * (top + 1)))


def test_a_named_t3_id_at_the_limit_passes_and_one_more_character_is_refused():
    top = _largest_accepted(lambda i: _raw(t3=i))
    assert name_budget.name_problem(_raw(t3="x" * top), "r") is None
    problem = name_budget.name_problem(_raw(t3="x" * (top + 1)), "r")
    assert problem is not None and "__T3_" in problem[0] and "more than" in problem[0]


def test_the_limit_of_a_named_place_is_exactly_the_budget():
    """The longest path of a recipe with named places may be the budget and no more: the path measured is the one that is judged."""
    raw = _raw(t2="a" * 30)
    over = BUDGET - _longest_for(raw)
    ok = _raw(t2="a" * (30 + over))
    assert _longest_for(ok) == BUDGET and name_budget.name_problem(ok, "r") is None
    assert name_budget.name_problem(_raw(t2="a" * (31 + over)), "r") is not None


def test_a_named_t2_is_stored_in_three_folders_and_a_named_t3_in_one():
    t2_paths = [p for _, p in name_budget.longest_paths(_raw(t2="zz"), "r") if "__T2_zz" in p]
    assert len(t2_paths) == 3 and len({p.split("/")[1] for p in t2_paths}) == 3
    t3_paths = [p for _, p in name_budget.longest_paths(_raw(t3="yy"), "r") if "__T3_yy" in p]
    assert len(t3_paths) == 1


def test_a_place_with_no_stored_file_is_still_judged_in_bytes():
    """A place id that the file system could not hold as a name is refused even when its path is short: Linux stops a name at 255 UTF-8 bytes (D-1286)."""
    long_bytes = "ø" * 130                                      # 130 characters, 260 bytes
    assert name_budget.name_problem(_raw(t2=long_bytes), "r") is not None
    assert [s for s in name_budget.place_stored_names(_raw(t2="a"), "r")]
    assert all(portable_names.name_length_problem(s) is None for s in name_budget.place_stored_names(_raw(t2="a"), "r"))


def test_the_check_runs_on_every_system(monkeypatch):
    long = _raw(t2="x" * 200)
    for windows in (True, False):
        monkeypatch.setattr(path_length, "on_windows", lambda w=None, windows=windows: windows)
        assert name_budget.name_problem(long, "r") is not None


def test_the_demo_has_four_characters_of_room():
    """The ST22 demo: the longest shipped path is 116 of 120, so an id 4 characters longer than the one it replaces passes and 5 fails. Modelled on a path of 116 characters."""
    raw = _raw(t2="x" * 10)
    base = _longest_for(raw)
    pad = 116 - base
    start = _raw(t2="x" * (10 + pad))
    assert _longest_for(start) == 116 and name_budget.name_problem(start, "r") is None
    assert name_budget.name_problem(_raw(t2="x" * (10 + pad + 4)), "r") is None
    assert name_budget.name_problem(_raw(t2="x" * (10 + pad + 5)), "r") is not None


def test_the_export_member_of_a_place_id_is_counted():
    names = export_names.place_member_names("T2", "abc")
    assert "T2_abc.tsv" in names and not any("_data" in n for n in names)           # no `_data` (D-1458)
    assert "T3_abc.tsv" in export_names.place_member_names("T3", "abc")
    too_long = "e" * (portable_names.MAX_NAME_BYTES - 4)                              # `T2_` + id + `.tsv` is one over the limit of a name
    problem = name_budget.export_problem(_raw(t2=too_long))
    assert problem is not None and "bytes" in problem[0]


def test_a_named_place_with_no_steps_is_judged_too():
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}, "tier2": {"x" * 260: {"ui_label": "A", "from": "T", "steps": []}}}}, "analysis_groups": {}}
    assert name_budget.name_problem(raw, "r") is not None


def test_the_stored_names_of_every_place_are_listed_with_or_without_steps():
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}, "tier2": {"a": {"ui_label": "A", "from": "T", "steps": [STEP]}},
                                  "tier3": {"b": {"ui_label": "B", "from": "a", "steps": []}}}}, "analysis_groups": {}}
    assert sorted(name_budget.place_stored_names(raw, "r")) == ["r@T__T2_a.parquet", "r@T__T3_b.parquet"]


def test_a_place_id_that_is_too_long_for_a_file_name_is_refused_with_the_export_or_the_stored_name_sentence_whatever_the_path_budget():
    huge = 100000                                                    # the path budget does not decide: only the length of one name does
    problem = name_budget.name_problem(_raw(t2="x" * 250), "r", huge)
    assert problem is not None and "too long" in problem[0] and ("for the export" in problem[0] or "as a file name" in problem[0])
    assert name_budget.name_problem(_raw(t2="x" * 20), "r", huge) is None
    assert "for the export" in name_budget.export_problem(_raw(t2="x" * 250))[0]


def _with_own_steps(place_id: str = "audit_for_p", steps=(STEP,)) -> dict:
    raw = _raw(t3="q")
    raw["data_schemas"]["T"]["tier3"][place_id] = {"ui_label": "steps for this plot", "from": "q", "steps": list(steps)}
    raw["analysis_groups"]["g"]["plots"] = {"p": {"from": place_id}, "p2": {"from": "q"}, "p3": {"from": "q"}}
    return raw


def test_the_steps_for_one_plot_are_counted_under_their_own_stored_name_and_export_member():
    """D-1612: the place the audit writes beside a shared named T3 is stored as `__PS_<id>` in the folder of the named T3 and exported as `PS_<id>.tsv`."""
    raw = _with_own_steps()
    assert sorted(name_budget.place_stored_names(raw, "r")) == ["r@T__PS_audit_for_p.parquet", "r@T__T2_a.parquet", "r@T__T3_q.parquet"]
    assert [p for _, p in name_budget.longest_paths(raw, "r") if "audit_for_p" in p] == [p for _, p in name_budget.longest_paths(raw, "r") if "/tables/r@T__PS_audit_for_p.parquet" in p] != []
    assert not any("__PS_" in p for _, p in name_budget.longest_paths(_with_own_steps(steps=()), "r"))
    problem = name_budget.export_problem(_with_own_steps("audit_for_" + "x" * 245))
    assert problem is not None and "'PS_audit_for_x" in problem[0]


def test_the_name_of_the_steps_for_one_plot_may_fill_the_budget_and_no_more():
    top = max(n for n in range(1, 200) if name_budget.name_problem(_with_own_steps("audit_for_" + "x" * n), "r") is None)
    assert _longest_for(_with_own_steps("audit_for_" + "x" * top)) == BUDGET
    problem = name_budget.name_problem(_with_own_steps("audit_for_" + "x" * (top + 1)), "r")
    assert problem is not None and "__PS_audit_for_x" in problem[0]
