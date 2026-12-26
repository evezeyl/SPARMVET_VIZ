"""The portable release (zip with its own Python, and the uv way): the list of what ships, the build script, the launcher, the lock and the release configuration.

Headless and offline: the full build (Python, wheels, documentation) and the start of the real zip are `assets/scripts/smoke_portable_release.py`, run by the
workflow `.github/workflows/portable-release.yml`. What is checked here is what can go wrong without a download: a file listed but missing, a list that
leaks a file that must not ship, a start script that no longer matches the layout, a lock that drifts from the constraints, a settings file the app does not accept.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_portable_release.py -q
"""
from __future__ import annotations

import importlib.util
import json
import os
import socket
import stat
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = _load("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")
launch = _load("release_launch", ROOT / "release" / "launch.py")
smoke = _load("smoke_portable_release", ROOT / "assets" / "scripts" / "smoke_portable_release.py")


@pytest.fixture(autouse=True)
def _restore_process_state():
    """launch.main sets SPARMVET_DEPLOYMENT, PYTHONPATH, PATH (quarto, tinytex) and changes sys.path and the folder: restore all, so that a later test in the same worker does not see them."""
    environ, path, cwd = dict(os.environ), list(sys.path), os.getcwd()
    yield
    os.environ.clear()
    os.environ.update(environ)
    sys.path[:] = path
    os.chdir(cwd)


@pytest.fixture(scope="module")
def profile():
    return build.load_profile()


@pytest.fixture(scope="module")
def staged(tmp_path_factory, profile):
    """The release folder of the source flavour (no Python, no libraries, no documentation): what the build lays out from the list."""
    stage = tmp_path_factory.mktemp("stage") / "sparmvet-demo"
    stage.mkdir()
    build.stage_files(profile, "source", stage)
    return stage


CGMLST_SHIPPED = ("recipes/cgmlst_hamming.yaml", "recipes/cgmlst_hamming_readme.md")   # the recipe and its guide, no data


# ---- the list of what ships ------------------------------------------------------------------------------------------------------------------------------------

def test_every_listed_source_exists(profile):
    missing = [i["src"] for i in profile["copy"] + profile["file"] if not (ROOT / i["src"]).exists()]
    missing += [f"libs/{lib}/src" for lib in profile["release"]["libs"] if not (ROOT / "libs" / lib / "src").is_dir()]
    assert not missing, missing


def test_the_python_of_the_release_is_one_everywhere(profile):
    minor = profile["release"]["python"]
    assert (ROOT / ".python-version").read_text().strip() == minor
    requires = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["requires-python"]
    assert requires == f">={minor},<3.{int(minor.split('.')[1]) + 1}", requires


def test_what_must_not_ship_is_not_staged(staged):
    shipped = {p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file()}
    assert not [f for f in shipped if "/tests/" in f or f.startswith(("app/tests", "testing/", ".claude", "FOR_EVE", "tmpAI", "USER_DIRECTORY", "docs/"))], "tests, process files or docs sources in the release"
    assert not [f for f in shipped if f.startswith("libs/test_lab")], "the Test Lab library is not part of the demo"
    assert not [f for f in shipped if f.startswith("config/app_features/") and f != "config/app_features/release.yaml"], "only the release app features ship (no developer, no qa)"
    assert not [f for f in shipped if "blueprint_standard" in f or "testlab_standard" in f or f.startswith("config/ui/agents")]
    assert not [f for f in shipped if "cgmlst" in f.lower() and f not in CGMLST_SHIPPED], "the cgMLST recipe ships without any data or example-data file"
    assert not [f for f in shipped if f.endswith((".pyc",)) or "__pycache__" in f]


def test_what_must_ship_is_staged(staged):
    for needed in ["launch.py", "sparmvet_settings.yaml", "README.txt", "pyproject.toml", "uv.lock", ".python-version", "start-uv.bat", "start-uv.sh",
                   "app/src/main.py", "config/app_features/release.yaml", "config/ui/theme.css", "config/palettes.yaml",
                   "recipes/1_test_data_ST22_dummy.yaml", "recipes/figshare_integration.yaml", "assets/gallery_data/gallery_index.json"]:
        assert (staged / needed).is_file(), needed
    assert not (staged / "start.bat").exists(), "the full flavour's start script is not in the source flavour"


