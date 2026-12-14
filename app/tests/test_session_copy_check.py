"""The recipe check with the profile `audit` on the session's copy of its template, at Restore and at every import (D-1313; refines D-1296, D-1294, D-1290).

What the design expects:
- a copy that passes the check opens (a copy with no audit steps, and a copy with a well-formed audit step);
- a copy that fails it is refused with ONE plain line that names the first problem of the checker; nothing is opened, written or changed (D-1313);
- the check runs at Restore (the session's copy in its folder, also when the session runs on its own copy because its template is not in the deployment), at the import of a session
  zip (before anything is written) and at the import of a bundle (before the session is made);
- the copy is a file of the session: it passes the recipe hash first (D-1296), the check judges what the hash cannot (a copy whose recorded hashes match but whose content breaks a rule).

Mutation index (each was made once and the named test failed):
  C1 Restore does not run the check          -> test_a_restore_of_a_copy_that_fails_the_check_is_refused_and_changes_nothing
  C2 the zip import does not run the check   -> test_a_session_zip_whose_copy_fails_the_check_is_refused_and_writes_nothing
  C3 the bundle import does not run the check -> test_a_bundle_whose_recipe_fails_the_check_is_refused_and_leaves_nothing

The order check of D-1294 (ST16, an audit step before an own step) is on the branch `task/audit-step-order`; its tests here are skipped until the checker has the code (`ST16`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_copy_check.py -q

# @deps
# provides: test:session_copy_check
# consumes: app/modules/recipe_copy.py (copy_check_refusal), app/modules/session_manager.py (import_session_zip), app/modules/bundle_importer.py, app/handlers/session_handlers.py
# consumed_by: CI
# doc: .claude/design/session_register.md, .claude/design/home_guardrails.md
# @end_deps
"""
from __future__ import annotations

import copy as _copy
import io
import zipfile
from pathlib import Path

import pytest
import yaml
from shiny import reactive

from app.modules import recipe_copy as rc
from app.modules import session_data
from app.modules import session_register as sr
from app.modules.bundle_importer import BundleImportError, import_bundle
from app.modules.session_data import put, session_intake
from app.modules.session_manager import SessionImportLimits, SessionImportRefused, SessionManager
from app.tests.register_seed import a_step, data_files, tiny_recipe_text
from app.tests.test_bundle_importer import _build_bundle, _fresh_bootloader, _tree
from app.tests.test_session_copy_restore import DEMO, _template
from app.tests.test_session_data import TinyView
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen
from utils import recipe_check
from utils.table_keys import clear_data_analysis_recipe_cache

BIG = SessionImportLimits(max_zip_bytes=10**8, max_unpacked_bytes=10**9, where="the test")
GOOD_STEP = {"id": "audit_1a2b3c4d_1", "action": "modif_filter", "column": "group", "op": "ne", "value": "zzz", "na": "keep", "comment": "the reason the user gave"}
HAS_ST16 = "ST16" in Path(recipe_check.__file__).read_text(encoding="utf-8")
NEEDS_ST16 = pytest.mark.skipif(not HAS_ST16, reason="D-1294 (ST16, the order of an audit step) is in the branch task/audit-step-order; these tests run once it has landed")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _with_steps(text: str, *steps: dict, own_after: dict | None = None) -> str:
    """The recipe text with `steps` appended to the tier 1 of its first table (the demo: its first table that is not the metadata; the tiny recipe: T). `own_after` is an own step written after them."""
    raw = yaml.safe_load(text)
    name = next(n for n in raw["data_schemas"] if n != "metadata_schema")
    held = raw["data_schemas"][name].setdefault("tier1", {}).setdefault("steps", [])
    held.extend(_copy.deepcopy(s) for s in steps)
    if own_after:
        held.append(_copy.deepcopy(own_after))
    return yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)


