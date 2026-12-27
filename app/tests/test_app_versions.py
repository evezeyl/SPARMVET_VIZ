"""The versions of the software a session and an export were made with (SESSION-WORKSPACE-BUILD slice W1; D-0956, D-0961, D-0962, D-0963).

The app version is read from `pyproject.toml`, polars and plotnine from the installed packages, the commit from git (`unknown` with no git). The register and every save record them. A
Restore of a session whose save was made with another app, polars or plotnine version is refused, nothing applied; another commit alone is no reason. The export records the app version.

Mutation index (each seen failing):
  MUTATION W1a  `app_version` reads the installed package instead of `pyproject.toml` (the root package is not installed: "unknown")
  MUTATION W1b  `versions_problem` also compares the git commit
  MUTATION W1c  the handler ignores `session_version_refusal` (the session is restored on other software)
  MUTATION W1d  a save does not record its versions
  MUTATION W1e  `git_commit` raises when git is missing

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_app_versions.py -q
"""
import subprocess
import tomllib
from pathlib import Path

import pytest
from shiny import reactive

from app.modules import app_versions as av
from app.modules import session_register as sr
from app.modules.session_manager import session_version_refusal
from app.tests.register_seed import a_step, data_files
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen

ROOT = Path(__file__).resolve().parents[2]
SAME = {"app": "0.1.0", "polars": "1.2.3", "plotnine": "0.14.0", "git_commit": "abc1234"}


def _as(monkeypatch, **changes):
    monkeypatch.setattr(av, "current_versions", lambda: {**SAME, **changes})


# -- the one function that gives the versions --------------------------------------------------------------------------

def test_the_app_version_is_the_one_in_pyproject_toml():
    expected = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert av.app_version() == expected != "unknown"          # MUTATION W1a fails here


def test_polars_and_plotnine_are_the_installed_versions():
    import plotnine
    import polars
    got = av.current_versions()
    assert got["polars"] == polars.__version__ and got["plotnine"] == plotnine.__version__
    assert set(got) == {"app", "polars", "plotnine", "git_commit"} and all(isinstance(v, str) and v for v in got.values())


def test_no_git_gives_unknown_and_never_an_error(monkeypatch):
    def boom(*a, **k):
        raise FileNotFoundError("git")
    monkeypatch.setattr(subprocess, "run", boom)
    av.git_commit.cache_clear()
    try:
        assert av.git_commit() == "unknown"          # MUTATION W1e fails here
        assert av.current_versions()["git_commit"] == "unknown"
    finally:
        av.git_commit.cache_clear()


def test_a_missing_pyproject_gives_unknown(monkeypatch, tmp_path):
    monkeypatch.setattr(av, "_ROOT", tmp_path)
    assert av.app_version() == "unknown"


def test_the_rule_compares_app_polars_plotnine_and_never_the_commit():
    assert av.versions_problem(SAME, SAME) is None
    assert av.versions_problem({**SAME, "git_commit": "other"}, SAME) is None          # MUTATION W1b fails here
    assert av.versions_problem({**SAME, "app": "0.2.0"}, SAME) == {"app": ("0.2.0", "0.1.0")}
    assert av.versions_problem({**SAME, "polars": "9.9"}, SAME) == {"polars": ("9.9", "1.2.3")}
    assert set(av.versions_problem({**SAME, "polars": "9", "plotnine": "8"}, SAME)) == {"polars", "plotnine"}
    assert av.versions_problem(None, SAME) is None and av.versions_problem({}, SAME) is None, "a record with no versions cannot differ"


# -- the register and the saves record them -----------------------------------------------------------------------------

def test_a_new_register_records_the_versions(tmp_path, monkeypatch):
    _as(monkeypatch)
    register = sr.new_register("tiny", "a" * 64, data_files(tmp_path))
    assert register["versions"] == SAME


def test_a_save_records_the_versions_it_was_made_with(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {})
    _as(monkeypatch, polars="9.9.9")
    screen.manager.write_t3_ghost(KEY, audit_steps=[a_step()])
    save = screen.manager.list_t3_ghosts(KEY)[0]
    assert save["versions"] == {**SAME, "polars": "9.9.9"}          # MUTATION W1d fails here


# -- the pure refusal ---------------------------------------------------------------------------------------------------

def test_the_refusal_names_both_versions_and_says_to_delete(tmp_path, monkeypatch):
    _as(monkeypatch)
    register = sr.new_register("tiny", "a" * 64, data_files(tmp_path), label="my run")
    text = session_version_refusal(register, {"versions": {**SAME, "polars": "0.9.0"}})
    assert text and "my run" in text and "not restored" in text
    assert "polars version 0.9.0 (session) against 1.2.3 (this app)" in text
    assert "polars 0.9.0" in text and "polars 1.2.3" in text, "both sets of versions are listed"
    assert ". Suggestion: delete the session" in text


def test_the_save_is_judged_not_the_register(tmp_path, monkeypatch):
    _as(monkeypatch, app="0.2.0")
    register = sr.new_register("tiny", "a" * 64, data_files(tmp_path))          # made with app 0.2.0
    assert session_version_refusal(register, {"versions": {**SAME, "app": "0.2.0"}}) is None
    _as(monkeypatch)
    assert session_version_refusal(register, {"versions": {**SAME, "app": "0.2.0"}}), "now app 0.1.0: the save of 0.2.0 is refused"
    assert session_version_refusal(register, {"versions": SAME}) is None, "the save made with the running version is accepted although the register is older"