def test_the_examples_and_the_three_recipes_ship_and_cgmlst_has_no_data(staged):
    for needed in ["examples/README.txt", "examples/custom.css", "examples/sparmvet_settings.example.yaml",
                   "recipes/1_test_data_ST22_dummy.yaml", "recipes/figshare_integration.yaml", "recipes/cgmlst_hamming.yaml"]:
        assert (staged / needed).is_file(), needed
    assert not (staged / "recipes" / "cgmlst_hamming.data.yaml").exists()
    assert not [p for p in staged.rglob("*") if p.is_file() and "cgmlst" in p.as_posix().lower() and p.relative_to(staged).as_posix() not in CGMLST_SHIPPED]
    text = (staged / "recipes" / "cgmlst_hamming.yaml").read_text(encoding="utf-8")
    assert "USER_DIRECTORY" not in text and "own two files" in text
    readme = (staged / "examples" / "README.txt").read_text(encoding="utf-8")
    for column in ["isolate1", "hamming", "missing_alleles_isolate2", "Schema origin", "Species"]:
        assert column in readme, column


def test_every_settings_file_lists_all_three_recipes_that_ship(staged):
    for name in ["sparmvet_settings.yaml", "examples/sparmvet_settings.example.yaml"]:
        listed = yaml.safe_load((staged / name).read_text(encoding="utf-8"))["listed_data_analysis_recipes"]
        assert sorted(listed) == ["1_test_data_ST22_dummy", "cgmlst_hamming", "figshare_integration"], name
    example = yaml.safe_load((staged / "examples" / "sparmvet_settings.example.yaml").read_text(encoding="utf-8"))
    assert (staged / example["branding"]["theme_css"]).is_file()
    container = yaml.safe_load((ROOT / "release" / "container_settings.yaml").read_text(encoding="utf-8"))
    assert "cgmlst_hamming" in container["listed_data_analysis_recipes"]


def test_the_tester_guide_points_to_the_examples():
    guide = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8")
    assert "Playing with the examples" in guide and "examples/README.txt" in guide and "/sparmvet/app/examples" in guide


def test_the_example_data_files_the_recipes_list_are_in_the_release(staged):
    listed = 0
    for data_file in sorted((staged / "recipes").glob("*.data.yaml")):
        tables = yaml.safe_load(data_file.read_text(encoding="utf-8"))["tables"]
        for table, entry in tables.items():
            listed += 1
            target = (data_file.parent / entry["path"]).resolve()      # paths start at the folder of the recipe (D-1148)
            assert target.is_file(), f"{data_file.name}: table {table} lists {entry['path']}, which is not in the release"
            assert staged.resolve() in target.parents, f"{data_file.name}: table {table} lists {entry['path']}, which leaves the release"
    assert listed >= 18


def test_the_settings_list_only_recipes_that_ship(staged):
    settings = yaml.safe_load((staged / "sparmvet_settings.yaml").read_text(encoding="utf-8"))
    for recipe in settings["listed_data_analysis_recipes"]:
        assert (staged / "recipes" / f"{recipe}.yaml").is_file(), recipe
    for key, folder in settings["locations"].items():
        if key != "user_data":                      # the app makes user_data; the others must be there
            assert (staged / folder).is_dir(), (key, folder)
    assert settings["default_app_features"] == "release"
    assert not (staged / "config" / "app_features" / "developer.yaml").exists()


def test_batch_files_have_windows_line_ends(tmp_path, profile):
    stage = tmp_path / "full"
    stage.mkdir()
    build.stage_files(profile, "full", stage)
    for bat in stage.glob("*.bat"):
        data = bat.read_bytes()
        assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b""), bat.name
    assert os.access(stage / "start.sh", os.X_OK)


def test_the_start_scripts_set_utf8_and_enter_their_own_folder():
    # Windows opens text files with the local code page unless UTF-8 mode is on; the app reads and writes UTF-8 (labels with accents, recipe text)
    for name in ["start.bat", "start-uv.bat"]:
        text = (ROOT / "release" / name).read_text()
        assert 'cd /d "%~dp0"' in text and "set PYTHONUTF8=1" in text, name
    for name in ["start.sh", "start-uv.sh"]:
        text = (ROOT / "release" / name).read_text()
        assert 'cd "$(dirname "$0")"' in text and "PYTHONUTF8=1" in text, name
    assert r"%~dp0python\python.exe" in (ROOT / "release" / "start.bat").read_text()
    assert "./python/bin/python3" in (ROOT / "release" / "start.sh").read_text()


