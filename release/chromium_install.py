"""Put the pinned headless Chromium into a release folder and tell Quarto to use it (D-1106).

Quarto draws the mermaid diagram of the report section "Data Lineage" with a Chromium when it renders the PDF and the Word form of an export's report. Left to itself it
looks for a Chrome or Edge of the computer (or one it downloaded earlier, an old one): then the report would depend on what the computer has, and on a computer without one the export fails.
So every build ships ONE headless Chromium, the version and the hashes of release/chromium.toml, in the folder `chromium/` of the release:
  - the build (assets/scripts/build_portable_release.py) puts it there for the full zip and the container image;
  - the uv way fetches it at its first start (`launch.py --fetch-chromium`, like Quarto, TinyTeX, uv's Python and the libraries), and checks the same hashes.
At every start launch.py sets QUARTO_CHROMIUM to that program (Quarto reads it before it looks anywhere else) and the app tells Quarto nothing else: a Chrome or Edge of the computer is never run.

Nothing here is a guess: a file that does not match its hash is removed and the error says so in plain words.
"""
from __future__ import annotations

import hashlib
import io
import os
import shutil
import stat
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Callable, List, Optional

import quarto_install            # next to this file (launch.py and the build put the folder on the import path); the download and hash helpers are the same

HERE = Path(__file__).resolve().parent
PIN_NAME = "chromium.toml"
FOLDER = "chromium"
ENVIRONMENT_MARK = "SPARMVET_CHROMIUM"       # set by put_on_path(): the program of this release (the isolation report and the smoke tests read it)
QUARTO_VARIABLE = "QUARTO_CHROMIUM"          # the variable Quarto reads before it looks for any browser (quarto.js, findChrome)
LICENCE_FILE = "LICENSE.headless_shell"      # the licences of Chromium and of the libraries inside it, in the archive
LIBS_FOLDER = "lib"                          # inside chromium/: the system libraries a bare Linux lacks (D-1112); only the wrapper below puts them on the library path, only for the browser
LIBS_LICENCES_FOLDER = "lib-licences"        # inside chromium/: the copyright text of every package of those libraries
FONTS_FOLDER = "fonts"                       # inside chromium/: the free font family the diagrams are written in (D-1123), and the private fontconfig file that points the browser at it
FONTS_CONF = "fonts.conf"                    # inside chromium/: the private fontconfig file (FONTCONFIG_FILE of the browser only)
WRAPPER = "run-chrome-headless-shell"        # inside chromium/: the program Quarto is told to start on Linux; it starts the real browser, with the bundled libraries when the computer lacks some
WRAPPER_TEXT = """#!/bin/sh
# Starts the headless browser of this release (D-1112). The libraries in ./lib are the ones a bare Linux lacks (libnss3, libX11 and others, see ARCHIVE.txt): they are put on the library path of
# THIS program only, and only when the computer lacks a library the browser needs; a computer that has them uses its own. Nothing else of the system is changed.
here=$(dirname "$(readlink -f "$0")")
if [ -f "$here/fonts.conf" ]; then
  # The diagrams of the PDF and Word reports need a font and a bare Linux has none (D-1123): the browser reads this private fontconfig file, which adds the bundled DejaVu fonts to what the computer has.
  FONTCONFIG_FILE="$here/fonts.conf"
  export FONTCONFIG_FILE
fi
if [ -d "$here/lib" ]; then
  if ! command -v ldd >/dev/null 2>&1 || ldd "$here/chrome-headless-shell" 2>/dev/null | grep -q "not found"; then
    LD_LIBRARY_PATH="$here/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export LD_LIBRARY_PATH
  fi
fi
exec "$here/chrome-headless-shell" "$@"
"""


class ChromiumError(Exception):
    """A plain-words reason the browser could not be put in place."""


def platform_name(platform: Optional[str] = None) -> str:
    try:
        return quarto_install.platform_name(platform)
    except quarto_install.QuartoError as error:
        raise ChromiumError(str(error).replace("Quarto", "The headless browser")) from error


def load_pin(path: Path) -> dict:
    return quarto_install.load_pin(path)