def _column_of_first_table(text: str) -> str:
    raw = yaml.safe_load(text)
    name = next(n for n in raw["data_schemas"] if n != "metadata_schema")
    return list(raw["data_schemas"][name]["input_fields"])[1]


def _no_reason(step: dict) -> dict:
    return {k: v for k, v in step.items() if k != "comment"}


# -- the check itself --------------------------------------------------------------------------------------------------------------

def test_a_copy_with_no_audit_steps_and_a_copy_with_a_good_audit_step_pass(tmp_path):
    path = tmp_path / "tiny.yaml"
    path.write_text(tiny_recipe_text("tiny"), encoding="utf-8")
    assert rc.copy_check_refusal(path, "restored") is None
    path.write_text(_with_steps(tiny_recipe_text("tiny"), GOOD_STEP), encoding="utf-8")
    assert rc.copy_check_refusal(path, "restored") is None


def test_a_copy_that_breaks_a_rule_is_refused_with_one_plain_line_naming_the_first_problem(tmp_path):
    path = tmp_path / "tiny.yaml"
    path.write_text(_with_steps(tiny_recipe_text("tiny"), _no_reason(GOOD_STEP)), encoding="utf-8")
    line = rc.copy_check_refusal(path, "imported")
    assert line and "was not imported and nothing was changed" in line and "[ST08]" in line and "reason" in line, line
    assert line.count("Suggestion:") <= 1 and "Suggestion: Suggestion" not in line and "\n" not in line, line


def test_a_file_that_cannot_be_read_as_a_recipe_is_refused_not_passed(tmp_path):
    path = tmp_path / "tiny.yaml"
    path.write_text("id: tiny\n- not a mapping\n", encoding="utf-8")
    assert rc.copy_check_refusal(path, "restored")
    assert rc.copy_check_refusal(tmp_path / "gone.yaml", "restored")


# -- Restore -----------------------------------------------------------------------------------------------------------------------

def _scene(tmp_path, monkeypatch, make_text):
    """A session of the demo template whose copy text is `make_text(flat text)`, with the register, the hashes and one save made on that copy (the hashes match: the check judges the content)."""
    version, trigger = reactive.Value(0), reactive.Value(0)
    recipes = tmp_path / "recipes"
    path = _template(recipes)
    files = data_files(tmp_path / "data")
    view = TinyView(files, recipes)
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe=DEMO, extra={"orchestrator": view, "data_refresh_trigger": trigger, "recipe_run_version": version})
    flat = rc.import_template(path)
    made = rc.FlatCopy(recipe_id=DEMO, text=make_text(flat.text))
    import shutil
    shutil.rmtree(screen.manager.root / KEY)
    record = rc.keep(screen.manager.root / KEY, made, "2026-12-01T10:00:00", "ST22 Dummy Dataset")
    sr.write_register(screen.manager.root / KEY, sr.new_register(DEMO, "", screen.files, session_id=KEY, recipe_copy=record))
    screen.manager.write_t3_ghost(KEY, [a_step()], {}, recipe_sha256=made.sha256)
    return screen, view, version


def _good_step_for(text: str) -> dict:
    return {**GOOD_STEP, "column": _column_of_first_table(text)}


def test_a_restore_of_a_copy_with_no_audit_steps_opens(tmp_path, monkeypatch):
    screen, view, version = _scene(tmp_path, monkeypatch, lambda t: t)
    screen.run("_handle_session_actions")
    run = view.recipe_run(DEMO)
    assert run is not None and run.session_id == KEY and not screen.texts("error"), screen.notes


def test_a_restore_of_a_copy_with_a_good_audit_step_opens(tmp_path, monkeypatch):
    screen, view, version = _scene(tmp_path, monkeypatch, lambda t: _with_steps(t, _good_step_for(t)))
    screen.run("_handle_session_actions")
    run = view.recipe_run(DEMO)
    assert run is not None and run.session_id == KEY and not screen.texts("error"), screen.notes


