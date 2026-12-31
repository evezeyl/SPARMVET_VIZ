#!/usr/bin/env python3
"""Build the portable release of SPARMVET-VIZ: a zip that a person unzips and starts, with no installation and no admin rights.

Four flavours (all are built from the one list in release/profile.toml):
  full       the app, its own Python and all libraries (python/ with the libraries in it): double-click start.bat (start.sh on Linux).
             Needs no internet on the user's computer.
  source     the app and the lock file only (small): the user installs uv, then start-uv.bat (start-uv.sh) lets uv fetch the
             same Python and the same libraries from uv.lock. Needs internet the first time.
  container  not a zip: a folder that is the build context of the container image (assets/containers/Dockerfile): the same files, the
             locked libraries as requirements.txt with their hashes, and the Dockerfile. With --image the script then builds the image with
             podman or docker. The image has the app and the libraries; the Python is the one of the pinned base image.
  connect    not a zip: the folder that assets/scripts/bundle_connect.sh uploads to Posit Connect: the files of the list, taken from the files git
             tracks, the libraries as wheels in pkgs/ and VERSION.txt. No Python, no documentation. It stops when the folder holds any other file.

The libraries come from uv.lock (the same versions in both flavours). The Python is a python-build-standalone build that `uv`
lists for the platform; a Windows zip can be built on Linux and the other way round, but only a build on the platform itself
can pre-compile the libraries and run its smoke test.

Quarto (renders the report of an export; D-1082) is in every build: the full zip and the image hold the Quarto of THEIR platform in quarto/ (the pinned archive
of release/quarto.toml, checked against its SHA-256); the source zip (the uv way) holds the pin, and launch.py fetches the Quarto of the computer it runs on at the first start.
LaTeX (the PDF form of that report; D-1091) is in every build the same way: tinytex/ (the pinned TinyTeX archive of release/tinytex.toml plus the TeX packages it pins, each checked by its hash); the uv way fetches it at the first start.
The headless browser that Quarto draws the report's Data Lineage diagram with (PDF and Word; D-1106) is in every build the same way: chromium/ (the pinned chrome-headless-shell archive of release/chromium.toml, checked by its SHA-256 and by Google's MD5); the uv way fetches it at the first start.

Needs: `uv` on the PATH, the repository checkout, and (full flavour) internet for the Python and the wheels.
Example: ./.venv/bin/python assets/scripts/build_portable_release.py --platform linux --flavour full --out tmpAI/release_out
Nothing in the repository is changed; the output goes to --out (default: dist/release, git-ignored).
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import platform as host_platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]


def _load_release_module(name: str):
    """release/<name>.py, the module the release itself ships and runs (loaded by path: it is not a package)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / "release" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


quarto_install = _load_release_module("quarto_install")
tinytex_install = _load_release_module("tinytex_install")
chromium_install = _load_release_module("chromium_install")
third_party = _load_release_module("third_party")
DEFAULT_PROFILE = ROOT / "release" / "profile.toml"
PLATFORMS = ("windows", "linux")
FLAVOURS = ("full", "source", "container", "connect")
# the platform names uv uses for the wheels of each target
WHEEL_PLATFORM = {"windows": "x86_64-pc-windows-msvc", "linux": "x86_64-manylinux_2_28"}
ZIP_EPOCH = (2026, 1, 1, 0, 0, 0)       # a fixed time stamp: the same files give the same zip bytes


class BuildError(Exception):
    """A plain-words reason the build stopped."""


def host() -> str:
    """The platform this script runs on: `windows` or `linux` (others are not built)."""
    name = host_platform.system().lower()
    if name not in PLATFORMS:
        raise BuildError(f"This machine is '{name}'; the release is built for windows and linux only.")
    return name


def load_profile(path: Path = DEFAULT_PROFILE) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def _excluded(name: str, patterns: Iterable[str]) -> bool:
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def copy_entry(src: Path, dest: Path, exclude: Iterable[str] = ()) -> List[Path]:
    """Copy a file or a folder (without what `exclude` names); return the files written. A missing source is an error, never skipped."""
    if not src.exists():
        raise BuildError(f"The release profile lists {src}, which is not there.")
    written: List[Path] = []
    if src.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        return [dest]
    for current, folders, files in os.walk(src):
        folders[:] = sorted(f for f in folders if not _excluded(f, exclude))
        for name in sorted(files):
            if _excluded(name, exclude):
                continue
            target = dest / Path(current).relative_to(src) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(current) / name, target)
            written.append(target)
    return written


def apply_rewrites(stage: Path, rewrites: Iterable[dict]) -> List[Tuple[Path, int]]:
    """Replace the listed texts in the listed files of the stage (UTF-8). A rule that changes nothing is an error: the profile and the files would disagree."""
    done: List[Tuple[Path, int]] = []
    for rule in rewrites:
        matches = sorted(stage.glob(rule["files"]))
        if not matches:
            raise BuildError(f"The rewrite rule for '{rule['files']}' matches no file in the release.")
        for file in matches:
            text = file.read_text(encoding="utf-8")
            count = 0
            for old, new in rule["replace"]:
                count += text.count(old)
                text = text.replace(old, new)
            file.write_text(text, encoding="utf-8", newline="\n")
            done.append((file, count))
        if sum(c for f, c in done if f in matches) == 0:
            raise BuildError(f"The rewrite rule for '{rule['files']}' changed nothing: its texts are not in the files.")
    return done


def ships_in(item: dict, flavour: str) -> bool:
    """True when a [[file]] entry of the profile goes into `flavour`: no `flavour` key = every flavour; a name or a list of names = those only."""
    named = item.get("flavour")
    if named is None:
        return True
    return flavour in ([named] if isinstance(named, str) else named)