def archive_for(pin: dict, platform: str) -> dict:
    """{file, sha256, md5, url, top, program} of the Chromium archive for `platform`."""
    entry = pin.get(platform)
    if not entry or not all(entry.get(key) for key in ("file", "sha256", "md5", "dir", "top", "program")):
        raise ChromiumError(f"{PIN_NAME} pins no Chromium archive (file, dir, top, program, sha256, md5) for {platform}.")
    url = pin["url"].format(version=pin["version"], dir=entry["dir"], file=entry["file"])
    return {"file": entry["file"], "sha256": entry["sha256"].lower(), "md5": entry["md5"].lower(), "top": entry["top"], "program": entry["program"],
            "url": url}


def md5_of(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)      # the hash that Google publishes for the file; a second check next to the SHA-256, never the only one
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(archive: Path, entry: dict) -> None:
    """Stop, in plain words, when the file is not the pinned one; the bad file is removed so that it is never reused."""
    sha256, md5 = quarto_install.sha256_of(archive), md5_of(archive)
    if sha256 != entry["sha256"] or md5 != entry["md5"]:
        archive.unlink(missing_ok=True)
        raise ChromiumError(f"The downloaded headless browser ({archive.name}) does not match the hashes pinned in {PIN_NAME} (SHA-256 expected {entry['sha256']}, got {sha256}; "
                            f"MD5 expected {entry['md5']}, got {md5}). The file was removed and nothing was installed. Run again; if it repeats, do not use this download.")


