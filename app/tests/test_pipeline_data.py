"""A pipeline hands its data to the app with the same kind of file as the example data (slice W6 of `.claude/design/session_workspace.md`; D-0974, D-0976, D-1007,
D-1022, D-0966, D-0968, D-1001, D-1034, D-0764).

What the design expects (each point is a test below; stated before the run, D-0561):
- the deployment names the pipeline's data file in a setting (`pipeline_data`); the environment variable `SPARMVET_PIPELINE_DATA` overrides it for one run (D-1007);
- the shipped `pipeline_test` deployment opens its recipe on the data its pipeline file lists, copied into the session, with NO lookup of a file by table name
  (`data_lookup: by_dataset_id` is gone from it; the raw data folder is not read);
- the pipeline's data needs no answer of the user: no "Replace it or continue" question, and the template's example data is never offered in such a deployment;
- a listed file that is missing is named, and NOTHING is imported (all or none: a pipeline run is complete or refused); the recipe's own path is not read in its place;
- the origin kind "pipeline" is recorded in the register (per table, with the path the pipeline file lists) and in the export;
- the listed files are only read (byte-equal, same modification time); a session already made on exactly these files is followed, not made again;
- a deployment that names both the old lookup by table name and a pipeline data file is refused at start.

PROVISIONAL (the builder's, listed in the report of W6): the names `pipeline_data` and `SPARMVET_PIPELINE_DATA`; the paths of the pipeline file are relative to the project
root (as the example data's); all or none; in a pipeline deployment every template in HOME reads only from the session.

Mutation index (each was made once and the named test failed; the report of W6 lists the runs):
  P1 `take_pipeline_data` imports the usable files when one listed file is missing          -> test_a_listed_file_that_is_missing_is_named_and_nothing_is_imported
  P2 `take_pipeline_data` records the origin "example"                                      -> test_the_origin_kind_is_pipeline_in_the_register_and_the_export
  P3 `resolve_pipeline_data` prefers the deployment setting over the variable                 -> test_the_environment_variable_overrides_the_deployment_setting
  P4 `reads_only_session` ignores the pipeline data file (a table read at its recipe path)    -> test_a_listed_file_that_is_missing_is_named_and_nothing_is_imported
  P5 `data_file_records` says "app_copy_of_upload" for a pipeline copy                          -> test_the_origin_kind_is_pipeline_in_the_register_and_the_export
  P6 `pipeline_test.yaml` keeps `data_lookup: by_dataset_id`                                  -> test_pipeline_test_opens_on_the_data_its_file_hands_with_no_lookup_by_table_name

Run: source tmpAI/env.sh; $PY -m pytest app/tests/test_pipeline_data.py -q
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.handlers.recipe_gate_handlers import PIPELINE_REFUSED, view_data_status
from app.modules import pipeline_data as pd
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.modules.data_import_check import Candidate, apply_import
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_analysis_recipe_validator import data_status_of
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_data import DATA_FOLDER, session_intake
from app.modules.session_manager import SessionManager, data_source_of, files_now
from utils.errors import IngestionError
from utils.example_data import read_example_data
from utils.id_completion import METADATA_ID

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
PIPELINE_TEST = ROOT / "testing" / "deployments" / "pipeline_test.yaml"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _shipped_setting() -> Path:
    config = yaml.safe_load(PIPELINE_TEST.read_text(encoding="utf-8"))
    setting = pd.resolve_pipeline_data(config, {})
    assert setting.path is not None, "pipeline_test names its pipeline data file"
    return setting.path


@pytest.fixture
def world(tmp_path):
    """The demo template in a folder of its own, and the pipeline data file of `pipeline_test` with every file it lists copied under `pipeline/` with the same relative path (the
    paths are relative to the project root in the app; here to `base`), so a test can change or remove a listed file without touching the repository. The raw data folder of the
    views is an EMPTY folder: a lookup by table name would find nothing."""
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    shutil.copy(RECIPES / f"{DEMO}.yaml", recipes / f"{DEMO}.yaml")
    shutil.copytree(RECIPES / DEMO, recipes / DEMO)
    shutil.copy(RECIPES / f"{DEMO}.data.yaml", recipes / f"{DEMO}.data.yaml")      # the template HAS example data: a pipeline deployment never offers it
    shipped_file = ROOT / _shipped_setting()
    shipped = read_example_data(shipped_file, DEMO, base=ROOT)
    assert shipped.entries and all(e.usable for e in shipped.entries.values()) and not shipped.problems, "the shipped pipeline data of pipeline_test is complete"
    base = tmp_path / "pipeline"
    for entry in shipped.entries.values():
        target = base / entry.from_project
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(entry.path, target)
    handoff = tmp_path / "handoff" / "pipeline_data.yaml"
    handoff.parent.mkdir()
    shutil.copy(shipped_file, handoff)
    raw = tmp_path / "raw_data_empty"
    raw.mkdir()
    manager = SessionManager(tmp_path / "user")
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, base=base, handoff=handoff, raw=raw, manager=manager, entries=shipped.entries)


def _view(world, handoff=None) -> DataOrchestrator:
    """A view of HOME in a pipeline deployment, as `server.py` makes it: the default lookup (by recipe path), the pipeline data file, an opener and an intake folder."""
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir(),
                            pipeline_data=handoff or world.handoff)
    view.example_base = world.base
    return view


def _sync(view: DataOrchestrator, manager: SessionManager) -> dict:
    """What HOME's sync does after the handoff (`home_theater._sync_session_provenance`)."""
    register = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO), source=data_source_of(view, DEMO),
                                       intake=session_intake(view.session_files(DEMO)) or None)
    manager.follow_session_data(view, DEMO, register)
    view.set_recipe_run(DEMO, manager.run_of_session(register))
    return register


