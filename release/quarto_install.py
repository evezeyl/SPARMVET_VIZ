"""Put the pinned Quarto into a release folder and on the PATH of the app (D-1082).

Quarto renders the report of an export (report.html). The release ships ONE Quarto, the version and the SHA-256 of
release/quarto.toml, in the folder `quarto/` of the release:
  - the build (assets/scripts/build_portable_release.py) puts it there for the full zip and the container image;
  - the uv way fetches it at its first start (`launch.py --fetch-quarto`, like uv fetches Python and the libraries), and checks the same hash.
At every start launch.py puts `quarto/bin` first on the PATH of the app, so that the app finds this Quarto and never one of the computer.

Nothing here is a guess: a file that does not match its hash is removed and the error says so in plain words.
"""
from __future__ import annotations

import hashlib
import http.client
import contextvars
import os
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Type

HERE = Path(__file__).resolve().parent
PIN_NAME = "quarto.toml"
FOLDER = "quarto"

# D-1119: nothing waits for ever. Python connects to one address at most CONNECT_TIMEOUT seconds (IPv4 addresses first), each read waits at most READ_TIMEOUT seconds, and one download
# (all its addresses and reads) ends after TOTAL_TIMEOUT seconds; curl and PowerShell get the same limits. A step that is not a download (the 7-Zip unpack) has STEP_TIMEOUT.
CONNECT_TIMEOUT = 15
READ_TIMEOUT = 60
TOTAL_TIMEOUT = 3000
STEP_TIMEOUT = 900


_DEADLINE: contextvars.ContextVar = contextvars.ContextVar("sparmvet_download_deadline", default=None)


def _left() -> float:
    """Seconds left of the one time limit of the file being fetched (D-1119: one deadline per file, shared by every method and every source); TOTAL_TIMEOUT when no file is being fetched."""
    deadline = _DEADLINE.get()
    return float(TOTAL_TIMEOUT) if deadline is None else deadline - time.monotonic()


def _limit() -> int:
    """The time limit, in whole seconds (at least 1), that a download step gets now: what is left of the file's deadline, never more than TOTAL_TIMEOUT."""
    return max(1, int(min(TOTAL_TIMEOUT, _left())))


class QuartoError(Exception):
    """A plain-words reason Quarto could not be put in place."""


def platform_name(platform: Optional[str] = None) -> str:
    """`windows` or `linux` (the platforms of the release)."""
    name = platform or ("windows" if sys.platform == "win32" else "linux")
    if name not in ("windows", "linux"):
        raise QuartoError(f"No Quarto is pinned for '{name}' (the release is built for windows and linux).")
    return name


def load_pin(path: Path) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def archive_for(pin: dict, platform: str) -> dict:
    """{file, sha256, url} of the Quarto archive for `platform`."""
    entry = pin.get(platform)
    if not entry or not entry.get("file") or not entry.get("sha256"):
        raise QuartoError(f"{PIN_NAME} pins no Quarto archive and hash for {platform}.")
    url = pin["url"].format(version=pin["version"], file=entry["file"])
    return {"file": entry["file"], "sha256": entry["sha256"].lower(), "url": url}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(archive: Path, expected: str) -> None:
    """Stop, in plain words, when the file is not the pinned one; the bad file is removed so that it is never reused."""
    actual = sha256_of(archive)
    if actual != expected.lower():
        archive.unlink(missing_ok=True)
        raise QuartoError(f"The downloaded Quarto ({archive.name}) does not match the SHA-256 pinned in {PIN_NAME} (expected {expected}, got {actual}). "
                          "The file was removed and nothing was installed. Run again; if it repeats, do not use this download.")


def _connect_v4_first(address, timeout=None, source_address=None):
    """`socket.create_connection` that tries the IPv4 addresses of the name first, each for at most CONNECT_TIMEOUT seconds (D-1119). Why: archive.ubuntu.com has IPv6 addresses
    that did not answer, and Python waited minutes for each one before it tried the next; the first IPv4 address answers at once."""
    host, port = address
    found = socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)
    found.sort(key=lambda item: 0 if item[0] == socket.AF_INET else 1)      # a stable sort: the order of the system is kept inside each family
    problem: Optional[OSError] = None
    for family, kind, protocol, _name, target in found:
        sock = socket.socket(family, kind, protocol)
        try:
            sock.settimeout(CONNECT_TIMEOUT)
            if source_address:
                sock.bind(source_address)
            sock.connect(target)
            sock.settimeout(timeout if isinstance(timeout, (int, float)) else READ_TIMEOUT)
            return sock
        except OSError as error:
            problem = error
            sock.close()
    raise problem or OSError(f"no address was found for {host}")