def stage_files(profile: dict, flavour: str, stage: Path, root: Path = ROOT) -> List[Path]:
    """Lay out the files of the release (without Python and libraries) in `stage`, as the profile says."""
    written: List[Path] = []
    for lib in profile["release"]["libs"]:
        written += copy_entry(root / "libs" / lib / "src", stage / "libs" / lib / "src", ["__pycache__", "*.pyc", "*.egg-info", "*.dist-info"])      # an egg-info is the trace of a `pip install -e` on the build machine, never part of the release (it makes the library look installed twice)
    for item in profile.get("copy", []):
        written += copy_entry(root / item["src"], stage / item["dest"], item.get("exclude", []))
    for item in profile.get("file", []):
        if ships_in(item, flavour):
            written += copy_entry(root / item["src"], stage / item["dest"])
    apply_rewrites(stage, profile.get("rewrite", []))
    for bat in stage.glob("*.bat"):                      # Windows batch files are written with Windows line ends
        bat.write_bytes(bat.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    for script in stage.glob("*.sh"):
        script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return written


def prepare_docs(mode: str, site: Optional[Path], root: Path = ROOT) -> Optional[Path]:
    """The rendered documentation (HTML) to ship in docs/_site, where the app looks for it (app/src/main.py), or None.

    Quarto is only needed here, to render; the tester's computer never needs it. mode: `render` runs `quarto render docs --no-execute`
    into docs/_site; `reuse` ships the docs/_site that is already there; `none` ships no documentation (the "Full Documentation" link is then absent).
    `site` is a folder with an already rendered site (for example from CI) and wins over `mode`."""
    if site is not None:
        if not (site / "index.html").is_file():
            raise BuildError(f"{site} holds no rendered documentation (no index.html).")
        return site
    if mode == "none":
        return None
    rendered = root / "docs" / "_site"
    if mode == "render":
        quarto = shutil.which("quarto")
        if quarto is None:
            raise BuildError("Quarto is not on the PATH, so the documentation cannot be rendered. Install Quarto, or use --docs reuse (a site already rendered), --docs-site DIR, or --docs none.")
        subprocess.run([quarto, "render", "docs", "--no-execute"], cwd=root, check=True, capture_output=True)
    if not (rendered / "index.html").is_file():
        raise BuildError("docs/_site holds no rendered documentation. Run `quarto render docs --no-execute`, or use --docs render.")
    return rendered


def uv_run(args: List[str], **kwargs) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["uv", *args], check=True, text=True, encoding="utf-8", **kwargs)
    except FileNotFoundError as error:
        raise BuildError("`uv` is not on the PATH. Install it (https://docs.astral.sh/uv/) and run again.") from error
    except subprocess.CalledProcessError as error:
        raise BuildError(f"`uv {' '.join(args[:3])} ...` failed (exit {error.returncode}).") from error


def pick_python_url(listing: List[dict], minor: str, target: str) -> Tuple[str, str]:
    """(version, url) of the newest standalone CPython `minor` (for example "3.14") for `target` in the output of `uv python list --output-format json`."""
    candidates = []
    for entry in listing:
        version = entry.get("version", "")
        if (entry.get("implementation") == "cpython" and entry.get("variant") == "default" and entry.get("os") == target
                and entry.get("arch") == "x86_64" and entry.get("libc") in ("gnu", "none", None) and entry.get("url")
                and ".".join(version.split(".")[:2]) == minor and version.replace(".", "").isdigit()):
            candidates.append((tuple(int(p) for p in version.split(".")), version, entry["url"]))
    if not candidates:
        raise BuildError(f"uv knows no standalone CPython {minor} for {target} (x86_64). Run `uv self update` and try again.")
    _, version, url = max(candidates)
    return version, url


SUMS_URL = "https://github.com/astral-sh/python-build-standalone/releases/download/{tag}/SHA256SUMS"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def published_sha256(sums_text: str, archive_name: str) -> str:
    """The SHA-256 that the python-build-standalone release publishes for `archive_name` (its SHA256SUMS file: `<hash>  <name>` per line)."""
    for line in sums_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == archive_name:
            return parts[0].lower()
    raise BuildError(f"The published SHA256SUMS of the Python release has no line for {archive_name}, so the download cannot be verified. Nothing was built.")


def verify_archive(archive: Path, expected: str) -> None:
    """Stop the build, in plain words, when the file's SHA-256 is not the published one; the bad file is removed so that it is not reused."""
    actual = sha256_of(archive)
    if actual != expected.lower():
        archive.unlink(missing_ok=True)
        raise BuildError(f"The downloaded Python ({archive.name}) does not match its published SHA-256 (expected {expected}, got {actual}). "
                         "The file was removed and nothing was built. Run again; if it repeats, do not use this download.")


def _http_get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "sparmvet-viz-release-build"})      # the server refuses the default Python agent
    with urllib.request.urlopen(request, timeout=300) as response:     # noqa: S310 - https URL
        return response.read()