def test_a_restore_of_a_copy_that_fails_the_check_is_refused_and_changes_nothing(tmp_path, monkeypatch):
    screen, view, version = _scene(tmp_path, monkeypatch, lambda t: _with_steps(t, _no_reason(_good_step_for(t))))
    with reactive.isolate():
        before = dict(screen.home_state.get())
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")                                                           # MUTATION C1 fails here
    assert "does not pass the recipe check" in text and "was not restored and nothing was changed" in text and "[ST08]" in text and "Suggestion:" in text, text
    assert view.recipe_run(DEMO) is None
    with reactive.isolate():
        assert dict(screen.home_state.get()) == before and version.get() == 0
    last = screen.manager.read_register(KEY)["events"][-1]
    assert last["kind"] == "restore" and last["outcome"] == "refused" and "recipe check" in last["detail"]


def test_a_restore_of_a_copy_that_holds_the_removed_audit_steps_key_is_refused_naming_the_new_form(tmp_path, monkeypatch):
    """D-1280, D-1313: the removed two-list key is refused at Restore by the check; the line says how audit steps are written now (this was the gate's job at the opening, after the Restore)."""
    def old_form(text):
        raw = yaml.safe_load(text)
        raw["data_schemas"]["Summary"]["tier1"]["audit_steps"] = []
        return yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)
    screen, view, _version = _scene(tmp_path, monkeypatch, old_form)
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "audit_steps" in text and "plain step" in text and view.recipe_run(DEMO) is None, text


def test_a_restore_on_the_sessions_own_copy_refuses_a_copy_that_fails_the_check_and_moves_nothing(tmp_path, monkeypatch):
    """D-1252 path: the template is not in the deployment, so the Restore runs the session on its own copy; the same check refuses before the view is moved to it."""
    import shutil
    from types import SimpleNamespace
    from app.handlers import session_handlers
    screen, view, _version = _scene(tmp_path, monkeypatch, lambda t: _with_steps(t, _no_reason(_good_step_for(t))))
    screen2 = Screen(tmp_path / "second", monkeypatch, {RESTORE: 1}, open_recipe="another_recipe", extra={"orchestrator": view})
    shutil.rmtree(screen2.manager.root / KEY)
    shutil.copytree(screen.manager.root / KEY, screen2.manager.root / KEY)
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True, discovered_data_analysis_recipes={}, available_data_analysis_recipes={}))      # the template is not in this deployment
    screen2.run("_handle_session_actions")
    [text] = screen2.texts("error")
    assert "does not pass the recipe check" in text and "[ST08]" in text and view.recipe_run(DEMO) is None, screen2.notes


@NEEDS_ST16
def test_a_restore_of_a_copy_with_an_audit_step_before_an_own_step_is_refused(tmp_path, monkeypatch):
    """D-1294 (depends on task/audit-step-order, ST16): an audit step stands after the own steps of its tier; a copy edited against it is refused."""
    own = {"action": "polars_unique", "keep": "first", "maintain_order": True}
    screen, view, _version = _scene(tmp_path, monkeypatch, lambda t: _with_steps(t, _good_step_for(t), own_after=own))
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "[ST16]" in text and view.recipe_run(DEMO) is None, text


# -- the import of a session zip -----------------------------------------------------------------------------------------------------

def _source(tmp_path, text):
    sm = SessionManager(tmp_path / "src" / "user")
    folder = tmp_path / "src" / "up"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "my_amr.tsv").write_text("sample_id\tgene\nS7\tmecA\n")
    stored, _ = put(sm.root / KEY, folder / "my_amr.tsv", "my_amr.tsv", ".tsv")
    files = {**data_files(tmp_path / "src" / "data"), "amr": {"path": str(stored.path), "sha256": stored.sha256}}
    record = rc.keep(sm.root / KEY, rc.FlatCopy(recipe_id="tiny", text=text), "2026-12-01T10:00:00")
    register = sr.new_register("tiny", "a" * 64, files, session_id=KEY, intake=session_data.take_into_session(sm.root / KEY, session_intake({"amr": stored}), files), recipe_copy=record)
    sr.write_register(sm.root / KEY, register)
    sm.write_t3_ghost(KEY, [a_step()], {})
    return sm


