"""An export tells the user what it could not write (VERIF-FIX-2, places 11 to 14 and the `*_ERROR.txt` files;
D-0050 "No silent error that is the rule.").

Before: the data source paths that could not be read, the keys that could not be written into a picture, a reproducibility step that
failed and a Quarto render that failed were swallowed or written only INSIDE the zip (a file nobody opens before the user trusts the
export). What the export does is not changed (it still goes on and still writes the same files); the user is told on screen, with a
Suggestion:. The real download generator runs headless as in `test_export_download_path.py`.

Mutation index (grep "MUTATION"; each seen failing):
  MUTATION E1  `build_export_provenance` swallows the data source error again (no problem in the result)
  MUTATION E2  the generator does not show the problems of the provenance
  MUTATION E3  `_embed_png_provenance` swallows the error again
  MUTATION E4  `_embed_svg_provenance` swallows the error again
  MUTATION E5  the generator does not tell the pictures that got no keys
  MUTATION E6  the reproducibility failure is only written in the zip
  MUTATION E7  the Quarto failure is only written in the zip
  MUTATION E8  the `*_ERROR.txt` files are not summarised on screen

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_errors_visible.py -q
"""
import datetime
import io
import zipfile
from types import SimpleNamespace
from unittest import mock

import pytest
import yaml

from app.handlers import export_handlers
from app.modules import audit_log_use
from app.modules.audit_log import AuditLogDamaged
from app.modules.export_fault import export_fault_text, reader_reason
from app.modules.id_check_run import IdCheckRun
from app.modules.recipe_copy import TemplateUnreadable
from app.modules.session_register import SessionFileRefused
from app.handlers.export_handlers import NOT_WRITTEN_HEADING
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import step, world_of
from app.handlers.export_handlers import _embed_png_provenance, _embed_svg_provenance, build_export_provenance
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _prov(orchestrator):
    return build_export_provenance(
        now=datetime.datetime(2026, 11, 16, 12, 0, 0), data_analysis_recipe_id="tiny", safe_name="jdoe", app_features="qa",
        preset="web", dpi=300, all_plots=[],
        tiers_exported=["T1"], data_analysis_recipe_sha="m" * 64, data_sha="d" * 64,
        bootloader=SimpleNamespace(available_data_analysis_recipes={}), orchestrator=orchestrator)


def _bundle(world, notes, monkeypatch, extra_values=None):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, notes, monkeypatch, extra_values=extra_values))
    assert len(yielded) == 1
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def _texts(notes, kind):
    return [m for t, m in notes if t == kind]


# -- place 11: the data source paths -----------------------------------------------------------------------------------------

def test_data_source_paths_that_cannot_be_read_are_a_problem_of_the_provenance():
    """MUTATION E1 fails here."""
    class Failing:
        def recipe_file(self, recipe_id):
            return __file__      # any file: the recipe detail can be read here

        def recipe_run(self, recipe_id):
            return None      # the view runs the recipe on disk (S6b)

        def get_source_files(self, recipe_id):
            raise OSError("the data folder cannot be listed")
    prov = _prov(Failing())
    assert prov["data_source_paths"] == {}, "what is recorded is as before"
    assert len(prov["problems"]) == 1, prov["problems"]
    text = prov["problems"][0]
    assert "data folder cannot be listed" in text and "data file" in text and ". Suggestion:" in text, text


def test_data_source_paths_that_can_be_read_are_no_problem(tmp_path):
    """The control: everything the provenance asks for can be read."""
    table = tmp_path / "T.tsv"
    table.write_text("a\n1\n", encoding="utf-8")
    prov = _prov(SimpleNamespace(recipe_run=lambda recipe_id: None, recipe_file=lambda recipe_id: __file__,
                                 get_source_files=lambda recipe_id: {"T": str(table)}))
    assert prov["data_source_paths"] == {"T": "T.tsv"} and prov["problems"] == []


