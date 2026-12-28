"""Items 409, 417, 418 and 419: the reading rules (a written date format, a written number of decimals) are one rule, told the same way in BLUEPRINT and HOME.

Each case is one made-up recipe. BLUEPRINT: the build check shows the problem at its field or step, "What HOME would say" refuses it with the same words, and the
export for HOME writes nothing. HOME: the gate refuses a recipe written by hand before any data is read (the data file is not there), and the import of a session
refuses a recipe copy that holds the fault. A value that does not fit is only seen when the data is read: BLUEPRINT's data check and HOME's say it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_reading_rules_both_places.py -q

# @deps
# consumes: app/blueprint/check_service.py, app/blueprint/export_service.py, app/shared/gate.py, app/modules/home_data_check.py, app/modules/session_import.py
# doc: .claude/design/recipe_format_spec.md (FD07, FD08, ST06, ST18, ST19)
# @end_deps
"""
import copy
from datetime import date
from types import SimpleNamespace

import pytest
import yaml

from app.blueprint import export_service as ex
from app.blueprint.check_service import CheckService
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.name_budget import name_problem
from app.shared import gate
from app.src.bootloader import Bootloader
from app.tests.test_session_import_one_reader import assert_refused, copy_changed, empty_app, made
from utils.recipe_factory import minimal_join, minimal_named_place, minimal_recipe, minimal_schema, write_recipe
from utils.recipe_loader import load_recipe

GOOD_DATE = {"type": "Date", "format": "%d/%m/%Y"}
GOOD_AMOUNT = {"type": "Decimal", "precision": 6, "scale": 2}


def recipe(*, when=GOOD_DATE, amount=GOOD_AMOUNT, steps=(), word="String"):
    columns = {"sample_id": "String", "when": dict(when), "amount": dict(amount), "word": word}
    return minimal_recipe("d", schemas={"table": minimal_schema(columns, entity_key="sample_id", table_id="table", tier1=list(steps))})


def formula(text):
    return {"action": "polars_with_columns", "named_exprs": {"made": text}}


def pattern(columns, dtype):
    return {"action": "polars_cast", "columns": columns, "dtype": dtype}


def field(definition):
    def change(doc):
        doc["data_schemas"]["T"]["input_fields"]["group"] = {"original_name": "group", **definition}
    return change


def steps_of_table(*steps, table_field=None):
    def change(doc):
        doc["data_schemas"]["T"]["tier1"]["steps"] = list(steps)
        if table_field:
            field(table_field)(doc)
    return change


def joined(*steps):
    """A table and a second table with a text column, joined, and then `steps` written in the join."""
    base = recipe()["data_schemas"]["table"]
    other = minimal_schema({"sample_id": "String", "other_word": "String"}, entity_key="sample_id", table_id="other")
    join = minimal_join(["table", "other"], [{"action": "polars_join", "right_ingredient": "other", "on": ["sample_id"], "how": "left", "maintain_order": "left"}, *steps])
    return minimal_recipe("d", schemas={"table": base, "other": other}, joins={"both": join})


def joined_copy(*steps):
    def change(doc):
        other = copy.deepcopy(doc["data_schemas"]["T"])
        other["input_fields"]["group"] = {"original_name": "group", "type": "String"}
        doc["data_schemas"]["U"] = other
        doc["joins"] = {"J": {"ui_label": "J", "from": ["T", "U"], "tier1": {"steps": [
            {"action": "polars_join", "right_ingredient": "U", "on": ["sample_id"], "how": "left", "maintain_order": "left", "suffix": "_u"}, *steps]}}}
    return change


def named_place(*steps):
    """`steps` written in a named T2 of the table."""
    schema = recipe()["data_schemas"]["table"]
    schema["tier2"] = {"later": minimal_named_place("T2", "table", list(steps), "Later")}
    return minimal_recipe("d", schemas={"table": schema})