class _V4FirstHTTPConnection(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _connect_v4_first


class _V4FirstHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _connect_v4_first


class _V4FirstHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_V4FirstHTTPConnection, req)


class _V4FirstHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_V4FirstHTTPSConnection, req, context=self._context)


def _python_opener() -> urllib.request.OpenerDirector:
    """Python's own way: the proxy settings of the computer (the variables HTTP_PROXY, HTTPS_PROXY, NO_PROXY, and on Windows the settings of the user; `ProxyHandler` is part of every opener
    and the connection to the proxy is made by `_connect_v4_first` too), IPv4 first."""
    return urllib.request.build_opener(urllib.request.ProxyHandler(), _V4FirstHTTPHandler(), _V4FirstHTTPSHandler())


def _urllib_get(url: str, part: Path) -> None:
    """Download with Python's own TLS stack (on Windows it reads the Windows certificate store, which Windows fills ON DEMAND: a fresh computer may lack the root of github.com).
    Limits (D-1119): CONNECT_TIMEOUT per address, READ_TIMEOUT per read, TOTAL_TIMEOUT for the whole file."""
    request = urllib.request.Request(url, headers={"User-Agent": "sparmvet-viz-release"})
    limit = _limit()
    deadline = time.monotonic() + limit
    with _python_opener().open(request, timeout=READ_TIMEOUT) as response, open(part, "wb") as out:      # noqa: S310 - https URL
        while True:
            if time.monotonic() > deadline:
                raise OSError(f"the download took longer than the time limit ({limit} s left of the {TOTAL_TIMEOUT} s for this file) and was stopped")
            block = response.read1(1 << 20)      # what has arrived, not "wait until 1 MiB": so the time limit above is checked while a slow server sends
            if not block:
                break
            out.write(block)


def _system_program(name: str) -> Optional[str]:
    """A program of Windows itself (System32), or the first one of that name on the PATH."""
    root = os.environ.get("SystemRoot") or os.environ.get("windir") or r"C:\Windows"
    for candidate in (Path(root) / "System32" / name, Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / name):
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name)


def _curl_get(url: str, part: Path) -> None:
    """Download with `curl` (curl.exe is shipped with Windows 10 1803 and later; most Linux has curl): it uses the TLS of the system (on Windows schannel, which fetches a missing root
    certificate by itself and honours the company's root certificates) and the proxy variables, and tries IPv4 and IPv6 at the same time. Stops on an HTTP error (-f), follows redirects (-L),
    tries again on a network failure; the limits are CONNECT_TIMEOUT and TOTAL_TIMEOUT; it never reads the keyboard (D-1119)."""
    curl = _system_program("curl.exe") or shutil.which("curl")
    if curl is None:
        raise OSError("curl is not on this computer")
    try:
        result = subprocess.run([curl, "-fL", "--silent", "--show-error", "--retry", "2", "--connect-timeout", str(CONNECT_TIMEOUT), "--max-time", str(_limit()), "-o", str(part), url],
                                capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=_limit() + 60)
    except subprocess.TimeoutExpired as error:
        raise OSError(f"curl was stopped at the time limit ({TOTAL_TIMEOUT // 60} minutes for this file)") from error
    if result.returncode != 0:
        raise OSError(f"curl stopped with code {result.returncode}: {(result.stderr or '').strip()[:300]}")


