"""The versions an export records when the app runs from a release or without git history, and what the builds put there (item 465).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_release_versions.py -q
"""
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

from app.handlers.export_handlers import NOT_RECORDED
from app.modules import app_versions, session_import
from app.tests.test_cache_chain import World
from app.tests.test_export_errors_visible import _bundle
from app.tests.test_export_provenance_not_recorded import _details, _fresh_cache, _prov, _repo_with_tag, release_folder  # noqa: F401 - fixtures

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


smoke = _load("smoke_portable_for_versions", ROOT / "assets" / "scripts" / "smoke_portable_release.py")
build = _load("build_portable_for_versions", ROOT / "assets" / "scripts" / "build_portable_release.py")


def _as_container(monkeypatch, image_ref):
    monkeypatch.setenv("container", "podman")
    if image_ref is None:
        monkeypatch.delenv("SPARMVET_IMAGE_REF", raising=False)
    else:
        monkeypatch.setenv("SPARMVET_IMAGE_REF", image_ref)


# ---- a copy without git history ---------------------------------------------------------------------------------------------------------------------------------

def test_a_copy_without_git_and_without_a_version_file_says_so_and_warns_nothing(release_folder):  # noqa: F811
    (release_folder / "uv.lock").write_text("lock\n", encoding="utf-8")
    shutil.copy(ROOT / "pyproject.toml", release_folder)
    prov = _prov()
    assert prov["git_commit"] == prov["release_version"] == app_versions.NO_GIT_HISTORY
    assert prov["not_recorded"] == [] and prov["problems"] == []