def test_the_generator_shows_the_problems_of_the_provenance(tmp_path, monkeypatch):
    """MUTATION E2 fails here."""
    real = export_handlers.build_export_provenance
    monkeypatch.setattr(export_handlers, "build_export_provenance",
                        lambda **kw: real(**{**kw, "orchestrator": SimpleNamespace(
                            recipe_run=lambda recipe_id: None, get_source_files=mock.Mock(side_effect=OSError("the data folder cannot be listed")))}))
    notes = []
    _bundle(World(tmp_path), notes, monkeypatch)
    warnings = _texts(notes, "warning")
    assert any("data folder cannot be listed" in m and ". Suggestion:" in m for m in warnings), notes


# -- place 12: the keys in a picture ---------------------------------------------------------------------------------

def test_a_picture_that_cannot_take_the_keys_is_still_returned_and_the_error_is_given_to_the_caller():
    """MUTATION E3 and MUTATION E4 fail here."""
    prov = {"data_analysis_recipe_id": "tiny"}
    problems = []
    assert _embed_png_provenance(b"this is not a png", prov, "p", "C", on_problem=problems.append) == b"this is not a png"
    assert _embed_svg_provenance(b"<svg", prov, "p", "C", on_problem=problems.append) == b"<svg"
    assert len(problems) == 2 and all(isinstance(p, Exception) for p in problems), problems


def test_a_picture_that_takes_the_keys_reports_nothing():
    """The control."""
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", (4, 4)).save(out, format="PNG")
    problems = []
    result = _embed_png_provenance(out.getvalue(), {"data_analysis_recipe_id": "tiny"}, "p", "C", on_problem=problems.append)
    assert problems == [] and result != out.getvalue()
    assert _embed_png_provenance(b"not a png", {}, "p", "C") == b"not a png", "no callback: as before"


def test_the_generator_tells_which_pictures_got_no_keys(tmp_path, monkeypatch, caplog):
    """MUTATION E5 fails here: one text for all of them, not one per picture."""
    def failing(raw, prov, plot_id, ds="", on_problem=None):
        on_problem(RuntimeError("PIL is not installed"))
        return raw
    monkeypatch.setattr(export_handlers, "_embed_png_provenance", failing)
    notes = []
    _bundle(World(tmp_path), notes, monkeypatch)
    warnings = [m for m in _texts(notes, "warning") if "keys" in m and "picture" in m]
    assert len(warnings) == 1 and "a fault inside the app" in warnings[0] and "'p'" in warnings[0], notes
    assert "RuntimeError" not in warnings[0] and "PIL is not installed" in caplog.text, "the log has the error's words"
    assert ". Suggestion:" in warnings[0]


# -- place 13: the session part (it replaces the reproducibility step, D-1311, D-1315) ----------------------------------------------

def test_a_session_part_that_fails_refuses_the_export_and_says_so(tmp_path, monkeypatch, caplog):
    """MUTATION E6 fails here. D-1315: no bundle without its session part; the user is told on the screen and the zip holds only EXPORT_NOT_CREATED.txt."""
    monkeypatch.setattr("app.handlers.export_handlers.build_temporary_session", mock.Mock(side_effect=ValueError("cannot build")))
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    assert [n for n in archive.namelist()] == ["EXPORT_NOT_CREATED.txt"]
    errors = [m for m in _texts(notes, "error") if "session part" in m]
    assert len(errors) == 1 and ". Suggestion:" in errors[0] and "ask the person who runs this app" in errors[0], notes
    assert "ValueError" not in errors[0] and "cannot build" in caplog.text, "no error name for the reader; the log has it"


def test_a_session_part_that_works_is_not_told(tmp_path, monkeypatch):
    """The control."""
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    assert any("/session/" in n and n.endswith("session.json") for n in archive.namelist())
    assert not [m for m in notes if "session part" in m[1]]


# -- place 14: Quarto ----------------------------------------------------------------------------------------------------

def test_a_quarto_render_that_fails_is_told_and_the_source_stays_in_the_bundle(tmp_path, monkeypatch):
    """MUTATION E7 fails here. The harness lets `quarto render` fail with 'no render in this test'."""
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    names = archive.namelist()
    assert any(n.endswith("report.qmd") for n in names) and any(n.endswith("report_RENDER_FAILED.txt") for n in names), "as before"
    warnings = [m for m in _texts(notes, "warning") if "Quarto" in m]
    assert len(warnings) == 1 and "no render in this test" in warnings[0] and "report.qmd" in warnings[0], notes
    assert ". Suggestion:" in warnings[0]