def _status(view: DataOrchestrator):
    check = check_data_analysis_recipe_data(view.recipe_file(DEMO), with_ids=False, session_files=view.session_files(DEMO) or None,
                                            session_only=view.reads_only_session(DEMO))
    return data_status_of(check)


def _stamp(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), os.stat(path).st_mtime_ns


# -- the setting --------------------------------------------------------------------------------------------------------------

def test_the_environment_variable_overrides_the_deployment_setting(tmp_path):
    config = {"pipeline_data": "testing/data/by_dataset_id/pipeline_data.yaml"}
    assert pd.resolve_pipeline_data(config, {}).path == Path("testing/data/by_dataset_id/pipeline_data.yaml")
    assert pd.resolve_pipeline_data(config, {}).source == pd.SETTING_SOURCE
    other = tmp_path / "run_42" / "pipeline_data.yaml"
    by_var = pd.resolve_pipeline_data(config, {pd.PIPELINE_DATA_ENV: str(other)})
    assert by_var.path == other and by_var.source == pd.ENV_SOURCE                                                # MUTATION P3 fails here
    assert pd.resolve_pipeline_data({}, {pd.PIPELINE_DATA_ENV: str(other)}).path == other, "the variable alone makes a run a pipeline run"
    assert pd.resolve_pipeline_data(config, {pd.PIPELINE_DATA_ENV: ""}).path == Path(config["pipeline_data"]), "an empty variable is not set"
    assert pd.resolve_pipeline_data({}, {}).path is None, "no setting, no variable: no pipeline data"


def test_the_bootloader_reads_the_setting_and_the_variable_overrides_it(tmp_path, monkeypatch):
    from app.tests.test_bootloader_launch import _deployment
    from app.src.bootloader import Bootloader
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE", pd.PIPELINE_DATA_ENV):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(ROOT)
    dep, _ = _deployment(tmp_path, default_app_features="qa", pipeline_data="handoff/one.yaml")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    assert Bootloader().pipeline_data == Path("handoff/one.yaml")
    monkeypatch.setenv(pd.PIPELINE_DATA_ENV, "/data/run_7/pipeline_data.yaml")
    assert Bootloader().pipeline_data == Path("/data/run_7/pipeline_data.yaml")


def test_a_deployment_with_the_lookup_by_table_name_and_a_pipeline_data_file_is_refused(tmp_path, monkeypatch, capsys):
    from app.tests.test_bootloader_launch import _deployment
    from app.src.bootloader import Bootloader
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE", pd.PIPELINE_DATA_ENV):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(ROOT)
    dep, _ = _deployment(tmp_path, default_app_features="qa", pipeline_data="handoff/one.yaml", data_lookup="by_dataset_id")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    with pytest.raises(SystemExit):
        Bootloader()
    assert "The deployment key 'data_lookup' was removed" in capsys.readouterr().err      # W5: the lookup by table name is gone (D-0968)
    good, _ = _deployment(tmp_path, name="good.yaml", default_app_features="qa", pipeline_data=["not", "a", "path"])
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(good))
    with pytest.raises(SystemExit):
        Bootloader()
    assert "pipeline_data must be the path of the pipeline's data file" in capsys.readouterr().err