def _powershell_get(url: str, part: Path) -> None:
    """Download with Windows PowerShell's `Invoke-WebRequest`: Windows' own TLS and the proxy settings of the user. The address and the file go through the environment, never into the command text.
    It has a time limit and never reads the keyboard (D-1119)."""
    shell = _system_program("powershell.exe")
    if shell is None:
        raise OSError("PowerShell is not on this computer")
    command = ("$ProgressPreference = 'SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; "
               f"Invoke-WebRequest -UseBasicParsing -TimeoutSec {_limit()} -Uri $env:SPARMVET_URL -OutFile $env:SPARMVET_OUT")
    try:
        result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=_limit() + 60,
                                env={**os.environ, "SPARMVET_URL": url, "SPARMVET_OUT": str(part)})
    except subprocess.TimeoutExpired as error:
        raise OSError(f"PowerShell was stopped at the time limit ({TOTAL_TIMEOUT // 60} minutes for this file)") from error
    if result.returncode != 0:
        raise OSError(f"PowerShell stopped with code {result.returncode}: {(result.stderr or '').strip()[:300]}")


def download_methods(platform: Optional[str] = None) -> List[Callable[[str, Path], None]]:
    """The ways to download, in the order they are tried (D-1119): curl first on every system (the TLS and the proxy of the system), then PowerShell on Windows, then Python's own."""
    return [_curl_get, _powershell_get, _urllib_get] if (platform or ("windows" if sys.platform == "win32" else "linux")) == "windows" else [_curl_get, _urllib_get]


def _http_get_to(url: str, target: Path, methods: Optional[List[Callable[[str, Path], None]]] = None) -> None:
    """Download `url` to `target`: to a temporary name first and renamed only when the download is complete, so a stopped download never looks like the file (the caller then checks its hash).

    Every way of `download_methods` is tried until one works; when all fail the error names each way and what it said, and, for a certificate error, says what it means."""
    part = target.with_suffix(target.suffix + ".part")
    problems: List[str] = []
    token = _DEADLINE.set(time.monotonic() + TOTAL_TIMEOUT) if _DEADLINE.get() is None else None      # called alone: this download is its own file
    for method in (methods if methods is not None else download_methods()):
        if _left() <= 0:
            problems.append(f"{method.__name__.strip('_').replace('_get', '')}: not started, the time limit for this file ran out")
            continue
        part.unlink(missing_ok=True)
        try:
            method(url, part)
            if not part.is_file():
                raise OSError("no file was written")
            part.replace(target)
            if token is not None:
                _DEADLINE.reset(token)
            return
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            problems.append(f"{method.__name__.strip('_').replace('_get', '')}: {error}")
        finally:
            part.unlink(missing_ok=True)
    if token is not None:
        _DEADLINE.reset(token)
    text = "; ".join(problems)
    hint = (" A certificate error on a new Windows means that it has not yet learned the certificate of the site; opening the address once in the browser usually fixes it."
            if "CERTIFICATE_VERIFY_FAILED" in text or "certificate" in text.lower() else "")
    raise OSError(text + "." + hint)