#   name: (the recipe, the code of the check, (the kind of element the click opens, its marked key, the column or the step it is),
#          how the recipe copy of a session is changed to hold the same fault; its table is T with a text column `group`)
CASES = {
    "date format":  (recipe(when={"type": "Date"}), "FD07", ("field", "format", "when"), field({"type": "Date"})),
    "decimals":     (recipe(amount={"type": "Decimal", "precision": 6}), "FD08", ("field", "scale", "amount"), field({"type": "Decimal", "precision": 6})),
    "formula":      (recipe(steps=[formula("pl.col('word').str.to_date()")]), "ST06", ("step", "named_exprs", 0), steps_of_table(formula("pl.col('group').str.to_date()"))),
    "type step":    (recipe(steps=[pattern(["word"], "Date")]), "ST18", ("step", "dtype", 0), steps_of_table(pattern(["group"], "Date"))),
    "type step in a join": (joined(pattern(["other_word"], "Date")), "ST18", ("step", "dtype", 1), joined_copy(pattern(["group"], "Date"))),
    "formula in a join": (joined(formula("pl.col('other_word').str.to_date()")), "ST06", ("step", "named_exprs", 1), joined_copy(formula("pl.col('group').str.to_date()"))),
    "type step on an Enum": (recipe(word={"type": "Enum", "categories": ["a", "b"]}, steps=[pattern(["word"], "Date")]), "ST18", ("step", "dtype", 0),
                             steps_of_table(pattern(["group"], "Date"), table_field={"type": "Enum", "categories": ["a", "b"]})),
    "type step to Decimal": (recipe(steps=[pattern(["word"], "Decimal")]), "ST19", ("step", "dtype", 0), steps_of_table(pattern(["group"], "Decimal"))),
    "type step, column pattern": (recipe(steps=[pattern(["^wo.*$"], "Date")]), "ST18", ("step", "dtype", 0), steps_of_table(pattern(["^gr.*$"], "Date"))),
}


# the declared type is followed through the steps that keep it: each of them, then the type step on the text column (named `c` in the step, `after` behind it)
FOLLOWED_STEPS = {
    "select": lambda c: ({"action": "polars_select", "exprs": ["sample_id", c]}, c),
    "drop": lambda c: ({"action": "polars_drop", "columns": ["sample_id"]}, c),
    "rename": lambda c: ({"action": "polars_rename", "mapping": {c: "moved"}}, "moved"),
    "fill": lambda c: ({"action": "polars_fill_null", "columns": [c], "value": "x"}, c),
    "fill into a new column": lambda c: ({"action": "polars_fill_null", "columns": [c], "value": "x", "target_column": "moved"}, "moved"),
}


def after_step(kind, column):
    step, after = FOLLOWED_STEPS[kind](column)
    return [step, pattern([after], "Date")]


for _kind in FOLLOWED_STEPS:
    CASES[f"type step after a {_kind}"] = (recipe(steps=after_step(_kind, "word")), "ST18", ("step", "dtype", 1), steps_of_table(*after_step(_kind, "group")))
ROWS = "sample_id\twhen\tamount\tword\ns1\t03/04/2024\t1.50\ta\n"


@pytest.fixture
def check(tmp_path):
    return CheckService(name_check=name_problem, data_folders=(tmp_path,))


def write(tmp_path, made_recipe, rows=ROWS, data_name="x.tsv", other_rows="sample_id\tother_word\ns1\t03/04/2024\n"):
    folder = tmp_path / "draft"
    folder.mkdir()
    files = {"table": data_name}
    if rows is not None:
        (folder / data_name).write_text(rows, encoding="utf-8")
    if "other" in made_recipe["data_schemas"]:
        files["other"] = "other.tsv"
        if rows is not None:
            (folder / "other.tsv").write_text(other_rows, encoding="utf-8")
    return write_recipe(folder / "d.yaml", made_recipe, data=files)


def of_code(problems, code):
    return [p for p in problems if f"[{code}]" in p.problem]


def test_the_recipe_of_these_tests_is_valid_in_both_places(tmp_path, check):
    path = write(tmp_path, recipe())
    assert gate.validate_data_analysis_recipe(path, "run", True, name_check=name_problem) == []
    assert not check.build_check(path).errors and not check.home_would_say(path).refused and check.home_would_say(path).data_problems == ()
    assert check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=(tmp_path,)).problems == []
    exported = ex.export_for_home(path, tmp_path / "exports", date(2026, 12, 23), check=check)
    assert isinstance(exported, ex.Exported) and gate.validate_data_analysis_recipe(exported.folder / "d.yaml", "run", True, name_check=name_problem) == []