# -- pipeline_test opens on its handed data ------------------------------------------------------------------------------------

def test_pipeline_test_opens_on_the_data_its_file_hands_with_no_lookup_by_table_name(tmp_path):
    config = yaml.safe_load(PIPELINE_TEST.read_text(encoding="utf-8"))
    assert "data_lookup" not in config, "pipeline_test no longer finds its data by table name"                    # MUTATION P6 fails here
    handoff = ROOT / _shipped_setting()
    listed = read_example_data(handoff, config["default_data_analysis_recipe"], base=ROOT)
    before = {t: _stamp(e.path) for t, e in listed.entries.items()}
    raw = tmp_path / "raw_data_empty"
    raw.mkdir()
    manager = SessionManager(tmp_path / "user")
    view = DataOrchestrator(ROOT / config["locations"]["data_analysis_recipes"], 
                            copy_opener=rc.CopyOpener(manager), intake_dir=manager.new_intake_dir(), pipeline_data=handoff)
    view.example_base = ROOT
    recipe = config["default_data_analysis_recipe"]
    assert not hasattr(view, "discover_by_dataset_id") and not view.example_offer(recipe), "no lookup by table name (W5), no example-data question"
    taken = pd.take_pipeline_data(view, manager, recipe)
    assert not taken.refused and set(taken.imported) == set(listed.entries)
    register = manager.ensure_register(recipe, files_now(view, recipe), copy=view.recipe_run(recipe), source=data_source_of(view, recipe),
                                       intake=session_intake(view.session_files(recipe)) or None)
    manager.follow_session_data(view, recipe, register)
    folder = manager.folder_of(register["session_id"])
    assert all(Path(p).is_relative_to(folder) for p in view.get_source_files(recipe).values()), "every table is read from the session's own copy"
    check = check_data_analysis_recipe_data(view.recipe_file(recipe), with_ids=False, session_files=view.session_files(recipe), session_only=view.reads_only_session(recipe))
    assert data_status_of(check).usable, data_status_of(check)
    assert view.read_source(recipe, TABLE).collect().height > 0
    assert {t: _stamp(e.path) for t, e in listed.entries.items()} == before, "the pipeline's files are only read"


# -- no question, no fallback -------------------------------------------------------------------------------------------------

def test_a_pipeline_deployment_reads_only_from_the_session_and_never_offers_the_example_data(world):
    view = _view(world)
    assert view.reads_only_session(DEMO) and not view.example_offer(DEMO)
    assert view.get_source_files(DEMO) == {}, "before the handoff no table has a file: the recipe's own path is not read"
    other = _view(world)
    other.pipeline_data = None
    assert other.example_offer(DEMO), "the same template outside a pipeline deployment offers its example data"


def test_an_upload_in_a_pipeline_deployment_never_changes_the_pipelines_file(world, monkeypatch):
    """S5 (D-0720): an upload is kept as a copy and read from there. The files the pipeline lists keep their bytes and their modification time."""
    monkeypatch.chdir(world.base)
    view = _view(world)
    assert not pd.take_pipeline_data(view, world.manager, DEMO).refused
    _sync(view, world.manager)
    listed = world.base / world.entries[TABLE].text
    before = {t: _stamp(world.base / e.text) for t, e in world.entries.items()}
    changed = b"".join(listed.read_bytes().splitlines(keepends=True)[:-1])      # one line less: other data, still readable
    upload = world.tmp / "upload" / listed.name
    upload.parent.mkdir()
    upload.write_bytes(changed)
    outcome = apply_import(view, DEMO, [Candidate(name=upload.name, tmp_path=upload, ds_id=TABLE)], view.intake_dir)
    assert outcome.ok and outcome.written, [v.error for v in outcome.verdicts]
    assert Path(view.get_source_files(DEMO)[TABLE]).read_bytes() == changed, "the view reads the upload"
    assert {t: _stamp(world.base / e.text) for t, e in world.entries.items()} == before