# ---- the release configuration the app reads -------------------------------------------------------------------------------------------------------------------

def test_the_staged_release_configuration_loads_in_the_real_bootloader(staged, tmp_path):
    """A child process in a copy of the staged folder, with only the staged code on the import path: HOME and GALLERY on, BLUEPRINT and Test Lab off, the three recipes offered."""
    import shutil
    work = tmp_path / "run"
    shutil.copytree(staged, work)         # the app makes its folder next to the settings: never in the shared stage
    script = (
        "import json, os, sys\n"
        f"sys.path[:0] = {[str(p) for p in launch.python_path_entries(work)]!r}\n"
        "os.environ['SPARMVET_DEPLOYMENT'] = os.path.abspath('sparmvet_settings.yaml')\n"
        "from app.src.bootloader import bootloader as b\n"
        "print('RESULT ' + json.dumps({'recipes': sorted(b.available_data_analysis_recipes), 'rejected': sorted(b.rejected_data_analysis_recipes),\n"
        " 'flags': {f: b.is_enabled(f) for f in ['gallery_enabled','blueprint_enabled','blueprint_agent_enabled','test_lab_enabled','t3_sandbox_enabled','export_enabled']},\n"
        " 'user_data': str(b.get_location('user_data'))}))\n")
    result = subprocess.run([sys.executable, "-c", script], cwd=work, capture_output=True, text=True, timeout=180, env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": ""})
    assert result.returncode == 0, result.stderr[-1500:]
    data = json.loads(next(line for line in result.stdout.splitlines() if line.startswith("RESULT "))[len("RESULT "):])
    assert data["recipes"] == ["1_test_data_ST22_dummy", "cgmlst_hamming", "figshare_integration"] and data["rejected"] == []
    assert data["flags"] == {"gallery_enabled": True, "blueprint_enabled": False, "blueprint_agent_enabled": False, "test_lab_enabled": False, "t3_sandbox_enabled": True, "export_enabled": True}
    assert (work / data["user_data"]).resolve() == (work / "my_data").resolve()      # the app reads a relative folder from the working folder: launch.py moves there first


# ---- the lock --------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_lock_holds_the_constrained_versions_for_windows_and_linux():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["uv"]
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    versions = {p["name"]: p["version"] for p in lock["package"]}
    for constraint in pyproject["constraint-dependencies"]:
        name, version = constraint.split("==")
        assert versions.get(name) == version, f"{name}: the lock has {versions.get(name)}, the constraint is {version} (run `uv lock`)"
    assert set(pyproject["environments"]) == {"sys_platform == 'win32'", "sys_platform == 'linux'"}
    assert pyproject["package"] is False
    assert lock["requires-python"] == "==3.14.*"


def test_the_lock_has_a_windows_wheel_for_each_compiled_package():
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    for name in ["polars-runtime-32", "numpy", "pandas", "pyarrow", "matplotlib", "fastexcel", "scipy", "statsmodels", "pillow"]:
        package = next(p for p in lock["package"] if p["name"] == name)
        urls = [w["url"] for w in package.get("wheels", [])]
        assert any("win_amd64" in u or "win32" in u for u in urls), f"{name} has no Windows wheel in the lock"
        assert any("manylinux" in u and "x86_64" in u for u in urls), f"{name} has no Linux wheel in the lock"


# ---- the launcher ----------------------------------------------------------------------------------------------------------------------------------------------

def test_free_port_skips_a_busy_port():
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        assert launch.free_port(first=port, tries=5) != port
    assert launch.free_port(first=port, tries=5) == port


def test_read_locations_are_full_paths_from_the_release_folder(tmp_path):
    settings = tmp_path / "s.yaml"
    settings.write_text("locations:\n  user_data: 'my_data/'\n  data_analysis_recipes: '~/mine/'\n", encoding="utf-8")
    found = launch.read_locations(settings, tmp_path)
    assert found["user_data"] == (tmp_path / "my_data").resolve()
    assert found["data_analysis_recipes"] == Path(os.path.expanduser("~/mine")).resolve()


def test_an_unwritable_folder_is_said_in_plain_words(tmp_path):
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    message = launch.check_writable(blocker / "inside")
    assert message and "cannot write" in message and "sparmvet_settings.yaml" in message
    assert launch.check_writable(tmp_path / "new" / "deeper") is None and (tmp_path / "new" / "deeper").is_dir()


def test_the_banner_says_address_how_to_stop_and_where_the_files_are():
    text = launch.banner(8003, {"user_data": Path("/x/my_data"), "data_analysis_recipes": Path("/x/recipes")})
    assert "http://127.0.0.1:8003" in text and "Close this window" in text and "/x/my_data" in text and "/x/recipes" in text and "this computer only" in text


def test_the_launcher_check_runs_in_the_staged_folder(staged, tmp_path):
    work = tmp_path / "copy"
    import shutil
    shutil.copytree(staged, work)
    result = subprocess.run([sys.executable, str(work / "launch.py"), "--check", "--port", "8123"], capture_output=True, text=True, timeout=120, env={**os.environ, "PYTHONUTF8": "1"})
    assert result.returncode == 0, result.stdout + result.stderr
    assert "http://127.0.0.1:8123" in result.stdout and str(work / "my_data") in result.stdout
    assert (work / "my_data").is_dir()
    (work / "sparmvet_settings.yaml").unlink()
    gone = subprocess.run([sys.executable, str(work / "launch.py"), "--check"], capture_output=True, text=True, timeout=120)
    assert gone.returncode == 2 and "settings file" in gone.stdout


# ---- the build script ------------------------------------------------------------------------------------------------------------------------------------------

def _listing(*rows):
    return [{"implementation": "cpython", "variant": "default", "arch": "x86_64", "version": v, "os": o, "libc": c, "url": f"https://example/{v}-{o}.tar.gz"} for v, o, c in rows]


def test_the_newest_patch_of_the_pinned_minor_is_picked_for_the_target():
    listing = _listing(("3.14.2", "windows", "none"), ("3.14.10", "windows", "none"), ("3.14.9", "linux", "gnu"), ("3.15.0", "windows", "none"), ("3.13.9", "windows", "none"))
    assert build.pick_python_url(listing, "3.14", "windows") == ("3.14.10", "https://example/3.14.10-windows.tar.gz")      # 3.14.10 is newer than 3.14.2 (not text order)
    assert build.pick_python_url(listing, "3.14", "linux")[0] == "3.14.9"


def test_no_python_for_the_target_is_a_plain_error():
    with pytest.raises(build.BuildError, match="no standalone CPython 3.14"):
        build.pick_python_url(_listing(("3.13.9", "windows", "none")), "3.14", "windows")
    with pytest.raises(build.BuildError):
        build.pick_python_url([], "3.14", "linux")


def test_a_listed_file_that_is_missing_stops_the_build(tmp_path):
    with pytest.raises(build.BuildError, match="not there"):
        build.copy_entry(tmp_path / "nope", tmp_path / "out")


def test_exclusions_apply_to_files_and_folders(tmp_path):
    (tmp_path / "src" / "tests").mkdir(parents=True)
    (tmp_path / "src" / "keep.py").write_text("x")
    (tmp_path / "src" / "tests" / "t.py").write_text("x")
    (tmp_path / "src" / "a.pyc").write_text("x")
    written = build.copy_entry(tmp_path / "src", tmp_path / "out", ["tests", "*.pyc"])
    assert [p.name for p in written] == ["keep.py"]


def test_a_rewrite_that_changes_nothing_is_an_error(tmp_path):
    (tmp_path / "recipes").mkdir()
    (tmp_path / "recipes" / "a.data.yaml").write_text("path: ./elsewhere/x.tsv\n", encoding="utf-8")
    with pytest.raises(build.BuildError, match="changed nothing"):
        build.apply_rewrites(tmp_path, [{"files": "recipes/*.data.yaml", "replace": [["./testing/", "./example_data/"]]}])
    with pytest.raises(build.BuildError, match="matches no file"):
        build.apply_rewrites(tmp_path, [{"files": "nothing/*.yaml", "replace": [["a", "b"]]}])


def test_the_zip_has_one_folder_and_keeps_the_execute_bit(tmp_path):
    stage = tmp_path / "stage"
    (stage / "bin").mkdir(parents=True)
    run = stage / "bin" / "run"
    run.write_text("#!/bin/sh\n")
    run.chmod(0o755)
    (stage / "data.txt").write_text("d")
    zip_path = tmp_path / "out" / "r.zip"
    size = build.make_zip(stage, "sparmvet-demo", zip_path)
    assert size == zip_path.stat().st_size > 0
    with zipfile.ZipFile(zip_path) as archive:
        assert {n.split("/")[0] for n in archive.namelist()} == {"sparmvet-demo"}
        assert stat.S_IMODE(archive.getinfo("sparmvet-demo/bin/run").external_attr >> 16) & stat.S_IXUSR
        assert not stat.S_IMODE(archive.getinfo("sparmvet-demo/data.txt").external_attr >> 16) & stat.S_IXUSR


def test_documentation_must_be_rendered_or_the_build_says_so(tmp_path):
    with pytest.raises(build.BuildError, match="no rendered documentation"):
        build.prepare_docs("reuse", tmp_path / "empty_site")
    (tmp_path / "docs" / "_site").mkdir(parents=True)
    with pytest.raises(build.BuildError, match="no rendered documentation"):
        build.prepare_docs("reuse", None, root=tmp_path)
    assert build.prepare_docs("none", None, root=tmp_path) is None
    (tmp_path / "docs" / "_site" / "index.html").write_text("<html>")
    assert build.prepare_docs("reuse", None, root=tmp_path) == tmp_path / "docs" / "_site"


# ---- the documentation pages ------------------------------------------------------------------------------------------------------------------------------------

def test_the_release_pages_are_in_the_book_and_share_the_tester_text():
    book = (ROOT / "docs" / "_quarto.yml").read_text()
    for page in ["deployment/portable_release.qmd", "deployment/release_howto.qmd"]:
        assert page in book and (ROOT / "docs" / page).is_file(), page
    assert "_tester_guide.md" in (ROOT / "docs" / "deployment" / "portable_release.qmd").read_text()
    assert (ROOT / "docs" / "deployment" / "_tester_guide.md").is_file()


def test_the_guide_and_the_settings_tell_that_moved_recipes_must_be_copied():
    # found in the test outside the repository: an empty recipes folder stops the app, and the guide did not say to copy the recipes
    guide = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text()
    settings = (ROOT / "release" / "sparmvet_settings.yaml").read_text()
    for text in (guide, settings):
        assert "copy everything" in text and "recipes" in text


# ---- integrity of the download and of the files shipped ------------------------------------------------------------------------------------------------------------

SUMS = "aaa111  cpython-3.14.4+1-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz\nbbb222 *other.tar.gz\n"


def test_the_published_hash_is_read_for_the_named_archive_only():
    assert build.published_sha256(SUMS, "cpython-3.14.4+1-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz") == "aaa111"
    assert build.published_sha256(SUMS, "other.tar.gz") == "bbb222"
    with pytest.raises(build.BuildError, match="no line for"):
        build.published_sha256(SUMS, "missing.tar.gz")


def test_a_download_whose_hash_differs_stops_the_build_and_is_removed(tmp_path):
    archive = tmp_path / "py.tar.gz"
    archive.write_bytes(b"not the published file")
    with pytest.raises(build.BuildError, match="does not match its published SHA-256"):
        build.verify_archive(archive, "0" * 64)
    assert not archive.exists()


def test_a_download_whose_hash_matches_passes(tmp_path):
    archive = tmp_path / "py.tar.gz"
    archive.write_bytes(b"the published file")
    build.verify_archive(archive, build.sha256_of(archive).upper())
    assert archive.exists()


def test_the_wheels_are_installed_with_their_hashes_checked():
    source = (ROOT / "assets" / "scripts" / "build_portable_release.py").read_text(encoding="utf-8")
    assert "--require-hashes" in source and "--no-hashes" not in source


def test_a_path_of_the_build_machine_in_a_shipped_file_stops_the_build(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "page.html").write_text('ROOT="/home/someone/work/repo"', encoding="utf-8")
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "lib.py").write_text("/home/someone/work/repo", encoding="utf-8")        # third-party code is not read
    with pytest.raises(build.BuildError, match="docs/page.html"):
        build.refuse_build_machine_paths(tmp_path, ["/home/someone"])
    (tmp_path / "docs" / "page.html").write_text("no path here", encoding="utf-8")
    build.refuse_build_machine_paths(tmp_path, ["/home/someone"])


