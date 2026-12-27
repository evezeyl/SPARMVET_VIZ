"""A detail of the provenance that cannot be read is told: on screen and in README.txt, report.qmd and effective_run.yaml (EXPORT-PROVENANCE-SILENT, D-0050).

Each detail fails once here. The export is not stopped.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_provenance_not_recorded.py -q
"""
import datetime
import subprocess
import sys
from types import SimpleNamespace
from unittest import mock

import pytest
import yaml

from app.handlers import export_handlers
from app.handlers.export_handlers import NOT_RECORDED, NOT_RECORDED_HEADING, build_export_provenance
from app.modules import app_versions
from app.tests.test_cache_chain import World
from app.tests.test_export_errors_visible import _bundle, _texts
from utils.table_keys import clear_data_analysis_recipe_cache

REAL_RUN_GROUP = app_versions.run_group


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _no_describe(cmd, *args, **kwargs):
    if "describe" in cmd:
        raise FileNotFoundError("no git at /home/someone/bin")
    return REAL_RUN_GROUP(cmd, *args, **kwargs)


def _orchestrator(**over):
    base = {"recipe_file": lambda rid: "/x/tiny.yaml", "recipe_run": lambda rid: None, "get_source_files": lambda rid: {}}
    return SimpleNamespace(**{**base, **over})


def _prov(orchestrator=None, **over):
    args = dict(now=datetime.datetime(2026, 12, 23, 12, 0, 0), data_analysis_recipe_id="tiny", safe_name="u", app_features="qa", preset="web", dpi=300,
                all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha="m" * 64, data_sha="d" * 64,
                bootloader=SimpleNamespace(available_data_analysis_recipes={}, project_root=None), orchestrator=orchestrator or _orchestrator())
    return build_export_provenance(**{**args, **over})


def _details(prov):
    return [m["detail"] for m in prov["not_recorded"]]


def _one_failure(prov, detail):
    assert _details(prov) == [detail], prov["not_recorded"]
    assert len(prov["problems"]) == 1 and detail in prov["problems"][0] and ". Suggestion:" in prov["problems"][0], prov["problems"]


def test_when_everything_is_read_nothing_is_reported():
    prov = _prov()
    assert prov["not_recorded"] == [] and prov["problems"] == []


def test_a_release_version_that_cannot_be_read_is_told():
    with mock.patch.object(app_versions, "run_group", _no_describe):
        prov = _prov()
    _one_failure(prov, "the release version (git describe)")
    assert prov["release_version"] == NOT_RECORDED
    assert "/home/someone" not in str(prov["not_recorded"]), "the files of the bundle never get the error's own words (a path of this computer)"


def test_git_describe_has_a_time_limit_and_one_that_is_over_it_is_told():
    limits = []

    def _too_long(cmd, *args, **kwargs):
        if "describe" not in cmd:
            return REAL_RUN_GROUP(cmd, *args, **kwargs)
        limits.append(kwargs.get("timeout"))
        raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))

    with mock.patch.object(app_versions, "run_group", _too_long):
        prov = _prov()
    assert limits == [app_versions.GIT_DESCRIBE_SECONDS]
    _one_failure(prov, "the release version (git describe)")
    assert prov["release_version"] == NOT_RECORDED


@pytest.mark.parametrize("key,detail", [("app", "the version of the app"), ("polars", "the version of Polars"),
                                        ("plotnine", "the version of plotnine"), ("git_commit", "the git commit of the app")])
def test_a_version_that_is_unknown_is_told(monkeypatch, key, detail):
    now = {**app_versions.current_versions(), key: app_versions.UNKNOWN}
    monkeypatch.setattr(app_versions, "current_versions", lambda: now)
    _one_failure(_prov(), detail)


def test_a_shiny_version_that_cannot_be_read_is_told(monkeypatch):
    monkeypatch.setitem(sys.modules, "shiny", None)
    _one_failure(_prov(), "the version of Shiny")