def test_a_listed_file_that_is_missing_is_named_and_nothing_is_imported(world):
    (world.base / world.entries[TABLE].text).unlink()
    (world.recipes / f"{DEMO}.data.yaml").unlink()      # no example data: only the pipeline deployment makes the view read from the session alone
    view = _view(world)
    taken = pd.take_pipeline_data(view, world.manager, DEMO)
    assert taken.imported == {} and view.session_files(DEMO) == {}, "all or none: nothing is imported"            # MUTATION P1 fails here
    assert any(TABLE in line and world.entries[TABLE].text in line and "is not there" in line for line in taken.refused)
    assert not any(p.is_file() for p in (Path(view.intake_dir) / DATA_FOLDER).rglob("*")), "no data file was copied into the intake"
    assert view.get_source_files(DEMO) == {}, "the recipe's own path is not read in place of the missing file"       # MUTATION P4 fails here
    with pytest.raises(IngestionError):
        view.read_source(DEMO, "FastP")
    gate = SimpleNamespace(available_data_analysis_recipes=[DEMO], data_status=lambda *a, **k: pytest.fail("the data is not checked when the handoff was refused"))
    status = view_data_status(gate, view, DEMO)
    assert not status.usable and status.other[0].startswith(PIPELINE_REFUSED) and TABLE in status.other[0] and world.handoff.name in status.other[0]
    assert not list(world.manager.root.glob("s_*")), "no session is made"


def test_a_table_the_pipeline_file_does_not_list_refuses_the_handoff(world):
    text = world.handoff.read_text(encoding="utf-8")
    start = text.index(f"  {TABLE}:")
    end = text.index("\n  ", start + 3)
    world.handoff.write_text(text[:start] + text[end + 1:], encoding="utf-8")
    view = _view(world)
    taken = pd.take_pipeline_data(view, world.manager, DEMO)
    assert taken.imported == {} and any(TABLE in line and "lists no file" in line for line in taken.refused)


def test_a_pipeline_file_that_is_not_there_or_is_for_another_template_is_named(world):
    gone = world.tmp / "handoff" / "not_written_yet.yaml"
    view = _view(world, handoff=gone)
    taken = pd.take_pipeline_data(view, world.manager, DEMO)
    assert taken.imported == {} and any(str(gone) in line and "is not there" in line for line in taken.refused)
    world.handoff.write_text(world.handoff.read_text(encoding="utf-8").replace(f"recipe_id: {DEMO}", "recipe_id: other_template"), encoding="utf-8")
    view = _view(world)
    taken = pd.take_pipeline_data(view, world.manager, DEMO)
    assert taken.imported == {} and any("other_template" in line for line in taken.refused)
    assert view.get_source_files(DEMO) == {}


# -- the origin kind, the register and the export -----------------------------------------------------------------------------

def test_the_origin_kind_is_pipeline_in_the_register_and_the_export(world, monkeypatch):
    monkeypatch.chdir(world.base)      # the folder the app runs from: the origin of a copy is recorded from it
    view = _view(world)
    before = {t: _stamp(world.base / e.text) for t, e in world.entries.items()}
    taken = pd.take_pipeline_data(view, world.manager, DEMO)
    assert not taken.refused and set(taken.imported) == set(world.entries)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    for table, rec in register["main_data"]["files"].items():
        assert rec["source"] == sr.SOURCE_PIPELINE, table                                                        # MUTATION P2 fails here
        assert rec["original_path"] == world.entries[table].from_project and rec["stored"]
        assert (folder / rec["copy_path"]).read_bytes() == (world.base / world.entries[table].text).read_bytes()
    meta = sr.current_metadata(register)
    assert meta["source"] == sr.SOURCE_PIPELINE and meta["original_path"] == world.entries[METADATA_ID].from_project
    assert {t: _stamp(world.base / e.text) for t, e in world.entries.items()} == before, "the listed files are byte-equal and keep their modification time"
    distinct = {(world.base / e.text).read_bytes() for e in world.entries.values()}
    assert len([p for p in (folder / DATA_FOLDER).iterdir() if p.is_file()]) == len(distinct), "one copy per distinct file (D-1036 point 3)"
    assert _status(view).usable
    from app.handlers.export_handlers import data_file_lines, data_file_records
    records = data_file_records(view, DEMO, view.get_source_files(DEMO))
    assert all(r["read_from"] == "app_copy_of_pipeline_data" for r in records.values()), records                  # MUTATION P5 fails here
    assert records[TABLE]["original_path"] == world.entries[TABLE].from_project
    lines = data_file_lines(records)
    assert all("delivered by the pipeline" in line and "not a file you uploaded" in line for line in lines), lines