def test_the_staged_release_holds_no_path_of_this_machine(staged):
    build.refuse_build_machine_paths(staged)


def test_the_batch_files_pass_the_arguments_on():
    for name in ("start.bat", "start-uv.bat"):
        assert "%*" in [l for l in (ROOT / "release" / name).read_text(encoding="utf-8").splitlines() if "launch.py" in l and not l.startswith("rem")][0]


def test_the_writable_check_covers_the_recipes_folder_inside_the_release_and_outside_it(tmp_path, monkeypatch):
    """D-1098: the recipes folder must be writable wherever it is (before, only a folder inside the release was checked)."""
    settings = tmp_path / "s.yaml"
    settings.write_text("locations:\n  user_data: ./my_data/\n  data_analysis_recipes: ./recipes/\n", encoding="utf-8")
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    asked = []
    monkeypatch.setattr(launch, "check_writable", lambda folder, advice=None: asked.append((folder.name, bool(advice))) or None)
    monkeypatch.chdir(tmp_path)
    assert launch.main(["--settings", str(settings), "--check"]) == 0
    assert asked == [("my_data", False), ("recipes", True)]
    outside = tmp_path / "elsewhere" / "recipes_outside"
    outside.parent.mkdir()
    settings.write_text(f"locations:\n  user_data: ./my_data/\n  data_analysis_recipes: {outside}\n", encoding="utf-8")
    asked.clear()
    assert launch.main(["--settings", str(settings), "--check"]) == 0
    assert ("recipes_outside", True) in asked