def test_a_recipe_file_the_app_does_not_know_is_told():
    prov = _prov(_orchestrator(recipe_file=lambda rid: None))
    _one_failure(prov, "the name and the place of the recipe file")
    assert prov["data_analysis_recipe_name"] == prov["data_analysis_recipe_path"] == NOT_RECORDED


def test_a_recipe_file_that_cannot_be_read_is_told():
    prov = _prov(_orchestrator(recipe_file=mock.Mock(side_effect=OSError("locked"))))
    _one_failure(prov, "the name and the place of the recipe file")


def test_data_files_that_cannot_be_listed_are_told():
    prov = _prov(_orchestrator(get_source_files=mock.Mock(side_effect=OSError("cannot list"))))
    assert _details(prov) == ["the data files (names, dates, sha256)"]
    assert any("cannot list" in p for p in prov["problems"])


def test_a_data_file_that_cannot_be_read_is_told_by_its_table(tmp_path):
    prov = _prov(_orchestrator(get_source_files=lambda rid: {"T": tmp_path / "gone.tsv"}))
    _one_failure(prov, "the date and the sha256 of the data file of the table T")


def test_the_keys_of_the_stored_tables_that_cannot_be_read_are_told(tmp_path, monkeypatch):
    stored = tmp_path / "t.parquet"
    stored.write_bytes(b"x")
    monkeypatch.setattr(export_handlers, "tier1_path_for", lambda *a: stored)
    monkeypatch.setattr("utils.hashing.get_parquet_metadata_hash", mock.Mock(side_effect=OSError("broken")))
    _one_failure(_prov(anchor_dir=tmp_path, tables=["T"]), "the keys of the stored tables")


def test_the_bundle_and_the_screen_say_what_is_missing(tmp_path, monkeypatch):
    notes = []
    with mock.patch.object(app_versions, "run_group", _no_describe):
        bundle = _bundle(World(tmp_path), notes, monkeypatch)
    member = {n.rsplit("/", 1)[-1]: bundle.read(n).decode() for n in bundle.namelist() if n.rsplit("/", 1)[-1] in ("README.txt", "report.qmd", "effective_run.yaml")}
    assert len(member) == 3, bundle.namelist()
    for name in ("README.txt", "report.qmd"):
        assert NOT_RECORDED_HEADING in member[name] and "the release version (git describe): it could not be read" in member[name] and "FileNotFoundError" not in member[name], name
    record = yaml.safe_load(member["effective_run.yaml"])
    assert record["not_recorded"] == [{"detail": "the release version (git describe)", "why": "FileNotFoundError"}]
    assert any("the release version (git describe)" in m for m in _texts(notes, "warning")), notes


def test_a_bundle_with_nothing_missing_says_nothing_about_it(tmp_path, monkeypatch):
    bundle = _bundle(World(tmp_path), [], monkeypatch)
    for name in bundle.namelist():
        if name.rsplit("/", 1)[-1] in ("README.txt", "report.qmd", "effective_run.yaml"):
            assert "not_recorded" not in bundle.read(name).decode() and "could NOT record" not in bundle.read(name).decode(), name


def test_a_text_with_special_characters_is_escaped_in_the_report(tmp_path, monkeypatch):
    """The heading and the lines go through the report's escaping function: markdown and HTML in them must not be read as markup."""
    special = "Heading <script> *x* `y` {{< z >}}:"
    monkeypatch.setattr(export_handlers, "NOT_RECORDED_HEADING", special)
    with mock.patch.object(app_versions, "run_group", _no_describe):
        bundle = _bundle(World(tmp_path), [], monkeypatch)
    report = next(bundle.read(n).decode() for n in bundle.namelist() if n.rsplit("/", 1)[-1] == "report.qmd")
    assert export_handlers._qp(special) in report and special not in report
    assert export_handlers._qp(special) != special, "the sample has to need escaping, else this test cannot fail"