def test_a_session_already_made_on_these_pipeline_files_is_followed(world):
    first = _view(world)
    pd.take_pipeline_data(first, world.manager, DEMO)
    register = _sync(first, world.manager)
    again = _view(world)                       # a new page of the app on the same pipeline run
    taken = pd.take_pipeline_data(again, world.manager, DEMO)
    assert taken.followed == register["session_id"] and not taken.refused
    assert not any(p.is_file() for p in (Path(again.intake_dir) / DATA_FOLDER).rglob("*")), "no data file is copied again"
    folder = world.manager.folder_of(register["session_id"])
    assert all(held.path.is_relative_to(folder) for held in again.session_files(DEMO).values())


def test_a_new_pipeline_run_with_other_data_makes_another_session(world):
    first = _view(world)
    pd.take_pipeline_data(first, world.manager, DEMO)
    one = _sync(first, world.manager)
    listed = world.base / world.entries[TABLE].text
    lines = listed.read_text(encoding="utf-8").splitlines(keepends=True)
    listed.write_text("".join(lines[:3]), encoding="utf-8")              # the next pipeline run wrote other data
    again = _view(world)
    taken = pd.take_pipeline_data(again, world.manager, DEMO)
    assert taken.followed is None and TABLE in taken.imported
    two = _sync(again, world.manager)
    assert two["session_id"] != one["session_id"], "other main data is another session (M727)"


# -- D-1056: each table keeps the path it was listed under, also when tables share one copy ------------------------------------

SHARERS = ("QA_year_types", "QA_aggregated_no_key")      # their files have the bytes of the metadata's file: one copy, three listed paths


def test_each_table_keeps_its_own_listed_path_when_tables_share_one_copy(world, monkeypatch):
    monkeypatch.chdir(world.base)
    for table in SHARERS:
        assert (world.base / world.entries[table].text).read_bytes() == (world.base / world.entries[METADATA_ID].text).read_bytes()
    paths = {world.entries[t].from_project for t in (METADATA_ID, *SHARERS)}
    assert len(paths) == 3, "the three tables are listed under three different paths"
    view = _view(world)
    pd.take_pipeline_data(view, world.manager, DEMO)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    meta = sr.current_metadata(register)
    assert sorted(meta["tables"]) == sorted(SHARERS)
    for table in SHARERS:
        assert meta["table_files"][table]["original_path"] == world.entries[table].from_project, table
    assert len([p for p in (folder / DATA_FOLDER).iterdir() if p.is_file()]) == len({(world.base / e.text).read_bytes() for e in world.entries.values()}), "still one copy (D-1018)"
    from app.modules.session_data import session_files_of_register
    read = session_files_of_register(register, folder)
    for table in SHARERS:
        assert read[table].original_path == world.entries[table].from_project and read[table].original_name == Path(world.entries[table].text).name
        assert read[table].rel == read[METADATA_ID].rel
    from app.handlers.export_handlers import data_file_lines, data_file_records
    records = data_file_records(view, DEMO, view.get_source_files(DEMO))
    for table in SHARERS:
        assert records[table]["original_path"] == world.entries[table].from_project, table
        assert world.entries[table].from_project in "\n".join(data_file_lines({table: records[table]}))


# -- D-1048: the paths inside the pipeline data file start at the project root, not at the folder the app is started from --------------