def fetch_python(minor: str, target: str, dest: Path, cache: Path) -> str:
    """Download the standalone Python for `target`, verify it against the SHA256SUMS published with the python-build-standalone release on GitHub
    (not against anything that came with the download), and unpack it as `dest` (so that dest/python.exe or dest/bin/python3 exists). Returns its version."""
    listing = json.loads(uv_run(["python", "list", "--all-platforms", "--only-downloads", "--output-format", "json"], capture_output=True).stdout)
    version, url = pick_python_url(listing, minor, target)
    cache.mkdir(parents=True, exist_ok=True)
    name = url.rsplit("/", 1)[-1].replace("%2B", "+")
    tag = re.search(r"/releases/download/([^/]+)/", url)
    if tag is None:
        raise BuildError(f"Cannot tell the release of the Python download from its address ({url}), so it cannot be verified.")
    expected = published_sha256(_http_get(SUMS_URL.format(tag=tag.group(1))).decode("utf-8"), name)
    archive = cache / name
    if archive.exists():
        verify_archive(archive, expected)                 # a cached file is checked too
    else:
        print(f"downloading Python {version} for {target}: {url}")
        part = archive.with_suffix(".part")
        part.write_bytes(_http_get(url))
        part.replace(archive)
        verify_archive(archive, expected)
    unpack = dest.parent / "_python_unpack"
    shutil.rmtree(unpack, ignore_errors=True)
    with tarfile.open(archive) as tar:
        tar.extractall(unpack, filter="data")
    shutil.move(str(unpack / "python"), str(dest))
    shutil.rmtree(unpack, ignore_errors=True)
    return version


def site_packages_of(python_dir: Path, target: str) -> Path:
    if target == "windows":
        return python_dir / "Lib" / "site-packages"
    found = sorted((python_dir / "lib").glob("python3.*/site-packages"))
    if not found:
        raise BuildError(f"No site-packages folder in {python_dir}.")
    return found[0]


def export_requirements(dest: Path, root: Path = ROOT) -> int:
    """Write the locked libraries of uv.lock (with the hash of every wheel, no header: the header would name this machine's folder) to `dest`; returns how many packages.
    The one place that turns the lock into an install list: the zip and the container image both read what it writes."""
    uv_run(["export", "--frozen", "--no-dev", "--no-emit-project", "--no-header", "--project", str(root), "-o", str(dest)], capture_output=True)
    return sum(1 for line in dest.read_text(encoding="utf-8").splitlines() if line and not line.startswith(("#", " ")))


def install_libraries(stage_python: Path, target: str, minor: str, root: Path = ROOT) -> int:
    """Install the locked libraries (uv.lock) into the Python's own site-packages, as wheels built for `target`. Every wheel is checked against the hash in uv.lock (--require-hashes): a different file stops the install. Returns how many packages."""
    requirements = stage_python.parent / "_requirements.txt"
    count = export_requirements(requirements, root)
    site = site_packages_of(stage_python, target)
    site.mkdir(parents=True, exist_ok=True)
    uv_run(["pip", "install", "--python-platform", WHEEL_PLATFORM[target], "--python-version", minor, "--only-binary", ":all:", "--require-hashes",
            "--target", str(site), "-r", str(requirements), "--link-mode", "copy", "--no-cache"], capture_output=True)
    requirements.unlink()
    return count


# Windows stops a path at 260 characters (MAX_PATH, 259 usable) unless the owner of the computer has switched on long paths, which needs administrator rights. Measured 2026-12-08 on the
# Windows zip: BEFORE dropping the test folders of the libraries and shortening the top folder the longest path was 145 characters (statsmodels' test data under python/Lib/site-packages/
# statsmodels/tsa/vector_ar/tests/JMulTi_results/, top folder `sparmvet-demo`); AFTER, the longest is 130 (a cache file of Quarto's own, quarto/share/deno_std/cache/remote/https/cdn.skypack.dev/
# <64 hex>, top folder `sparmvet`; 120 outside Quarto). Explorer's "Extract All" makes a folder named like the zip (36 characters today) inside the chosen folder, so a chosen folder can be at
# most 259 - LIMIT - 1 - 36 - 1 characters long: with the limit 135 that is 86, enough for C:\\Users\\first.last\\Documents\\some folder and for most OneDrive folders. The limit is 5 above the longest
# path today: the check passes the current build and stops the build when a new file makes the paths longer (a bigger limit would shrink the folders that work).
MAX_PATH_IN_ZIP = 135


TEST_FOLDER_NAMES = ("tests", "test")          # the test folders of the libraries: never imported when the app runs (the smoke tests run the app, the demo recipe and the Gallery on the pruned set)


def prune_test_folders(site: Path) -> Tuple[int, int, int]:
    """Remove the test folders (named `tests` or `test`, at any depth) of the installed libraries from `site` (decided by Eve, 2026-12-08, after the measurement of SANDBOX-FIXES-1):
    they hold the longest paths of the Python tree (statsmodels' JMulTi_results files, 145 characters), tens of thousands of small files (the unpacking time on Windows) and no library
    imports them when the app runs. Returns (folders, files, bytes) removed. A folder named `test` or `tests` that a library really imports would fail the smoke tests."""
    folders = files = size = 0
    for current, names, _ in os.walk(site):
        for name in [n for n in names if n.lower() in TEST_FOLDER_NAMES]:
            target = Path(current) / name
            for path in target.rglob("*"):
                if path.is_file():
                    files += 1
                    size += path.stat().st_size
            shutil.rmtree(target)
            folders += 1
            names.remove(name)
    return folders, files, size


def too_long_paths(stage: Path, folder: str, limit: int = MAX_PATH_IN_ZIP) -> List[Tuple[int, str]]:
    """[(length, path)] of the files of `stage` whose path inside the zip (`folder/...`) is longer than `limit` characters, longest first."""
    found = []
    for current, _, names in os.walk(stage):
        for name in names:
            inside = f"{folder}/{(Path(current) / name).relative_to(stage).as_posix()}"
            if len(inside) > limit:
                found.append((len(inside), inside))
    return sorted(found, reverse=True)


def refuse_long_paths(stage: Path, folder: str, limit: int = MAX_PATH_IN_ZIP) -> None:
    """Stop the build when a path inside the zip is longer than `limit` (Windows stops unpacking at 260 characters, and the user's own folder takes part of them)."""
    found = too_long_paths(stage, folder, limit)
    if found:
        raise BuildError(f"{len(found)} path(s) in the release are longer than {limit} characters, so Windows could not unpack the zip into a folder of normal depth (its limit is 260). "
                         f"The longest: {found[0][1]} ({found[0][0]} characters). Take the files out of the release or shorten the names (the longest files today are the test data of statsmodels and the cache files of Quarto).")