@pytest.mark.parametrize("name", CASES)
def test_blueprint_shows_it_at_its_place_and_will_not_hand_it_over(tmp_path, check, name):
    made_recipe, code, (element, key, place), _change = CASES[name]
    path = write(tmp_path, made_recipe)
    [finding] = [f for f in check.build_check(path).errors if f.code == code]
    assert (finding.node.element, finding.node.field) == (element, key) and finding.node.path[-1] == place      # the column, or the step
    raw, _ = load_recipe(path)
    held = raw
    for part in finding.node.path:          # the place the click opens is a place of the recipe
        held = held[part]
    assert isinstance(held, dict)
    verdict = check.home_would_say(path)
    assert verdict.refused and of_code(verdict.problems, code)
    result = ex.export_for_home(path, tmp_path / "exports", date(2026, 12, 23), check=check)
    assert isinstance(result, ex.Refused) and any(finding.message in line for line in result.problems)
    assert not (tmp_path / "exports").exists()


@pytest.mark.parametrize("name", CASES)
def test_home_refuses_a_hand_written_recipe_before_reading_any_data_in_the_same_words(tmp_path, check, name):
    made_recipe, code, _where, _change = CASES[name]
    path = write(tmp_path, made_recipe, rows=None)                      # there is no data file: nothing can have been read
    problems, _contact = Bootloader._gate_one(SimpleNamespace(_contact_of=lambda p: None), str(path))
    [told] = of_code(problems, code)
    [finding] = [f for f in check.build_check(path).errors if f.code == code]
    assert told.problem == f"[{code}] {finding.message}" and (told.tip or "") == (finding.fix or "")
    assert [p.text() for p in of_code(check.home_would_say(path).problems, code)] == [told.text()]


@pytest.mark.parametrize("name", CASES)
def test_the_import_of_a_session_refuses_a_recipe_copy_with_the_fault(tmp_path, monkeypatch, name):
    _bundle, session_zip, *_ = made(tmp_path, monkeypatch)

    _recipe, code, _where, edit = CASES[name]

    def change(text):
        doc = yaml.safe_load(text)
        edit(doc)
        return yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)

    assert_refused(empty_app(tmp_path), copy_changed(session_zip, change), code)


@pytest.mark.parametrize("name, rows, words", [
    ("date", "sample_id\twhen\tamount\tword\ns1\t31/02/2024\t1.50\ta\n", ("when", "31/02/2024")),
    ("decimal", "sample_id\twhen\tamount\tword\ns1\t03/04/2024\t1.234\ta\n", ("amount", "1.234")),
])
def test_a_value_that_does_not_fit_is_said_by_both_data_checks_in_the_same_words(tmp_path, check, name, rows, words):
    path = write(tmp_path, recipe(), rows=rows)
    assert gate.validate_data_analysis_recipe(path, "run", True, name_check=name_problem) == []
    blueprint = check.data_check(path).problems
    home = check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=(tmp_path,), correctable=path).problems      # as HOME asks it (D-0342)
    assert [p.text() for p in blueprint] == [p.text() for p in home] and len(home) == 1
    assert all(word in home[0].text() for word in words)
    assert check.home_would_say(path).data_problems == tuple(blueprint)


# Item 418: where the types are not declared, only running the step can tell. The data checks must reach that refusal, not only the build.
RUN_ONLY = {
    "a computed column in a join": lambda: joined(formula("pl.col('other_word').str.strip_chars()"), pattern(["made"], "Date")),
    "a computed column in a named place": lambda: named_place(formula("pl.col('word').str.strip_chars()"), pattern(["made"], "Date")),
}


@pytest.mark.parametrize("name", RUN_ONLY)
def test_what_only_the_run_can_tell_is_said_by_both_data_checks(tmp_path, check, name):
    path = write(tmp_path, RUN_ONLY[name]())
    assert gate.validate_data_analysis_recipe(path, "run", True, name_check=name_problem) == []     # the check of the recipe cannot know the type
    blueprint = check.data_check(path).problems
    home = check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=(tmp_path,), correctable=path).problems      # as HOME asks it (D-0342)
    assert [p.text() for p in blueprint] == [p.text() for p in home] and len(home) == 1
    assert "made" in home[0].text() and "does not guess how it is written" in home[0].text()


def test_a_year_that_a_formula_reads_from_two_digits_is_said_by_both_data_checks(tmp_path, check):
    path = write(tmp_path, recipe(steps=[formula("pl.col('word').str.to_date('%d/%m/%Y')")]), rows="sample_id\twhen\tamount\tword\ns1\t03/04/2024\t1.50\t03/04/24\n")
    blueprint = check.data_check(path).problems
    home = check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=(tmp_path,), correctable=path).problems      # as HOME asks it (D-0342)
    assert [p.text() for p in blueprint] == [p.text() for p in home] and len(home) == 1
    assert "read as the year 24" in home[0].text() and "four digits" in home[0].text()