def fetch_archive(pin: dict, platform: str, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> Path:
    """The verified archive in `cache` (downloaded when it is not there; a cached file is checked too; one source, D-1127)."""
    entry = archive_for(pin, platform)
    return quarto_install.fetch_verified(entry["url"], cache / entry["file"], lambda path: verify(path, entry), ChromiumError, "The headless browser", download, PIN_NAME)


def browser_program(root: Path, folder: str = FOLDER) -> Optional[Path]:
    """The browser program inside `root/chromium`, or None."""
    for name in ("chrome-headless-shell.exe", "chrome-headless-shell"):
        candidate = root / folder / name
        if candidate.is_file():
            return candidate
    return None


def unpack(archive: Path, dest: Path, entry: dict) -> None:
    """Unpack so that dest/<program> exists (the one top folder of the zip is not kept) and the program can be run (a zip does not keep the execute bit)."""
    work = dest.parent / f"_{dest.name}_unpack"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        with zipfile.ZipFile(archive) as bundle:
            for name in bundle.namelist():
                if name.startswith("/") or ".." in Path(name).parts:
                    raise ChromiumError(f"{archive.name} holds an unsafe path ({name}); nothing was installed.")
            bundle.extractall(work)
        root = work / entry["top"]
        if not (root / entry["program"]).is_file():
            raise ChromiumError(f"{archive.name} holds no {entry['top']}/{entry['program']}: it is not the archive that {PIN_NAME} describes; nothing was installed.")
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(root), str(dest))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    program = dest / entry["program"]
    program.chmod(program.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def libs_pin(pin: dict, platform: str) -> Optional[dict]:
    """The `[libs]` part of the pin for `platform`: the system libraries to bundle (Linux only), or None."""
    return pin.get("libs") if platform == "linux" and pin.get("libs") else None


def _ar_member(deb: bytes, prefix: str) -> tuple:
    """(name, bytes) of the first member of a .deb (an `ar` archive) whose name starts with `prefix`."""
    if not deb.startswith(b"!<arch>\n"):
        raise ChromiumError("A downloaded library package is not a .deb file.")
    position = 8
    while position + 60 <= len(deb):
        header = deb[position:position + 60]
        name, size = header[:16].decode("ascii", "replace").strip().rstrip("/"), int(header[48:58].decode("ascii").strip())
        body = deb[position + 60:position + 60 + size]
        if name.startswith(prefix):
            return name, body
        position += 60 + size + (size % 2)
    raise ChromiumError(f"A library package holds no {prefix}.")


def open_deb(path: Path) -> tarfile.TarFile:
    """The files of a .deb: its data.tar, in whatever compression it has (xz, gz, bz2; zstd with the Python of the release)."""
    name, body = _ar_member(Path(path).read_bytes(), "data.tar")
    if name.endswith(".zst"):
        try:
            from compression import zstd             # Python 3.14
        except ImportError as error:
            raise ChromiumError("A library package is compressed with zstd and this Python cannot read it.") from error
        body = zstd.decompress(body)
    return tarfile.open(fileobj=io.BytesIO(body), mode="r:*")


def _member_named(tar: tarfile.TarFile, name: str) -> tarfile.TarInfo:
    """The file `name` of a package under its library folders (`usr/lib/x86_64-linux-gnu`, `lib/x86_64-linux-gnu`, and their `nss` folder), a link followed to the file it names."""
    folders = ("usr/lib/x86_64-linux-gnu/", "lib/x86_64-linux-gnu/", "usr/lib/x86_64-linux-gnu/nss/", "lib/x86_64-linux-gnu/nss/")
    by_path = {m.name.lstrip("./"): m for m in tar.getmembers()}
    member = next((by_path[f + name] for f in folders if f + name in by_path), None)
    seen = 0
    while member is not None and member.issym() and seen < 8:
        target = member.linkname
        folder = member.name.lstrip("./").rsplit("/", 1)[0]
        resolved = target.lstrip("/") if target.startswith("/") else os.path.normpath(f"{folder}/{target}")
        member, seen = by_path.get(resolved), seen + 1
    if member is None or not member.isfile():
        raise ChromiumError(f"A library package does not hold the file {name}.")
    return member


def _verify_package(deb: Path, package: dict) -> None:
    """Stop, in plain words, when the package is not the pinned one; the bad file is removed so that it is never reused."""
    actual = quarto_install.sha256_of(deb)
    if actual != package["sha256"].lower():
        deb.unlink(missing_ok=True)
        raise ChromiumError(f"The downloaded library package {deb.name} does not match the SHA-256 pinned in {PIN_NAME} (expected {package['sha256']}, got {actual}). "
                            "The file was removed and nothing was installed.")


def install_libs(root: Path, libs: dict, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> List[dict]:
    """Download (checked against the SHA-256 of the pin), unpack and put `take` files of every package of the pin into `root/chromium/lib`, the copyright text of each package into
    `root/chromium/lib-licences`, and write the wrapper that starts the browser with them. Returns the pin's package rows. Nothing is guessed: a package with another hash is removed and refused."""
    folder = root / FOLDER
    target = folder / LIBS_FOLDER
    shutil.rmtree(target, ignore_errors=True)
    shutil.rmtree(folder / LIBS_LICENCES_FOLDER, ignore_errors=True)
    target.mkdir(parents=True)
    (folder / LIBS_LICENCES_FOLDER).mkdir(parents=True)
    cache.mkdir(parents=True, exist_ok=True)
    rows = libs.get("package") or []
    if not rows:
        raise ChromiumError(f"{PIN_NAME} lists no library package.")
    for package in rows:
        url = libs["base"].rstrip("/") + "/" + package["file"]
        deb = cache / Path(package["file"]).name
        quarto_install.fetch_verified(url, deb, lambda path, package=package: _verify_package(path, package), ChromiumError,
                                      f"A system library of the browser ({package['name']})", download, PIN_NAME)
        with open_deb(deb) as tar:
            for name in package["take"]:
                member = _member_named(tar, name)
                (target / name).write_bytes(tar.extractfile(member).read())
                os.chmod(target / name, 0o755 if ".so" in name else 0o644)
            copyright_member = next((m for m in tar.getmembers() if m.name.lstrip("./") == f"usr/share/doc/{package['name']}/copyright"), None)
            if copyright_member is None:
                raise ChromiumError(f"The library package {package['name']} holds no copyright file: its licence cannot be shipped, so it is not shipped.")
            (folder / LIBS_LICENCES_FOLDER / f"{package['name']}.copyright").write_bytes(tar.extractfile(copyright_member).read())
    write_wrapper(root)
    return list(rows)


def write_wrapper(root: Path) -> Path:
    """The program Quarto is told to start on Linux (libraries and fonts, see WRAPPER_TEXT)."""
    wrapper = root / FOLDER / WRAPPER
    wrapper.write_text(WRAPPER_TEXT, encoding="utf-8", newline="\n")
    wrapper.chmod(0o755)
    return wrapper


FONTS_CONF_TEXT = """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<!-- Private fontconfig file of the headless browser of this release (D-1123). Only the browser reads it (the wrapper sets FONTCONFIG_FILE for it); the system is never changed.
     It adds the bundled DejaVu fonts (./fonts) to the fonts of the computer, and makes the generic family "sans-serif" resolve to DejaVu Sans, so the diagrams look the same everywhere. -->
<fontconfig>
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
  <dir prefix="relative">fonts</dir>
  <cachedir prefix="xdg">fontconfig</cachedir>
  <alias><family>sans-serif</family><prefer><family>DejaVu Sans</family></prefer></alias>
</fontconfig>
"""


def fonts_pin(pin: dict, platform: str) -> Optional[dict]:
    """The `[fonts]` part of the pin for `platform`: the free font family to bundle (Linux only), or None."""
    return pin.get("fonts") if platform == "linux" and pin.get("fonts") else None


def _verify_fonts(archive: Path, fonts: dict) -> None:
    actual = quarto_install.sha256_of(archive)
    if actual != fonts["sha256"].lower():
        archive.unlink(missing_ok=True)
        raise ChromiumError(f"The downloaded font archive {archive.name} does not match the SHA-256 pinned in {PIN_NAME} (expected {fonts['sha256']}, got {actual}). "
                            "The file was removed and nothing was installed.")


def install_fonts(root: Path, fonts: dict, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> List[str]:
    """Download (checked against the SHA-256 of the pin), and put the pinned font files UNMODIFIED, with the licence text and the copyright lines of the archive, into `root/chromium/fonts`;
    write the private fontconfig file and the wrapper that points the browser at it. Returns the names of the font files."""
    folder = root / FOLDER
    target = folder / FONTS_FOLDER
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / fonts["file"]
    quarto_install.fetch_verified(fonts["url"], archive, lambda path: _verify_fonts(path, fonts), ChromiumError,
                                  "The font of the diagrams", download, PIN_NAME)
    top = fonts["top"]
    with tarfile.open(archive, "r:*") as tar:
        members = {m.name: m for m in tar.getmembers() if m.isfile()}
        for name in list(fonts["files"]) + list(fonts["notices"]):
            member = members.get(f"{top}/{name}")
            if member is None:
                raise ChromiumError(f"The font archive {archive.name} holds no {top}/{name}; nothing was installed.")
            (target / Path(name).name).write_bytes(tar.extractfile(member).read())
    (folder / FONTS_CONF).write_text(FONTS_CONF_TEXT, encoding="utf-8", newline="\n")
    write_wrapper(root)
    return [Path(name).name for name in fonts["files"]]


def launcher(root: Path, folder: str = FOLDER) -> Optional[Path]:
    """The program Quarto is told to start: the wrapper when the release bundles libraries (Linux), else the browser itself."""
    wrapper = root / folder / WRAPPER
    return wrapper if wrapper.is_file() else browser_program(root, folder)


def write_record(root: Path, pin: dict, platform: str) -> Path:
    """chromium/ARCHIVE.txt: exactly which archive this browser is (for the licence audit and for a person who asks). The unmodified official archive; LICENSE.headless_shell stays in the folder."""
    entry = archive_for(pin, platform)
    record = root / FOLDER / "ARCHIVE.txt"
    record.write_text("\n".join([
        f"Chrome for Testing: chrome-headless-shell {pin['version']} ({pin['channel']} channel, {pin['date']}) for {platform}, the unmodified official archive:",
        f"file:   {entry['file']}",
        f"url:    {entry['url']}",
        f"sha256: {entry['sha256']}",
        f"md5:    {entry['md5']} (the hash Google publishes for this file)",
        f"licences: {LICENCE_FILE} in this folder (Chromium is BSD-3-Clause; the file lists the licences of the more than 100 libraries inside it) and THIRD_PARTY_LICENSES/chromium/ of the release.",
        "source: " + pin["source"].format(version=pin["version"]) + " (the Chromium source tag of this version; the program is Google's unmodified build)",
        *libs_lines(root, pin, platform),
        *fonts_lines(root, pin, platform),
        ""]), encoding="utf-8")
    return record


def libs_lines(root: Path, pin: dict, platform: str) -> List[str]:
    """The lines of ARCHIVE.txt about the system libraries that were bundled (none when none were)."""
    libs = libs_pin(pin, platform)
    if not libs or not (root / FOLDER / LIBS_FOLDER).is_dir():
        return []
    lines = [f"system libraries (D-1112): the libraries a bare Linux lacks, from the unmodified packages of {libs['distribution']} (glibc {libs['glibc_minimum']} or newer), each file checked against the SHA-256 of its package; "
             f"they are in lib/ and are put on the library path of the browser ONLY, and only when the computer lacks a library the browser needs (run-chrome-headless-shell); the copyright text of each package is in {LIBS_LICENCES_FOLDER}/:"]
    for package in libs["package"]:
        lines.append(f"  {package['name']} {package['version']} sha256 {package['sha256']} ({', '.join(package['take'])}) from {libs['base'].rstrip('/')}/{package['file']}")
    return lines


def fonts_lines(root: Path, pin: dict, platform: str) -> List[str]:
    """The lines of ARCHIVE.txt about the bundled font (none when none was bundled)."""
    fonts = fonts_pin(pin, platform)
    if not fonts or not (root / FOLDER / FONTS_FOLDER).is_dir():
        return []
    return [f"font (D-1123): {fonts['name']} {fonts['version']}, the unmodified files {', '.join(Path(n).name for n in fonts['files'])} of {fonts['url']} (sha256 of the archive {fonts['sha256']}), in fonts/ with its licence text (LICENSE) "
            f"and copyright lines (AUTHORS); the browser reads them through the private fontconfig file fonts.conf (FONTCONFIG_FILE of the browser only). Licence: {fonts['licence']}, see THIRD_PARTY_LICENSES/chromium/fonts/."]


def describe(pin: dict, platform: str) -> str:
    """One line for VERSION.txt: the version, the archive and its hash."""
    entry = archive_for(pin, platform)
    return f"chrome-headless-shell {pin['version']} ({entry['file']}, sha256 {entry['sha256']})"


def install(root: Path, platform: Optional[str] = None, cache: Optional[Path] = None, pin_file: Optional[Path] = None,
            download: Callable[[str, Path], None] = quarto_install._http_get_to) -> Path:
    """Fetch (or reuse the cached archive), verify and unpack the pinned browser as `root/chromium`; returns its program."""
    platform = platform_name(platform)
    pin = load_pin(pin_file or (root / PIN_NAME if (root / PIN_NAME).is_file() else HERE / PIN_NAME))
    cache = cache or (root / f"_{FOLDER}_download")
    archive = fetch_archive(pin, platform, cache, download)
    unpack(archive, root / FOLDER, archive_for(pin, platform))
    libs = libs_pin(pin, platform)
    if libs:
        install_libs(root, libs, cache, download)
    fonts = fonts_pin(pin, platform)
    if fonts:
        install_fonts(root, fonts, cache, download)
    write_record(root, pin, platform)
    if cache == root / f"_{FOLDER}_download":
        shutil.rmtree(cache, ignore_errors=True)
    found = browser_program(root)
    assert found is not None
    return found


def quarto_data_folder(env: dict) -> Path:
    """Where Quarto keeps its data on Linux: XDG_DATA_HOME, else ~/.local/share, then `quarto/chromium` (it makes that folder before it looks at QUARTO_CHROMIUM: quarto.js, getBrowserExecutablePath)."""
    base = env.get("XDG_DATA_HOME") or str(Path(env.get("HOME") or os.path.expanduser("~")) / ".local" / "share")
    return Path(base) / "quarto" / "chromium"


def make_quarto_data_folder_writable(env: dict) -> Optional[Path]:
    """Linux: Quarto makes `<data home>/quarto/chromium` even when QUARTO_CHROMIUM names a browser, and stops with "Read-only file system" when it cannot (a read-only image, a home that is
    mounted read-only, a computer that gives the app no home). Probe it; when it cannot be made, point XDG_DATA_HOME at a folder of the temporary files that can. Returns that folder, or None
    when nothing was needed (or on Windows, where Quarto uses LOCALAPPDATA, which the user can always write)."""
    if os.name == "nt":
        return None
    try:
        quarto_data_folder(env).mkdir(parents=True, exist_ok=True)
        return None
    except OSError:
        user = env.get("USER") or (str(os.getuid()) if hasattr(os, "getuid") else "user")
        folder = Path(tempfile.gettempdir()) / f"sparmvet-xdg-{user}"
        folder.mkdir(parents=True, exist_ok=True)
        env["XDG_DATA_HOME"] = str(folder)
        return folder


def is_complete(root: Path) -> bool:
    """True when `root/chromium` holds the browser program AND its record `ARCHIVE.txt`, which `install` writes last: a folder without it is the rest of an installation that stopped."""
    return browser_program(root) is not None and (root / FOLDER / "ARCHIVE.txt").is_file()


def put_on_path(root: Path, env: Optional[dict] = None) -> Optional[Path]:
    """Tell Quarto to draw its diagrams with the browser of this release: QUARTO_CHROMIUM (the variable Quarto reads first) and SPARMVET_CHROMIUM (what the isolation
    report shows). Returns the program, or None when it is not there (then nothing is set and a variable inherited from the computer is removed, so that it is never used)."""
    env = os.environ if env is None else env
    program = browser_program(root)
    if program is None:
        env.pop(QUARTO_VARIABLE, None)
        env.pop(ENVIRONMENT_MARK, None)
        return None
    env[QUARTO_VARIABLE] = str(launcher(root) or program)
    env[ENVIRONMENT_MARK] = str(program)
    make_quarto_data_folder_writable(env)
    return program


def library_problems(program: Path, run: Callable = subprocess.run, bundled: Optional[Path] = None) -> List[str]:
    """Linux: the system libraries that the browser program needs and the computer lacks (read with `ldd`; the names, in order). Empty on Windows, when `ldd` is missing or when nothing is lacking.
    `bundled`: the folder of the libraries this release brings (`chromium/lib`): they count as present, as the wrapper makes them for the browser."""
    if os.name == "nt" or shutil.which("ldd") is None:
        return []
    env = None
    if bundled is not None and bundled.is_dir():
        env = {**os.environ, "LD_LIBRARY_PATH": str(bundled) + (os.pathsep + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")}
    try:
        result = run(["ldd", str(program)], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.split("=>")[0].strip() for line in (result.stdout or "").splitlines() if "not found" in line]


def prepare(root: Path, fetch: bool = False, platform: Optional[str] = None) -> Optional[str]:
    """What launch.py does at every start: set QUARTO_CHROMIUM to the shipped browser; with `fetch` (the uv way) install it first when it is not there.
    Returns None when the browser is in place and can start, else ONE plain line for the start text (the app still starts: the PDF and Word forms of the export's report then say they cannot be made)."""
    if not is_complete(root) and fetch:
        print("The first start downloads a headless browser (it draws the diagram of the PDF and Word reports) and checks its hashes; this needs the internet and takes a minute or two.", flush=True)
        try:
            install(root, platform)
        except (ChromiumError, quarto_install.QuartoError) as error:
            return f"The headless browser is not installed: {error}"
    program = put_on_path(root)
    if program is None:
        return ("The headless browser is not in this folder, so the PDF and Word reports of an export cannot draw their Data Lineage diagram and cannot be made (the HTML form still can). "
                "A release folder always ships it; this one was changed or built without it.")
    lacking = library_problems(program, bundled=root / FOLDER / LIBS_FOLDER)
    if lacking:
        return (f"The headless browser of this release cannot start here: this computer lacks {len(lacking)} system libraries ({', '.join(lacking[:6])}{', ...' if len(lacking) > 6 else ''}). "
                "The PDF and Word reports of an export cannot be made until they are installed (on Ubuntu and Debian: sudo apt install libnss3 libatk-bridge2.0-0 libgbm1 libxkbcommon0 libasound2 libxdamage1 libxrandr2 libxcomposite1 libcups2). "
                "The HTML form is not affected. The list is in the guide, docs/deployment/dependencies.qmd.")
    return None
