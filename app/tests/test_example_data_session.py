"""The example data of a template enters the session as a copy (slice W4b of `.claude/design/session_workspace.md`; D-1022, D-0966, D-0967, D-0968, D-0970, D-0764, D-1034).

What the design expects (each point is a test below; stated before the run, D-0561):
- the example-data file of a template is found by the template's id (`<id>.data.yaml` next to it) and is paired by the id it holds, never by its name alone;
- before the user answers, nothing runs on the example data: the view holds no file of the template, the recipe's own `source.path` is NOT read in its place (no hidden fallback,
  D-0968), and HOME's data status says the data waits for the answer;
- "Continue" copies every listed file into the session's own folder; the listed files (the template's or the user's) are byte-equal and keep their modification time afterwards;
  the register records, per table, the origin kind "example" and the original path; the view reads only the session's copies;
- "Replace it" is not asked again for that template while it stays chosen; the tables wait for their files, named, and the recipe's path is not read;
- an edit of the template's data file after the session was made changes no row of the session, and a Restore of the session is not refused;
- a header-only file gives a table with no rows (a warning), not an error;
- a listed file that is not there is named, and nothing is imported for that table (it waits, named);
- a session already made on exactly these example files is followed at once by a new view (no question again: the first run happened);
- a deployment whose pipeline delivers the data by table name does not offer the example data (slice W6 brings the pipeline's handoff);
- the example-data files are not recipes: every discovery of recipes leaves them out.

Mutation index (each was made once and the named test failed; the report of W4b lists the runs):
  N1 `locate_dataset_file` falls back to the recipe's path for a session-only template       -> test_nothing_runs_on_the_example_data_before_the_answer
  N2 `take_example_data` records the origin "uploaded"                                          -> test_continue_copies_the_example_data_into_the_session_and_leaves_the_files_untouched
  N3 `put` MOVES the listed file instead of copying it                                         -> test_continue_copies_the_example_data_into_the_session_and_leaves_the_files_untouched
  N4 `example_offer` ignores "Replace it"                                                      -> test_replace_it_is_not_asked_again_and_the_tables_wait_named
  N5 `take_example_data` imports a listed file that is not there as an empty table              -> test_a_listed_file_that_is_missing_is_named_and_nothing_is_imported_for_its_table
  N6 `example_data_file` pairs by any `*.data.yaml` of the folder                              -> test_the_example_data_file_is_found_by_the_template_id_and_paired_by_its_recipe_id
  N7 the view reads the template's data file again after the session was made                  -> test_an_edit_of_the_template_data_after_the_session_changes_no_row_and_restore_is_not_refused

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_example_data_session.py -q
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.modules.import_switch import Uploads
from app.handlers.recipe_gate_handlers import EXAMPLE_WAITING
from app.modules import example_data_use as edu
from app.modules import recipe_copy as rc
from app.modules import session_data
from app.modules import session_register as sr
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_analysis_recipe_validator import NO_SESSION_FILE_WORDS, data_status_of, find_data_analysis_recipes
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import schemas_of
from utils.errors import IngestionError
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager, data_source_of, files_now, session_data_refusal
from app.tests.example_data_templates import TEMPLATES_WITHOUT_EXAMPLE_DATA
from utils.example_data import example_data_file_of, read_example_data
from utils.id_completion import METADATA_ID

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    """The demo template and its shipped example-data file in a folder of its own; every listed data file copied under `example/` with the same relative path (the paths of the
    example-data file are relative to the recipe's folder, which sits in the project at `testing/recipes` as in the repository), so a test can change or remove a listed file without touching the repository."""
    base = tmp_path / "example"      # the project of the test: the recipe folder and the data keep the places they have in the repository (`testing/recipes`, `testing/data`, `config`)
    recipes = base / "testing" / "recipes"
    recipes.mkdir(parents=True)
    shutil.copy(RECIPES / f"{DEMO}.yaml", recipes / f"{DEMO}.yaml")
    shutil.copytree(RECIPES / DEMO, recipes / DEMO)
    shutil.copy(RECIPES / f"{DEMO}.data.yaml", recipes / f"{DEMO}.data.yaml")
    shipped = read_example_data(RECIPES / f"{DEMO}.data.yaml", DEMO)
    assert shipped.entries and all(e.usable for e in shipped.entries.values()), "the shipped example data of the demo is complete"
    for entry in shipped.entries.values():
        target = base / entry.from_project
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(entry.path, target)
    manager = SessionManager(tmp_path / "user")
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, base=base, manager=manager, entries=shipped.entries)


