"""Checks of a library list or reader against the app layer (the second batch of LIB-TESTS-APP-IMPORTS), moved verbatim out of libs/*/tests.

A library test must not import `app` (Clear Lines, `rules_runtime_environment.md` section 4; rule 7 of `test_import_boundary.py`).
Each section names the library file it came from. Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_library_checks_through_app_modules.py -q
"""
import copy
import io
import zipfile

import pytest

from utils.place_names import place_name

from utils import key_drop
from utils.data_folders import folders_from
from utils.example_data import read_example_data


# --- from libs/ingestion/tests/test_cut_and_ragged_files.py ---

SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False,
          "input_fields": {"a": {"original_name": "a", "type": "String"}, "b": {"original_name": "b", "type": "String"},
                           "c": {"original_name": "c", "type": "String"}}}
BASE = b"a\tb\tc\n1\t2\t3\n4\t5\t6"


def test_an_extra_blank_last_line_is_refused_through_check_file(tmp_path):
    from app.shared.file_check import check_file
    path = tmp_path / "data.tsv"
    path.write_bytes(BASE + b"\n\n")
    verdict = check_file(path, "data.tsv", {"T": SCHEMA})
    assert verdict.error and "line 4" in verdict.error and "data.tsv" in verdict.error


def test_the_same_refusals_reach_home_through_check_file(tmp_path):
    from app.shared.file_check import check_file
    path = tmp_path / "data.tsv"
    path.write_bytes(b"a\tb\tc\n1\t2\t3\n4\t5")
    verdict = check_file(path, "data.tsv", {"T": SCHEMA})
    assert verdict.error and "line 3" in verdict.error and "data.tsv" in verdict.error


# --- from libs/utils/tests/test_data_folders.py ---

def _listing(folder, **tables):
    body = "recipe_id: r\ntables:\n" + "".join(f"  {t}:\n    path: {p}\n" for t, p in tables.items())
    file = folder / "r.data.yaml"
    file.write_text(body, encoding="utf-8")
    return file


@pytest.fixture
def world(tmp_path, monkeypatch):
    project = tmp_path / "project"
    (project / "recipes").mkdir(parents=True)
    (project / "data").mkdir()
    (project / "data" / "a.tsv").write_text("x\n1\n", encoding="utf-8")
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "b.tsv").write_text("x\n1\n", encoding="utf-8")
    monkeypatch.chdir(project)
    return project, outside


def test_the_folder_of_the_pipeline_data_file_counts_by_key_and_by_variable(world, tmp_path):
    project, outside = world
    pipeline_file = outside / "handoff.yaml"      # the operator names this file (the deployment key `pipeline_data` or the variable); its folder is allowed
    allowed = folders_from(project, None, {}, pipeline_file)
    assert outside in allowed
    got = read_example_data(_listing(project / "recipes", A=str(outside / "b.tsv")), "r", allowed=allowed).entries
    assert got["A"].usable
    # the same through the way the app reads both sources of the name
    from app.modules.pipeline_data import resolve_pipeline_data
    by_key = resolve_pipeline_data({"pipeline_data": str(pipeline_file)}, {}).path
    by_variable = resolve_pipeline_data({}, {"SPARMVET_PIPELINE_DATA": str(pipeline_file)}).path
    assert folders_from(project, None, {}, by_key) == folders_from(project, None, {}, by_variable) == allowed


# --- from libs/utils/tests/test_formula_column_exponent.py ---

def test_the_exponent_advice_is_shown_to_the_author():
    from app.shared.gate import SHOWN_ADVICES
    assert "ST17" in SHOWN_ADVICES


# --- from libs/utils/tests/test_key_drop.py ---

