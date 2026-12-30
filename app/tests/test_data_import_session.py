"""Data Import and the session (S8): an Apply of other MAIN data tells the user BEFORE anything is kept that it starts a new session on the original recipe, and the user says yes or no.

What is tested, without a browser (the handlers are run as plain functions on a real orchestrator, a real `SessionManager` and a real store; the sync of HOME is played by the same
calls it makes, `ensure_register` with the files the view reads; `test_data_import_session_browser.py` runs the whole thing in a browser):
  * the impact (pure): equal main data (no dialog), other main data (dialog), metadata only (no dialog), mixed (dialog, said), the same other data a second time (reopens that session),
    a view that reads no data yet, files the view reads that cannot be read;
  * the handler: other main data shows the dialog and keeps NOTHING until yes; cancel (no yes) keeps nothing; yes keeps the copies, the earlier session and its saved steps are untouched
    and a new register is made; a refused file shows its reasons and no dialog and keeps nothing; metadata only is applied at once as before.

Mutation index (grep "MUTATION"; each seen failing):
  MUTATION A  `import_impact` compares nothing: every upload asks
  MUTATION B  `import_impact` never asks
  MUTATION C  the handler applies at once, then shows the dialog
  MUTATION D  the handler keeps the files before the yes
  MUTATION E  the same data again is told as a new session

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_data_import_session.py -q
"""
import contextlib
import hashlib
import io
import json
import shutil
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from shiny import reactive, render, ui

import app.handlers.data_import_handlers as handlers
from app.modules import data_import_session as dis
from app.modules import session_data  # noqa: F401 - the module of the copies (W4a)
from app.modules.session_data import SHORT_HASH_LENGTH
from app.modules import session_register as sr
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_import_check import Candidate, check_candidates
from app.modules.session_data import session_intake
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import tier1_path_for
from app.tests.listed_data import list_data
from app.modules.session_manager import SessionManager, files_now, make_audit_step

RECIPE = """id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    source: {{type: local_tsv, path: {t_path}}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{type: String, is_entity_id: true}}
      country: {{type: String}}
    tier1: {{steps: []}}
  U:
    source: {{type: local_tsv, path: {u_path}}}
    null_values: []
    strip: false
    completion: {{marker: U_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      id: {{type: String, is_entity_id: true}}
      value: {{type: Float64}}
    tier1: {{steps: []}}
metadata_schema:
  source: {{type: local_tsv, path: {m_path}}}
  null_values: []
  strip: false
  completion: {{marker: M_not_in_original_data, meaning: no result for this entity}}
  input_fields:
    sample_id: {{type: String, is_entity_id: true}}
    species: {{type: String}}
  tier1: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: T
        mapping: {{x: country}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
"""