@pytest.mark.parametrize("with_project_root", (True, False))
def test_the_paths_inside_the_pipeline_file_start_at_the_project_root_of_the_deployment(tmp_path, monkeypatch, with_project_root):
    """The app's own objects (the bootloader and HOME's orchestrator as `server.py` makes it), started from a folder that holds a file of the same name. With a
    `project_root` in the deployment file that folder's file is not read; without one the paths start at the folder the app is started from, as before."""
    from app.src.bootloader import Bootloader
    from app.src.server import new_home_orchestrator
    from app.tests.test_bootloader_launch import _deployment
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE", pd.PIPELINE_DATA_ENV):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    project, started_from = tmp_path / "project", tmp_path / "dep_data" / "user_data"      # a `locations` folder, so its files may be read
    for folder in (tmp_path / "home", project / "data", started_from / "data"):
        folder.mkdir(parents=True)
    for folder in (project, started_from):
        (folder / "data" / "a.tsv").write_text("sample_id\tv\n1\t2\n", encoding="utf-8")
    pipeline = tmp_path / "handoff" / "pipeline.yaml"
    pipeline.parent.mkdir()
    pipeline.write_text("recipe_id: tpl\ntables:\n  A:\n    path: data/a.tsv\n", encoding="utf-8")
    extra = {"project_root": str(project)} if with_project_root else {}
    dep, root = _deployment(tmp_path, default_app_features="qa", pipeline_data=str(pipeline), **extra)
    (root / "data_analysis_recipes" / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.chdir(started_from)
    entry = new_home_orchestrator(Bootloader()).pipeline_data_of("tpl").entries["A"]
    assert entry.usable, entry.problem
    base = project if with_project_root else started_from      # without a `project_root`: unchanged, the folder the app is started from
    assert os.path.realpath(entry.path) == os.path.realpath(base / "data" / "a.tsv")


# -- the origin path of a copy is counted from the project root, wherever the app is started from ---------------------------------

def _exported_origins(view, manager) -> tuple[dict, str]:
    """What the pipeline handoff leaves for a reader: the origin path per table in the session's register, and the lines of README.txt and report.qmd (one writer)."""
    from app.handlers.export_handlers import data_file_lines, data_file_records
    assert not pd.take_pipeline_data(view, manager, DEMO).refused
    register = _sync(view, manager)
    origins = {table: rec["original_path"] for table, rec in register["main_data"]["files"].items()}
    origins[METADATA_ID] = sr.current_metadata(register)["original_path"]
    return origins, "\n".join(data_file_lines(data_file_records(view, DEMO, view.get_source_files(DEMO))))


@pytest.mark.parametrize("started_in_project", (True, False))
def test_the_origin_of_a_pipeline_file_is_named_from_the_project_root_wherever_the_app_starts(world, monkeypatch, started_in_project):
    elsewhere = world.tmp / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(world.base if started_in_project else elsewhere)
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir(),
                            pipeline_data=world.handoff, example_base=world.base)      # as `server.new_home_orchestrator` wires it
    origins, lines = _exported_origins(view, world.manager)
    assert origins == {table: world.entries[table].from_project for table in origins}, origins
    assert TABLE in origins and METADATA_ID in origins
    for entry in world.entries.values():
        assert f"(copied from {entry.from_project})" in lines, entry.from_project
    assert str(world.tmp) not in lines, "no machine path travels"


def test_the_origin_of_example_data_is_named_from_the_project_root_and_a_file_outside_it_is_not_named(tmp_path, monkeypatch):
    project, outside, elsewhere = tmp_path / "project", tmp_path / "outside", tmp_path / "elsewhere"
    for folder in (project / "recipes", project / "data", outside, elsewhere):
        folder.mkdir(parents=True)
    for file in (project / "data" / "in.tsv", outside / "out.tsv"):
        file.write_text("sample_id\n1\n", encoding="utf-8")
    recipe = project / "recipes" / "tpl.yaml"
    recipe.write_text("id: tpl\n", encoding="utf-8")
    (project / "recipes" / "tpl.data.yaml").write_text(
        "recipe_id: tpl\ntables:\n  In:\n    path: ../data/in.tsv\n  Out:\n    path: ../../outside/out.tsv\n", encoding="utf-8")
    monkeypatch.chdir(elsewhere)
    view = DataOrchestrator(project / "recipes", example_base=project, allowed_data_folders=(project, outside))
    entries = read_example_data(recipe.with_name("tpl.data.yaml"), "tpl", allowed=(project, outside), project=project).entries
    assert entries["In"].from_project == "data/in.tsv"
    assert sr.portable_path(entries["Out"].from_project) is None, "a file in an allowed folder outside the project: its path is not written"
    through_view = view.example_data_of("tpl", {"data_schemas": {"In": {}, "Out": {}}}).entries
    assert {t: e.from_project for t, e in through_view.items()} == {t: e.from_project for t, e in entries.items()}