def add_quarto(stage: Path, target: str, cache: Path) -> Path:
    """Put the pinned Quarto of `target` into stage/quarto (the archive is verified against the SHA-256 of release/quarto.toml; a cached archive is checked too)."""
    try:
        pin = quarto_install.load_pin(ROOT / "release" / quarto_install.PIN_NAME)
        archive = quarto_install.fetch_archive(pin, target, cache)
        quarto_install.unpack(archive, stage / quarto_install.FOLDER)
        quarto_install.write_record(stage, pin, target)
    except quarto_install.QuartoError as error:
        raise BuildError(str(error)) from error
    program = quarto_install.quarto_program(stage)
    if program is None:
        raise BuildError("The unpacked Quarto holds no bin/quarto program.")
    return program


def add_tinytex(stage: Path, target: str, cache: Path) -> Path:
    """Put the pinned LaTeX of `target` into stage/tinytex: the TinyTeX archive (SHA-256 of release/tinytex.toml), what the pin takes out, the links replaced by copies, and the extra
    TeX packages (SHA-512 of the pin each). A cached file is checked too. Returns the program folder."""
    try:
        return tinytex_install.install(stage, target, cache, ROOT / "release" / tinytex_install.PIN_NAME)
    except (tinytex_install.TinyTexError, quarto_install.QuartoError) as error:
        raise BuildError(str(error)) from error


def add_chromium(stage: Path, target: str, cache: Path) -> Path:
    """Put the pinned headless browser of `target` into stage/chromium (the archive is verified against the SHA-256 and the MD5 of release/chromium.toml; a cached archive is checked too)."""
    try:
        return chromium_install.install(stage, target, cache, ROOT / "release" / chromium_install.PIN_NAME)
    except (chromium_install.ChromiumError, quarto_install.QuartoError) as error:
        raise BuildError(str(error)) from error


def pbs_full_archive(minor: str, target: str, cache: Path) -> Tuple[str, Path]:
    """The FULL archive of the python-build-standalone release that `fetch_python` uses for `target` (it holds python/licenses with the texts of the C libraries
    that the install-only archive leaves out), downloaded into `cache` and verified against the SHA256SUMS of the release. Returns (tag, path)."""
    listing = json.loads(uv_run(["python", "list", "--all-platforms", "--only-downloads", "--output-format", "json"], capture_output=True).stdout)
    version, url = pick_python_url(listing, minor, target)
    tag = re.search(r"/releases/download/([^/]+)/", url)
    if tag is None:
        raise BuildError(f"Cannot tell the release of the Python download from its address ({url}), so its licence files cannot be fetched.")
    sums = _http_get(SUMS_URL.format(tag=tag.group(1))).decode("utf-8")
    kind = r"(?:pgo\+lto|pgo)" if target == "linux" else r"pgo"
    triple = "x86_64-unknown-linux-gnu" if target == "linux" else "x86_64-pc-windows-msvc"
    pattern = re.compile(rf"cpython-{re.escape(version)}\+{re.escape(tag.group(1))}-{triple}-{kind}-full\.tar\.zst$")
    names = [line.split()[1].lstrip("*") for line in sums.splitlines() if len(line.split()) == 2 and pattern.match(line.split()[1].lstrip("*"))]
    if not names:
        raise BuildError(f"The python-build-standalone release {tag.group(1)} publishes no full archive for CPython {version} on {target}, so the licences of the Python runtime cannot be shipped.")
    name = sorted(names)[0]
    expected = published_sha256(sums, name)
    archive = cache / name
    cache.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        print(f"downloading the licence files of the Python build: {name}")
        part = archive.with_suffix(".part")
        part.write_bytes(_http_get(f"https://github.com/astral-sh/python-build-standalone/releases/download/{tag.group(1)}/{name.replace('+', '%2B')}"))
        part.replace(archive)
    verify_archive(archive, expected)
    return tag.group(1), archive


def installed_site_for_licences(requirements: Path, target: str, minor: str, work: Path) -> Path:
    """Install the locked libraries of `target` into a work folder only to read their licence files (the build of the container image and of the uv zip does not
    install them itself). The uv cache is used, so a second build downloads nothing."""
    site = work / f"site_{target}"
    shutil.rmtree(site, ignore_errors=True)
    site.mkdir(parents=True)
    uv_run(["pip", "install", "--python-platform", WHEEL_PLATFORM[target], "--python-version", minor, "--only-binary", ":all:", "--require-hashes",
            "--target", str(site), "-r", str(requirements), "--link-mode", "copy"], capture_output=True)
    return site