T_OWN = "sample_id\tcountry\ns1\tNO\ns2\tSE\n"
T_OTHER = "sample_id\tcountry\ns7\tDK\ns8\tFI\n"
T_THIRD = "sample_id\tcountry\ns9\tIS\n"
U_OWN = "id\tvalue\nu1\t1.5\n"
M_OWN = "sample_id\tspecies\ns1\tcat\ns2\tdog\n"
M_NEW = "sample_id\tspecies\ns1\tcat\ns2\thorse\n"      # S7: an update keeps the ids of the session (D-0986); it changes information only
T_BAD = "sample_id\tcountry\ns1\tNO\textra\tfield\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class World:
    def __init__(self, root: Path):
        self.root = root
        self.data, self.up, self.recipes, self.raw = root / "data", root / "uploads", root / "recipes", root / "raw"
        for folder in (self.data, self.up, self.recipes, self.raw):
            folder.mkdir(parents=True)
        self.t, self.u, self.m = self.data / "T.tsv", self.data / "U.tsv", self.data / "M.tsv"
        self.t.write_text(T_OWN)
        self.u.write_text(U_OWN)
        self.m.write_text(M_OWN)
        (self.recipes / "tiny.yaml").write_text(RECIPE.format(t_path=self.t, u_path=self.u, m_path=self.m))
        list_data(self.recipes / "tiny.yaml", base=self.data)      # W5 (D-0967): the files are listed in the example-data file
        self.orch = DataOrchestrator(self.recipes, example_base=self.data)
        self.manager = SessionManager(root / "user")
        self.store = self.manager.new_intake_dir()      # W4a: the intake folder of the view, where an Apply keeps its copies (the name `store` kept for the tests)
        self.orch.intake_dir = self.store
        self.n = 0

    def own_files(self) -> dict:
        return {p: p.read_bytes() for p in self.data.rglob("*") if p.is_file()}

    def stored(self) -> list[Path]:
        return sorted(p for p in self.store.rglob("*") if p.is_file() and p.name not in ("INDEX.md", "README.txt")) if self.store.exists() else []

    def upload(self, name: str, text: str, ds_id: str) -> Candidate:
        self.n += 1
        path = self.up / f"{self.n}_{name}"
        path.write_text(text)
        return Candidate(name=name, tmp_path=path, ds_id=ds_id)

    def files(self) -> dict:
        with contextlib.redirect_stdout(io.StringIO()):
            return files_now(self.orch, "tiny")

    def open_session(self, prefer: str | None = None) -> dict:
        """What HOME's sync does: the register of the recipe on the data the view reads now (found or made)."""
        with contextlib.redirect_stdout(io.StringIO()):
            return self.manager.ensure_register("tiny", self.files(), prefer=prefer, recipe_name="Tiny",
                                                intake=session_intake(self.orch.session_files("tiny")) or None)

    def impact(self, *candidates: Candidate, current="now"):
        verdicts = check_candidates(self.orch, "tiny", list(candidates))
        assert all(v.ok for v in verdicts), [v.error for v in verdicts]
        return dis.import_impact(self.files() if current == "now" else current, verdicts, dis.hashes_of_uploads(verdicts), recipe_id="tiny", sessions_root=self.manager.root)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# -- the impact: when is the user asked --------------------------------------------------------------------------------

def test_main_data_equal_to_what_the_session_reads_asks_nothing(world):
    impact = world.impact(world.upload("T.tsv", T_OWN, "T"))
    assert not impact.asks and not impact.new_session and impact.changed == ()


def test_other_main_data_asks_and_names_the_table_and_the_uploaded_file(world):
    impact = world.impact(world.upload("other_T.tsv", T_OTHER, "T"))
    assert impact.asks and impact.new_session and impact.changed == (("T", "other_T.tsv"),) and impact.reopens is None
    text = " ".join(dis.dialog_lines(impact))
    assert "starts a new session from the template in the list" in text and "Your audit stays in" in text and "other_T.tsv" in text
    assert "your own files are not changed" in text


def test_a_metadata_only_upload_asks_nothing_it_is_an_update_of_the_same_session(world):
    impact = world.impact(world.upload("meta.tsv", M_NEW, "metadata_schema"))
    assert not impact.asks and impact.metadata_too and impact.changed == ()


def test_metadata_with_other_main_data_in_one_apply_asks_and_says_the_metadata_goes_with_it(world):
    impact = world.impact(world.upload("T.tsv", T_OTHER, "T"), world.upload("meta.tsv", M_NEW, "metadata_schema"))
    assert impact.asks and impact.metadata_too
    assert any("metadata file of this Apply is used by the new session too" in line for line in dis.dialog_lines(impact))
    assert [t for t, _ in impact.changed] == ["T"]        # the metadata is not counted as main data


def test_two_tables_one_of_them_unchanged_names_only_the_changed_one(world):
    impact = world.impact(world.upload("T.tsv", T_OWN, "T"), world.upload("U.tsv", "id\tvalue\nu9\t9.0\n", "U"))
    assert impact.asks and [t for t, _ in impact.changed] == ["U"]