def test_the_start_stops_with_a_plain_sentence_when_the_recipes_folder_cannot_be_written(tmp_path, monkeypatch, capsys):
    settings = tmp_path / "s.yaml"
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    settings.write_text(f"locations:\n  user_data: ./my_data/\n  data_analysis_recipes: {blocker}/recipes\n", encoding="utf-8")
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    monkeypatch.chdir(tmp_path)
    assert launch.main(["--settings", str(settings), "--check"]) == 2
    out = capsys.readouterr().out
    assert "cannot write" in out and "must be writable" in out and "SPARMVET_RECIPES_DIR" in out


def test_the_start_stops_when_the_settings_still_name_the_removed_raw_data(tmp_path, monkeypatch, capsys):
    settings = tmp_path / "s.yaml"
    settings.write_text("locations:\n  user_data: ./my_data/\n  data_analysis_recipes: ./recipes/\n  raw_data: example_data/\n", encoding="utf-8")
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    monkeypatch.chdir(tmp_path)
    assert launch.main(["--settings", str(settings), "--check"]) == 2
    out = capsys.readouterr().out
    assert "raw_data" in out and "removed" in out and "delete this line" in out.lower()


def test_a_variable_sets_the_folders_and_the_start_text_says_where_each_value_came_from(tmp_path, monkeypatch, capsys):
    settings = tmp_path / "s.yaml"
    settings.write_text("locations:\n  user_data: ./my_data/\n  data_analysis_recipes: ./recipes/\n", encoding="utf-8")
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    monkeypatch.chdir(tmp_path)
    mine = tmp_path / "mine"
    monkeypatch.setenv("SPARMVET_USER_DATA", str(mine))
    monkeypatch.setenv("SPARMVET_PORT", "9123")
    assert launch.main(["--settings", str(settings), "--check"]) == 0
    out = capsys.readouterr().out
    assert mine.is_dir() and not (tmp_path / "my_data").exists(), "the folder of the variable is used, the one of the settings is not made"
    assert f"{mine}   (from the environment variable SPARMVET_USER_DATA)" in out
    assert "(from the settings file" in out and "http://127.0.0.1:9123" in out and "environment variable SPARMVET_PORT" in out
    assert launch.main(["--settings", str(settings), "--port", "9200", "--check"]) == 0
    assert "http://127.0.0.1:9200" in capsys.readouterr().out, "an option of the start wins over the variable"