def test_a_checkout_where_git_fails_is_still_listed(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()      # says "checkout", but git cannot read it
    (tmp_path / "uv.lock").write_text("lock\n", encoding="utf-8")
    monkeypatch.setattr(app_versions, "_ROOT", tmp_path)
    app_versions.git_commit.cache_clear()
    try:
        prov = _prov()
    finally:
        app_versions.git_commit.cache_clear()
    assert {"the git commit of the app", "the release version (git describe)"} <= set(_details(prov))
    assert app_versions.NO_GIT_HISTORY not in (prov["git_commit"], prov["release_version"])


def test_the_refusal_of_an_old_bundle_does_not_name_the_words_as_a_commit():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("top/effective_run.yaml", yaml.safe_dump({"git_commit": app_versions.NO_GIT_HISTORY}))
    assert session_import._bundle_commit(zipfile.ZipFile(buffer), "top") is None


# ---- uv.lock and the container image ----------------------------------------------------------------------------------------------------------------------------

def test_the_hash_of_uv_lock_is_that_of_the_app_folder_and_a_missing_one_is_listed(release_folder):  # noqa: F811
    prov = _prov()
    assert prov["uv_lock_sha256"] is None and "the sha256 of uv.lock" in _details(prov)
    (release_folder / "uv.lock").write_bytes(b"lock\n")
    assert _prov()["uv_lock_sha256"] == hashlib.sha256(b"lock\n").hexdigest()


def test_an_image_that_says_its_name_is_recorded(monkeypatch):
    _as_container(monkeypatch, "example/app:1.0")
    prov = _prov()
    assert prov["containerized"] is True and prov["image_ref"] == "example/app:1.0" and prov["not_recorded"] == []


@pytest.mark.parametrize("image_ref", [None, ""])
def test_an_image_that_does_not_say_its_name_is_listed(monkeypatch, image_ref):
    _as_container(monkeypatch, image_ref)
    prov = _prov()
    assert prov["image_ref"] is None and _details(prov) == ["the name of the container image"]


def test_outside_a_container_no_image_name_is_expected(monkeypatch):
    monkeypatch.delenv("container", raising=False)
    monkeypatch.setenv("SPARMVET_IMAGE_REF", "example/app:1.0")
    if Path("/.dockerenv").exists():
        pytest.skip("this test run is itself in a container")
    prov = _prov()
    assert prov["image_ref"] is None and prov["not_recorded"] == []


def test_the_build_gives_the_image_its_name(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(build.shutil, "which", lambda name: "/bin/true")
    monkeypatch.setattr(build.subprocess, "run", lambda command, **k: calls.append(command))
    for extra, wanted in ((None, "local:1"), ("registry/app:1", "registry/app:1")):
        args = build.parse_args(["--flavour", "container", "--image", "local:1", "--engine", "podman", "--keep-stage"] + (["--image-ref", extra] if extra else []))
        build.build_image(tmp_path, args, "0.1.0", "abc")
        assert f"IMAGE_REF={wanted}" in calls[-1]
    dockerfile = (ROOT / "assets" / "containers" / "Dockerfile").read_text(encoding="utf-8")
    assert 'ENV SPARMVET_IMAGE_REF="${IMAGE_REF}"' in dockerfile and "ARG IMAGE_REF=" in dockerfile


def test_the_published_image_records_the_name_it_is_published_under():
    text = (ROOT / ".github" / "workflows" / "portable-release.yml").read_text(encoding="utf-8")
    assert '--image sparmvet-demo:publish --image-ref "$GHCR_IMAGE:$IMAGE_VERSION"' in text


@pytest.mark.parametrize("flavour", ["full", "source", "container"])
def test_every_build_of_a_release_holds_uv_lock(flavour, tmp_path):
    stage = tmp_path / "sparmvet"
    stage.mkdir()
    build.stage_files(build.load_profile(), flavour, stage)
    assert (stage / "uv.lock").read_bytes() == (ROOT / "uv.lock").read_bytes()


# ---- what the smoke tests read out of an exported bundle --------------------------------------------------------------------------------------------------------

def _record(bundle) -> dict:
    name = next(n for n in bundle.namelist() if n.rsplit("/", 1)[-1] == "effective_run.yaml")
    return yaml.safe_load(bundle.read(name))


def _rewritten(bundle, **changes) -> zipfile.ZipFile:
    """The exported record with some values changed, written as the app writes it."""
    record = _record(bundle)
    for key, value in changes.items():
        if key.startswith("software_"):
            record["software_versions"][key.removeprefix("software_")] = value
        else:
            record[key] = value
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("top/effective_run.yaml", yaml.safe_dump(record, sort_keys=False, allow_unicode=True))
    return zipfile.ZipFile(buffer)


def test_an_exported_bundle_with_every_version_passes_the_check_of_the_smoke_test(tmp_path, monkeypatch):
    bundle = _bundle(World(tmp_path), [], monkeypatch)
    assert smoke.version_problems(bundle) == []


@pytest.mark.parametrize("key,value,named", [
    ("app_version", "unknown", "app_version"), ("release_version", "not recorded", "release_version"), ("git_commit", app_versions.NO_GIT_HISTORY, "git_commit"),
    ("git_commit", "", "git_commit"), ("uv_lock_sha256", None, "uv_lock_sha256"), ("software_python", "", "software_versions.python"),
    ("software_polars", "unknown", "software_versions.polars"), ("software_plotnine", None, "software_versions.plotnine"), ("software_shiny", "", "software_versions.shiny"),
    ("software_app", "unknown", "software_versions.app"), ("software_pillow", "", "software_versions.pillow"),
])
def test_the_smoke_check_fails_on_a_version_that_is_not_there(tmp_path, monkeypatch, key, value, named):
    bundle = _bundle(World(tmp_path), [], monkeypatch)
    problems = smoke.version_problems(_rewritten(bundle, **{key: value}))
    assert len(problems) == 1 and problems[0].startswith(named), problems


def test_the_smoke_check_of_an_image_needs_the_container_and_its_name(tmp_path, monkeypatch):
    bundle = _bundle(World(tmp_path), [], monkeypatch)
    good = _rewritten(bundle, containerized=True, image_ref="example/app:1.0")
    assert smoke.version_problems(good, in_container=True) == []
    listed = _rewritten(bundle, containerized=True, image_ref=None, not_recorded=[{"detail": "the name of the container image", "why": "x"}])
    assert smoke.version_problems(listed, in_container=True) == ["image_ref is empty"]
    unseen = _rewritten(bundle, containerized=False, image_ref="example/app:1.0")
    assert smoke.version_problems(unseen, in_container=True) == ["containerized is not true, though the app runs in a container"]
    assert smoke.version_problems(listed) == [], "a zip is not asked for an image"


def test_the_image_smoke_tests_ask_for_the_container():
    scripts = ROOT / "assets" / "scripts"
    assert "export_and_check_report(page, formats, collected, in_container=True)" in (scripts / "smoke_release_image.py").read_text(encoding="utf-8")
    assert "export_and_check_report(page, in_container=True)" in (scripts / "smoke_release_apptainer.py").read_text(encoding="utf-8")


def test_the_smoke_check_fails_without_the_record():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("top/README.txt", "x")
    assert smoke.version_problems(zipfile.ZipFile(buffer)) == ["the export holds no effective_run.yaml"]


def test_the_smoke_test_knows_the_words_of_the_app():
    assert app_versions.NO_GIT_HISTORY in smoke.NOT_READ and app_versions.UNKNOWN in smoke.NOT_READ


def test_the_smoke_test_of_an_export_runs_the_check():
    import inspect
    assert "version_problems(bundle, in_container)" in inspect.getsource(smoke.export_and_check_report)


# ---- Posit Connect ----------------------------------------------------------------------------------------------------------------------------------------------

def _connect_tree(tmp_path: Path) -> Path:
    """A copy of what bundle_connect.sh needs, with a stand-in interpreter: no wheel is built and nothing is uploaded; the upload step keeps the VERSION.txt it saw."""
    tree = tmp_path / "app"
    (tree / "assets" / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "scripts" / "bundle_connect.sh", tree / "assets" / "scripts")
    shutil.copy(ROOT / "pyproject.toml", tree)
    (tree / "requirements-connect.txt").write_text("app\n", encoding="utf-8")
    script = (tree / "assets" / "scripts" / "bundle_connect.sh").read_text(encoding="utf-8")
    stub = tree / re.search(r'^PYTHON="\./(.+)"$', script, re.M).group(1)      # the interpreter the script names, inside this copy
    stub.parent.mkdir(parents=True)
    stub.write_text('#!/bin/sh\ncase "$*" in\n  *"pip wheel"*) touch pkgs/x.whl ;;\n  *app.src.main*) : ;;\n  *rsconnect*) cp VERSION.txt ../uploaded.txt ;;\n'
                    f'  *) PYTHONPATH="{ROOT / "assets" / "scripts"}" exec "{sys.executable}" "$@" ;;\nesac\n', encoding="utf-8")
    stub.chmod(0o755)
    return tree


def _deploy(tree: Path):
    env = {**os.environ, "CONNECT_SERVER": "https://example.invalid", "CONNECT_API_KEY": "<key>"}
    return subprocess.run(["bash", "assets/scripts/bundle_connect.sh", "--deploy"], cwd=tree, env=env, capture_output=True, text=True, timeout=120)


@pytest.mark.skipif(os.name == "nt", reason="a bash script")
def test_the_connect_bundle_uploads_a_version_file_and_removes_it(tmp_path, monkeypatch):
    tree = _repo_with_tag(tmp_path / "repo", "t")
    tree = _connect_tree(tree)
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
    subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "one"], cwd=tree, check=True)
    commit = build.git_short(tree)
    (tree / "VERSION.txt").write_text("git_commit: left-over\n", encoding="utf-8")      # an interrupted run left it
    done = _deploy(tree)
    assert done.returncode == 0, done.stdout + done.stderr
    uploaded = (tree.parent / "uploaded.txt").read_text(encoding="utf-8")
    assert f"git_commit: {commit}\n" in uploaded and f"release: sparmvet-connect-{build.app_version()}-{commit}\n" in uploaded
    assert not (tree / "VERSION.txt").exists(), "a VERSION.txt left in a checkout would be taken for the commit of later code"


