"""Put the pinned LaTeX (TinyTeX) into a release folder and on the PATH of the app (D-1091).

Quarto renders the PDF form of the report of an export with LaTeX, so every build ships one: TinyTeX, the version and the SHA-256 of release/tinytex.toml,
in the folder `tinytex/` of the release, plus the few TeX packages that TinyTeX-1 lacks and our report needs (the SHA-512 of each is in the same file):
  - the build (assets/scripts/build_portable_release.py) puts it there for the full zip and the container image;
  - the uv way fetches it at its first start (`launch.py --fetch-tinytex`, like Quarto, uv's Python and the libraries), and checks the same hashes.
At every start launch.py puts `tinytex/bin/<system>` first on the PATH of the app, takes the TeX variables of the computer away, and tells Quarto not to install TeX
packages by itself (it would need the internet and a writable tree): the PDF is rendered with this LaTeX and nothing else, and needs no internet.

Nothing here is a guess: a file that does not match its hash is removed and the error says so in plain words.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path
from typing import Callable, Dict, List, Optional

import quarto_install            # next to this file (launch.py and the build put the folder on the import path); the download and hash helpers are the same

HERE = Path(__file__).resolve().parent
PIN_NAME = "tinytex.toml"
FOLDER = "tinytex"
TLPDB = Path("tlpkg") / "texlive.tlpdb"
# The TeX variables of a computer that has its own TeX: none of them reaches the TeX of the release (the tree knows its own places from where its programs are).
HOST_TEX_VARIABLES = ("TEXINPUTS", "TEXFORMATS", "TEXMFCNF", "TEXMFHOME", "TEXMFLOCAL", "TEXMF", "TEXMFDIST", "TEXMFVAR", "TEXMFSYSVAR", "TEXMFCONFIG",
                      "TEXMFSYSCONFIG", "TEXMFCACHE", "TEXMFDBS", "TEXMFAUXTREES", "TEXMFOUTPUT", "TEXFONTS", "TEXPSHEADERS", "TFMFONTS", "T1FONTS", "OPENTYPEFONTS",
                      "TTFONTS", "LUAINPUTS", "LIBINPUTS", "OSFONTDIR", "TEXPICTS", "TEXPOOL", "TEXDOCS", "VFFONTS", "PKFONTS", "SELFAUTOLOC", "SELFAUTODIR", "SELFAUTOPARENT",
                      "KPATHSEA_DEBUG", "TEXMFHOME_SAVED")
QUARTO_LATEX_FLAG = "latex-auto-install:false"   # `quarto render ... -M latex-auto-install:false`: a missing TeX package is an error that names it, never an install from the internet
ENVIRONMENT_MARK = "SPARMVET_TINYTEX"            # set by prepare(): the folder of the TeX of this release; the export asks it whether to pass QUARTO_LATEX_FLAG


class TinyTexError(Exception):
    """A plain-words reason the LaTeX could not be put in place."""


def platform_name(platform: Optional[str] = None) -> str:
    try:
        return quarto_install.platform_name(platform)
    except quarto_install.QuartoError as error:
        raise TinyTexError(str(error).replace("Quarto", "TinyTeX")) from error


def load_pin(path: Path) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def archive_for(pin: dict, platform: str) -> dict:
    """{file, sha256, url, top, bin} of the TinyTeX archive for `platform`."""
    entry = pin.get(platform)
    if not entry or not all(entry.get(key) for key in ("file", "sha256", "top", "bin")):
        raise TinyTexError(f"{PIN_NAME} pins no TinyTeX archive (file, sha256, top, bin) for {platform}.")
    url = pin["url"].format(version=pin["version"], file=entry["file"])
    return {"file": entry["file"], "sha256": entry["sha256"].lower(), "top": entry["top"], "bin": entry["bin"],
            "url": url}


def extra_packages(pin: dict) -> List[dict]:
    """The TeX packages added to the archive: [{name, revision, version, license, sha512, url}]."""
    rows = []
    for item in pin.get("packages", {}).get("extra", []):
        if not all(item.get(key) for key in ("name", "revision", "sha512", "license")):
            raise TinyTexError(f"{PIN_NAME}: an extra package needs name, revision, license and sha512 ({item}).")
        url = pin["packages"]["repository"].format(name=item["name"])
        rows.append({**item, "sha512": item["sha512"].lower(), "url": url})
    return rows


def sha256_of(path: Path) -> str:
    return quarto_install.sha256_of(path)


def sha512_of(path: Path) -> str:
    digest = hashlib.sha512()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _verify(path: Path, expected: str, algorithm: str, what: str) -> None:
    """Stop, in plain words, when the file is not the pinned one; the bad file is removed so that it is never reused."""
    actual = sha256_of(path) if algorithm == "sha256" else sha512_of(path)
    if actual != expected.lower():
        path.unlink(missing_ok=True)
        raise TinyTexError(f"The downloaded {what} ({path.name}) does not match the {algorithm.upper()} pinned in {PIN_NAME} (expected {expected}, got {actual}). "
                           "The file was removed and nothing was installed. If the pin is old (a server keeps only the newest revision of a TeX package), update the pin; "
                           "otherwise run again, and if it repeats, do not use this download.")


def _fetch(url, target: Path, expected: str, algorithm: str, what: str, download: Callable[[str, Path], None]) -> Path:
    """The verified file (one source, D-1127)."""
    return quarto_install.fetch_verified(url, target, lambda path: _verify(path, expected, algorithm, what), TinyTexError, what, download, PIN_NAME)


def fetch_archive(pin: dict, platform: str, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> Path:
    """The verified TinyTeX archive in `cache` (downloaded when it is not there; a cached file is checked too)."""
    entry = archive_for(pin, platform)
    return _fetch(entry["url"], cache / entry["file"], entry["sha256"], "sha256", "TinyTeX", download)


def fetch_extra(package: dict, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> Path:
    return _fetch(package["url"], cache / f"{package['name']}-{package['revision']}.tar.xz", package["sha512"], "sha512", f"TeX package {package['name']}", download)


def sevenzip() -> Optional[str]:
    """A 7-Zip program (the Windows archive of TinyTeX is a self-extracting 7z file), or None."""
    for name in ("7z", "7zz", "7za", "7zr"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if Path(candidate).is_file():
            return candidate
    return None


def extract_windows_archive(archive: Path, work: Path, run: Callable = subprocess.run) -> None:
    """Unpack TinyTeX-1-windows-*.exe (a 7-Zip self-extracting archive) into `work`: with 7-Zip when there is one, else (only on Windows) by running the archive itself
    with its own switches (-y: yes to all, -o: the folder), which is how the TinyTeX installers unpack it."""
    program = sevenzip()
    if program is not None:
        command = [program, "x", "-y", f"-o{work}", str(archive)]
    elif os.name == "nt":
        command = [str(archive), "-y", f"-o{work}"]
    else:
        raise TinyTexError("The Windows TinyTeX archive is a 7-Zip file and no 7-Zip program (7z, 7zz, 7za) is on this computer. Install p7zip (for example `dnf install p7zip-plugins`, "
                           "`apt install p7zip-full`) and build again.")
    try:
        result = run(command, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=quarto_install.STEP_TIMEOUT)      # D-1119: no keyboard input, a time limit
    except subprocess.TimeoutExpired as error:
        raise TinyTexError(f"Unpacking {archive.name} was stopped after {quarto_install.STEP_TIMEOUT // 60} minutes ({' '.join(command[:2])} ...).") from error
    if result.returncode != 0:
        raise TinyTexError(f"Unpacking {archive.name} failed ({' '.join(command[:2])} ... exit {result.returncode}): {(result.stderr or result.stdout or '').strip()[:300]}")


def dereference_links(tree: Path) -> List[str]:
    """Replace every symbolic link of the tree by a copy of what it points to (a zip or a Windows computer may not keep links; the programs of TeX choose their format
    by the name they are called with, which a copy keeps). A link that points outside the tree or nowhere is removed. Returns what was done, as readable lines."""
    done: List[str] = []
    for path in sorted(tree.rglob("*")):
        if not path.is_symlink():
            continue
        target = path.resolve()
        relative = path.relative_to(tree).as_posix()
        path.unlink()
        if target.is_file() and tree.resolve() in target.parents:
            shutil.copy2(target, path)
            done.append(f"{relative}: copy of {target.relative_to(tree.resolve()).as_posix()}")
        else:
            done.append(f"{relative}: removed (its target is not in the tree)")
    return done


def prune(tree: Path, pin: dict, platform: str) -> List[str]:
    """Take out what the pin lists as not needed (engines the report never uses, tlmgr's installers and caches). A listed path that is not there is an error: the
    pinned archive changed and the list must be read again. Returns the removed paths."""
    entry = archive_for(pin, platform)
    removed: List[str] = []
    listed = (pin.get("prune", {}) or {}).get(platform, [])
    for item in listed:
        path = tree / item.format(bin=entry["bin"])
        if not (path.exists() or path.is_symlink()):
            raise TinyTexError(f"{PIN_NAME} lists {item} to take out, and it is not in the TinyTeX archive of {platform}. The archive is not the one the list was made for: read the list again.")
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
        removed.append(item.format(bin=entry["bin"]))
    return removed


def unpack(archive: Path, dest: Path, platform: str, pin: dict) -> None:
    """Unpack so that dest/bin/<system>/lualatex exists, with the links of the tree replaced by copies (dereference_links); the one top folder of the archive is not kept."""
    entry = archive_for(pin, platform)
    work = dest.parent / f"_{dest.name}_unpack"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        if archive.name.endswith(".exe"):
            extract_windows_archive(archive, work)
        else:
            with tarfile.open(archive) as bundle:
                bundle.extractall(work, filter="data")
        root = work / entry["top"]
        if not root.is_dir():
            raise TinyTexError(f"{archive.name} holds no folder '{entry['top']}': it is not the TinyTeX archive that {PIN_NAME} describes.")
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(root), str(dest))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if tex_bin(dest.parent, dest.name) is None:
        raise TinyTexError(f"{archive.name} holds no lualatex program; nothing was installed.")


LS_R_HEADER = "% ls-R -- filename database for kpathsea; do not change this line."


def ls_r_text(folder: Path) -> str:
    """The text of the ls-R file of `folder`, the way mktexlsr writes it: the header, then for each folder (the root first, then the others in name order) the line
    `./<path>:` and the names it holds (files and folders, in name order, `ls-R` itself included), a blank line between the sections. kpathsea trusts an ls-R file it
    finds, so a file that is not listed in it is never found: it must be written again after files are put into the folder."""
    lines = [LS_R_HEADER, ""]
    sections = [Path(".")] + sorted(p.relative_to(folder) for p in folder.rglob("*") if p.is_dir())
    for index, relative in enumerate(sorted(set(sections), key=lambda p: p.as_posix())):
        names = sorted({entry.name for entry in (folder / relative).iterdir()} | ({"ls-R"} if relative == Path(".") else set()))
        lines.append(f"./{'' if relative == Path('.') else relative.as_posix()}:".replace("./.:", "./:"))
        lines += names
        lines.append("")
    return "\n".join(lines)


def write_ls_r(folder: Path) -> None:
    """(Re)write `folder/ls-R` (see ls_r_text). A read-only old file is replaced."""
    target = folder / "ls-R"
    target.unlink(missing_ok=True)
    target.write_text(ls_r_text(folder), encoding="utf-8", newline="\n")


def install_extra(tree: Path, package: dict, archive: Path) -> List[str]:
    """Put the files of one extra TeX package into the tree: its TeX files (paths of the TDS, `tex/latex/...`) into texmf-local, which TinyTeX searches by itself
    (its ls-R file is written again after the packages are in), and its record `tlpkg/tlpobj/<name>.tlpobj` into the tree and into the database tlpkg/texlive.tlpdb (the list of what is installed).
    Returns the files written (relative to the tree)."""
    written: List[str] = []
    local = tree / "texmf-local"
    with tarfile.open(archive) as bundle:
        for member in bundle:
            if not member.isfile():
                continue
            name = Path(member.name)
            if name.is_absolute() or ".." in name.parts:
                raise TinyTexError(f"The archive of the TeX package {package['name']} holds an unsafe path ({member.name}); nothing was installed.")
            target = tree / name if name.parts[0] == "tlpkg" else local / name
            target.parent.mkdir(parents=True, exist_ok=True)
            handle = bundle.extractfile(member)
            assert handle is not None
            target.write_bytes(handle.read())
            written.append(target.relative_to(tree).as_posix())
    record = tree / "tlpkg" / "tlpobj" / f"{package['name']}.tlpobj"
    if not record.is_file():
        raise TinyTexError(f"The archive of the TeX package {package['name']} holds no tlpkg/tlpobj/{package['name']}.tlpobj record.")
    database = tree / TLPDB
    data = database.read_bytes()
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    block = record.read_bytes().replace(b"\r\n", b"\n").strip(b"\n").replace(b"\n", newline)
    if f"name {package['name']}".encode() + newline in data:
        raise TinyTexError(f"The TeX package {package['name']} is already in the database of the TinyTeX archive: the pin lists a package that TinyTeX already has.")
    database.write_bytes(data.rstrip(b"\r\n") + newline + newline + block + newline)
    return written


def install_extras(tree: Path, pin: dict, cache: Path, download: Callable[[str, Path], None] = quarto_install._http_get_to) -> List[dict]:
    """Download (or reuse, checked), verify and install every extra package of the pin; returns the pin's rows."""
    rows = extra_packages(pin)
    for package in rows:
        install_extra(tree, package, fetch_extra(package, cache, download))
    write_ls_r(tree / "texmf-local")
    return rows


def installed_packages(tree: Path) -> Dict[str, dict]:
    """{name: {revision, license}} of the packages in the tree's database (the license is the catalogue's, when the database has it)."""
    found: Dict[str, dict] = {}
    text = (tree / TLPDB).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    for block in text.split("\n\n"):
        fields: Dict[str, str] = {}
        for line in block.splitlines():
            key, _, value = line.partition(" ")
            if key in ("name", "revision", "catalogue-license", "catalogue-version", "category") and key not in fields:
                fields[key] = value.strip()
        if "name" in fields and "." not in fields["name"].replace("texlive.infra", "") and not fields["name"].startswith("00texlive"):
            found[fields["name"]] = {"revision": fields.get("revision", ""), "license": fields.get("catalogue-license", ""), "version": fields.get("catalogue-version", "")}
    return found


def write_record(root: Path, pin: dict, platform: str, removed: List[str]) -> Path:
    """tinytex/ARCHIVE.txt: exactly which archives this LaTeX is made of (for the licence audit and for a person who asks)."""
    entry = archive_for(pin, platform)
    lines = [f"TinyTeX {pin['version']} (TeX Live {pin['texlive']}) for {platform}: the official archive, with the changes below.",
             f"file:   {entry['file']}",
             f"url:    {entry['url']}",
             f"sha256: {entry['sha256']}",
             "extra TeX packages (files of the CTAN archives, each checked against its SHA-512; installed in texmf-local):"]
    for package in extra_packages(pin):
        lines.append(f"  {package['name']} revision {package['revision']} {package['version']} ({package['license']}) sha512 {package['sha512']}")
    lines.append("taken out of the archive (see prune in tinytex.toml): " + (", ".join(removed) if removed else "nothing"))
    lines += ["licences: THIRD_PARTY_LICENSES/ of the release (texlive-packages.txt lists the licence of every package; LICENSE.TL and LICENSE.CTAN are in this folder).",
              f"source of the programs: TeX Live source release {pin['texlive_source']} (the programs of TinyTeX are the unmodified TeX Live binaries)", ""]
    record = root / FOLDER / "ARCHIVE.txt"
    record.write_text("\n".join(lines), encoding="utf-8")
    return record


def describe(pin: dict, platform: str) -> str:
    """One line for VERSION.txt: the version, the archive and its hash, and the number of extra packages."""
    entry = archive_for(pin, platform)
    return f"TinyTeX {pin['version']} ({entry['file']}, sha256 {entry['sha256']}) + {len(extra_packages(pin))} TeX packages"


def tex_bin(root: Path, folder: str = FOLDER) -> Optional[Path]:
    """The program folder of the TeX in `root/tinytex` (the one that holds lualatex), or None."""
    base = root / folder / "bin"
    if not base.is_dir():
        return None
    for candidate in sorted(p for p in base.iterdir() if p.is_dir()):
        if (candidate / "lualatex").is_file() or (candidate / "lualatex.exe").is_file():
            return candidate
    return None


def install(root: Path, platform: Optional[str] = None, cache: Optional[Path] = None, pin_file: Optional[Path] = None,
            download: Callable[[str, Path], None] = quarto_install._http_get_to) -> Path:
    """Fetch (or reuse the cached archives), verify and unpack the pinned TinyTeX as `root/tinytex`, take out what the pin lists, replace the links by copies, add the
    extra TeX packages; returns the program folder."""
    platform = platform_name(platform)
    pin = load_pin(pin_file or (root / PIN_NAME if (root / PIN_NAME).is_file() else HERE / PIN_NAME))
    cache = cache or (root / f"_{FOLDER}_download")
    archive = fetch_archive(pin, platform, cache, download)
    unpack(archive, root / FOLDER, platform, pin)
    removed = prune(root / FOLDER, pin, platform)
    dereference_links(root / FOLDER)
    install_extras(root / FOLDER, pin, cache, download)
    write_record(root, pin, platform, removed)
    if cache == root / f"_{FOLDER}_download":
        shutil.rmtree(cache, ignore_errors=True)
    found = tex_bin(root)
    assert found is not None
    return found


def clean_environment(env: dict) -> List[str]:
    """Take the TeX variables of the computer out of `env` (so a TeX Live of the computer cannot change where this TeX looks). Returns the names removed."""
    removed = [name for name in HOST_TEX_VARIABLES if name in env]
    for name in removed:
        del env[name]
    return removed


def writable_texmf_var(root: Path) -> Optional[Path]:
    """None when the tree's own texmf-var is writable (TeX keeps its font cache there); else a folder of the computer's temporary files that is (a read-only image or folder)."""
    var = root / FOLDER / "texmf-var"
    probe = var / "luatex-cache"
    try:
        probe.mkdir(parents=True, exist_ok=True)
        test = probe / ".sparmvet_write_test"
        test.write_text("x", encoding="utf-8")
        test.unlink()
        return None
    except OSError:
        pass
    user = os.environ.get("USERNAME") or os.environ.get("USER") or (str(os.getuid()) if hasattr(os, "getuid") else "user")
    folder = Path(tempfile.gettempdir()) / f"sparmvet-texmf-{user}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def is_complete(root: Path) -> bool:
    """True when `root/tinytex` holds lualatex AND its record `ARCHIVE.txt`, which `install` writes LAST (after the extra TeX packages): a tree without it is the rest of an installation that
    stopped at a package (a download that failed) and is never taken for a finished one, so that the uv way fetches again instead of starting with a TeX that lacks packages."""
    return tex_bin(root) is not None and (root / FOLDER / "ARCHIVE.txt").is_file()


def put_on_path(root: Path, env: Optional[dict] = None) -> Optional[Path]:
    """Put `root/tinytex/bin/<system>` first on the PATH of `env` (default: this process), take the TeX variables of the computer away, give TeX a writable place for its
    caches when the tree is read-only, and set SPARMVET_TINYTEX (the export then tells Quarto not to install packages). Returns the program folder, or None when it is not there."""
    env = os.environ if env is None else env
    program = tex_bin(root)
    if program is None:
        return None
    clean_environment(env)
    env["PATH"] = str(program) + os.pathsep + env.get("PATH", "")
    env[ENVIRONMENT_MARK] = str(root / FOLDER)
    # LuaTeX indexes the fonts of the computer when it builds its font list (minutes on a computer with many fonts) and the report uses only the Latin Modern of this tree:
    # point it at a folder that does not exist, so no font of the computer is read or can change the PDF.
    env["OSFONTDIR"] = str(root / FOLDER / "no-system-fonts")
    cache = writable_texmf_var(root)
    if cache is not None:
        env["TEXMFVAR"] = str(cache)
    return program


def prepare(root: Path, fetch: bool = False, platform: Optional[str] = None) -> Optional[str]:
    """What launch.py does at every start: put the shipped TeX on the PATH; with `fetch` (the uv way) install it first when it is not there.
    Returns None when TeX is in place, else ONE plain line for the start text (the app still starts: the PDF choice of the export then says it cannot be made)."""
    if not is_complete(root) and fetch:
        print("The first start downloads LaTeX (TinyTeX; it renders the PDF report of an export) and checks its hashes; this needs the internet and takes a minute or two.", flush=True)
        try:
            install(root, platform)
        except (TinyTexError, quarto_install.QuartoError) as error:
            return f"LaTeX is not installed: {error}"
    if put_on_path(root) is None:
        return ("LaTeX is not in this folder, so the PDF report of an export cannot be made (the HTML and Word forms still can): the export then holds the source report.qmd instead. "
                "A release folder always ships it; this one was changed or built without it.")
    return None


def is_read_only_tree(root: Path) -> bool:
    """True when the tree cannot be written (used by the isolation report)."""
    return writable_texmf_var(root) is not None
