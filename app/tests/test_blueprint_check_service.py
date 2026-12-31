"""BLUEPRINT's check service (slice BP-S14; design round 2, section 5; D-1136, D-1137, D-1222).

What each test holds:
- "What HOME would say" is HOME's gate on the same files: for every shipped recipe, retest recipe, Gallery example as the app opens it and faulty variant of
  `assets/scripts/gate_baseline.py`, the refusal and its problems equal `validate_data_analysis_recipe(path, "run", home_gate=True, name_check=...)` and the problems of
  the data check equal HOME's data check on the same example data. The comparison is shown to fail (the tests marked "caught").
- Every problem path of the checks, on all those recipes and in the three profiles, opens a form node that exists in the recipe (or its parent with the field marked).
- A draft with errors still gets its answer: the checks inform and never block.
- The reader of the draft's example data says in plain words what a table lacks (no example-data file, no file listed, a file that is not there, a wrong file).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_check_service.py -q

# @deps
# consumes: app/blueprint/check_service.py, app/blueprint/draft_reader.py, app/blueprint/problem_form.py, assets/scripts/gate_baseline.py, app/shared/gate.py, app/modules/home_data_check.py, app/modules/name_budget.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 5), .claude/knowledge/decision_ledger.md (D-1136, D-1137, D-1222)
# @end_deps
"""
import importlib.util
import re
import shutil
import tempfile
from pathlib import Path

import pytest
import yaml

from app.blueprint import check_service as cs
from app.blueprint.check_service import CheckService, render_line
from app.blueprint.draft_reader import DraftTableReader, NoTableFile
from app.blueprint.problem_form import form_node
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.name_budget import name_problem
from app.shared import gate
from app.tests.blueprint_recipe_fixture import CLEAN, M_DATA, T_DATA, recipe_text, write_source
from app.tests.test_id_completion_in_the_app import world
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("gate_baseline", ROOT / "assets/scripts/gate_baseline.py")
baseline = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(baseline)


@pytest.fixture(scope="module")
def cases():
    work = Path(tempfile.mkdtemp(prefix="gate_baseline_bpS14_"))
    try:
        yield baseline.Recorder(ROOT, work).cases()
    finally:
        shutil.rmtree(work, ignore_errors=True)


@pytest.fixture(scope="module")
def service():
    """The check service of HOME (name check handed in); a Gallery example is staged outside the project and lists its bundle's data."""
    return CheckService(name_check=name_problem)


def _no_file_words(text: str) -> str:
    """HOME reads where there are no sessions and says "has no data file:"; a draft is a session of its own and says "has no data file in this session:" (design section 4).
    Only these words are replaced; the rest of the message stays and is compared."""
    return text.replace(" has no data file in this session:", " has no data file:")


HOME_NO_FILE_TIP = "Name its file in the example-data file of the recipe (<recipe id>.data.yaml, next to the recipe), or provide it in a session."


BLUEPRINT_NO_FILE_TIP = "Upload a file for it, or name it in the example data of the recipe (<recipe id>.data.yaml, next to the recipe)."      # the agreed words, written out


def _data_key(p) -> tuple:
    """What must be equal between HOME's data check and the draft's: where, what, kind, table, file. Only the words of a table with no file differ, by design (section 4)."""
    tip = HOME_NO_FILE_TIP if p.tip == BLUEPRINT_NO_FILE_TIP else p.tip      # the agreed words of the tip; everything else of the tip is compared
    return (p.data_analysis_recipe, p.location, _no_file_words(p.problem), tip, p.kind, p.table, p.file)


# --- the verdict equals HOME's gate on the same files ---------------------------------------------------------------------------------------------------------

def _home_problems(path: Path):
    return gate.validate_data_analysis_recipe(path, "run", True, name_check=name_problem, correctable=path)      # HOME says where a problem is written (D-0342)