def fetch_verified(url: str, target: Path, verify: Callable[[Path], None], error: Type[Exception], what: str, download: Callable[[str, Path], None],
                   pin_name: str = PIN_NAME, full_zip: bool = True) -> Path:
    """The file `target`, checked by `verify` (D-1119, D-1127: one source for every file). A file that is already there is checked first (cut short by a stop, or damaged: `verify` removes
    it and the file is fetched again). The file is accepted only when its hash matches the pin. When the source gives no file, or one that does not match, ONE plain `error` names the file,
    the address with what it said, what to do (try again later; put the file by hand in the folder of `target`: the next start checks it against the pin) and the other way
    (the full zip carries the file and needs no download)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        try:
            verify(target)
            return target
        except error:
            pass
    token = _DEADLINE.set(time.monotonic() + TOTAL_TIMEOUT)      # ONE time limit for this file, shared by every method (D-1119)
    try:
        try:
            download(url, target)
            verify(target)
            return target
        except OSError as failure:
            problem = f"{url}: {failure}"
        except error as mismatch:
            target.unlink(missing_ok=True)
            problem = f"{url}: {mismatch}"
    finally:
        _DEADLINE.reset(token)
    by_hand = (f"What to do: check the internet connection and the proxy settings and start again later (the site may be down or blocked by a firewall or a company proxy); or get the file {target.name} from the address above (the original site of the file) on a computer or a network that can reach it, put it in the folder {target.parent} under exactly this name "
               f"and start again: the start checks it against the hash pinned in {pin_name}")
    other = "; or use the full zip of the release for your system, which carries it and needs no download." if full_zip else "."
    raise error(f"{what} could not be fetched: the file {target.name}. Tried: {problem}. {by_hand}{other}")


def fetch_archive(pin: dict, platform: str, cache: Path, download: Callable[[str, Path], None] = _http_get_to) -> Path:
    """The verified archive in `cache` (downloaded when it is not there; a cached file is checked too)."""
    entry = archive_for(pin, platform)
    archive = cache / entry["file"]
    return fetch_verified(entry["url"], archive, lambda path: verify(path, entry["sha256"]), QuartoError, "Quarto", download)


def unpack(archive: Path, dest: Path) -> None:
    """Unpack so that dest/bin/quarto (quarto.exe on Windows) exists; the one top folder of the tar (`quarto-<version>/`) is not kept."""
    work = dest.parent / f"_{dest.name}_unpack"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        if archive.name.endswith(".zip"):
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(work)
        else:
            with tarfile.open(archive) as bundle:
                bundle.extractall(work, filter="data")
        entries = [p for p in work.iterdir()]
        root = entries[0] if len(entries) == 1 and entries[0].is_dir() and not (work / "bin").exists() else work
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(root), str(dest))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if quarto_program(dest.parent, dest.name) is None:
        raise QuartoError(f"{archive.name} holds no bin/quarto program; nothing was installed.")


def write_record(root: Path, pin: dict, platform: str) -> Path:
    """quarto/ARCHIVE.txt: exactly which archive this Quarto is (for the licence audit and for a person who asks). The licences of Quarto and of what it bundles
    (Pandoc GPL-2.0-or-later, Deno, Dart Sass, esbuild, Typst) stay where the archive has them: quarto/share/COPYING.md and quarto/share/COPYRIGHT; nothing is removed or changed."""
    entry = archive_for(pin, platform)
    record = root / FOLDER / "ARCHIVE.txt"
    record.write_text("\n".join([
        f"Quarto {pin['version']} for {platform}, the unmodified official archive:",
        f"file:   {entry['file']}",
        f"url:    {entry['url']}",
        f"sha256: {entry['sha256']}",
        "licences: share/COPYING.md and share/COPYRIGHT in this folder (Quarto is MIT licensed; Pandoc is GPL-2.0-or-later, Deno, Dart Sass and esbuild are MIT, Typst is Apache-2.0; see THIRD_PARTY_LICENSES/ of the release).",
        "source: https://github.com/quarto-dev/quarto-cli (the release tag v" + pin["version"] + ")",
        ""]), encoding="utf-8")
    return record


def describe(pin: dict, platform: str) -> str:
    """One line for VERSION.txt: the version, the archive and its hash."""
    entry = archive_for(pin, platform)
    return f"{pin['version']} ({entry['file']}, sha256 {entry['sha256']})"


def quarto_program(root: Path, folder: str = FOLDER) -> Optional[Path]:
    """The Quarto program inside `root/quarto`, or None."""
    for name in ("quarto.exe", "quarto"):
        candidate = root / folder / "bin" / name
        if candidate.is_file():
            return candidate
    return None


def install(root: Path, platform: Optional[str] = None, cache: Optional[Path] = None, pin_file: Optional[Path] = None) -> Path:
    """Fetch (or reuse the cached archive), verify and unpack the pinned Quarto as `root/quarto`; returns its program."""
    platform = platform_name(platform)
    pin = load_pin(pin_file or (root / PIN_NAME if (root / PIN_NAME).is_file() else HERE / PIN_NAME))
    archive = fetch_archive(pin, platform, cache or (root / f"_{FOLDER}_download"))
    unpack(archive, root / FOLDER)
    write_record(root, pin, platform)
    if cache is None:
        shutil.rmtree(root / f"_{FOLDER}_download", ignore_errors=True)
    found = quarto_program(root)
    assert found is not None
    return found


def is_complete(root: Path) -> bool:
    """True when `root/quarto` holds the program AND its record `ARCHIVE.txt`, which `install` writes LAST: a folder without it is the rest of an installation that stopped (a download or an unpack
    that failed half way) and is never taken for a finished one."""
    return quarto_program(root) is not None and (root / FOLDER / "ARCHIVE.txt").is_file()


WHICH_TEXT = """#!/bin/sh
# A stand-in for the system program `which` (D-1124): Quarto starts `which` to find programs, and a bare Linux (Fedora 43 minimal, a slim container) has none. It is in a private folder that is
# LAST on the PATH of the app, so a real `which` always wins; it prints the full path of each name given and exits 1 when one is not found. Nothing is installed on the system.
status=0
for name in "$@"; do
  case "$name" in -*) continue ;; esac
  found=$(command -v -- "$name" 2>/dev/null)
  case "$found" in
    /*) printf '%s\\n' "$found" ;;
    *) status=1 ;;
  esac
done
exit $status
"""
WHICH_FOLDER = "sparmvet-tools"


def _unsafe(path: Path, directory: bool) -> Optional[str]:
    """Why a path under the shared temp folder must not be trusted (not ours, a link, or writable by others); None when it is safe (a planted `which` would run for every user)."""
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        return "it is a symbolic link"
    if directory and not stat.S_ISDIR(info.st_mode):
        return "it is not a folder"
    if info.st_uid != os.getuid():
        return "it belongs to another user"
    if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH) and not directory:
        return "others can write to it"
    return None


def which_stand_in_folder(env: Optional[dict] = None) -> Optional[Path]:
    """Linux and macOS: the private folder that holds the stand-in `which`, made when the computer has no `which` on the PATH of `env` (D-1124); None when the computer has one or on Windows."""
    if os.name == "nt":
        return None
    env = os.environ if env is None else env
    if shutil.which("which", path=env.get("PATH", "")):
        return None
    user = env.get("USER") or (str(os.getuid()) if hasattr(os, "getuid") else "user")
    folder = Path(tempfile.gettempdir()) / f"{WHICH_FOLDER}-{user}"
    try:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        why = _unsafe(folder, directory=True)
        if why:
            print(f"quarto_install: the stand-in folder {folder} is not used: {why}", file=sys.stderr)
            return None
        os.chmod(folder, 0o700)
        program = folder / "which"
        if program.exists() or program.is_symlink():
            why = _unsafe(program, directory=False)
            if why:
                print(f"quarto_install: the stand-in {program} is not used: {why}", file=sys.stderr)
                return None
        if not program.is_file() or program.read_text(encoding="utf-8") != WHICH_TEXT:
            program.write_text(WHICH_TEXT, encoding="utf-8", newline="\n")
        program.chmod(0o755)
    except OSError:
        return None
    return folder


def put_on_path(root: Path, env: Optional[dict] = None) -> Optional[Path]:
    """Put `root/quarto/bin` first on the PATH of `env` (default: this process), so that the app runs this Quarto. Returns the program, or None when it is not there.
    When the computer has no `which`, the private stand-in folder is put LAST on the PATH (D-1124)."""
    env = os.environ if env is None else env
    program = quarto_program(root)
    if program is None:
        return None
    env["PATH"] = str(program.parent) + os.pathsep + env.get("PATH", "")
    stand_in = which_stand_in_folder(env)
    if stand_in is not None:
        env["PATH"] = env["PATH"] + os.pathsep + str(stand_in)
    return program


def prepare(root: Path, fetch: bool = False, platform: Optional[str] = None) -> Optional[str]:
    """What launch.py does at every start: put the shipped Quarto on the PATH; with `fetch` (the uv way) install it first when it is not there.
    Returns None when Quarto is in place, else ONE plain line for the start text (the app still starts: the export then holds report.qmd and says so)."""
    if not is_complete(root) and fetch:
        print("The first start downloads Quarto (it renders the report of an export) and checks its hash; this needs the internet and takes a minute.", flush=True)
        try:
            install(root, platform)
        except QuartoError as error:
            return f"Quarto is not installed: {error}"
    if put_on_path(root) is None:
        return ("Quarto is not in this folder, so an export cannot render its report (report.html): it holds the source report.qmd instead. "
                "A release folder always ships it; this one was changed or built without it.")
    return None