def _view(world) -> DataOrchestrator:
    """A view of HOME as `server.py` makes it (the opener of the session's copy, an intake folder of its own), reading the example data under `world.base`."""
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir())
    view.example_base = world.base      # the project of the test; the listed paths (`../data/...`, from the recipe folder) name the files kept under `world.base / entry.from_project`, the same place
    return view


def _sync(view: DataOrchestrator, manager: SessionManager) -> dict:
    """What HOME's sync does after an answer (`home_theater._sync_session_provenance`): the register of the data the view reads is made with its copy and its intake, then the
    view reads the session's own copies and runs the session's own copy of the template."""
    register = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO), source=data_source_of(view, DEMO),
                                       intake=session_intake(view.session_files(DEMO)) or None)
    manager.follow_session_data(view, DEMO, register)
    view.set_recipe_run(DEMO, manager.run_of_session(register))
    return register


def _status(view: DataOrchestrator):
    """HOME's data status of the demo as this view runs it (`recipe_gate_handlers.view_data_status`, without the bootloader's gate of the template list)."""
    if view.example_offer(DEMO):
        return None
    check = check_data_analysis_recipe_data(view.recipe_file(DEMO), with_ids=False, session_files=view.session_files(DEMO) or None,
                                            session_only=view.reads_only_session(DEMO))
    return data_status_of(check)


def _rows(view: DataOrchestrator, table: str) -> int:
    return view.read_source(DEMO, table).collect().height


def _stamp(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), os.stat(path).st_mtime_ns


# -- the file and its pairing ---------------------------------------------------------------------------------------------------

def test_the_example_data_file_is_found_by_the_template_id_and_paired_by_its_recipe_id(world):
    view = _view(world)
    assert view.example_data_file(DEMO) == world.recipes / f"{DEMO}.data.yaml" == example_data_file_of(world.recipes / f"{DEMO}.yaml")
    assert view.example_data_of(DEMO).found and set(view.example_data_of(DEMO).entries) == set(world.entries)
    # another template's example-data file in the same folder is not this template's (MUTATION N6 fails here)
    (world.recipes / f"{DEMO}.data.yaml").rename(world.recipes / "other_template.data.yaml")
    # W5: every template of HOME is read only from the session (a recipe names no data file): with no example-data file nothing is offered and nothing is read
    assert not view.example_data_file(DEMO).is_file() and view.reads_only_session(DEMO) and not view.example_offer(DEMO)
    # a file named for the template but holding another recipe_id is refused in plain words: nothing is offered
    text = (world.recipes / "other_template.data.yaml").read_text(encoding="utf-8").replace(f"recipe_id: {DEMO}", "recipe_id: other_template")
    (world.recipes / f"{DEMO}.data.yaml").write_text(text, encoding="utf-8")
    example = view.example_data_of(DEMO)
    assert example.found and not example.entries and "for the template 'other_template', not '1_test_data_ST22_dummy'" in example.problems[0]
    assert edu.take_example_data(view, DEMO).imported == {}


def test_the_example_data_files_are_not_recipes(world):
    assert [p.name for p in find_data_analysis_recipes(world.recipes)] == [f"{DEMO}.yaml"]
    assert not any(p.name.endswith(".data.yaml") for p in find_data_analysis_recipes(RECIPES))


# -- before the answer --------------------------------------------------------------------------------------------------------