@pytest.fixture
def release_folder(tmp_path, monkeypatch):
    """The app root of a release build: VERSION.txt and no git."""
    monkeypatch.setattr(app_versions, "_ROOT", tmp_path)
    app_versions.git_commit.cache_clear()
    yield tmp_path
    app_versions.git_commit.cache_clear()


def test_a_release_build_records_the_commit_and_release_of_its_version_file(release_folder):
    (release_folder / "VERSION.txt").write_text("release: app-0.1.0-linux\napp_version: 0.1.0\ngit_commit: abc1234\n", encoding="utf-8")
    with mock.patch.object(app_versions, "run_group", _no_describe):
        prov = _prov()
    assert prov["git_commit"] == "abc1234" and prov["release_version"] == "app-0.1.0-linux"
    assert not [d for d in _details(prov) if "commit" in d or "release" in d]


def test_a_release_built_without_git_says_the_commit_was_not_recorded(release_folder):
    (release_folder / "VERSION.txt").write_text("release: app-0.1.0-linux\ngit_commit: nogit\n", encoding="utf-8")
    assert app_versions.release_field("git_commit") == app_versions.UNKNOWN
    assert "the git commit of the app" in _details(_prov())


def test_a_release_without_git_unzipped_inside_another_repository_never_takes_its_commit(tmp_path, monkeypatch):
    """A release folder holds VERSION.txt; the repository around it is not the app's. Its commit and release name must not be recorded."""
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
    for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "outer"]):
        subprocess.run(git + args, cwd=tmp_path, check=True)
    root = tmp_path / "app-release"
    root.mkdir()
    (root / "VERSION.txt").write_text("git_commit: nogit\n", encoding="utf-8")
    monkeypatch.setattr(app_versions, "_ROOT", root)
    monkeypatch.chdir(root)
    app_versions.git_commit.cache_clear()
    try:
        prov = _prov()
    finally:
        app_versions.git_commit.cache_clear()
    assert prov["git_commit"] == app_versions.UNKNOWN and prov["release_version"] == NOT_RECORDED
    assert {"the git commit of the app", "the release version"} <= set(_details(prov))


def _repo_with_tag(folder, tag):
    folder.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
    for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", tag], ["tag", tag]):
        subprocess.run(git + args, cwd=folder, check=True)
    return folder


def test_the_release_name_is_that_of_the_app_not_of_the_folder_it_was_started_from(tmp_path, monkeypatch):
    app = _repo_with_tag(tmp_path / "app", "app-tag")
    monkeypatch.setattr(app_versions, "_ROOT", app)
    monkeypatch.chdir(_repo_with_tag(tmp_path / "elsewhere", "other-tag"))
    assert _prov()["release_version"] == "app-tag"


def test_an_app_folder_that_is_not_a_git_checkout_takes_no_name_from_a_repository_around_it(tmp_path, monkeypatch):
    outer = _repo_with_tag(tmp_path / "outer", "outer-tag")
    (outer / "app").mkdir()
    monkeypatch.setattr(app_versions, "_ROOT", outer / "app")
    monkeypatch.chdir(outer)
    prov = _prov()
    assert prov["release_version"] == app_versions.NO_GIT_HISTORY == prov["git_commit"]


def test_a_copy_of_the_app_inside_another_repository_never_takes_its_commit(tmp_path, monkeypatch):
    """No `.git` in the app folder and no VERSION.txt: git would walk up to the repository around it, which is not the app's."""
    outer = _repo_with_tag(tmp_path / "outer", "outer-tag")
    root = outer / "app-copy"
    root.mkdir()
    monkeypatch.setattr(app_versions, "_ROOT", root)
    app_versions.git_commit.cache_clear()
    try:
        prov = _prov()
    finally:
        app_versions.git_commit.cache_clear()
    assert prov["git_commit"] == prov["release_version"] == app_versions.NO_GIT_HISTORY
    assert not [d for d in _details(prov) if "commit" in d or "release" in d]