def test_a_bad_port_or_a_locked_folder_stops_the_start_in_plain_words(tmp_path, monkeypatch, capsys):
    settings = tmp_path / "s.yaml"
    settings.write_text("locked_locations: [gallery]\nlocations:\n  user_data: ./my_data/\n  data_analysis_recipes: ./recipes/\n  gallery: ./g/\n", encoding="utf-8")
    (tmp_path / "g").mkdir()
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SPARMVET_PORT", "eighty")
    assert launch.main(["--settings", str(settings), "--check"]) == 2
    assert "not a number" in capsys.readouterr().out
    monkeypatch.delenv("SPARMVET_PORT")
    monkeypatch.setenv("SPARMVET_GALLERY_DIR", str(tmp_path))
    assert launch.main(["--settings", str(settings), "--check"]) == 2
    assert "locks the folder gallery" in capsys.readouterr().out


def test_a_gallery_folder_set_by_a_variable_that_does_not_exist_is_told_before_the_app_starts(tmp_path, monkeypatch, capsys):
    settings = tmp_path / "s.yaml"
    settings.write_text("locations:\n  user_data: ./my_data/\n  data_analysis_recipes: ./recipes/\n  gallery: ./g/\n", encoding="utf-8")
    monkeypatch.setattr(launch, "HERE", tmp_path.resolve())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SPARMVET_GALLERY_DIR", str(tmp_path / "typo_gallery"))
    assert launch.main(["--settings", str(settings), "--check"]) == 2
    out = capsys.readouterr().out
    assert "the Gallery examples" in out and "SPARMVET_GALLERY_DIR" in out