def test_nothing_runs_on_the_example_data_before_the_answer(world):
    view = _view(world)
    assert view.reads_only_session(DEMO) and view.example_offer(DEMO)
    from utils.table_keys import load_data_analysis_recipe
    assert "path" not in schemas_of(load_data_analysis_recipe(world.recipes / f"{DEMO}.yaml").raw)[TABLE]["source"], "W5: a template names no data file"
    assert world.entries[TABLE].path.is_file(), "the file the example-data file lists is there, and is not read before the answer"
    assert view.get_source_files(DEMO) == {}, "no table has a file before the answer: the recipe's own path is not read in its place"      # MUTATION N1 fails here
    with pytest.raises(IngestionError, match=NO_SESSION_FILE_WORDS):
        view.read_source(DEMO, TABLE)
    assert not list(world.manager.root.glob("s_*")), "no session is made before the answer"
    from app.handlers.recipe_gate_handlers import view_data_status
    gate = SimpleNamespace(available_data_analysis_recipes=[DEMO], data_status=lambda *a, **k: pytest.fail("the data is not checked before the answer"), is_enabled=lambda flag: True)
    status = view_data_status(gate, view, DEMO)
    assert not status.usable and status.other[0].startswith(EXAMPLE_WAITING)
    lines = edu.notice_lines(view.example_data_of(DEMO))
    assert len(lines) == len(world.entries) and f"{TABLE}: {world.entries[TABLE].text}" in lines


# -- Continue -----------------------------------------------------------------------------------------------------------------

def test_continue_copies_the_example_data_into_the_session_and_leaves_the_files_untouched(world, monkeypatch):
    monkeypatch.chdir(world.base)      # the folder the app runs from: the origin of a copy is recorded from it
    view = _view(world)
    before = {t: _stamp(world.base / e.from_project) for t, e in world.entries.items()}
    taken = edu.take_example_data(view, DEMO)
    assert set(taken.imported) == set(world.entries) and not taken.not_imported
    assert not view.example_offer(DEMO), "after Continue the question is not asked again"
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    for table, rec in register["main_data"]["files"].items():
        entry = world.entries[table]
        assert rec["source"] == sr.SOURCE_EXAMPLE, table                                                       # MUTATION N2 fails here
        assert rec["original_path"] == entry.from_project and rec["original_name"] == Path(entry.text).name
        assert rec["stored"] and (folder / rec["copy_path"]).read_bytes() == (world.base / entry.from_project).read_bytes()
    meta = sr.current_metadata(register)
    assert meta["source"] == sr.SOURCE_EXAMPLE and meta["original_path"] == world.entries[METADATA_ID].from_project and meta["stored"]
    assert all(held.path.is_relative_to(folder) for held in view.session_files(DEMO).values()), "the view reads only the session's copies"
    assert set(view.get_source_files(DEMO)) == set(world.entries)
    after = {t: _stamp(world.base / e.from_project) for t, e in world.entries.items()}
    assert after == before, "the listed files are byte-equal and keep their modification time"                   # MUTATION N3 fails here
    distinct = {e.text for e in world.entries.values()}
    assert len([p for p in (folder / session_data.DATA_FOLDER).iterdir() if p.is_file()]) == len(distinct), "one copy per distinct file (D-1036 point 3)"
    status = _status(view)
    assert status.usable, status


def test_a_session_already_made_on_these_example_files_is_followed_without_asking(world):
    first = _view(world)
    edu.take_example_data(first, DEMO)
    register = _sync(first, world.manager)
    again = _view(world)                                     # a new page of the app
    assert again.example_offer(DEMO)
    found = edu.example_session(again, world.manager, DEMO)
    assert found is not None and found["session_id"] == register["session_id"]
    edu.follow_example_session(again, world.manager, DEMO, found)
    assert not again.example_offer(DEMO)
    folder = world.manager.folder_of(register["session_id"])
    assert all(held.path.is_relative_to(folder) for held in again.session_files(DEMO).values())


# -- Replace it ---------------------------------------------------------------------------------------------------------------