def test_a_quarto_that_is_not_installed_is_told_with_its_own_words(tmp_path, monkeypatch):
    from app.handlers import export_handlers

    def missing(args, *a, **k):
        raise FileNotFoundError(2, "No such file or directory: 'quarto'")
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch)
    monkeypatch.setattr(export_handlers, "run_group", missing)
    _run(function)
    warnings = [m for m in _texts(notes, "warning") if "Quarto" in m]
    assert len(warnings) == 1 and "quarto" in warnings[0].lower() and "install" in warnings[0].lower(), notes


# -- the `*_ERROR.txt` files -----------------------------------------------------------------------------------------

def test_the_error_files_of_the_zip_are_summarised_on_screen(tmp_path, monkeypatch):
    """MUTATION E8 fails here. A plot or a table that fails is written as *_ERROR.txt inside the zip (still the case); before,
    the user was told nothing when the export finished."""
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch)
    real = world.orch.materialize_tier1
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=RuntimeError("the tier 1 table broke")))
    yielded = _run(function)
    names = zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()
    assert any(n.endswith("T1_ERROR.txt") for n in names), "the file is still written"
    summaries = [m for t, m in notes if "ERROR.txt" in m]
    assert len(summaries) == 1 and "a fault inside the app" in summaries[0] and ". Suggestion:" in summaries[0], notes
    assert "RuntimeError" not in summaries[0] and "the tier 1 table broke" not in summaries[0], summaries[0]
    assert "T1" in summaries[0] or "table" in summaries[0], "the summary still says which part is missing"
    monkeypatch.setattr(world.orch, "materialize_tier1", real)


def test_an_export_without_error_files_gets_no_summary(tmp_path, monkeypatch):
    """The control."""
    notes = []
    _bundle(World(tmp_path), notes, monkeypatch)
    assert not [m for t, m in notes if "ERROR.txt" in m], notes


# -- fix round 1: texts that are true, one form, notices held until the bundle is handed over ---------------------------------

def test_the_quarto_suggestion_is_true_for_the_bundle_the_user_receives(tmp_path, monkeypatch):
    """MUTATION Q1 fails here. Before: 'render report.qmd yourself with quarto render ...', which gives a report with no figures:
    report.qmd links `_render/<plot>.png` and no `_render/` folder is in the zip. The text is read against the produced zip."""
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    names = archive.namelist()
    qmd = next(n for n in names if n.endswith("/report.qmd"))
    folder = qmd.rsplit("/", 1)[0]
    assert not any("/_render/" in n or n.startswith("_render/") for n in names), "the premise: no _render/ folder in the zip"
    assert "_render/p.png" in archive.read(qmd).decode(), "the premise: the report links its figures there"
    assert f"{folder}/C/plots/p.png" in names, "the pictures are in <table>/plots/"
    warnings = [m for m in _texts(notes, "warning") if "Quarto" in m]
    assert len(warnings) == 1
    text = warnings[0]
    assert "quarto render report.qmd" not in text, text
    assert "<table>/plots/" in text and "_render/" in text and "not in the bundle" in text and "shows no figures" in text, text
    assert text.count("Suggestion:") == 2 and "Fix:" not in text, text
    stub = archive.read(next(n for n in names if n.endswith("report_RENDER_FAILED.txt"))).decode()
    assert "<table>/plots/" in stub and "not in the bundle" in stub and "run:" not in stub, stub