def test_the_same_other_data_a_second_time_reopens_the_session_already_made_on_it(world):
    first = world.open_session()
    out = _apply_directly(world, world.upload("T.tsv", T_OTHER, "T"))
    assert out.ok
    second = world.open_session(prefer=first["session_id"])
    assert second["session_id"] != first["session_id"]
    # the view goes back to the earlier data (the recipe's own file), then uploads the same other data again
    world.orch.set_session_files("tiny", {})
    impact = world.impact(world.upload("again.tsv", T_OTHER, "T"))
    assert impact.asks and impact.reopens and impact.reopens["session_id"] == second["session_id"]      # MUTATION E: reopens is None
    assert dis.dialog_title(impact) == "This opens the session of this data"
    assert "Apply opens it" in " ".join(dis.dialog_lines(impact)) and "not applied until you restore" in " ".join(dis.dialog_lines(impact))


def test_a_view_that_reads_no_main_file_yet_has_no_earlier_session_nothing_is_asked(world):
    impact = world.impact(world.upload("T.tsv", T_OTHER, "T"), current={})
    assert not impact.asks


def test_files_the_view_cannot_read_ask_and_say_so(world):
    impact = world.impact(world.upload("T.tsv", T_OWN, "T"), current=None)
    assert impact.asks and impact.unknown_now and "could not read the files the session reads now" in " ".join(dis.dialog_lines(impact))
    assert not world.impact(world.upload("meta.tsv", M_NEW, "metadata_schema"), current=None).asks      # a metadata-only Apply has no main change to ask about


# -- the handler -------------------------------------------------------------------------------------------------------

def _apply_directly(world, *candidates):
    from app.modules.data_import_check import apply_import
    with contextlib.redirect_stdout(io.StringIO()):
        return apply_import(world.orch, "tiny", list(candidates), world.store)


class FakeInput:
    def __init__(self, values):
        self.values = values

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda: self.values[name]


class Panel:
    """`define_data_import_server` with its decorators made plain; a real orchestrator, session manager and store."""

    def __init__(self, world: World, monkeypatch, sid: str, flags=("metadata_ingestion_enabled", "data_ingestion_enabled")):
        self.world = world
        self.functions, self.notes, self.modals, self.removed = {}, [], [], []
        monkeypatch.setattr(reactive, "Effect", lambda fn: self.functions.setdefault(fn.__name__, fn))
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(render, "ui", lambda fn: self.functions.setdefault(fn.__name__, fn))
        monkeypatch.setattr(ui, "notification_show", lambda message, **kw: self.notes.append((kw.get("type"), str(message))))
        monkeypatch.setattr(ui, "modal_show", lambda modal, **kw: self.modals.append(str(modal)))
        monkeypatch.setattr(ui, "modal_remove", lambda *a, **k: self.removed.append(1))
        monkeypatch.setattr(handlers, "bootloader", SimpleNamespace(
            get_default_data_analysis_recipe=lambda: "tiny", get_app_folder=lambda name: world.root / "user" / "SPARMVET-VIZ_APP" / name,
            set_cached_asset=lambda *a, **k: None,
            is_enabled=lambda flag: flag in flags))      # the upload effects exist only when an ingestion flag is on; test_lab_enabled stays off
        self.usable = True      # what `view_data_status` says before the Apply: a recipe that waits for its files is not usable
        monkeypatch.setattr(handlers, "view_data_status", lambda *a: SimpleNamespace(usable=self.usable))
        self.run_version = reactive.Value(0)
        self.values = {"data_import_multi_upload": None, "data_import_apply": None, "data_import_new_session_yes": None}
        self.home_state = reactive.Value({"session_id": sid})
        self.trigger = reactive.Value(0)
        handlers.define_data_import_server(
            FakeInput(self.values), lambda fn: fn, SimpleNamespace(), orchestrator=world.orch, active_cfg=lambda: None,
            chosen_recipe=lambda: self.values.get("data_analysis_recipe_id") or "tiny", safe_input=lambda i, k, d: self.values.get(k, d), data_refresh_trigger=self.trigger, notification_log=reactive.Value([]),
            home_state=self.home_state, session_manager=world.manager, recipe_run_version=self.run_version)

    def run(self, name):
        with reactive.isolate(), contextlib.redirect_stdout(io.StringIO()):
            return self.functions[name]()

    def choose(self, *candidates: Candidate):
        """The user picks the files and assigns each to a dataset."""
        self.values["data_import_multi_upload"] = [{"name": c.name, "datapath": str(c.tmp_path)} for c in candidates]
        for i, c in enumerate(candidates):
            self.values[f"data_import_assign_{i}"] = c.ds_id
        self.run("_handle_multi_upload")

    def apply(self):
        self.run("_handle_apply")

    def yes(self):
        self.run("_handle_new_session_yes")

    def triggered(self) -> int:
        with reactive.isolate():
            return self.trigger.get()

    @property
    def texts(self):
        return [t for _, t in self.notes]