def write_third_party(profile: dict, flavour: str, target: str, stage: Path, cache: Path, work: Path, root: Path = ROOT, docs_shipped: Optional[bool] = None) -> Path:
    """Write THIRD_PARTY_LICENSES/ into the stage: the licence and notice files of every Python package of the lock (read from the packages themselves, for the platform(s) of
    this flavour), the licence files of the Python runtime, of Quarto and of the other components, and the index (README.md). A package of the lock with no licence file stops the build."""
    section = profile["third_party"]
    dest = stage / section["dir"]
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    minor = profile["release"]["python"]
    platforms = ["linux", "windows"] if flavour == "source" else [target]
    work.mkdir(parents=True, exist_ok=True)
    requirements = work / "_licence_requirements.txt"
    export_requirements(requirements, root)
    requirements_text = requirements.read_text(encoding="utf-8")
    package_rows: Dict[str, list] = {}
    runtime_rows: Dict[str, List[str]] = {}
    pbs_tag = None
    try:
        for platform in platforms:
            wanted = third_party.locked_packages(requirements_text, platform)
            if flavour == "full":
                site = site_packages_of(stage / "python", platform)
            else:
                site = installed_site_for_licences(requirements, platform, minor, work)
            found = third_party.harvest(site, wanted)
            missing = third_party.missing_packages(wanted, found)
            if missing:
                raise BuildError(f"No licence file was found for {len(missing)} locked package(s) on {platform}: {', '.join(missing)}. Add the licence text by hand to the build "
                                 "(release/third_party) before shipping; nothing was built.")
            package_rows[platform] = third_party.write_packages(dest, platform, found)
            if flavour != "container":
                tag, archive = pbs_full_archive(minor, platform, cache)
                pbs_tag = tag
                runtime_rows[platform] = third_party.extract_pbs_licences(archive, dest / "python-runtime" / platform)
                pip_row = third_party.extract_pbs_pip(archive, dest / "python-packages" / platform)       # pip comes with the Python build, it is not in the lock (audit r8, item 4)
                if pip_row is not None:
                    package_rows[platform] = sorted(package_rows[platform] + [pip_row], key=lambda row: row[0].lower())
        components = third_party.load_components(root / section["components"])
        third_party.copy_texts(root / section["texts"], dest, [c for c in components if third_party.in_platforms(c, platforms)])        # a Windows-only text is not in the Linux zip
        site_libs = stage / "docs" / "_site" / "site_libs"
        shipped = (stage / "docs" / "_site").exists() if docs_shipped is None else docs_shipped
        if shipped and not site_libs.is_dir():
            raise BuildError(f"The build ships the documentation but {site_libs} is missing, so the licences of its web libraries cannot be checked; nothing was built.")
        if not shipped:
            print("licences of the web libraries of the documentation: not checked (this build ships no documentation)")
        else:
            unnamed = third_party.uncovered_site_libs(site_libs, components)
            if unnamed:
                raise BuildError(f"The documentation site holds {len(unnamed)} web library file(s) that no entry of release/third_party/components.toml names ({', '.join(unnamed[:8])}"
                                 f"{', ...' if len(unnamed) > 8 else ''}). Find the library and its licence, add its text and an entry with `covers`; nothing was built.")
        quarto_dir = stage / quarto_install.FOLDER
        quarto_files: List[str] = []
        if quarto_dir.is_dir():
            quarto_files = third_party.copy_quarto_licences(quarto_dir, dest)
            for relative, text in (("share/COPYING.md", "quarto-COPYING.md"), ("share/COPYRIGHT", "quarto-COPYRIGHT.txt")):
                pinned = root / section["texts"] / f"quarto-{quarto_install.load_pin(root / 'release' / quarto_install.PIN_NAME)['version']}-{text.split('-', 1)[1]}"
                if not pinned.is_file() or pinned.read_bytes().replace(b"\r\n", b"\n") != (quarto_dir / relative).read_bytes().replace(b"\r\n", b"\n"):   # the Windows archive has CRLF line ends, the same text
                    raise BuildError(f"The licence file {relative} of the Quarto in this build differs from the text kept in {section['texts']} ({pinned.name}). "
                                     "Read what changed, then update the text and the Quarto entries of release/third_party/components.toml; nothing was built.")
        tex_dir = stage / tinytex_install.FOLDER
        texlive_files: List[str] = []
        if tex_dir.is_dir():
            tex_pin = tinytex_install.load_pin(root / "release" / tinytex_install.PIN_NAME)
            texlive_files = third_party.write_texlive(dest, tex_dir, tinytex_install.installed_packages(tex_dir), tinytex_install.extra_packages(tex_pin))
        chromium_pin = chromium_install.load_pin(root / "release" / chromium_install.PIN_NAME)
        chromium_files = third_party.write_chromium(dest, stage / chromium_install.FOLDER, root / section["texts"], chromium_pin["version"], platforms)
        intro = (root / section["intro"]).read_text(encoding="utf-8")
        archive_record = stage / chromium_install.FOLDER / "ARCHIVE.txt"
        ubuntu = third_party.ubuntu_packages(archive_record.read_text(encoding="utf-8", errors="replace")) if archive_record.is_file() else []
        dockerfile = root / "assets" / "containers" / "Dockerfile"
        debian = third_party.debian_packages(dockerfile.read_text(encoding="utf-8")) if flavour == "container" and dockerfile.is_file() else []
        third_party.write_index(dest, intro, components, flavour, platforms, package_rows, runtime_rows, quarto_files, pbs_tag, texlive_files, chromium_files, ubuntu, debian)
    except third_party.ThirdPartyError as error:
        raise BuildError(str(error)) from error
    return dest