def test_what_home_would_say_is_the_gate_of_home_on_every_recipe(cases, service):
    """Equal on every shipped, retest, Gallery and faulty recipe: the refusal, the problems, and (when HOME opens it) the problems of the data."""
    refused = opened = 0
    for name, path in cases.items():
        verdict = service.home_would_say(path)
        home = _home_problems(path)
        assert verdict.refused == bool(home), name
        assert [str(p) for p in verdict.problems] == [str(p) for p in home], name
        if home:
            refused += 1
            assert verdict.data_problems == (), name
            continue
        opened += 1
        theirs = check_data_analysis_recipe_data(path, with_ids=False)
        assert [_data_key(p) for p in verdict.data_problems] == [_data_key(p) for p in theirs.problems], name
        assert list(verdict.warnings) == list(theirs.warnings), name      # HOME shows no advice of the checker: the data warnings only
    assert refused >= 5 and opened >= 30, (refused, opened)      # the record has refused recipes (faulty variants) and many that open


def test_the_comparison_is_caught_when_the_service_forgets_home_rules(cases):
    """Break once: a service that asks the gate without HOME's rules (home_gate off and no rule of the names) differs on the long-name variant."""
    long_name = next(p for n, p in cases.items() if "v_long_name_" in n)
    assert _home_problems(long_name), "the faulty variant must be refused by HOME"
    assert CheckService(name_check=name_problem).home_would_say(long_name).refused
    assert not CheckService(name_check=None).home_would_say(long_name).refused      # the forgotten rule is a different verdict: the equality test above would fail on it


def test_the_comparison_is_caught_when_the_data_check_is_skipped(cases, service, monkeypatch):
    missing = next(p for n, p in cases.items() if n.endswith("v_data_missing_file"))
    assert service.home_would_say(missing).data_problems
    monkeypatch.setattr(cs, "check_data", lambda *a, **k: gate.DataCheck([]))
    assert service.home_would_say(missing).data_problems == ()


