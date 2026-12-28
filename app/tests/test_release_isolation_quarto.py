"""The release runs only on its own Python, libraries and Quarto (D-1081, D-1082, D-1083), in every build: the zip with its Python, the uv way, the image, Apptainer.

Headless and offline. What needs the real thing (an image, Apptainer, a browser, the Windows runner) is `assets/scripts/smoke_portable_release.py`,
`smoke_release_image.py` and `smoke_release_apptainer.py`, run by `.github/workflows/portable-release.yml`. Here: the rules those scripts judge by (they must be able to FAIL),
the isolation of the launcher on a hostile environment, the Quarto pin and its installer, what each flavour ships, and the guide.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_release_isolation_quarto.py -q
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest
import yaml
from app.tests.program_said import said

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = _load("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")
quarto_install = sys.modules["quarto_install"]
smoke = _load("smoke_portable_release", ROOT / "assets" / "scripts" / "smoke_portable_release.py")
smoke_image = _load("smoke_release_image", ROOT / "assets" / "scripts" / "smoke_release_image.py")
smoke_apptainer = _load("smoke_release_apptainer", ROOT / "assets" / "scripts" / "smoke_release_apptainer.py")
DOCKERFILE = (ROOT / "assets" / "containers" / "Dockerfile").read_text(encoding="utf-8")
WORKFLOW = ROOT / ".github" / "workflows" / "portable-release.yml"
PIN = ROOT / "release" / "quarto.toml"


@pytest.fixture(scope="module")
def profile():
    return build.load_profile()


def _stage(profile, flavour, tmp_path_factory):
    stage = tmp_path_factory.mktemp(flavour) / "sparmvet-demo"
    stage.mkdir()
    build.stage_files(profile, flavour, stage)
    return stage


@pytest.fixture(scope="module", params=["full", "source", "container"])
def stage(request, profile, tmp_path_factory):
    return _stage(profile, request.param, tmp_path_factory)


# ---- Python runs isolated (D-1081) -----------------------------------------------------------------------------------------------------------------------

def test_the_image_starts_python_isolated_and_has_no_user_site():
    entry = re.search(r"^ENTRYPOINT (\[.*\])$", DOCKERFILE, re.M)
    assert entry, "the image has an ENTRYPOINT"
    command = json.loads(entry.group(1))
    assert command[0] == "python" and command[1] == "-I", "-I: no user site-packages, no PYTHONPATH, no PYTHONHOME of the computer (Apptainer binds the home folder)"
    assert command[-1] == "/sparmvet/app/container_start.py"
    assert "-X" in command and "utf8" in command, "-I ignores PYTHONUTF8, so the mode is asked for explicitly"
    assert re.search(r"PYTHONNOUSERSITE=1", DOCKERFILE), "the programs the app starts get no user site either"


def test_every_start_script_runs_python_isolated():
    windows_python = (ROOT / "release" / "start.bat").read_text()
    assert r'"%~dp0python\python.exe" -I -X utf8 "%~dp0launch.py"' in windows_python
    assert "./python/bin/python3 -I -X utf8 launch.py" in (ROOT / "release" / "start.sh").read_text()
    assert "python -I -X utf8 launch.py --fetch-quarto" in (ROOT / "release" / "start-uv.sh").read_text()
    assert "python -I -X utf8 launch.py --fetch-quarto" in (ROOT / "release" / "start-uv.bat").read_text()


def test_the_smoke_test_starts_the_release_the_way_the_scripts_do(tmp_path):
    release = tmp_path / "rel"
    (release / "python" / "bin").mkdir(parents=True)
    zip_command = smoke.start_command(release, 9000, ["--isolation-report"])
    assert zip_command[1:4] == ["-I", "-X", "utf8"] and zip_command[-1] == "--isolation-report"
    (release / "python").rename(tmp_path / "gone")
    uv_command = smoke.start_command(release, 9000)
    assert uv_command[:8] == ["uv", "run", "--frozen", "--no-dev", "python", "-I", "-X", "utf8"] and "--fetch-quarto" in uv_command


def test_the_launcher_does_not_take_over_the_pythonpath_of_the_computer():
    text = (ROOT / "release" / "launch.py").read_text(encoding="utf-8")
    assert 'os.environ.get("PYTHONPATH")' not in text, "an inherited PYTHONPATH is never appended"
    assert 'os.environ["PYTHONNOUSERSITE"] = "1"' in text


def _hostile_run(folder: Path, base: Path, isolated: bool) -> dict:
    decoys = smoke.make_decoys(base)
    command = [sys.executable, *(["-I", "-X", "utf8"] if isolated else []), str(folder / "launch.py"), "--isolation-report"]
    env = {**os.environ, **decoys["env"]}
    env.pop("PYTHONNOUSERSITE", None)
    result = subprocess.run(command, capture_output=True, text=True, timeout=300, env=env, cwd=folder)
    return {"report": smoke.read_isolation_report(result.stdout + result.stderr), "decoys": decoys}


def test_a_hostile_pythonpath_and_user_site_do_not_reach_the_launcher(tmp_path, tmp_path_factory, profile):
    """The launcher, started as the start scripts start it (python -I), on a computer whose PYTHONPATH and user site-packages hold decoy plotnine, polars and matplotlib: none is loaded.
    The control: the same start WITHOUT -I does load the PYTHONPATH decoy (so this test can fail, and the decoys are really in the way)."""
    folder = _stage(profile, "source", tmp_path_factory)
    shutil.copytree(folder, tmp_path / "copy")
    work = tmp_path / "copy"
    isolated = _hostile_run(work, tmp_path / "hostile_a", True)
    report, decoys = isolated["report"], isolated["decoys"]
    assert report["flags"]["isolated"] == 1 and report["flags"]["no_user_site"] == 1
    assert not decoys["marker"].exists(), "a decoy library of the computer was imported"
    assert not any("hostile_a" in entry for entry in report["sys_path"]) and "hostile_a" not in report["pythonpath_env"], report["sys_path"]
    assert report["modules"]["plotnine"].get("file") and "error" not in report["modules"]["plotnine"]
    assert all(entry.startswith(str(work)) or "python" in entry.lower() or entry.startswith(sys.prefix) or entry.startswith(sys.base_prefix)
               for entry in report["pythonpath_env"].split(os.pathsep)), report["pythonpath_env"]
    careless = _hostile_run(work, tmp_path / "hostile_b", False)
    assert "decoy" in careless["report"]["modules"]["plotnine"].get("error", ""), "without -I the decoy of the PYTHONPATH is imported: the test would catch a leak"


# ---- the judge of the smoke tests can fail --------------------------------------------------------------------------------------------------------------------

def _good_report(root="/sparmvet/app", locked=None):
    locked = locked or {f"lib{i}": f"1.{i}" for i in range(40)}
    return {"executable": "/usr/local/bin/python", "prefix": "/usr/local", "base_prefix": "/usr/local",
            "flags": {"isolated": 1, "no_user_site": 1, "ignore_environment": 1, "utf8_mode": 1}, "pythonpath_env": root,
            "sys_path": [root, "/usr/local/lib/python3.14", "/usr/local/lib/python3.14/site-packages"],
            "modules": {"polars": {"file": "/usr/local/lib/python3.14/site-packages/polars/__init__.py", "version": "1"}, "app": {"file": f"{root}/app/__init__.py", "version": None},
                        "scipy": {"error": "ModuleNotFoundError: not shipped"}},
            "distributions": {**locked, "pip": "25"}, "quarto": f"{root}/quarto/bin/quarto",
            "lualatex": f"{root}/tinytex/bin/x86_64-linux/lualatex", "tex_environment": {"SPARMVET_TINYTEX": f"{root}/tinytex", "OSFONTDIR": f"{root}/tinytex/no-system-fonts"},
            "chromium": {"QUARTO_CHROMIUM": f"{root}/chromium/chrome-headless-shell", "SPARMVET_CHROMIUM": f"{root}/chromium/chrome-headless-shell", "CHROME_PATH": None, "PUPPETEER_EXECUTABLE_PATH": None}}, locked


def _problems(report, locked, **kw):
    return smoke.isolation_problems(report, ["/sparmvet/app"], locked, **kw)


def test_a_clean_report_has_no_problem_and_each_leak_is_named():
    report, locked = _good_report()
    assert _problems(report, locked) == []
    bad = json.loads(json.dumps(report))
    bad["sys_path"].append("/home/someone/.local/lib/python3.14/site-packages")
    assert any("/home/someone" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["sys_path"].insert(0, "")
    assert any("outside the release" in p for p in _problems(bad, locked)), "the current folder on the path is a leak"
    bad = json.loads(json.dumps(report)); bad["flags"]["isolated"] = 0
    assert any("isolated" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["pythonpath_env"] = "/sparmvet/app:/repo/libs/utils/src"
    assert any("PYTHONPATH" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["modules"]["polars"]["file"] = "/home/me/.local/lib/python3.14/site-packages/polars/__init__.py"
    assert any("polars is loaded from outside" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["modules"]["plotnine"] = {"error": "ImportError: decoy plotnine"}
    assert any("plotnine cannot be imported" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["distributions"]["lib3"] = "9.9"
    assert any("lib3 9.9 is installed, uv.lock says 1.3" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["distributions"]["numpy-from-host"] = "1"
    assert any("numpy-from-host" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["quarto"] = "/usr/bin/quarto"
    assert any("not the one of the release" in p for p in _problems(bad, locked))
    bad = json.loads(json.dumps(report)); bad["quarto"] = None
    assert any("Quarto is not on the PATH" in p for p in _problems(bad, locked))
    empty = {**report, "distributions": {"pip": "25"}}
    assert any("only 0 of the locked libraries" in p for p in _problems(empty, locked)), "a release that holds none of the locked libraries must not pass"


def test_a_decoy_that_was_imported_is_a_problem(tmp_path):
    report, locked = _good_report()
    marker = tmp_path / "LOADED"
    assert _problems(report, locked, marker=marker) == []
    marker.write_text("polars\n")
    assert any("decoy library of the computer was imported" in p for p in _problems(report, locked, marker=marker))


def test_the_decoys_are_where_python_looks_and_fail_when_imported(tmp_path):
    decoys = smoke.make_decoys(tmp_path / "h", "3.14")
    assert (tmp_path / "h" / "home" / ".local" / "lib" / "python3.14" / "site-packages" / "polars" / "__init__.py").is_file()
    assert (tmp_path / "h" / "appdata" / "Python" / "Python314" / "site-packages" / "matplotlib" / "__init__.py").is_file(), "the Windows place of the user site-packages"
    result = subprocess.run([sys.executable, "-c", "import plotnine"], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": decoys["env"]["PYTHONPATH"]})
    assert result.returncode != 0 and "decoy plotnine" in result.stderr
    assert decoys["marker"].read_text().split() == ["plotnine"]


def test_the_lock_is_read_like_the_build_reads_it():
    assert smoke.parse_requirements("# c\nshiny==1.5.0 \\\n    --hash=sha256:ab\nNumPy_x==2.1 ; sys_platform == 'win32' \\\n    --hash=sha256:cd\n") == {"shiny": "1.5.0", "numpy-x": "2.1"}


def test_package_names_are_compared_in_their_pep503_form():
    report = _load("isolation_report_names", ROOT / "release" / "isolation_report.py")
    assert report.normalise("jaraco.classes") == report.normalise("jaraco-classes") == report.normalise("Jaraco_Classes") == "jaraco-classes"
    assert report.normalise("A.b__c--d") == "a-b-c-d"
    locked = smoke.parse_requirements("jaraco-classes==3.4\nZope.Interface==7.0\nNumPy_x==2.1\n")
    assert set(locked) == {"jaraco-classes", "zope-interface", "numpy-x"}
    assert {report.normalise(n) for n in ("jaraco.classes", "zope.interface", "numpy_x")} == set(locked)


def test_the_two_copies_of_the_name_rule_agree():
    report = _load("isolation_report_copy", ROOT / "release" / "isolation_report.py")
    third = _load("third_party_copy", ROOT / "release" / "third_party.py")
    for name in ("jaraco.classes", "Jaraco_Classes", "A.b__c--d", "zope.interface", "NumPy_x", "a-_.b", "PyYAML", "ruamel.yaml.clib", "x"):
        assert report.normalise(name) == third.normalise(name), name


def test_a_decoy_quarto_is_first_on_the_path_and_leaves_its_mark_when_run(tmp_path):
    decoy = smoke.make_decoy_quarto(tmp_path)
    assert (decoy["folder"] / "quarto").is_file() and os.access(decoy["folder"] / "quarto", os.X_OK) and not decoy["marker"].exists()
    result = subprocess.run([str(decoy["folder"] / "quarto"), "render"], capture_output=True)
    assert result.returncode == 1 and decoy["marker"].exists(), "if the app ever ran this program the smoke test would see the mark\n" + said(result)


def test_the_page_may_talk_to_this_computer_only():
    assert smoke.is_local("http://127.0.0.1:8000/x") and smoke.is_local("http://localhost:9/") and smoke.is_local("data:text/plain,x")
    assert not smoke.is_local("https://cdn.jsdelivr.net/npm/bootstrap-icons") and not smoke.is_local("https://fonts.googleapis.com/css")


def test_the_vendored_scripts_are_checked_by_the_smoke_test(monkeypatch):
    seen = []
    monkeypatch.setattr(smoke, "get", lambda url, timeout=5: (seen.append(url), 200)[1])
    smoke.check_vendor_files("http://x")
    assert any(u.endswith("/vendor/bootstrap-icons.css") for u in seen)
    monkeypatch.setattr(smoke, "get", lambda url, timeout=5: 404 if "bootstrap-icons.css" in url else 200)
    with pytest.raises(smoke.SmokeError, match="bootstrap-icons.css"):
        smoke.check_vendor_files("http://x")


def test_the_image_smoke_runs_the_isolation_run_with_mounted_decoys_before_the_runs():
    text = (ROOT / "assets" / "scripts" / "smoke_release_image.py").read_text(encoding="utf-8")
    assert "isolation_run(c, c.decoys)" in text and "--isolation-report" in text and "PYTHONPATH=/hostile/pythonpath" in text
    assert "export=True" in text and "check_process_maps" in text
    options = smoke_image.hostile_mounts({"folders": [Path("/h/home"), Path("/h/a"), Path("/h/pp")]}, ":Z")
    assert "PYTHONPATH=/hostile/pythonpath" in options and "/h/pp:/hostile/pythonpath:ro,Z" in options and "/h/home/.local:/tmp/sparmvet-home/.local:ro,Z" in options
    read_only = smoke_image.hostile_mounts({"folders": [Path("/h/home"), Path("/h/a"), Path("/h/pp")]}, "", user_site=False)
    assert "PYTHONPATH=/hostile/pythonpath" in read_only and not any(".local" in o for o in read_only), "a read-only run keeps the home writable"


def test_the_apptainer_smoke_runs_the_guide_command_and_a_careless_one_on_a_hostile_home():
    binds = ["--bind", "/a:/sparmvet/my_data"]
    assert smoke_apptainer.documented(binds, ["--home", "/h"]) == ["apptainer", "run", "--cleanenv", "--containall", "--home", "/h", *binds]
    assert smoke_apptainer.careless(binds) == ["apptainer", "run", *binds] and "--containall" not in smoke_apptainer.careless(binds)
    text = (ROOT / "assets" / "scripts" / "smoke_release_apptainer.py").read_text(encoding="utf-8")
    for needed in ("oci-archive://", "docker://", "check_hostile_is_real", "check_maps", "export_and_check_report", "--isolation-report"):
        assert needed in text, needed


# ---- Quarto in every build (D-1082) -----------------------------------------------------------------------------------------------------------------------

def test_the_pin_names_one_official_archive_with_a_hash_for_each_platform():
    pin = tomllib.loads(PIN.read_text(encoding="utf-8"))
    version = pin["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    assert pin["url"].startswith("https://github.com/quarto-dev/quarto-cli/releases/download/v{version}/")
    for platform, suffix in (("linux", "linux-amd64.tar.gz"), ("windows", "win.zip")):
        assert pin[platform]["file"] == f"quarto-{version}-{suffix}", platform
        assert re.fullmatch(r"[0-9a-f]{64}", pin[platform]["sha256"]), platform
        assert quarto_install.archive_for(pin, platform)["url"] == f"https://github.com/quarto-dev/quarto-cli/releases/download/v{version}/quarto-{version}-{suffix}"
    assert pin["linux"]["sha256"] != pin["windows"]["sha256"], "one archive for each platform"


def test_the_documentation_runner_uses_the_pinned_quarto_version():
    versions = set(re.findall(r"quarto-dev/quarto-actions/setup@[0-9a-f]{40} # v2\.\d+\.\d+\n\s+with:\n\s+version: ([\d.]+)", WORKFLOW.read_text(encoding="utf-8")))
    assert versions == {tomllib.loads(PIN.read_text(encoding="utf-8"))["version"]}


def test_a_platform_that_is_not_pinned_is_a_plain_error():
    with pytest.raises(quarto_install.QuartoError, match="macos"):
        quarto_install.platform_name("macos")
    with pytest.raises(quarto_install.QuartoError, match="pins no Quarto"):
        quarto_install.archive_for({"version": "1", "url": "u"}, "windows")


def _tar_with_top_folder(path: Path, version="9.9.9", program="quarto"):
    with tarfile.open(path, "w:gz") as bundle:
        for name, data in ((f"quarto-{version}/bin/{program}", b"#!/bin/sh\necho 9.9.9\n"), (f"quarto-{version}/share/COPYING.md", b"licence")):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o755
            bundle.addfile(info, io.BytesIO(data))


def _fake_pin(archive: Path, platform="linux"):
    return {"version": "9.9.9", "url": "https://example.invalid/{file}", platform: {"file": archive.name, "sha256": quarto_install.sha256_of(archive)}}


def test_an_archive_is_unpacked_without_its_top_folder_and_keeps_the_licences(tmp_path):
    archive = tmp_path / "quarto-9.9.9-linux-amd64.tar.gz"
    _tar_with_top_folder(archive)
    quarto_install.unpack(archive, tmp_path / "rel" / "quarto")
    assert (tmp_path / "rel" / "quarto" / "bin" / "quarto").is_file() and os.access(tmp_path / "rel" / "quarto" / "bin" / "quarto", os.X_OK)
    assert (tmp_path / "rel" / "quarto" / "share" / "COPYING.md").read_text() == "licence", "the licences of Quarto stay in the folder"
    assert quarto_install.quarto_program(tmp_path / "rel") == tmp_path / "rel" / "quarto" / "bin" / "quarto"
    assert not list((tmp_path / "rel").glob("_*")), "no work folder is left"


def test_a_windows_zip_without_a_top_folder_is_unpacked_too(tmp_path):
    archive = tmp_path / "quarto-9.9.9-win.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("bin/quarto.exe", b"MZ")
        bundle.writestr("share/COPYING.md", b"licence")
    quarto_install.unpack(archive, tmp_path / "rel" / "quarto")
    assert quarto_install.quarto_program(tmp_path / "rel").name == "quarto.exe"


def test_an_archive_without_a_program_is_refused(tmp_path):
    archive = tmp_path / "x.tar.gz"
    with tarfile.open(archive, "w:gz") as bundle:
        info = tarfile.TarInfo("quarto-9/readme"); info.size = 1
        bundle.addfile(info, io.BytesIO(b"x"))
    with pytest.raises(quarto_install.QuartoError, match="no bin/quarto program"):
        quarto_install.unpack(archive, tmp_path / "rel" / "quarto")


def test_a_download_with_another_hash_is_removed_and_nothing_is_installed(tmp_path):
    archive = tmp_path / "quarto-9.9.9-linux-amd64.tar.gz"
    _tar_with_top_folder(archive)
    pin = _fake_pin(archive)
    pin["linux"]["sha256"] = "0" * 64
    cache = tmp_path / "cache"
    cache.mkdir()
    shutil.copy(archive, cache / archive.name)
    def still_wrong(url, target):
        target.write_bytes(b"also not the pinned archive")
    with pytest.raises(quarto_install.QuartoError, match="does not match the SHA-256"):
        quarto_install.fetch_archive(pin, "linux", cache, still_wrong)
    assert not (cache / archive.name).exists(), "a bad file is not kept for the next run"


def test_a_cached_archive_that_does_not_match_is_downloaded_again_once(tmp_path):
    """A stop in the middle of a download, or a damaged file under its final name, must not fail on every start: it is removed and downloaded again (WINDOWS-RETEST-3, observation 5)."""
    source = tmp_path / "quarto-9.9.9-linux-amd64.tar.gz"
    _tar_with_top_folder(source)
    pin = _fake_pin(source)
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / source.name).write_bytes(b"cut short")
    calls = []

    def download(url, target):
        calls.append(url)
        shutil.copy(source, target)
    assert quarto_install.fetch_archive(pin, "linux", cache, download).read_bytes() == source.read_bytes()
    assert calls == [f"https://example.invalid/{source.name}"], "downloaded again, once"
    (cache / source.name).write_bytes(b"cut short again")
    calls.clear()

    def wrong_again(url, target):
        calls.append(url)
        target.write_bytes(b"still wrong")
    with pytest.raises(quarto_install.QuartoError, match="does not match"):
        quarto_install.fetch_archive(pin, "linux", cache, wrong_again)
    assert len(calls) == 1, "only one new download, then the problem is told"
    assert not (cache / source.name).exists()


def test_the_archive_is_downloaded_once_and_checked(tmp_path):
    source = tmp_path / "quarto-9.9.9-linux-amd64.tar.gz"
    _tar_with_top_folder(source)
    pin = _fake_pin(source)
    calls = []

    def download(url, target):
        calls.append(url)
        shutil.copy(source, target)
    cache = tmp_path / "cache"
    assert quarto_install.fetch_archive(pin, "linux", cache, download).name == source.name
    quarto_install.fetch_archive(pin, "linux", cache, download)
    assert calls == [f"https://example.invalid/{source.name}"], "a cached, verified archive is not downloaded again"

    def offline(url, target):
        raise OSError("no network")
    with pytest.raises(quarto_install.QuartoError, match="could not be fetched"):
        quarto_install.fetch_archive(pin, "linux", tmp_path / "other", offline)


def test_the_installed_quarto_records_its_archive(tmp_path):
    archive = tmp_path / "quarto-9.9.9-linux-amd64.tar.gz"
    _tar_with_top_folder(archive)
    pin = _fake_pin(archive)
    (tmp_path / "rel").mkdir()
    quarto_install.unpack(archive, tmp_path / "rel" / "quarto")
    record = quarto_install.write_record(tmp_path / "rel", pin, "linux").read_text(encoding="utf-8")
    assert archive.name in record and pin["linux"]["sha256"] in record and "COPYING.md" in record and "Pandoc" in record
    assert archive.name in quarto_install.describe(pin, "linux") and pin["linux"]["sha256"] in quarto_install.describe(pin, "linux")


def test_the_shipped_quarto_is_first_on_the_path_and_a_missing_one_is_said(tmp_path):
    assert quarto_install.prepare(tmp_path, platform="linux").startswith("Quarto is not in this folder"), "never silent: the start text says the export cannot render"
    program = tmp_path / "quarto" / "bin" / "quarto"
    program.parent.mkdir(parents=True)
    program.write_text("x")
    env = {"PATH": "/usr/bin"}
    assert quarto_install.put_on_path(tmp_path, env) == program
    assert env["PATH"].split(os.pathsep)[0] == str(program.parent), "the Quarto of the release wins over any other on the computer"
    saved = os.environ["PATH"]
    try:
        assert quarto_install.prepare(tmp_path) is None
    finally:
        os.environ["PATH"] = saved


def test_the_uv_way_fetches_quarto_at_the_first_start_and_says_so_when_it_cannot(tmp_path, monkeypatch, capsys):
    def failing(root, platform=None, cache=None, pin_file=None):
        raise quarto_install.QuartoError("could not be downloaded (offline)")
    monkeypatch.setattr(quarto_install, "install", failing)
    warning = quarto_install.prepare(tmp_path, fetch=True)
    assert "Quarto is not installed" in warning and "offline" in warning
    assert "downloads Quarto" in capsys.readouterr().out


def test_the_build_puts_the_quarto_of_its_platform_in_the_full_zip_and_the_image(tmp_path, monkeypatch):
    seen = []
    archives = {}
    for platform, program in (("linux", "quarto"), ("windows", "quarto.exe")):
        path = tmp_path / f"q_{platform}.tar.gz"
        _tar_with_top_folder(path, program=program)
        archives[platform] = path

    def fake_fetch(pin, platform, cache, download=None):
        seen.append(platform)
        return archives[platform]
    monkeypatch.setattr(build.quarto_install, "fetch_archive", fake_fetch)
    for platform, program in (("linux", "quarto"), ("windows", "quarto.exe")):
        stage = tmp_path / platform
        stage.mkdir()
        found = build.add_quarto(stage, platform, tmp_path / "cache")
        assert found == stage / "quarto" / "bin" / program
        assert (stage / "quarto" / "ARCHIVE.txt").is_file()
    assert seen == ["linux", "windows"]


def test_a_tampered_quarto_stops_the_build(tmp_path, monkeypatch):
    def refuse(pin, platform, cache, download=None):
        raise build.quarto_install.QuartoError("does not match the SHA-256 pinned")
    monkeypatch.setattr(build.quarto_install, "fetch_archive", refuse)
    with pytest.raises(build.BuildError, match="SHA-256"):
        build.add_quarto(tmp_path, "linux", tmp_path / "cache")


def test_the_quarto_folder_is_not_scanned_for_paths_of_the_build_machine(tmp_path):
    (tmp_path / "quarto" / "bin").mkdir(parents=True)
    (tmp_path / "quarto" / "bin" / "tool").write_text(str(Path.home()))
    build.refuse_build_machine_paths(tmp_path)                         # third-party code, like python/
    (tmp_path / "launch.py").write_text(str(Path.home()))
    with pytest.raises(build.BuildError, match="path of the build machine"):
        build.refuse_build_machine_paths(tmp_path)


def test_every_flavour_ships_the_pin_the_installer_and_the_report(stage):
    for needed in ("quarto.toml", "quarto_install.py", "isolation_report.py", "launch.py"):
        assert (stage / needed).is_file(), needed
    assert (stage / "quarto.toml").read_bytes() == PIN.read_bytes()


def test_the_zip_and_the_image_do_not_ship_the_other_platform_programs(profile):
    """The Quarto folder is added by the build for ITS platform only (add_quarto(stage, target)); the profile lists none, so no zip can carry the Quarto of another system."""
    assert not [i for i in profile.get("copy", []) + profile.get("file", []) if "quarto/" in i["dest"] and i["dest"].startswith("quarto/")]
    text = (ROOT / "assets" / "scripts" / "build_portable_release.py").read_text(encoding="utf-8")
    assert "add_quarto(stage, target, " in text and 'args.flavour in ("full", "container")' in text


# ---- The vendored icons: in every build, served by the app, no CDN -------------------------------------------------------------------------

def test_the_vendored_scripts_are_in_every_build_and_the_page_names_no_cdn(stage):
    ui = (ROOT / "app" / "src" / "ui.py").read_text(encoding="utf-8")
    vendored = set(re.findall(r'/vendor/([\w.\-]+)', ui))
    assert {"bootstrap-icons.css"} <= vendored
    for name in vendored:
        assert (stage / "app" / "src" / "www" / "vendor" / name).is_file(), name
    assert (stage / "app" / "src" / "www" / "vendor" / "fonts").is_dir()
    assert not re.search(r'(src|href)\s*=\s*["\']https?://(?!github\.com)', ui), "a script or style from the internet in the page shell"
    assert set(smoke.VENDOR_FILES) <= vendored


# ---- the guide ------------------------------------------------------------------------------------------------------------------------------------------------

PAGE = (ROOT / "docs" / "deployment" / "container.qmd").read_text(encoding="utf-8")


def test_the_guide_makes_the_apptainer_image_by_conversion_and_runs_it_contained():
    assert "apptainer build sparmvet.sif docker://ghcr.io/evezeyl/sparmvet-demo:latest" in PAGE
    assert "podman save --format oci-archive -o sparmvet.tar" in PAGE and "apptainer build sparmvet.sif oci-archive://$PWD/sparmvet.tar" in PAGE
    assert "docker-archive://" in PAGE
    assert "apptainer pull" not in PAGE, "the image is converted with `apptainer build` (D-1084)"
    run = [line for line in PAGE.splitlines() if line.startswith("apptainer run")]
    assert len(run) == 2 and all("--cleanenv --containall" in line for line in run) and "--host 127.0.0.1" in run[0] and "--env SPARMVET_PORT" in " ".join(PAGE.splitlines()[PAGE.splitlines().index(run[1]):][:3]), "the documented command, and the example with the variables (no --host: the variable and the default of Apptainer give 127.0.0.1)"
    assert smoke_apptainer.documented(["--bind", "$PWD/my_data:/sparmvet/my_data", "--bind", "$PWD/recipes:/sparmvet/recipes"])[:5] == ["apptainer", "run", "--cleanenv", "--containall", "--bind"]
    assert "Quarto" in PAGE and "--isolation-report" in PAGE and "python -I" in PAGE


def test_the_docs_are_titled_with_the_app_name():
    assert yaml.safe_load((ROOT / "docs" / "_quarto.yml").read_text(encoding="utf-8"))["book"]["title"] == "SPARMVET-VIZ"


# ---- the workflow ---------------------------------------------------------------------------------------------------------------------------------------------

def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_the_apptainer_job_installs_apptainer_by_a_pinned_commit_and_runs_the_smoke_test():
    job = _workflow()["jobs"]["container-apptainer"]
    uses = [s["uses"] for s in job["steps"] if "uses" in s]
    action = next(u for u in uses if "setup-apptainer" in u)
    assert re.fullmatch(r"eWaterCycle/setup-apptainer@[0-9a-f]{40}", action), "a well-known action, pinned by its commit"
    step = next(s for s in job["steps"] if s.get("uses", "").startswith("eWaterCycle/setup-apptainer"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(step["with"]["apptainer-version"])), "the Apptainer version is named, never latest"
    runs = yaml.safe_dump(job["steps"])
    assert "build_portable_release.py --flavour container" in runs and "smoke_release_apptainer.py --image" in runs


def test_publishing_does_not_wait_for_the_apptainer_job_and_is_unchanged():
    jobs = _workflow()["jobs"]
    publish = jobs["publish-image"]
    assert publish["needs"] == ["build-and-smoke-test", "container-image"]
    assert "container-apptainer" not in publish["needs"]
    assert publish["if"] == "startsWith(github.ref, 'refs/tags/release-') && github.repository == 'NorwegianVeterinaryInstitute/SPARMVET_VIZ'"      # a copy of the repository publishes no image
    assert not any("container-apptainer" in (job.get("needs") or []) for job in jobs.values())


def test_both_zip_runners_prove_the_quarto_inside_their_zip():
    job = _workflow()["jobs"]["build-and-smoke-test"]
    assert job["strategy"]["matrix"]["os"] == ["windows-latest", "ubuntu-latest"]
    text = yaml.safe_dump(job["steps"])
    assert "smoke_portable_release.py --zip" in text and "--flavour full" in text and "--flavour source" in text
    assert "make_decoy_quarto" in (ROOT / "assets" / "scripts" / "smoke_portable_release.py").read_text(encoding="utf-8")