def test_the_summary_has_the_reason_without_the_remedy_and_each_remedy_after_a_suggestion_label(tmp_path, monkeypatch):
    """MUTATION Q2 fails here. Before: '(VisualizationError: Plot ..., layer 1 (geom_barr): ... Fix: write geom_bar.). Suggestion: ...'."""
    world = World(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("geom_bar", "geom_barr"))
    clear_data_analysis_recipe_cache()
    notes = []
    _bundle(world, notes, monkeypatch)
    summaries = [m for t, m in notes if "ERROR.txt" in m and t == "error"]
    assert len(summaries) == 1, notes
    text = summaries[0]
    assert "geom_barr" in text and "is not a registered plot component" in text, text
    assert "Fix:" not in text, text
    assert text.count("Suggestion:") == 2, text
    assert "Suggestion: write plotnine_geom_bar" in text and "Suggestion: open the *_ERROR.txt files" in text, text
    reason, _, remedies = text.partition(". Suggestion:")
    assert "write plotnine_geom_bar" not in reason, "the reason holds the problem only"


def _refused_export(tmp_path, monkeypatch, extra_values=None, patch=None):
    from app.tests.test_export_download_path import _change_the_data_during_the_first_build
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch, extra_values=extra_values)
    _change_the_data_during_the_first_build(world, monkeypatch)
    if patch:
        patch()
    yielded = _run(function)
    return notes, zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()


def test_a_refused_export_shows_only_the_refusal_not_the_notices_of_a_zip_nobody_receives(tmp_path, monkeypatch):
    """MUTATION Q3 fails here: Quarto fails in this harness, a picture gets no keys, the provenance has a problem; the export is
    then refused because the data changed while a table was built. Only the refusal is shown."""
    real = export_handlers.build_export_provenance
    monkeypatch.setattr(export_handlers, "build_export_provenance",
                        lambda **kw: real(**{**kw, "orchestrator": SimpleNamespace(recipe_run=lambda recipe_id: None, get_source_files=mock.Mock(side_effect=OSError("no listing")))}))

    def failing(raw, prov, plot_id, ds="", on_problem=None):
        on_problem(RuntimeError("PIL is not installed"))
        return raw
    monkeypatch.setattr(export_handlers, "_embed_png_provenance", failing)
    notes, names = _refused_export(tmp_path, monkeypatch)
    assert names == ["EXPORT_NOT_CREATED.txt"]
    assert [m for t, m in notes if t == "error" and "Export blocked" in m], notes
    others = [m for t, m in notes if "Quarto" in m or "keys could not be written" in m or "no listing" in m or "ERROR.txt" in m]
    assert others == [], others


def test_the_same_export_that_is_handed_over_shows_those_notices(tmp_path, monkeypatch):
    """The control of the test above: without the change of the data the same notices are shown."""
    notes = []
    _bundle(World(tmp_path), notes, monkeypatch)
    assert [m for t, m in notes if "Quarto" in m], notes


# -- plain words for the reader, the technical name in effective_run.yaml -----------------------------------------------------

def _effective_run(archive):
    name = next(n for n in archive.namelist() if n.endswith("effective_run.yaml"))
    return yaml.safe_load(archive.read(name))


def _readme(archive):
    return archive.read(next(n for n in archive.namelist() if n.endswith("README.txt"))).decode()


def test_a_part_that_is_not_written_is_named_in_plain_words_and_its_error_is_in_the_run_file(tmp_path, monkeypatch):
    world = World(tmp_path)
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=IndexError("single positional indexer is out-of-bounds")))
    notes = []
    archive = _bundle(world, notes, monkeypatch)
    said = [m for m in _texts(notes, "error") if "could not be written" in m]
    assert len(said) == 1 and "a fault inside the app" in said[0] and "ask the person who runs this app" in said[0], notes
    assert "IndexError" not in " ".join(m for _, m in notes) and "positional" not in said[0]
    parts = [p for p in _effective_run(archive)["not_written"] if not p["part"].startswith("the rendered report")]      # no Quarto in this harness
    assert parts and {p["error_type"] for p in parts} == {"IndexError"}
    assert all(p["part"] in said[0] for p in parts[:6]), "each missing part is named to the reader"