def precompile(stage_python: Path, target: str) -> None:
    """Pre-compile the libraries with the release's own Python so that the first start is fast; only possible on the platform itself. The hash check keeps them valid after unzipping."""
    exe = stage_python / ("python.exe" if target == "windows" else "bin/python3")
    subprocess.run([str(exe), "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "checked-hash", str(site_packages_of(stage_python, target))], check=False)


def build_machine_paths() -> List[str]:
    """The home folder of the machine that builds (and the repository's own path): they must not appear in what is shipped."""
    found = {str(Path.home()), str(ROOT)}
    return sorted(p for p in found if p and p not in ("/", "\\") and len(p) > 3)


def refuse_build_machine_paths(stage: Path, paths: Optional[List[str]] = None) -> None:
    """Stop the build when a shipped text file names a path of the build machine (its home or checkout folder): such a path is private and means nothing on another computer.
    The python/, quarto/, tinytex/ and chromium/ folders (libraries, Quarto, LaTeX, the browser) are not read: they are third-party code."""
    paths = build_machine_paths() if paths is None else paths
    hits: List[str] = []
    for current, folders, files in os.walk(stage):
        folders[:] = [f for f in folders if not (Path(current) == stage and f in ("python", "quarto", "tinytex", "chromium"))]
        for name in files:
            data = (Path(current) / name).read_bytes()
            if any(p.encode("utf-8") in data for p in paths):
                hits.append((Path(current) / name).relative_to(stage).as_posix())
    if hits:
        shown = ", ".join(hits[:10]) + (f" and {len(hits) - 10} more" if len(hits) > 10 else "")
        raise BuildError(f"The release holds a path of the build machine ({', '.join(paths)}) in: {shown}. Replace it with a project-relative path in the source and build again.")


def make_zip(stage: Path, folder: str, zip_path: Path) -> int:
    """Zip `stage` under the folder name `folder`; keeps the execute bit of the Linux scripts and programs. Returns the size in bytes."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for current, folders, files in os.walk(stage):
            folders.sort()
            for name in sorted(files):
                path = Path(current) / name
                info = zipfile.ZipInfo(f"{folder}/{path.relative_to(stage).as_posix()}", ZIP_EPOCH)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (stat.S_IMODE(path.stat().st_mode) | stat.S_IFREG) << 16
                archive.writestr(info, path.read_bytes())
    return zip_path.stat().st_size


def write_version_file(stage: Path, **fields: str) -> None:
    (stage / "VERSION.txt").write_text("".join(f"{key}: {value}\n" for key, value in fields.items()), encoding="utf-8")


def git_short(root: Path = ROOT) -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip() or "nogit"
    except (OSError, subprocess.CalledProcessError):
        return "nogit"


def app_version(root: Path = ROOT) -> str:
    with open(root / "pyproject.toml", "rb") as handle:
        return str(tomllib.load(handle)["project"]["version"])


# ---- Posit Connect (assets/scripts/bundle_connect.sh) ---------------------------------------------------------------------------------------------------------------------

# rsconnect's own record of the content it deployed (it holds the app's id, so that the next deployment updates the same content). rsconnect never uploads this folder.
CONNECT_RECORD = "rsconnect-python"
# PROVISIONAL words: added to the commit and the release name in VERSION.txt when the bundle was made from a folder with changes that the commit does not hold.
CONNECT_UNCOMMITTED_WORDS = ", with changes that are not committed"


def git_names(root: Path, *options: str) -> List[str]:
    """The paths `git ls-files` names in `root`; a plain error when `root` is no git checkout."""
    try:
        done = subprocess.run(["git", "ls-files", "-z", *options], cwd=root, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise BuildError(f"The Connect bundle is made from the files git tracks, and git cannot list them in {root}. Run this in a git checkout of the app.") from error
    return [name for name in done.stdout.decode("utf-8").split("\0") if name]


def copy_tracked(root: Path, dest: Path) -> None:
    """Copy the files git tracks in `root`, as they are in the working folder, to `dest`; nothing else gets there."""
    for name in git_names(root):
        source = root / name
        if source.is_symlink():
            raise BuildError(f"{name} is a tracked symbolic link: it could bring a file git does not track into the bundle. Nothing was built.")
        if source.is_file():                              # a tracked file that was removed in the working folder is not sent
            if source.resolve() != root.resolve() / name:     # a folder of its path is a link now: the content lies somewhere else, outside the project or among the files git does not track
                raise BuildError(f"{name} is reached through a symbolic link: its real place is {source.resolve()}. Nothing was built.")
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest / name)


def left_out_of_the_list(root: Path, profile: dict) -> List[str]:
    """The files that lie where the profile takes files from but that git does not track, so the bundle does not get them (ignored files are not named)."""
    folders = [f"libs/{lib}/src" for lib in profile["release"]["libs"]]
    folders += [item["src"] for item in profile.get("copy", [])]
    folders += [item["src"] for item in profile.get("file", []) if ships_in(item, "connect")]
    return git_names(root, "--others", "--exclude-standard", "--", *folders)


def changed_since_commit(root: Path) -> List[str]:
    """The tracked files that differ from the last commit, staged or not, new staged files included."""
    try:
        done = subprocess.run(["git", "diff", "--name-only", "-z", "HEAD"], cwd=root, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise BuildError(f"git cannot compare {root} with its last commit, so the bundle cannot say what it holds. Nothing was built.") from error
    return [name for name in done.stdout.decode("utf-8").split("\0") if name]


def refuse_unlisted_files(bundle: Path, listed: Iterable[Path]) -> None:
    """Stop when the bundle folder holds a file that the list did not put there: rsconnect uploads whatever the folder holds."""
    known = set(listed)
    found = sorted(p.relative_to(bundle).as_posix() for p in bundle.rglob("*")
                   if (p.is_file() or p.is_symlink()) and p not in known and p.relative_to(bundle).parts[0] != CONNECT_RECORD)
    if found:
        raise BuildError(f"The Connect bundle holds files that are not in the list of what ships (release/profile.toml): {', '.join(found)}. Nothing was sent.")


def build_connect_bundle(profile: dict, bundle: Path, deployment: str, root: Path = ROOT) -> List[str]:
    """Make `bundle`, the folder rsconnect uploads: the files of release/profile.toml taken from the files git tracks, the wheels of the libraries
    (Connect cannot install editable packages) and VERSION.txt. Returns the paths in it. `deployment` is the deployment file the server is told to read:
    a relative path must be one of the files of the bundle, an absolute one is a file that is on the server already."""
    bundle.mkdir(parents=True, exist_ok=True)
    for old in bundle.iterdir():
        if old.name != CONNECT_RECORD:
            shutil.rmtree(old) if old.is_dir() and not old.is_symlink() else old.unlink()
    clean = bundle.parent / "_source"
    shutil.rmtree(clean, ignore_errors=True)
    try:
        copy_tracked(root, clean)
        listed = stage_files(profile, "connect", bundle, root=clean)
        if not Path(deployment).is_absolute() and bundle / deployment not in listed:
            raise BuildError(f"The deployment file {deployment} is not in the bundle. Add it to release/profile.toml as a [[file]] entry with flavour = \"connect\" (git must track it), "
                             "or give the full path of a file that is on the server already.")
        libs = [*(f"libs/{lib}" for lib in profile["release"]["libs"]), "app"]
        for lib in libs:
            uv_run(["build", "--wheel", "--out-dir", str(bundle / "pkgs"), str(clean / lib)], capture_output=True)
        (bundle / "pkgs" / ".gitignore").unlink(missing_ok=True)      # uv writes one into the folder it builds into
        listed += sorted((bundle / "pkgs").glob("*.whl"))
    finally:
        shutil.rmtree(clean, ignore_errors=True)
    wanted = (bundle / "requirements-connect.txt").read_text(encoding="utf-8").split()
    absent = [Path(lib).name for lib in libs if Path(lib).name not in wanted]
    if absent:
        print(f"WARNING: requirements-connect.txt does not name these libraries: {', '.join(absent)}")
    write_connect_version_file(bundle, root)
    listed.append(bundle / "VERSION.txt")
    refuse_unlisted_files(bundle, listed)
    return sorted(p.relative_to(bundle).as_posix() for p in set(listed))


def write_connect_version_file(bundle: Path, root: Path = ROOT) -> None:
    """VERSION.txt of a Posit Connect bundle: the folder on the server has no git history, so it says its release and commit like a zip does."""
    commit = git_short(root)
    changed = CONNECT_UNCOMMITTED_WORDS if changed_since_commit(root) else ""     # an export made on the server copies both values
    write_version_file(bundle, release=f"sparmvet-connect-{app_version(root)}-{commit}{changed}", app_version=app_version(root), git_commit=commit + changed,
                       python="chosen by Posit Connect", platform="Posit Connect (libraries from requirements-connect.txt)")


def connect(args: argparse.Namespace, profile: dict) -> Path:
    """The connect flavour: not a zip, a folder for rsconnect. Prints every file it holds."""
    bundle = args.out.resolve() / "connect" / profile["release"]["folder"]
    paths = build_connect_bundle(profile, bundle, args.connect_deployment, root=ROOT)
    print(f"The Connect bundle holds these {len(paths)} files:")
    for path in paths:
        print(f"  {path}")
    for path in left_out_of_the_list(ROOT, profile):
        print(f"Left out, git does not track it: {path}")
    changed = changed_since_commit(ROOT)
    if changed:
        print(f"Note: {len(changed)} tracked file(s) differ from commit {git_short(ROOT)}; the bundle takes them as they are now.")
    print(f"bundle folder: {bundle}")
    return bundle


def find_engine(wanted: Optional[str]) -> str:
    """The program that builds an image: the one asked for, else podman, else docker; a plain error when none is installed."""
    for candidate in ([wanted] if wanted else ["podman", "docker"]):
        if shutil.which(candidate):
            return candidate
    raise BuildError(f"{wanted or 'Neither podman nor docker'} is not on the PATH, so the image cannot be built. The folder with the files of the image stays in --out; build it later with `podman build <folder>`.")


def build_image(stage: Path, args: argparse.Namespace, version: str, commit: str) -> Path:
    """The container flavour: the stage is the build context (its Dockerfile comes from the profile). With --image build the image from it; without, keep the folder."""
    if not args.image:
        print(f"prepared the build context {stage} (no --image: not built). Build it with: podman build -t sparmvet-demo {stage}")
        return stage
    engine = find_engine(args.engine)
    try:
        subprocess.run([engine, "build", "-t", args.image, "--build-arg", f"APP_VERSION={version}", "--build-arg", f"GIT_COMMIT={commit}", "--build-arg", f"IMAGE_REF={args.image_ref or args.image}", str(stage)], check=True)
    except subprocess.CalledProcessError as error:
        raise BuildError(f"`{engine} build` failed (exit {error.returncode}); read its output above. The build context stays in {stage}.") from error
    print(f"built the image {args.image} with {engine}")
    if not args.keep_stage:
        shutil.rmtree(stage.parent, ignore_errors=True)
    return stage


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--platform", choices=PLATFORMS, default=None, help="the system the zip is for (default: this one)")
    parser.add_argument("--flavour", choices=FLAVOURS, default="full", help="full = with Python and libraries; source = for the uv way; container = the image; connect = the folder for Posit Connect (default: %(default)s)")
    parser.add_argument("--connect-deployment", default="config/deployment/connect/connect_template.yaml", metavar="PATH",
                        help="connect flavour only: the deployment file the server reads; a relative path must be in the bundle (default: %(default)s)")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE, help="the list of what ships (default: %(default)s)")
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "release", help="where the zip and the work folder go (default: %(default)s)")
    parser.add_argument("--docs", choices=("render", "reuse", "none"), default="render", help="documentation: render it with Quarto, reuse docs/_site as it is, or ship none (default: %(default)s)")
    parser.add_argument("--docs-site", type=Path, default=None, help="a folder with an already rendered documentation site to ship (wins over --docs)")
    parser.add_argument("--no-precompile", action="store_true", help="do not pre-compile the libraries (a build on another platform cannot)")
    parser.add_argument("--keep-stage", action="store_true", help="keep the work folder (the unzipped release) next to the zip")
    parser.add_argument("--image", default=None, metavar="NAME:TAG", help="container flavour only: build the image with this name and tag (for example sparmvet-demo:0.1.0)")
    parser.add_argument("--image-ref", default=None, metavar="NAME:TAG", help="container flavour only: the name the image is published under, which its exports record (default: --image)")
    parser.add_argument("--engine", choices=("podman", "docker"), default=None, help="container flavour only: the program that builds the image (default: podman if found, else docker)")
    return parser.parse_args(list(argv) if argv is not None else None)


def build(args: argparse.Namespace) -> Path:
    target = args.platform or ("linux" if args.flavour == "container" else host())
    profile = load_profile(args.profile)
    if args.flavour == "connect":
        return connect(args, profile)
    minor = profile["release"]["python"]
    folder = profile["release"]["folder"]
    stem = profile["release"].get("name", folder)           # the zip's file name (the folder inside it is shorter)
    commit = git_short()                                  # once: the name of the zip and VERSION.txt must say the same commit
    version = f"{app_version()}-{commit}"
    name = {"full": f"{stem}-{version}-{target}", "source": f"{stem}-{version}-source", "container": f"{stem}-{version}-container"}[args.flavour]
    work = args.out / f"_work_{name}"
    stage = work / folder
    shutil.rmtree(work, ignore_errors=True)
    stage.mkdir(parents=True)
    stage_files(profile, args.flavour, stage)
    docs_site = prepare_docs(args.docs, args.docs_site)
    if docs_site is not None:
        copy_entry(docs_site, stage / "docs" / "_site")
    else:
        print("WARNING: no documentation in this release (the 'Full Documentation' link will be absent).")
    python_version = "from uv.lock (uv fetches it)"
    if args.flavour in ("full", "container"):
        print(f"Quarto {quarto_install.load_pin(ROOT / 'release' / quarto_install.PIN_NAME)['version']} for {target}: {add_quarto(stage, target, args.out / '_downloads')}")
    if args.flavour in ("full", "container"):
        print(f"LaTeX (TinyTeX {tinytex_install.load_pin(ROOT / 'release' / tinytex_install.PIN_NAME)['version']}) for {target}: {add_tinytex(stage, target, args.out / '_downloads')}")
    if args.flavour in ("full", "container"):
        print(f"headless browser (chrome-headless-shell {chromium_install.load_pin(ROOT / 'release' / chromium_install.PIN_NAME)['version']}) for {target}: {add_chromium(stage, target, args.out / '_downloads')}")
    if args.flavour == "container":
        python_version = "the pinned base image of the Dockerfile"
        print(f"locked packages for the image: {export_requirements(stage / 'requirements.txt')}")
    if args.flavour == "full":
        python_version = fetch_python(minor, target, stage / "python", args.out / "_downloads")
        count = install_libraries(stage / "python", target, minor)
        print(f"installed {count} locked packages for {target}")
        dropped = prune_test_folders(site_packages_of(stage / "python", target))
        print(f"took the test folders of the libraries out: {dropped[0]} folders, {dropped[1]} files, {dropped[2] / 1e6:.1f} MB (not used when the app runs)")
        if not args.no_precompile and target == host():
            precompile(stage / "python", target)
    third_party_dir = write_third_party(profile, args.flavour, target, stage, args.out / "_downloads", work, docs_shipped=docs_site is not None)
    print(f"licences of third-party components: {third_party_dir.relative_to(stage)} ({sum(1 for _ in third_party_dir.rglob('*') if _.is_file())} files)")
    platform_text = {"full": target, "source": "windows and linux (uv)", "container": "linux container (x86_64)"}[args.flavour]
    pin = quarto_install.load_pin(ROOT / "release" / quarto_install.PIN_NAME)
    quarto_text = (quarto_install.describe(pin, target) if args.flavour in ("full", "container")
                   else f"{quarto_install.describe(pin, 'windows')} or {quarto_install.describe(pin, 'linux')}, fetched at the first start")
    tex_pin = tinytex_install.load_pin(ROOT / "release" / tinytex_install.PIN_NAME)
    tex_text = (tinytex_install.describe(tex_pin, target) if args.flavour in ("full", "container")
                else f"{tinytex_install.describe(tex_pin, 'windows')} or {tinytex_install.describe(tex_pin, 'linux')}, fetched at the first start")
    chromium_pin = chromium_install.load_pin(ROOT / "release" / chromium_install.PIN_NAME)
    chromium_text = (chromium_install.describe(chromium_pin, target) if args.flavour in ("full", "container")
                     else f"{chromium_install.describe(chromium_pin, 'windows')} or {chromium_install.describe(chromium_pin, 'linux')}, fetched at the first start")
    write_version_file(stage, release=name, flavour=args.flavour, app_version=app_version(), git_commit=commit, python=python_version, platform=platform_text, quarto=quarto_text, latex=tex_text, browser=chromium_text)
    refuse_build_machine_paths(stage)
    if args.flavour == "source" or (args.flavour == "full" and target == "windows"):      # the zips a Windows computer unpacks; Linux has no such limit (the pre-compiled files of the Linux Python are longer)
        refuse_long_paths(stage, folder)
    if args.flavour == "container":
        return build_image(stage, args, app_version(), commit)
    zip_path = args.out / f"{name}.zip"
    size = make_zip(stage, folder, zip_path)
    print(f"built {zip_path}  ({size / 1024 / 1024:.1f} MB)")
    if not args.keep_stage:
        shutil.rmtree(work, ignore_errors=True)
    return zip_path


def main(argv: Optional[Iterable[str]] = None) -> int:
    try:
        build(parse_args(argv))
    except BuildError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