def test_the_scope_sentence_names_the_plots_when_a_place_is_read_by_several_plots():
    """The old sentence "for that plot only" is false for a named place that several plots read: the drop there removes the column for all of them. The plots come from the graph (never assumed).
    MUTATION: `_scope_clause` returns SCOPE_CLAUSE always -> the second assert fails."""
    from app.tests.from_s5_recipes import raw
    gate = key_drop.DropGate(raw())
    one = gate._scope_clause(["T3:t3b"])                  # read by p_b only
    assert one == key_drop.SCOPE_CLAUSE
    several = gate._scope_clause(["T3:t3a"])              # read by p_3 and p_3b
    assert several != key_drop.SCOPE_CLAUSE and "Plot three and Plot three, second" in several and "that plot only" not in several
    assert gate._scope_clause([]) == key_drop.SCOPE_CLAUSE and gate._scope_clause(["T3:gone"]) == key_drop.SCOPE_CLAUSE
    assert key_drop.DropGate({})._scope_clause(["T3:t3a"]) == key_drop.SCOPE_CLAUSE


def _named_join_recipe(where):
    """The `from:` recipe of the S5 tests with a join step (key `sample_id`, right table U) written in a named T2 `jt2` of the join J (where="T2") or in a named T3 `jt3` that reads it (where="T3")."""
    from app.tests.from_s5_recipes import raw
    step = {"action": "polars_join", "right_ingredient": "U", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
    harmless = {"action": "polars_head", "n": 3}
    recipe = raw()
    recipe["joins"]["J"]["tier2"] = {"jt2": {"ui_label": "J second", "from": "J", "steps": [copy.deepcopy(step) if where == "T2" else copy.deepcopy(harmless)]}}
    recipe["joins"]["J"]["tier3"] = {"jt3": {"ui_label": "J third", "from": "jt2", "steps": [copy.deepcopy(step) if where == "T3" else copy.deepcopy(harmless)]}}
    recipe["analysis_groups"]["g"]["plots"]["p_jt"] = {"ui_label": "Plot jt", "from": "jt3"}
    return recipe


@pytest.mark.parametrize("where, refused, allowed", [
    ("T2", ["T1:T", "T1:U", "T1:J"], ["T2:jt2", "T3:jt3"]),                  # a join in a named T2: refused above it, allowed at it and below it (an audit step runs after the own steps)
    ("T3", ["T1:T", "T1:U", "T1:J", "T2:jt2"], ["T3:jt3"]),                  # a join in a named T3: refused at the T2 it reads and every place above
])
def test_a_key_read_by_a_join_in_a_named_place_is_refused_above_that_place_and_allowed_from_it(where, refused, allowed):
    """The gate follows the key through the steps of a NAMED T2 and T3 of a joined table (a joined table above and below the join). MUTATION: lineage_walk.py reads no join step as a key -> these fail."""
    recipe = _named_join_recipe(where)
    for place in refused:
        said = key_drop.key_drop_problem(recipe, place, ["sample_id"])
        assert said and f"read as a join key by step 1 of {place_name(recipe, f'{where}:jt{where[1]}')}" in said, (place, said)
    for place in allowed:
        assert key_drop.key_drop_problem(recipe, place, ["sample_id"]) is None, place
    assert key_drop.key_drop_problem(recipe, "T1:T", ["group"]) is None          # a column no join reads is not refused by this rule


# --- from libs/utils/tests/test_yaml_readers.py ---

ALIAS = "name: &x a\nother: *x\n"


def test_a_run_record_in_a_bundle_with_a_shortcut_is_refused():
    from app.modules.session_import import SessionImportRefused, ZipLayout, _run_record
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("top/effective_run.yaml", ALIAS)
        layout = ZipLayout("bundle", "top", "s", "top/session/s/")
        with pytest.raises(SessionImportRefused, match="not readable"):
            _run_record(zf, layout)


# --- from libs/utils/tests/test_yaml_shortcuts.py ---

import re

from utils.strict_yaml import load_no_shortcuts

SHARED = {"k": [1, 2]}


def _no_shortcut(text: str) -> None:
    assert not re.search(r"&id\d+|\*id\d+", text), text
    assert load_no_shortcuts(text) is not None


def test_the_flat_copy_of_a_template_writes_no_shortcut():
    from app.modules.flat_recipe import recipe_text as flat_text
    _no_shortcut(flat_text({"info": {"a": SHARED}, "data_schemas": {"t": {"f": SHARED}}}))