def test_a_connect_bundle_of_a_folder_without_git_keeps_its_version_file_or_says_nogit(tmp_path):
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    build.write_connect_version_file(tmp_path)
    assert "git_commit: nogit\n" in (tmp_path / "VERSION.txt").read_text(encoding="utf-8")
    (tmp_path / "VERSION.txt").write_text("git_commit: kept\n", encoding="utf-8")
    build.write_connect_version_file(tmp_path)
    assert (tmp_path / "VERSION.txt").read_text(encoding="utf-8") == "git_commit: kept\n"


# ---- Apptainer --------------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("variable", ["APPTAINER_CONTAINER", "SINGULARITY_CONTAINER"])
def test_apptainer_is_a_container_and_a_missing_image_name_is_listed(monkeypatch, variable):
    monkeypatch.delenv("container", raising=False)
    monkeypatch.delenv("SPARMVET_IMAGE_REF", raising=False)
    monkeypatch.setenv(variable, "/x/image.sif")
    prov = _prov()
    assert prov["containerized"] is True and _details(prov) == ["the name of the container image"]
    monkeypatch.setenv("SPARMVET_IMAGE_REF", "example/app:1.0")
    assert _prov()["image_ref"] == "example/app:1.0"


def test_the_start_of_the_image_and_the_export_read_the_same_apptainer_variables():
    text = (ROOT / "release" / "container_start.py").read_text(encoding="utf-8")
    body = text[text.index("def runs_in_apptainer"):].split("\n\n\n")[0]
    assert set(re.findall(r'env\.get\("([A-Z_]+)"\)', body)) == set(app_versions.APPTAINER_VARIABLES)