def test_an_audit_log_that_cannot_be_read_is_said_in_plain_words_in_the_readme(tmp_path, monkeypatch):
    world = World(tmp_path)
    monkeypatch.setattr("app.handlers.export_handlers._audit_log_of", mock.Mock(side_effect=KeyError("records")))
    notes = []
    archive = _bundle(world, notes, monkeypatch)
    readme = _readme(archive)
    assert "The log could not be fully read or written (a fault inside the app)" in readme and "KeyError" not in readme, readme
    assert _effective_run(archive)["audit_log"]["error"].startswith("KeyError")
    assert any("the audit log" in m for m in _texts(notes, "error")) and "KeyError" not in " ".join(m for _, m in notes), notes


def test_a_session_register_that_cannot_be_read_leaves_a_plain_note_and_its_error_type(tmp_path, monkeypatch):
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = False
    manager.deleted.return_value = False
    manager.folder_away.return_value = None
    manager.read_register.side_effect = KeyError("/home/somebody/register.json")
    monkeypatch.setattr("app.handlers.export_handlers._audit_log_of", mock.Mock(return_value=None))
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch, session_manager=manager, home_state=SimpleNamespace(get=lambda: {"session_id": "s1"}))
    session = _effective_run(zipfile.ZipFile(io.BytesIO(_run(function)[0])))["session"]
    assert session == {"session_id": "s1", "note": "the register of this session could not be read", "error_type": "KeyError"}


@pytest.mark.parametrize("error, words", [
    (OSError(28, "No space left on device"), "the disk is full"),
    (PermissionError(13, "Permission denied"), "no right"),
    (IndexError("positional"), "a fault inside the app"),
    (KeyError("k"), "a fault inside the app"),
])
def test_the_reason_for_a_reader_holds_no_error_name(error, words):
    said = reader_reason(error)
    assert words in said and type(error).__name__ not in said, said


# -- every part that can be lost: README.txt, the screen and effective_run.yaml ------------------------------------------------

def _fail(error):
    return mock.Mock(side_effect=error)


def _bad_plot(world, monkeypatch):
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("geom_bar", "geom_barr"))
    clear_data_analysis_recipe_cache()


# part -> (how it is lost, its name in README.txt and effective_run.yaml, what the screen says)
_LOSSES = {
    "plot": (_bad_plot, "the plot 'p'", "the plot 'p'"),
    "table": (lambda w, m: m.setattr(w.orch, "materialize_tier1", _fail(IndexError("x"))), "the table of", "the table of"),
    "audit log": (lambda w, m: m.setattr("app.handlers.export_handlers._audit_log_of", _fail(KeyError("x"))), "the audit log", "the audit log"),
    "lineage": (lambda w, m: m.setattr("app.handlers.export_handlers.lineage_of_recipe", _fail(IndexError("x"))), "the lineage graph", "the lineage graph"),
    "id log": (lambda w, m: m.setattr("app.handlers.export_handlers.run_id_checks", mock.Mock(return_value=IdCheckRun(None, (), None, "not made", fault=IndexError("x")))),
               "the log of the ids", "the log of the ids"),
    "guide": (lambda w, m: m.setattr("app.modules.recipe_guide_view.guide_view", _fail(IndexError("x"))), "the guide of the recipe", "guide of the recipe could not be read"),
    "report": (lambda w, m: None, "the rendered report (report.html)", "could not render report.html"),
}


@pytest.mark.parametrize("part", list(_LOSSES))
def test_each_part_that_can_be_lost_is_in_the_readme_on_the_screen_and_in_the_run_file(tmp_path, monkeypatch, part):
    lose, name, on_screen = _LOSSES[part]
    world = World(tmp_path)
    lose(world, monkeypatch)
    notes = []
    archive = _bundle(world, notes, monkeypatch)
    listed = _readme(archive).partition(NOT_WRITTEN_HEADING)[2].partition("\n\n")[0]
    assert name in listed and "effective_run.yaml names each error" in listed and "Error" not in listed, _readme(archive)
    assert any(on_screen in m for _, m in notes), notes
    assert any(name in p["part"] and p["error_type"] for p in _effective_run(archive)["not_written"]), _effective_run(archive).get("not_written")