def test_replace_it_is_not_asked_again_and_the_tables_wait_named(world):
    view = _view(world)
    view.decline_example(DEMO)
    assert not view.example_offer(DEMO)                                                                          # MUTATION N4 fails here
    view.forget_declined(keep=DEMO)
    assert not view.example_offer(DEMO), "the answer holds while its template stays chosen"
    status = _status(view)
    assert not status.usable and len(status.missing) == len(world.entries)
    assert all(NO_SESSION_FILE_WORDS in text for text in status.missing), "each table waits for its file, named; the recipe's path is not where it is expected"
    assert view.get_source_files(DEMO) == {}
    view.forget_declined(keep="another_template")
    assert view.example_offer(DEMO), "choosing another template and this one again asks again"


def _boot(world):
    """A bootloader stand-in with the REAL `data_status` and its checks; the template is listed (as `test_session_flat_copy._boot`)."""
    from app.src.bootloader import Bootloader
    template = world.recipes / f"{DEMO}.yaml"
    boot = Bootloader.__new__(Bootloader)
    boot._recipe_scan_cache, boot._data_status_cache, boot._copy_gate_cache = {}, {}, {}
    boot.deployment_config = {}
    boot.flags = {}
    boot.allowed_data_folders = (world.recipes.parent,)      # D-1596: what the bootloader builds from the deployment
    boot._all_data_analysis_recipes = {DEMO: str(template)}
    boot.available_data_analysis_recipes = {DEMO: str(template)}
    boot.get_location = lambda key: template.parent
    return boot


def test_home_asks_the_data_status_of_a_session_only_template_through_the_bootloader_and_the_recipes_path_is_not_read(world):
    """The plumbing HOME uses (`view_data_status` -> `Bootloader.data_status(session_only=...)` -> the data check): after "Replace it" no table has a file, so every table
    waits, named; the template's own `source.path` files exist and would make the status usable if the bootloader dropped `session_only` (MUTATION B fails here)."""
    from app.handlers.recipe_gate_handlers import view_data_status
    view = _view(world)
    view.decline_example(DEMO)
    status = view_data_status(_boot(world), view, DEMO)
    assert not status.usable, "the template's own data files are there, and they are not read"
    assert len(status.missing) == len(world.entries) and all(NO_SESSION_FILE_WORDS in text for text in status.missing)


# -- the session's data stays its own -----------------------------------------------------------------------------------------

def test_an_edit_of_the_template_data_after_the_session_changes_no_row_and_restore_is_not_refused(world):
    view = _view(world)
    edu.take_example_data(view, DEMO)
    register = _sync(view, world.manager)
    rows = _rows(view, TABLE)
    listed = world.base / world.entries[TABLE].from_project
    lines = listed.read_text(encoding="utf-8").splitlines(keepends=True)
    listed.write_text("".join(lines[:3]), encoding="utf-8")                  # the template's data file is edited: 2 data lines left
    clear_data_analysis_recipe_cache()
    assert _rows(view, TABLE) == rows, "the session reads its own copy"                                     # MUTATION N7 fails here
    # a Restore in a new page: the view reads the session's own copies (the register), and the data refusal compares those
    page = _view(world)
    assert edu.example_session(page, world.manager, DEMO) is None, "the edited file is other data: no session is on it"
    page.set_session_files(DEMO, session_data.session_files_of_register(register, world.manager.folder_of(register["session_id"])))
    assert session_data.stored_data_problem(register, world.manager.folder_of(register["session_id"]), uploads=Uploads(True, True)) is None
    assert session_data_refusal(register, files_now(page, DEMO), uploads=Uploads(True, True)) is None, "Restore is not refused"
    assert _rows(page, TABLE) == rows


REFERENCE = "AMR_phenotype_reference"      # a look-up table: it takes no part in the completion of the ids, so an empty file stays an empty table (D-0610)


def test_a_header_only_file_gives_a_table_with_no_rows_not_an_error(world):
    listed = world.base / world.entries[REFERENCE].from_project
    listed.write_text(listed.read_text(encoding="utf-8").splitlines(keepends=True)[0], encoding="utf-8")
    view = _view(world)
    taken = edu.take_example_data(view, DEMO)
    assert REFERENCE in taken.imported
    _sync(view, world.manager)
    assert _rows(view, REFERENCE) == 0
    status = _status(view)
    assert status.usable and any(REFERENCE in w for w in status.warnings), status