def test_a_session_zip_with_a_good_copy_is_imported(tmp_path):
    sm = _source(tmp_path, _with_steps(tiny_recipe_text("tiny"), GOOD_STEP))
    other = SessionManager(tmp_path / "dst" / "user")
    assert other.import_session_zip(sm.export_session_zip(KEY), limits=BIG) == KEY


def test_a_session_zip_whose_copy_fails_the_check_is_refused_and_writes_nothing(tmp_path):
    sm = _source(tmp_path, _with_steps(tiny_recipe_text("tiny"), _no_reason(GOOD_STEP)))
    other = SessionManager(tmp_path / "dst" / "user")
    before = _tree(tmp_path / "dst")
    with pytest.raises(SessionImportRefused, match=r"nothing was written.*does not pass the recipe check.*\[ST08\]"):      # MUTATION C2 fails here
        other.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    assert _tree(tmp_path / "dst") == before and other.read_register(KEY) is None


def test_a_session_zip_whose_copy_fails_the_check_leaves_the_stored_session_of_the_same_key_as_it_was(tmp_path):
    good = _source(tmp_path / "a", tiny_recipe_text("tiny"))
    bad = _source(tmp_path / "b", _with_steps(tiny_recipe_text("tiny"), _no_reason(GOOD_STEP)))
    other = SessionManager(tmp_path / "dst" / "user")
    other.import_session_zip(good.export_session_zip(KEY), limits=BIG)
    stored = other.read_register(KEY)
    with pytest.raises(SessionImportRefused, match="does not pass the recipe check"):
        other.import_session_zip(bad.export_session_zip(KEY), limits=BIG, on_exists="replace")
    assert other.read_register(KEY) == stored


@NEEDS_ST16
def test_a_session_zip_with_an_audit_step_before_an_own_step_is_refused(tmp_path):
    own = {"action": "polars_unique", "keep": "first", "maintain_order": True}
    sm = _source(tmp_path, _with_steps(tiny_recipe_text("tiny"), GOOD_STEP, own_after=own))
    with pytest.raises(SessionImportRefused, match=r"\[ST16\]"):
        SessionManager(tmp_path / "dst" / "user").import_session_zip(sm.export_session_zip(KEY), limits=BIG)


# -- the import of a bundle ----------------------------------------------------------------------------------------------------------

def _bundle_with_recipe(zb: bytes, change) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zb)) as zin, zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if "/data_analysis_recipes_reproducibility/" in info.filename:
                data = change(data.decode("utf-8")).encode("utf-8")
            zout.writestr(info, data)
    return out.getvalue()


def _tiny_step_text(step):
    return lambda text: _with_steps(text, step)


def test_a_bundle_whose_recipe_has_a_good_audit_step_is_imported(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    result = import_bundle(_bundle_with_recipe(zb, _tiny_step_text(GOOD_STEP)), bootloader=_fresh_bootloader(tmp_path))
    assert result.session_id


def test_a_bundle_whose_recipe_fails_the_check_is_refused_and_leaves_nothing(tmp_path):
    zb, _run, _orig = _build_bundle(tmp_path)
    with pytest.raises(BundleImportError, match=r"does not pass the recipe check.*\[ST08\]"):      # MUTATION C3 fails here
        import_bundle(_bundle_with_recipe(zb, _tiny_step_text(_no_reason(GOOD_STEP))), bootloader=_fresh_bootloader(tmp_path))
    assert list((tmp_path / "recipes").iterdir()) == [] and _tree(tmp_path / "user_data") == set()