def test_another_commit_alone_is_accepted(tmp_path, monkeypatch):
    _as(monkeypatch)
    register = sr.new_register("tiny", "a" * 64, data_files(tmp_path))
    assert session_version_refusal(register, {"versions": {**SAME, "git_commit": "zzzzzzz"}}) is None


def test_a_record_with_no_versions_is_refused(tmp_path, monkeypatch):
    _as(monkeypatch)
    register = sr.new_register("tiny", "a" * 64, data_files(tmp_path))
    register.pop("versions")
    assert "before the app recorded the software versions" in session_version_refusal(register, {})
    assert session_version_refusal(register, None)


# -- the Restore of the screen ------------------------------------------------------------------------------------------

def _state(screen):
    with reactive.isolate():
        return dict(screen.home_state.get())


def test_a_restore_on_another_polars_version_is_refused_and_nothing_is_applied(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _as(monkeypatch, polars="0.20.0")
    screen.manager.write_t3_ghost(KEY, audit_steps=[a_step()])
    _as(monkeypatch)          # the app is now run with polars 1.2.3
    before = _state(screen)
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and "polars version 0.20.0 (session) against 1.2.3 (this app)" in errors[0], screen.notes          # MUTATION W1c fails here
    assert _state(screen) == before and not _state(screen).get("audit_pipeline")


def test_a_restore_on_another_app_version_is_refused(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _as(monkeypatch, app="0.0.9")
    screen.manager.write_t3_ghost(KEY, audit_steps=[a_step()])
    _as(monkeypatch)
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and "app version 0.0.9 (session) against 0.1.0 (this app)" in errors[0], screen.notes
    assert not _state(screen).get("audit_pipeline")


def test_a_restore_on_equal_versions_and_another_commit_goes_through(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _as(monkeypatch, git_commit="1111111")
    screen.manager.write_t3_ghost(KEY, audit_steps=[a_step()])
    _as(monkeypatch, git_commit="2222222")
    screen.run("_handle_session_actions")
    assert screen.texts("error") == [] and screen.texts("warning") == [], screen.notes
    assert _state(screen)["audit_pipeline"]


def test_a_session_with_no_versions_is_refused_at_restore(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _as(monkeypatch)
    screen.manager.write_t3_ghost(KEY, audit_steps=[a_step()])
    # a session made before W1: neither the register nor the save holds versions
    folder = screen.manager.root / KEY
    register = sr.read_register(folder)
    register.pop("versions")
    (folder / sr.REGISTER_FILE).write_text(__import__("json").dumps(register))
    for save in (folder / sr.AUDITS_DIR).rglob("audit_*.json"):
        data = __import__("json").loads(save.read_text())
        data.pop("versions")
        save.write_text(__import__("json").dumps(data))
    screen.run("_handle_session_actions")
    assert any("before the app recorded the software versions" in m for m in screen.texts("error")), screen.notes
    assert screen.texts("warning") == [], screen.notes
    assert not _state(screen).get("audit_pipeline")


# -- the export ---------------------------------------------------------------------------------------------------------

def test_the_export_provenance_records_the_app_version_and_the_versions_of_the_one_function(monkeypatch):
    from datetime import datetime
    from types import SimpleNamespace
    from app.handlers.export_handlers import build_export_provenance
    _as(monkeypatch)
    monkeypatch.setattr(av, "has_uncommitted_changes", lambda: False)
    prov = build_export_provenance(
        now=datetime(2026, 12, 3), data_analysis_recipe_id="tiny", safe_name="x", app_features="qa", preset="p", dpi=100,
        all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha="a" * 64, data_sha="b" * 64, bootloader=SimpleNamespace(available_data_analysis_recipes={}))
    assert prov["app_version"] == "0.1.0" and prov["git_commit"] == "abc1234"
    assert prov["software_versions"]["polars"] == "1.2.3" and prov["software_versions"]["plotnine"] == "0.14.0" and prov["software_versions"]["app"] == "0.1.0"


@pytest.mark.parametrize("readable", [True, False])
def test_the_export_provenance_names_the_version_of_pillow_or_says_it_is_not_recorded(monkeypatch, readable):
    """Pillow writes the pictures of an export."""
    import PIL
    from datetime import datetime
    from types import SimpleNamespace
    from app.handlers.export_handlers import build_export_provenance
    if not readable:
        monkeypatch.delattr(PIL, "__version__")
    prov = build_export_provenance(
        now=datetime(2026, 12, 3), data_analysis_recipe_id="tiny", safe_name="x", app_features="qa", preset="p", dpi=100,
        all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha="a" * 64, data_sha="b" * 64, bootloader=SimpleNamespace(available_data_analysis_recipes={}))
    unrecorded = [line["detail"] for line in prov["not_recorded"]]
    if readable:
        assert prov["software_versions"]["pillow"] == PIL.__version__ and "the version of Pillow" not in unrecorded
    else:
        assert "pillow" not in prov["software_versions"] and "the version of Pillow" in unrecorded