def test_the_trace_of_an_editable_install_on_the_build_machine_is_not_shipped(profile, tmp_path):
    """A `pip install -e` leaves libs/<lib>/src/<lib>.egg-info (git-ignored). Shipped, it made the library look installed twice and failed the isolation check of the image smoke test (2026-12-08)."""
    fake_root = tmp_path / "root"
    for lib in profile["release"]["libs"]:
        (fake_root / "libs" / lib / "src" / lib).mkdir(parents=True)
        (fake_root / "libs" / lib / "src" / lib / "__init__.py").write_text("")
    (fake_root / "libs" / "utils" / "src" / "utils.egg-info").mkdir()
    (fake_root / "libs" / "utils" / "src" / "utils.egg-info" / "PKG-INFO").write_text("x")
    (fake_root / "libs" / "ingestion" / "src" / "ingestion-0.1.dist-info").mkdir()
    (fake_root / "libs" / "ingestion" / "src" / "ingestion-0.1.dist-info" / "METADATA").write_text("x")
    written = build.copy_entry(fake_root / "libs" / "utils" / "src", tmp_path / "out_utils", ["__pycache__", "*.pyc", "*.egg-info", "*.dist-info"])
    assert not any("egg-info" in str(p) for p in written)
    source = (ROOT / "assets" / "scripts" / "build_portable_release.py").read_text(encoding="utf-8")
    assert '["__pycache__", "*.pyc", "*.egg-info", "*.dist-info"]' in source, "stage_files copies the libraries with that exclusion list"
    stage = tmp_path / "stage"
    stage.mkdir()
    only_libs = {"release": profile["release"], "copy": [], "file": [], "rewrite": []}
    build.stage_files(only_libs, "source", stage, root=fake_root)
    assert not list(stage.rglob("*.egg-info")) and not list(stage.rglob("*.dist-info"))
    assert (stage / "libs" / "utils" / "src" / "utils" / "__init__.py").is_file()


@pytest.mark.parametrize("status", [200, 404])
def test_a_documentation_page_the_app_does_not_serve_fails_the_smoke_test(tmp_path, status):
    (tmp_path / "index.html").write_text("x", encoding="utf-8")

    class Reader:
        def goto(self, address, **kwargs):
            return type("Answer", (), {"status": status, "ok": status < 400})()

        def close(self):
            pass

    page = type("Page", (), {"context": type("Context", (), {"new_page": lambda self: Reader()})()})()
    if status == 200:
        assert smoke.open_documentation(page, "http://127.0.0.1:1", tmp_path) == 1
    else:
        with pytest.raises(smoke.SmokeError, match="404"):
            smoke.open_documentation(page, "http://127.0.0.1:1", tmp_path)