# ---- a VERSION.txt in a checkout, another repository around the app, changes not committed ----------------------------------------------------------------------

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    """A checkout of its own that stands for the app folder: one committed file in each code folder and one outside them."""
    folder = tmp_path / "checkout"
    folder.mkdir()
    for name in ("app/a.py", "libs/b.py", "config/c.yaml", "docs/d.md"):
        (folder / name).parent.mkdir(exist_ok=True)
        (folder / name).write_text("one\n", encoding="utf-8")
    shutil.copy(ROOT / "pyproject.toml", folder)
    (folder / "uv.lock").write_text("lock\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "one"], ["tag", "v1"]):
        subprocess.run(GIT + args, cwd=folder, check=True)
    monkeypatch.setattr(app_versions, "_ROOT", folder)
    app_versions.git_commit.cache_clear()
    yield folder
    app_versions.git_commit.cache_clear()


def test_a_checkout_never_believes_a_version_file(checkout):
    (checkout / "VERSION.txt").write_text("release: old\ngit_commit: 0000000\n", encoding="utf-8")
    prov = _prov()
    assert prov["release_version"] == "v1" and prov["git_commit"] == build.git_short(checkout) and prov["not_recorded"] == []


def test_a_clean_checkout_says_the_commit_and_nothing_about_changes(checkout):
    (checkout / "docs" / "d.md").write_text("two\n", encoding="utf-8")      # outside the code folders
    (checkout / ".git" / "info" / "exclude").write_text("*.pyc\n", encoding="utf-8")
    (checkout / "app" / "a.pyc").write_text("x\n", encoding="utf-8")        # ignored by git
    prov = _prov()
    assert prov["git_commit"] == build.git_short(checkout) and prov["release_version"] == "v1" and prov["problems"] == []


@pytest.mark.parametrize("name", ["app/a.py", "libs/b.py", "config/c.yaml", "app/new.py", "libs/new_module/m.py", "config/new.yaml"])
def test_changes_that_are_not_committed_are_said(checkout, name):
    (checkout / name).parent.mkdir(exist_ok=True)
    (checkout / name).write_text("two\n", encoding="utf-8")
    prov = _prov()
    assert prov["git_commit"] == build.git_short(checkout) + app_versions.UNCOMMITTED_WORDS
    assert prov["release_version"] == "v1" + app_versions.UNCOMMITTED_WORDS
    assert prov["not_recorded"] == [] and prov["problems"] == [], "information, not a failure"


def test_a_question_about_changes_that_git_cannot_answer_is_listed(checkout, monkeypatch):
    monkeypatch.setattr(app_versions, "has_uncommitted_changes", lambda: (_ for _ in ()).throw(OSError("x")))
    assert _details(_prov()) == ["whether the app had changes that are not in the commit"]


@pytest.mark.parametrize("broken", ["empty folder", "bad file"])
def test_a_broken_git_inside_another_repository_never_gives_the_outer_commit(tmp_path, monkeypatch, broken):
    outer = _repo_with_tag(tmp_path / "outer", "outer-tag")
    root = outer / "app-copy"
    root.mkdir()
    if broken == "empty folder":
        (root / ".git").mkdir()
    else:
        (root / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")
    monkeypatch.setattr(app_versions, "_ROOT", root)
    app_versions.git_commit.cache_clear()
    try:
        prov = _prov()
    finally:
        app_versions.git_commit.cache_clear()
    assert prov["git_commit"] == app_versions.UNKNOWN and prov["release_version"] == NOT_RECORDED
    assert {"the git commit of the app", "the release version (git describe)"} <= set(_details(prov))


# ---- our own image knows that it is an image --------------------------------------------------------------------------------------------------------------------

def _no_trace(monkeypatch):
    for name in ("container", "SPARMVET_IMAGE_REF") + app_versions.APPTAINER_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    if Path("/.dockerenv").exists():
        pytest.skip("this test run is itself in a container")


def _release_of(folder: Path, flavour: str) -> None:
    (folder / "VERSION.txt").write_text(f"release: r\nflavour: {flavour}\ngit_commit: abc1234\n", encoding="utf-8")


def test_the_image_is_containerized_without_any_trace_of_a_container_program(release_folder, monkeypatch):  # noqa: F811
    _release_of(release_folder, "container")
    _no_trace(monkeypatch)
    prov = _prov()
    assert prov["containerized"] is True and "the name of the container image" in _details(prov)
    monkeypatch.setenv("SPARMVET_IMAGE_REF", "example/app:1.0")
    assert _prov()["image_ref"] == "example/app:1.0"


@pytest.mark.parametrize("flavour", ["full", "source"])
def test_a_zip_is_containerized_only_by_a_trace(release_folder, monkeypatch, flavour):  # noqa: F811
    _release_of(release_folder, flavour)
    _no_trace(monkeypatch)
    outside = _prov()
    assert outside["containerized"] is False and "the name of the container image" not in _details(outside)
    monkeypatch.setenv("container", "podman")
    assert _prov()["containerized"] is True


@pytest.mark.parametrize("flavour", ["full", "source", "container"])
def test_every_build_writes_its_flavour(flavour, tmp_path, monkeypatch):
    written = {}
    class Stop(Exception):
        pass
    def keep(stage, **fields):
        written.update(fields)
        raise Stop
    monkeypatch.setattr(build, "write_version_file", keep)
    for name in ("add_quarto", "add_tinytex", "add_chromium"):
        monkeypatch.setattr(build, name, lambda stage, target, cache: stage)
    monkeypatch.setattr(build, "fetch_python", lambda *a: "3.14")
    monkeypatch.setattr(build, "install_libraries", lambda *a: 0)
    monkeypatch.setattr(build, "site_packages_of", lambda stage, target: stage)
    monkeypatch.setattr(build, "prune_test_folders", lambda *a: (0, 0, 0))
    monkeypatch.setattr(build, "write_third_party", lambda *a, **k: a[3])
    args = build.parse_args(["--flavour", flavour, "--docs", "none", "--no-precompile", "--out", str(tmp_path)])
    with pytest.raises(Stop):
        build.build(args)
    assert written["flavour"] == flavour


@pytest.mark.parametrize("flavour", ["full", "source", "container"])
def test_a_release_with_a_git_history_of_somebody_else_stays_the_release(checkout, flavour, monkeypatch):
    monkeypatch.setenv("SPARMVET_IMAGE_REF", "example/app:1.0")      # the image flavour is asked for its name
    (checkout / "VERSION.txt").write_text(f"release: app-1\nflavour: {flavour}\ngit_commit: abc1234\n", encoding="utf-8")
    (checkout / "app" / "a.py").write_text("two\n", encoding="utf-8")      # against their own commit: not known against the release, so nothing is said
    prov = _prov()
    assert prov["git_commit"] == "abc1234" and prov["release_version"] == "app-1" and prov["not_recorded"] == []


@pytest.mark.skipif(os.name == "nt", reason="a bash script")
def test_the_connect_bundle_neither_writes_over_nor_removes_the_version_file_of_a_release(tmp_path):
    tree = _connect_tree(tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)
    own = "release: app-1\nflavour: source\ngit_commit: abc1234\n"
    (tree / "VERSION.txt").write_text(own, encoding="utf-8")
    done = _deploy(tree)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (tree.parent / "uploaded.txt").read_text(encoding="utf-8") == own and (tree / "VERSION.txt").read_text(encoding="utf-8") == own
    build.write_connect_version_file(tree)
    assert (tree / "VERSION.txt").read_text(encoding="utf-8") == own