def test_a_listed_file_that_is_missing_is_named_and_nothing_is_imported_for_its_table(world):
    (world.base / world.entries[TABLE].from_project).unlink()
    view = _view(world)
    example = view.example_data_of(DEMO)
    assert not example.entries[TABLE].usable and "is not there" in example.entries[TABLE].problem
    assert any(line.startswith(f"{TABLE}: nothing would be imported") for line in edu.notice_lines(example))
    taken = edu.take_example_data(view, DEMO)
    assert TABLE not in taken.imported and "is not there" in taken.not_imported[TABLE]                             # MUTATION N5 fails here
    assert TABLE in edu.taken_words(taken)
    assert TABLE not in view.session_files(DEMO)
    with pytest.raises(IngestionError, match=NO_SESSION_FILE_WORDS):
        view.read_source(DEMO, TABLE)
    status = _status(view)
    assert not status.usable and any(f"'{TABLE}' {NO_SESSION_FILE_WORDS}" in text for text in status.missing)


def test_a_table_the_example_data_does_not_list_waits_named(world):
    path = world.recipes / f"{DEMO}.data.yaml"
    text = path.read_text(encoding="utf-8")
    start = text.index(f"  {TABLE}:")
    end = text.index("\n  ", start + 3)
    path.write_text(text[:start] + text[end + 1:], encoding="utf-8")
    view = _view(world)
    assert TABLE in view.example_data_of(DEMO).unlisted
    taken = edu.take_example_data(view, DEMO)
    assert "lists no file" in taken.not_imported[TABLE]


# -- deployments --------------------------------------------------------------------------------------------------------------

def test_a_pipeline_deployment_does_not_offer_the_example_data(world):
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager),
                            intake_dir=world.manager.new_intake_dir(), pipeline_data=world.tmp / "pipeline_data.yaml")
    assert view.reads_only_session(DEMO) and not view.example_offer(DEMO)


def test_a_context_with_no_sessions_reads_the_files_the_example_data_file_lists(world):
    """A script or a test of the engine (no copy opener) reads the files the example-data file lists (W5: a recipe names no data file, D-0967)."""
    view = DataOrchestrator(world.recipes, example_base=world.base)
    assert not view.reads_only_session(DEMO) and _rows(view, TABLE) > 0


# -- the shipped example-data files -------------------------------------------------------------------------------------------

SHIPPED = sorted(p for folder in (RECIPES, RECIPES / "retest") for p in folder.glob("*.data.yaml"))


def test_every_shipped_template_has_its_example_data_file_except_the_pinned_ones():
    """An example-data file is optional (D-1022); the templates without one are exactly the pinned set (none now: cgMLST has invented example data, D-1203)."""
    without = set()
    for folder in (RECIPES, RECIPES / "retest"):
        for template in find_data_analysis_recipes(folder):
            if not example_data_file_of(template).is_file():
                without.add(template.stem)
    assert without == set(TEMPLATES_WITHOUT_EXAMPLE_DATA), without ^ set(TEMPLATES_WITHOUT_EXAMPLE_DATA)


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.name)
def test_every_shipped_example_data_file_names_every_table_of_its_template_with_a_file_that_is_there(path):
    from utils.table_keys import load_data_analysis_recipe
    template = path.with_name(path.name.replace(".data.yaml", ".yaml"))
    raw = load_data_analysis_recipe(template).raw
    tables = list(schemas_of(raw))
    example = read_example_data(path, template.stem, tables)
    assert example.found and not example.problems and not example.unlisted, (example.problems, example.unlisted)
    assert all(e.usable for e in example.entries.values()), {t: e.problem for t, e in example.entries.items() if not e.usable}
    for table in example.entries:
        assert "path" not in schemas_of(raw)[table]["source"], f"{template.name}: {table} still names a data file (W5)"