def _earlier_session_with_a_step(world):
    register = world.open_session()
    sid = register["session_id"]
    step = make_audit_step("filter_row", {"column": "country", "op": "eq", "value": "NO"}, reason="keep one", place="T3:p")
    world.manager.write_t3_ghost(sid, [step])
    return sid


def _tree(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_other_main_data_shows_the_dialog_and_keeps_nothing_until_the_user_says_yes(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    own, sessions = world.own_files(), _tree(world.manager.root)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    assert len(panel.modals) == 1 and "starts a new session from the template in the list" in panel.modals[0] and "Your audit stays in" in panel.modals[0]
    assert world.stored() == [] and world.orch.session_files("tiny") == {}            # MUTATION C / D: kept before the yes
    assert panel.triggered() == 0 and not any("imported and kept" in t for t in panel.texts)
    assert world.own_files() == own and _tree(world.manager.root) == sessions


def test_cancel_keeps_nothing_and_the_files_stay_chosen_for_another_try(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    sessions = _tree(world.manager.root)
    # Cancel is the modal's own button: no handler runs; a click on Apply again asks again and a stale yes cannot apply the old files
    panel.apply()
    assert len(panel.modals) == 2
    assert world.stored() == [] and _tree(world.manager.root) == sessions and world.orch.session_files("tiny") == {}
    panel.values["data_import_assign_0"] = "U"                    # the user changed the assignment before pressing yes: only the click's assignment is kept
    panel.yes()
    assert any(p.name.startswith(hashlib.sha256(T_OTHER.encode()).hexdigest()[:SHORT_HASH_LENGTH]) for p in world.stored())      # the asked files, as asked (T)
    assert set(world.orch.session_files("tiny")) == {"T"}


def test_a_yes_without_an_ask_does_nothing(world, monkeypatch):
    panel = Panel(world, monkeypatch, "s_x")
    panel.yes()
    assert world.stored() == [] and panel.modals == []


def test_yes_keeps_the_copy_the_earlier_session_and_its_steps_stay_and_a_new_session_is_made(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    before = _tree(world.manager.root / sid)
    own = world.own_files()
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    panel.yes()
    assert panel.removed and len(world.stored()) == 1 and world.own_files() == own
    assert any("1 file(s) imported and kept by the app" in t for t in panel.texts) and panel.triggered() == 1
    # what HOME's sync then does: the register of the recipe on the new main data is found or made, the earlier one is not touched
    new = world.open_session(prefer=sid)
    assert new["session_id"] != sid and world.manager.created_register
    assert [e["kind"] for e in new["events"]][:1] == ["created"]
    assert _tree(world.manager.root / sid) == before                       # the earlier session, its register and its saved steps: byte for byte
    assert sr.current_audit(new) is None                                   # no step in the new session


def test_a_refused_file_shows_its_reasons_no_dialog_and_nothing_is_kept(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    sessions = _tree(world.manager.root)
    panel.choose(world.upload("bad_T.tsv", T_BAD, "T"))
    panel.apply()
    assert panel.modals == [] and world.stored() == [] and world.orch.session_files("tiny") == {}
    assert any("Nothing was imported" in t for t in panel.texts)
    assert _tree(world.manager.root) == sessions
    panel.yes()                                                           # no ask was made: nothing happens
    assert world.stored() == []


def test_one_refused_file_among_other_main_data_asks_nothing_and_keeps_nothing(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"), world.upload("bad_U.tsv", "id\tvalue\nu1\tnot a number\n", "U"))
    panel.apply()
    assert panel.modals == [] and world.stored() == []


def test_a_metadata_only_upload_is_applied_at_once_as_before_with_no_dialog(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("meta.tsv", M_NEW, "metadata_schema"))
    panel.apply()
    assert panel.modals == [] and len(world.stored()) == 1 and any("1 file(s) imported and kept by the app" in t for t in panel.texts)


def _run_version(panel) -> int:
    with reactive.isolate():
        return panel.run_version.get()


def test_an_apply_on_a_usable_recipe_does_not_open_it_again(world, monkeypatch):
    """A metadata update of an open recipe is not a new run: recipe_run_version stays (D-0715 keeps the view; the run is for a recipe that waited for its files)."""
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("meta.tsv", M_NEW, "metadata_schema"))
    panel.apply()
    assert len(world.stored()) == 1 and _run_version(panel) == 0


def test_an_apply_on_a_recipe_that_waited_for_its_files_opens_it(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.usable = False
    panel.choose(world.upload("meta.tsv", M_NEW, "metadata_schema"))
    panel.apply()
    assert len(world.stored()) == 1 and _run_version(panel) == 1


def test_main_data_equal_to_the_current_session_is_applied_at_once_with_no_dialog(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("T.tsv", T_OWN, "T"))
    panel.apply()
    assert panel.modals == [] and len(world.stored()) == 1


def test_the_same_other_data_uploaded_twice_reopens_the_session_the_second_time(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    panel.yes()
    new = world.open_session(prefer=sid)
    # back on the earlier data (what the session panel's Restore of the earlier session does), then the same other data once more
    world.orch.set_session_files("tiny", {})
    panel2 = Panel(world, monkeypatch, sid)
    panel2.choose(world.upload("other_T_again.tsv", T_OTHER, "T"))
    panel2.apply()
    assert len(panel2.modals) == 1 and "This template already has a session on exactly this data" in panel2.modals[0] and "Apply opens it" in panel2.modals[0]
    panel2.yes()
    again = world.open_session(prefer=sid)
    assert again["session_id"] == new["session_id"] and not world.manager.created_register       # D-0723: the same session, none made
    assert len(world.stored()) == 1                                         # the same bytes are kept once


def test_the_asked_files_are_checked_again_at_the_yes(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    cand = world.upload("other_T.tsv", T_OTHER, "T")
    panel.choose(cand)
    panel.apply()
    cand.tmp_path.write_text(T_BAD)                                       # the file changed while the dialog was open
    panel.yes()
    assert world.stored() == [] and world.orch.session_files("tiny") == {}
    assert any("Nothing was imported" in t for t in panel.texts)


def test_the_dialog_is_made_from_the_register_label_of_the_session_the_view_is_on(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    world.manager.set_session_label(sid, "My first run")
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    assert "My first run" in panel.modals[0]


def test_the_ui_gives_the_two_ways_out_and_the_yes_is_its_own_click(world, monkeypatch):
    sid = _earlier_session_with_a_step(world)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    html = panel.modals[0]
    assert dis.CANCEL_LABEL in html and dis.CONFIRM_LABEL in html and "data_import_new_session_yes" in html and "priority" in html
    json.dumps(html)


def test_the_dialog_reopens_only_the_session_of_the_template_content_the_view_runs(world):
    """D-1062: two sessions on the same other data, one for each template content; the dialog names the one of the content the view runs (or none for a content that has no session)."""
    from app.modules import session_register as sr
    first = world.open_session()
    out = _apply_directly(world, world.upload("T.tsv", T_OTHER, "T"))
    assert out.ok
    second = world.open_session(prefer=first["session_id"])

    def other_content(reg):
        reg["recipe_copy"] = {**(reg.get("recipe_copy") or {}), "content_sha256": "c" * 64}
    sr.update_register(world.manager.root / second["session_id"], other_content)
    world.orch.set_session_files("tiny", {})
    verdicts = check_candidates(world.orch, "tiny", [world.upload("again.tsv", T_OTHER, "T")])
    for content, expected in ((sr.copy_content_of(world.manager.read_register(second["session_id"])), second["session_id"]), ("d" * 64, None)):
        impact = dis.import_impact(world.files(), verdicts, dis.hashes_of_uploads(verdicts), recipe_id="tiny", sessions_root=world.manager.root, content_sha256=content)
        assert (impact.reopens or {}).get("session_id") == expected


# -- a copy the session holds is deleted outside the app: the same file writes it back ----------------------------------

def _session_read_from_its_own_copies(world, *candidates) -> str:
    """A session made on uploaded files, with the view reading the copies in the session folder (as after a Restore)."""
    assert _apply_directly(world, *candidates).ok
    register = world.open_session()
    sid = register["session_id"]
    folder = world.manager.root / sid
    mapping = world.orch.session_files("tiny")
    held = session_data.take_into_session(folder, session_intake(mapping), world.files())
    world.orch.set_session_files("tiny", {t: replace(f, path=folder / held[t]["copy_path"], rel=held[t]["copy_path"]) for t, f in mapping.items()})
    return sid


def _delete_copy(world, table: str) -> Path:
    path = world.orch.session_files("tiny")[table].path
    path.unlink()
    return path


def _verdicts(world, *candidates):
    with contextlib.redirect_stdout(io.StringIO()):
        return check_candidates(world.orch, "tiny", list(candidates))


@pytest.mark.parametrize("table, own", [("T", T_OTHER), ("metadata_schema", M_NEW)])
def test_the_same_file_uploaded_again_writes_the_deleted_copy_back_without_a_question(world, monkeypatch, table, own):
    sid = _session_read_from_its_own_copies(world, world.upload("own.tsv", own, table))
    gone = _delete_copy(world, table)
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("again.tsv", own, table))
    panel.apply()
    assert panel.modals == [] and any("imported and kept" in t for t in panel.texts), panel.texts      # not a new session, not "identical metadata"
    assert world.open_session(prefer=sid)["session_id"] == sid and not world.manager.created_register
    assert gone.read_text() == own                                                                        # the session's copy is back


@pytest.mark.parametrize("table, own, other", [("T", T_OTHER, T_THIRD), ("metadata_schema", M_NEW, M_OWN)])
def test_another_file_for_the_deleted_copy_is_refused_with_the_reason_and_nothing_is_kept(world, table, own, other):
    _session_read_from_its_own_copies(world, world.upload("own.tsv", own, table))
    _delete_copy(world, table)
    before = world.stored()
    out = _apply_directly(world, world.upload("other.tsv", other, table))
    assert not out.ok and "that copy is no longer there" in out.verdicts[0].error and world.stored() == before
    assert "Other files can be imported only after that file is back." in out.verdicts[0].error


def test_while_a_second_copy_is_still_gone_the_result_does_not_say_the_plots_are_refreshing(world, monkeypatch):
    sid = _session_read_from_its_own_copies(world, world.upload("own_t.tsv", T_OTHER, "T"), world.upload("own_m.tsv", M_NEW, "metadata_schema"))
    _delete_copy(world, "T"), _delete_copy(world, "metadata_schema")
    panel = Panel(world, monkeypatch, sid)
    panel.choose(world.upload("again_t.tsv", T_OTHER, "T"))
    panel.apply()
    result = [t for t in panel.texts if "imported and kept" in t]
    assert len(result) == 1 and "Plots are refreshing" not in result[0], panel.texts
    assert "'own_m.tsv' is still gone" in result[0] and "Upload the same file again" in result[0], result
    panel.choose(world.upload("again_m.tsv", M_NEW, "metadata_schema"))
    panel.apply()
    assert "Plots are refreshing now." in panel.texts[-1] and "still gone" not in panel.texts[-1], panel.texts


def test_a_file_for_a_table_whose_copy_is_there_is_refused_while_another_copy_is_gone(world):
    _session_read_from_its_own_copies(world, world.upload("T.tsv", T_OTHER, "T"))
    _delete_copy(world, "T")
    (verdict,) = _verdicts(world, world.upload("U.tsv", "id\tvalue\nu9\t9.0\n", "U"))
    assert "that copy is no longer there" in verdict.error


@pytest.mark.parametrize("together", [True, False])
def test_two_deleted_copies_come_back_together_or_one_after_the_other(world, together):
    _session_read_from_its_own_copies(world, world.upload("T.tsv", T_OTHER, "T"), world.upload("meta.tsv", M_NEW, "metadata_schema"))
    _delete_copy(world, "T")
    _delete_copy(world, "metadata_schema")
    again = [world.upload("T.tsv", T_OTHER, "T"), world.upload("meta.tsv", M_NEW, "metadata_schema")]
    for batch in ([again] if together else [[again[0]], [again[1]]]):
        out = _apply_directly(world, *batch)
        assert out.ok, [v.error for v in out.verdicts]
    files = world.files()
    assert files["T"]["sha256"] == hashlib.sha256(T_OTHER.encode()).hexdigest()
    assert files["metadata_schema"]["sha256"] == hashlib.sha256(M_NEW.encode()).hexdigest()


# -- a replacement that fails half way (HOME-DATA-IMPORT-HANDLER-TEST) -----------------------------------------------------

@pytest.mark.parametrize("new_t, second, asks", [(T_THIRD, ("second_U.tsv", "id\tvalue\nu9\t9.0\n", "U"), True), (T_OTHER, ("second_meta.tsv", M_NEW, "metadata_schema"), False)])
def test_when_a_later_copy_fails_the_handler_keeps_the_data_the_session_read_and_says_nothing_was_imported(world, monkeypatch, new_t, second, asks):
    """The user replaces two files of a session that already reads an upload, and the copy of the second one cannot be made: the view reads what it read before (never one new and one old file), the one
    result line says so, nothing is refreshed, and the chosen files stay listed, so that a second Apply takes them. With other main data (`asks`) this is the yes of the dialog."""
    panel = Panel(world, monkeypatch, _earlier_session_with_a_step(world))
    dropped = []
    handlers.bootloader.set_cached_asset = lambda *a: dropped.append(a)
    panel.choose(world.upload("first_T.tsv", T_OTHER, "T"))
    panel.apply()
    panel.yes()
    assert panel.triggered() == 1 and len(world.stored()) == 1
    read_before, stored_before, sessions = world.orch.session_files("tiny"), _tree(world.store), _tree(world.manager.root)

    panel.choose(world.upload("second_T.tsv", new_t, "T"), world.upload(*second))
    if asks:
        panel.apply()          # asked first; nothing is copied before the yes
        assert panel.modals[1:]
    real_copy, failed = shutil.copyfile, []

    def the_second_copy_fails(src, dst):
        if str(src).endswith(second[0]):
            failed.append(dst)
            Path(dst).write_bytes(b"half")          # part of the file is on disk when the copy stops
            raise OSError("disk full")
        return real_copy(src, dst)

    panel.notes.clear()
    dropped.clear()
    with monkeypatch.context() as broken:
        broken.setattr(shutil, "copyfile", the_second_copy_fails)
        if asks:
            panel.yes()
        else:
            panel.apply()
    assert len(failed) == 1, "the copy of the second file was not reached"
    assert bool(panel.modals[1:]) is asks
    last_kind, last_text = panel.notes[-1]
    assert last_kind == "warning" and "Nothing was imported" in last_text and f"'{second[0]}'" in last_text, panel.notes
    assert not any("imported and kept" in t for t in panel.texts), panel.texts
    assert world.orch.session_files("tiny") == read_before and _tree(world.store) == stored_before and _tree(world.manager.root) == sessions
    assert panel.triggered() == 1 and dropped == [] and _run_version(panel) == 0
    listed = str(panel.run("data_import_assignment_ui"))
    assert "second_T.tsv" in listed and second[0] in listed, "the chosen files are gone: the user would think they were taken"

    panel.apply()
    if asks:
        panel.yes()
    assert panel.triggered() == 2 and set(world.orch.session_files("tiny")) == {"T", second[2]}


# -- a stored table that cannot be removed -------------------------------------------------------------------------------

def _stored_old_table(world, table: str) -> Path:
    """The stored table of `table`, built from the data the view reads now, where the handler looks for it."""
    path = tier1_path_for(world.root / "user" / "SPARMVET-VIZ_APP" / "tables", "tiny", table)
    with contextlib.redirect_stdout(io.StringIO()):
        world.orch.materialize_tier1("tiny", table, path)
    assert path.is_file()
    return path


def _shown(world, table: str, path: Path) -> list:
    """The rows HOME reads for `table` after the upload (the reader of every view)."""
    with contextlib.redirect_stdout(io.StringIO()):
        return world.orch.materialize_tier1("tiny", table, path).collect().rows()


def _apply_with_unlink(panel, monkeypatch, asks: bool, path: Path, error: OSError):
    """Apply while removing `path` raises `error` (a file held by another program, a folder without the right to write); the lock is released after."""
    real = Path.unlink
    tried = []

    def unlink(self, *args, **kwargs):
        if self == path:
            tried.append(self)
            raise error
        return real(self, *args, **kwargs)

    with monkeypatch.context() as locked:
        locked.setattr(Path, "unlink", unlink)
        panel.apply()
        if asks:
            panel.yes()
    assert tried == [path], "the removal of the old table was not reached"


@pytest.mark.parametrize("table, name, text, asks, new_value", [("T", "other_T.tsv", T_OTHER, True, "DK"), ("metadata_schema", "meta.tsv", M_NEW, False, "horse")])
def test_an_old_stored_table_that_cannot_be_removed_is_told_in_one_line_and_never_shown_for_the_new_data(world, monkeypatch, table, name, text, asks, new_value):
    panel = Panel(world, monkeypatch, _earlier_session_with_a_step(world))
    dropped = []
    handlers.bootloader.set_cached_asset = lambda *a: dropped.append(a)
    path = _stored_old_table(world, table)
    old_bytes = path.read_bytes()
    panel.choose(world.upload(name, text, table))
    panel.notes.clear()

    _apply_with_unlink(panel, monkeypatch, asks, path, PermissionError(13, "Permission denied"))

    kind, line = panel.notes[-1]
    assert kind == "warning" and "imported and kept" in line and f"'{table}'" in line and str(path) in line and "Permission denied" in line, panel.notes
    assert "close any program that uses the file" in line and "Plots are refreshing now" not in line, line
    assert panel.triggered() == 1 and dropped and table in world.orch.session_files("tiny")
    assert path.read_bytes() == old_bytes                         # the left-over file is there ...
    assert any(new_value in row for row in _shown(world, table, path))      # ... and the table read is that of the new data
    assert path.read_bytes() != old_bytes


def test_a_file_that_stays_locked_gives_an_error_and_never_the_old_table(world, monkeypatch):
    panel = Panel(world, monkeypatch, _earlier_session_with_a_step(world))
    path = _stored_old_table(world, "T")
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    real = Path.unlink

    def unlink(self, *args, **kwargs):
        if self == path:
            raise PermissionError(13, "Permission denied")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", unlink)
    panel.apply()
    panel.yes()
    with pytest.raises(PermissionError):
        _shown(world, "T", path)


def test_an_old_stored_table_that_is_already_gone_is_no_error(world, monkeypatch):
    """Another tab removed it between the look and the removal."""
    panel = Panel(world, monkeypatch, _earlier_session_with_a_step(world))
    path = tier1_path_for(world.root / "user" / "SPARMVET-VIZ_APP" / "tables", "tiny", "T")
    real = Path.exists
    monkeypatch.setattr(Path, "exists", lambda self, *a, **k: True if self == path else real(self, *a, **k))
    panel.choose(world.upload("other_T.tsv", T_OTHER, "T"))
    panel.apply()
    panel.yes()
    kind, line = panel.notes[-1]
    assert kind == "success" and "Plots are refreshing now." in line and "could not remove" not in line, panel.notes