def test_a_check_that_cannot_run_is_a_refusal_as_in_home(cases, service, monkeypatch):
    ok = cases["testing/recipes/3_test_no_joins.yaml"]
    monkeypatch.setattr(cs, "check_data", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    verdict = service.home_would_say(ok)
    assert verdict.refused and "could not run" in verdict.text
    monkeypatch.undo()
    monkeypatch.setattr(cs, "validate_data_analysis_recipe", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):      # the gate's own guard returns a problem; a service that lost it would raise here
        service.home_would_say(ok)


def test_home_only_rules_are_in_the_verdict_and_not_in_the_build_check(tmp_path, service):
    """S11 (D-0773): a metadata table that no joined table uses is refused by HOME's gate and allowed while a recipe is built. Break once: ask the gate with home_gate off and this fails."""
    recipe = minimal_recipe("meta_unused")
    recipe["metadata_schema"] = minimal_schema({"sample_id": "String", "note": "String"}, entity_key="sample_id", label="Meta")
    path = write_recipe(tmp_path / "meta_unused.yaml", recipe)
    assert not any(f.code == "S11" for f in service.build_check(path).findings)
    verdict = service.home_would_say(path)
    assert verdict.refused and any("S11" in p.problem for p in verdict.problems)
    assert [str(p) for p in verdict.problems] == [str(p) for p in _home_problems(path)]


def test_a_refused_verdict_has_no_warnings_and_no_data_problems(cases, service, monkeypatch):
    """The slots of HomeVerdict are named: a refusal has no data problems, a failed check sets `check_failed`; no advice of the checker is in either."""
    bad = service.home_would_say(next(p for n, p in cases.items() if n.endswith("v_unknown_action")))
    assert bad.refused and bad.data_problems == () and bad.warnings == () and bad.check_failed is None
    ok = cases["testing/recipes/3_test_no_joins.yaml"]
    monkeypatch.setattr(cs, "check_data", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    failed = service.home_would_say(ok)
    assert failed.refused and failed.data_problems == () and failed.warnings == () and "boom" in failed.check_failed


def test_the_words_of_the_verdict(cases, service):
    ok = service.home_would_say(cases["testing/recipes/3_test_no_joins.yaml"])
    assert not ok.refused and ok.text.startswith("HOME would open this recipe")
    bad = service.home_would_say(next(p for n, p in cases.items() if n.endswith("v_unknown_action")))
    assert bad.refused and bad.text.startswith("HOME would refuse this recipe: ")


# --- the build check after each change -----------------------------------------------------------------------------------------------------------------------

def test_the_line_at_the_top():
    assert render_line(2, 3) == "2 errors, 3 warnings"
    assert render_line(1, 1) == "1 error, 1 warning"
    assert render_line(0, 0) == "0 errors, 0 warnings"


def test_a_new_draft_with_no_plot_has_no_error_in_the_build_profile(tmp_path, service):
    """The build profile accepts the placeholders of a recipe being built (design section 5): `analysis_groups: {}` is not an error there, T09 only in `run`."""
    path = write_recipe(tmp_path / "newdraft.yaml", minimal_recipe("newdraft", plots={}))
    assert service.build_check(path).errors == ()
    assert gate.checker_problems(path, "run"), "the same draft IS refused in the run profile (T09): that is what 'What HOME would say' tells"
    assert service.home_would_say(path).refused


def test_a_draft_with_errors_still_gets_its_answer(tmp_path, service):
    """Information, never a block: an error is a finding with its form node, and the draft can still be asked about HOME."""
    path = write_recipe(tmp_path / "broken.yaml", minimal_recipe("broken"))
    text = path.read_text(encoding="utf-8").replace("data_engine:", "data_engine_typo:", 1)
    path.write_text(text, encoding="utf-8")
    report = service.build_check(path)
    assert report.errors and report.line.startswith(f"{len(report.errors)} error")
    assert all(f.node is not None for f in report.findings)
    assert service.home_would_say(path).refused


def test_the_build_check_reports_the_reading_problems_of_the_files(tmp_path, service):
    path = tmp_path / "unreadable.yaml"
    path.write_text("a: [unclosed\n  - b", encoding="utf-8")
    report = service.build_check(path)
    assert report.errors and report.findings[0].node is None      # nothing can be opened: the file could not be read


def test_the_gallery_check_is_a_profile_on_request(tmp_path, service):
    path = write_recipe(tmp_path / "plain.yaml", minimal_recipe("plain"))
    assert not any(f.code.startswith("GP") for f in service.build_check(path).findings)
    gallery = service.gallery_check(path)
    assert gallery.profile == "gallery" and any(f.code.startswith("GP") for f in gallery.errors)


# --- from a problem to its form ----------------------------------------------------------------------------------------------------------------------------

def test_the_path_is_split_into_keys_and_indexes():
    from app.blueprint.problem_form import parse_path
    assert parse_path("joins.j.ingredients[2]") == ["joins", "j", "ingredients", 1]
    assert parse_path("data_schemas.Summary.tier1.steps[3].column") == ["data_schemas", "Summary", "tier1", "steps", 2, "column"]
    assert parse_path("") == []


def _recipe():
    return {"id": "r", "data_engine": "polars", "plot_engine": "plotnine", "info": {"ui_label": "R"},
            "data_schemas": {"Summary": {"input_fields": {"a": {"type": "String"}}, "tier1": {"steps": [{"action": "x"}, {"action": "y"}, {"action": "z", "column": "a"}]},
                                         "tier2": {"s2": {"from": "Summary", "steps": [{"action": "x"}]}}}},
            "joins": {"j": {"from": ["Summary", "Nope"], "tier1": {"steps": []}}},
            "analysis_groups": {"g": {"plots": {"p": {"from": "j", "layers": [{"name": "plotnine_geom_point"}]}}}}}


@pytest.mark.parametrize("path, element, node_path, field, item, missing", [
    ("joins.j.from[2]", "join", ("joins", "j"), "from", 1, False),
    ("data_schemas.Summary.tier1.steps[3].column", "step", ("data_schemas", "Summary", "tier1", "steps", 2), "column", None, False),
    ("data_schemas.Summary.input_fields.a.type", "field", ("data_schemas", "Summary", "input_fields", "a"), "type", None, False),
    ("analysis_groups.g.plots.p.layers[1]", "layer", ("analysis_groups", "g", "plots", "p", "layers", 0), None, None, False),
    ("data_schemas.Summary.tier2.s2.steps[1]", "step", ("data_schemas", "Summary", "tier2", "s2", "steps", 0), None, None, False),      # a step of a named place
    ("data_schemas.Summary.tier2.s2.ui_label", "named_t2", ("data_schemas", "Summary", "tier2", "s2"), "ui_label", None, True),        # the label of a named place that is not written
    ("data_schemas.Summary.tier2.nope.steps", "schema", ("data_schemas", "Summary"), "tier2", None, True),                         # a named place nobody wrote
    ("analysis_groups.g.plots.p.from", "plot", ("analysis_groups", "g", "plots", "p"), "from", None, False),
    ("info.contact", "info", ("info",), "contact", None, True),                       # a key that is not there: the parent with the field marked
    ("data_schemas.Summary.tier1.steps[9]", "tier", ("data_schemas", "Summary", "tier1"), "steps", None, True),       # an index past the end
    ("joins.nope.ingredients", "top", (), "joins", None, True),                       # an id nobody wrote
    ("data_schemas", "top", (), "data_schemas", None, False),
    ("", "top", (), None, None, False),
])
def test_a_path_opens_the_deepest_element_that_exists(path, element, node_path, field, item, missing):
    node = form_node(_recipe(), path)
    assert (node.element, node.path, node.field, node.item, node.missing) == (element, node_path, field, item, missing)


def _exists(raw, path):
    value = raw
    for part in path:
        if isinstance(part, int):
            assert isinstance(value, list) and part < len(value), path
        else:
            assert isinstance(value, dict) and part in value, path
        value = value[part]


def test_every_problem_path_opens_a_form_node_that_exists(cases, service):
    """Every problem and advice of the checks, on every case, in the three profiles of this service (build, gallery, run), opens a node that is in the recipe."""
    seen = 0
    for name, path in cases.items():
        raw, _ = load_recipe(path)
        if raw is None:
            continue
        reports = [service.build_check(path), service.gallery_check(path)]
        run = gate.checker_problems(path, "run", True)
        findings = [f for r in reports for f in r.findings]
        for f in findings:
            assert f.node is not None, (name, f.code, f.path)
            _exists(raw, f.node.path)
            if f.node.missing:
                assert f.node.field is not None, (name, f.code, f.path)
            seen += 1
        for p in run:
            node = form_node(raw, p.location)
            _exists(raw, node.path)
            seen += 1
    assert seen > 50, seen


# --- the reader of the draft's example data -----------------------------------------------------------------------------------------------------------------

PLAIN = dict(CLEAN, t2=[], c2=[], p3=[])      # no named place: the plot reads the joined table


def _draft(tmp_path, listing: str | None = None, data: dict | None = None):
    """A draft recipe `d` in the form with `from:` and no data listed (its example-data file only when `listing` is given)."""
    folder = tmp_path / "recipe"
    folder.mkdir()
    (folder / "d.yaml").write_text(recipe_text(**PLAIN).replace("id: messy", "id: d", 1), encoding="utf-8")
    if listing is not None:
        (folder / "d.data.yaml").write_text(listing, encoding="utf-8")
    return folder / "d.yaml"


def _table_ids(path):
    raw, _ = load_recipe(path)
    return list(raw["data_schemas"])


def test_no_example_data_file_is_said_in_plain_words(tmp_path, service):
    path = _draft(tmp_path)
    verdict = service.home_would_say(path)
    assert not verdict.refused and verdict.data_problems
    first = verdict.data_problems[0]
    assert first.kind == "missing_file" and first.in_session
    assert "has no data file in this session" in first.problem and "no example-data file d.data.yaml" in first.problem


def test_a_file_that_is_not_there_and_a_wrong_file(tmp_path, service):
    path = _draft(tmp_path)
    table = _table_ids(path)[0]
    (path.parent / "d.data.yaml").write_text(f"recipe_id: d\ntables:\n  {table}:\n    path: nothing_here.tsv\n", encoding="utf-8")
    gone = service.home_would_say(path).data_problems[0]
    assert gone.kind == "missing_file" and "is not there" in gone.problem
    (path.parent / "wrong.tsv").write_text("x\ty\n1\t2\n", encoding="utf-8")
    (path.parent / "d.data.yaml").write_text(f"recipe_id: d\ntables:\n  {table}:\n    path: wrong.tsv\n", encoding="utf-8")
    wrong = service.home_would_say(path).data_problems[0]
    assert wrong.kind == "wrong_file" and wrong.file.endswith("wrong.tsv")


def test_the_reader_raises_its_own_plain_error(tmp_path):
    path = _draft(tmp_path)
    with pytest.raises(NoTableFile) as caught:
        DraftTableReader(path).locate("sample_table", {})
    assert "no data file in this session" in str(caught.value) and caught.value.table == "sample_table"


def test_the_draft_reader_reads_the_files_of_the_example_data_like_home(tmp_path, service):
    """With the data of a draft listed (paths relative to the recipe's folder, D-1148) the draft passes the same data check as HOME."""
    path = write_source(tmp_path / "src", PLAIN, recipe_id="d")
    verdict = service.home_would_say(path)
    assert not verdict.refused and verdict.data_problems == ()
    reader = DraftTableReader(path)
    table = _table_ids(path)[0]
    assert reader.entries()[table].usable
    raw = load_recipe(path)[0]
    assert reader.prepare_ingredient(table, raw["data_schemas"][table], "d", raw).collect().height > 0


# --- item 725: the ids of the example data that are not in the metadata, in HOME's words -----------------------------------------------------------------------

EFFECT_OF_ONE = ("The entity that is not in the metadata gets no value from it, so a figure or table that uses a metadata column shows it as missing or "
                 "leaves it out.")


def test_an_id_that_the_metadata_lacks_is_named_in_homes_words(tmp_path, service):
    path = write_source(tmp_path / "src", CLEAN, recipe_id="d")      # " s1" (strip: false) is in the data and not in the metadata
    lines = service.metadata_id_lines(path)
    assert lines[1:] == (EFFECT_OF_ONE,) and lines[0].startswith("T: 1 entity is not in the metadata: `") and "s1" in lines[0], lines
    verdict = service.home_would_say(path)
    assert not verdict.refused and verdict.data_problems == () and verdict.warnings == (), "they inform only"


def test_every_table_with_such_ids_has_its_line_and_the_effect_is_said_once(tmp_path, service):
    world(tmp_path, {"A": ["s1", "s8"], "B": ["s1", "s9"]}, metadata=["s1"])
    lines = service.metadata_id_lines(tmp_path / "w.yaml")
    assert lines[:2] == ("A: 1 entity is not in the metadata: `s8`.", "B: 1 entity is not in the metadata: `s9`."), lines
    assert len(lines) == 3 and lines[2].startswith("The entities that are not in the metadata get no value from it")


@pytest.mark.parametrize("metadata", [["s1", "s2", "s3"], None])
def test_nothing_is_said_when_every_id_is_in_the_metadata_or_there_is_none(tmp_path, service, metadata):
    world(tmp_path, {"A": ["s1", "s2"]}, metadata=metadata)
    assert service.metadata_id_lines(tmp_path / "w.yaml") == ()


def test_ids_that_cannot_be_compared_are_said_so(tmp_path, service):
    path = write_source(tmp_path / "src", CLEAN, recipe_id="d", t_data=T_DATA, m_data=M_DATA)
    (path.parent / "data" / "M.tsv").unlink()
    lines = service.metadata_id_lines(path)
    assert len(lines) == 1 and lines[0].startswith("It is not known whether every entity of the example data is in the metadata: "), lines



def test_a_long_list_of_ids_does_not_point_to_a_log_that_blueprint_does_not_write(tmp_path, service):
    world(tmp_path, {"A": ["s1", *(f"x{i:02d}" for i in range(13))]}, metadata=["s1"])
    line = service.metadata_id_lines(tmp_path / "w.yaml")[0]
    assert line.startswith("A: 13 entities are not in the metadata: ") and line.endswith(", and 1 more."), line


def test_a_recipe_with_no_metadata_says_nothing_about_it_when_a_data_file_is_missing(tmp_path, service):
    world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    (tmp_path / "data" / "B.tsv").unlink()
    assert service.home_would_say(tmp_path / "w.yaml").data_problems, "the missing file is still told"
    assert service.metadata_id_lines(tmp_path / "w.yaml") == ()