def test_audit_steps_that_cannot_be_written_are_in_the_readme_on_the_screen_and_in_the_run_file(tmp_path, monkeypatch):
    world = world_of(tmp_path)
    monkeypatch.setattr("app.handlers.export_handlers.steps_by_place_yaml", _fail(IndexError("x")))
    notes = []
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, notes, monkeypatch, flags=FLAGS, **audit_kwargs(world, [step("T1:T")]))
    archive = zipfile.ZipFile(io.BytesIO(_run(function)[0]))
    assert "audit_steps.yaml" in _readme(archive).partition(NOT_WRITTEN_HEADING)[2].partition("\n\n")[0]
    assert any("audit_steps.yaml" in m for m in _texts(notes, "error")), notes
    assert [p["error_type"] for p in _effective_run(archive)["not_written"] if "audit_steps" in p["part"]] == ["IndexError"]


def test_every_lost_part_is_named_on_the_screen_also_when_there_are_many(tmp_path, monkeypatch):
    world = World(tmp_path)
    for part in ("table", "audit log", "lineage", "id log"):
        _LOSSES[part][0](world, monkeypatch)
    notes = []
    parts = _effective_run(_bundle(world, notes, monkeypatch))["not_written"]
    said = next(m for m in _texts(notes, "error") if "could not be written" in m)
    assert all(p["part"] in said for p in parts if not p["part"].startswith("the rendered report")) and "more" not in said, said


def test_a_damaged_audit_log_keeps_the_apps_own_words(tmp_path, monkeypatch):
    words = "Line 3 of the audit log is not a record. The log is not used as it is."
    monkeypatch.setattr("app.handlers.export_handlers._audit_log_of", _fail(AuditLogDamaged(words)))
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    assert words.rstrip(".") in _readme(archive) and "a fault inside the app" not in _readme(archive)
    assert any(words.rstrip(".") in m for m in _texts(notes, "error")), notes


@pytest.mark.parametrize("error", [TemplateUnreadable("The template cannot be read."), SessionFileRefused("x.yaml is not a session file.")])
def test_an_error_the_app_wrote_itself_keeps_its_words(error):
    assert reader_reason(error) == str(error).rstrip(".")
    assert str(error).rstrip(".") in export_fault_text(error)[0]


def test_a_refused_read_is_not_told_as_no_right_to_write(tmp_path, monkeypatch):
    world = World(tmp_path)
    monkeypatch.setattr(world.orch, "materialize_tier1", _fail(PermissionError(13, "Permission denied")))
    notes = []
    archive = _bundle(world, notes, monkeypatch)
    assert "no right to read or write there" in _readme(archive) and "no right to write there" not in " ".join(m for _, m in notes), notes


def test_an_audit_log_that_cannot_be_written_shows_no_error_name_and_is_logged(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(audit_log_use, "log_of", _fail(PermissionError(13, "Permission denied")))
    said = audit_log_use.record_export(tmp_path, {"session_id": "s1"}, "tiny", [], "recipe hash", "data hash", "h")
    assert "no right to write there" in said and "PermissionError" not in said and "Errno" not in said, said
    assert "PermissionError" in caplog.text


def test_a_lost_part_is_written_in_the_log_with_its_error_and_the_recipes_contact_is_named(tmp_path, monkeypatch, caplog):
    world = World(tmp_path)
    monkeypatch.setattr(world.orch, "materialize_tier1", _fail(IndexError("positional")))
    notes = []
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    _run(_download_function(world, view, notes, monkeypatch, info={"contact": "lab@example.org"}))
    assert any(r.getMessage().startswith("A part of the export could not be written") and r.exc_info[0] is IndexError for r in caplog.records if r.exc_info)
    assert any("ask lab@example.org" in m for m in _texts(notes, "error")), notes


def test_a_machine_stop_is_written_in_the_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr("app.modules.recipe_guide_view.guide_view", _fail(MemoryError()))
    notes = []
    archive = _bundle(World(tmp_path), notes, monkeypatch)
    assert "EXPORT_NOT_CREATED.txt" in archive.namelist()
    assert "The export stopped: MemoryError" in caplog.text, caplog.text
